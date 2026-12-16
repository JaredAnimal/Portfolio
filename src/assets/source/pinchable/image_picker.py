"""Image library for Pinchable: a local folder plus a tiny web page to pick and upload images.

The folder is the source of truth. Drop images into it, or use the page at http://127.0.0.1:<port>.
The current choice is saved in selected.txt so it survives restarts.
"""

import json
import threading
import urllib.parse
from http.server import BaseHTTPRequestHandler, ThreadingHTTPServer
from pathlib import Path

import cv2
import numpy as np

IMAGE_EXTS = {".png", ".jpg", ".jpeg", ".bmp", ".webp"}
MAX_UPLOAD_BYTES = 25 * 1024 * 1024
MAX_SIDE = 1024  # longest side of a loaded image is capped at this (aspect ratio kept)


class ImageLibrary:
    def __init__(self, folder: Path):
        self.folder = folder
        self.folder.mkdir(exist_ok=True)
        self.state_file = folder.parent / "selected.txt"
        self.lock = threading.Lock()
        self.selected = None          # file name, or None for the plain green square
        self._cache_key = None
        self._cache_img = None
        if self.state_file.exists():
            name = self.state_file.read_text(encoding="utf-8").strip()
            if name and (folder / name).is_file():
                self.selected = name
        if self.selected is None:
            names = self.list()
            self.selected = names[0] if names else None

    def list(self):
        return sorted(p.name for p in self.folder.iterdir()
                      if p.is_file() and p.suffix.lower() in IMAGE_EXTS)

    def select(self, name):
        if name is not None:
            name = Path(name).name
            if not (self.folder / name).is_file():
                return False
        with self.lock:
            self.selected = name
        self.state_file.write_text(name or "", encoding="utf-8")
        return True

    def step(self, delta):
        """Cycle through the folder (used by the n / p keys). None = green square."""
        options = [None] + self.list()
        with self.lock:
            cur = self.selected if self.selected in options else None
        self.select(options[(options.index(cur) + delta) % len(options)])

    def save_upload(self, name, data):
        name = Path(name).name
        if Path(name).suffix.lower() not in IMAGE_EXTS:
            raise ValueError("unsupported file type")
        if cv2.imdecode(np.frombuffer(data, np.uint8), cv2.IMREAD_UNCHANGED) is None:
            raise ValueError("not a readable image")
        (self.folder / name).write_bytes(data)
        return name

    def current_image(self):
        """The selected image as a BGR or BGRA array (original aspect ratio), or None for the green square."""
        with self.lock:
            name = self.selected
        if name is None:
            return None
        path = self.folder / name
        try:
            key = (name, path.stat().st_mtime)
        except FileNotFoundError:
            return None
        if key != self._cache_key:
            self._cache_key, self._cache_img = key, load_image(path)
        return self._cache_img


def load_image(path: Path):
    img = cv2.imdecode(np.fromfile(str(path), np.uint8), cv2.IMREAD_UNCHANGED)
    if img is None:
        return None
    if img.ndim == 2:
        img = cv2.cvtColor(img, cv2.COLOR_GRAY2BGR)
    h, w = img.shape[:2]
    if max(h, w) > MAX_SIDE:  # keep the full image and its aspect ratio, just cap the size
        scale = MAX_SIDE / max(h, w)
        img = cv2.resize(img, (max(int(w * scale), 1), max(int(h * scale), 1)), interpolation=cv2.INTER_AREA)
    return img


PAGE = """<!DOCTYPE html>
<html><head><meta charset="utf-8"><title>Pinchable images</title>
<style>
 body{font-family:system-ui,sans-serif;margin:24px;background:#111;color:#eee}
 h1{font-size:20px;margin:0 0 4px} p{color:#aaa;margin:0 0 16px}
 #grid{display:grid;grid-template-columns:repeat(auto-fill,minmax(150px,1fr));gap:12px}
 .tile{background:#222;border:3px solid transparent;border-radius:10px;padding:6px;cursor:pointer;text-align:center}
 .tile.sel{border-color:#2ecc40} .tile img,.tile .green{width:100%;aspect-ratio:1;object-fit:contain;border-radius:6px;display:block}
 .tile .green{background:#00c800} .tile span{display:block;font-size:12px;margin-top:6px;word-break:break-all}
 #drop{border:2px dashed #555;border-radius:10px;padding:18px;text-align:center;margin-bottom:16px;color:#aaa}
 #drop.over{border-color:#2ecc40;color:#eee}
</style></head><body>
<h1>Pinchable images</h1>
<p>Click an image to put it in the square. Files live in <code>__FOLDER__</code>.</p>
<div id="drop">Drop images here, or <label style="text-decoration:underline;cursor:pointer">browse
 <input id="file" type="file" accept="image/*" multiple hidden></label></div>
<div id="grid"></div>
<script>
async function refresh(){
  const s = await (await fetch('/state')).json();
  const grid = document.getElementById('grid'); grid.innerHTML='';
  const add = (name,label) => {
    const t=document.createElement('div'); t.className='tile'+(s.selected===name?' sel':'');
    t.innerHTML = name===null ? '<div class="green"></div>' : '<img loading="lazy">';
    if(name!==null) t.querySelector('img').src='/images/'+encodeURIComponent(name)+'?t='+Date.now();
    const sp=document.createElement('span'); sp.textContent=label; t.appendChild(sp);
    t.onclick=async()=>{await fetch('/select',{method:'POST',body:JSON.stringify({name})}); refresh();};
    grid.appendChild(t);
  };
  add(null,'Green square');
  s.images.forEach(n=>add(n,n));
}
async function upload(files){
  for(const f of files){
    const r=await fetch('/upload?name='+encodeURIComponent(f.name),{method:'POST',body:f});
    if(!r.ok) alert(f.name+': '+await r.text());
  }
  refresh();
}
document.getElementById('file').onchange=e=>upload(e.target.files);
const drop=document.getElementById('drop');
drop.ondragover=e=>{e.preventDefault();drop.classList.add('over')};
drop.ondragleave=()=>drop.classList.remove('over');
drop.ondrop=e=>{e.preventDefault();drop.classList.remove('over');upload(e.dataTransfer.files)};
refresh(); setInterval(refresh,3000);
</script></body></html>"""


def start_server(library: ImageLibrary, port: int):
    page = PAGE.replace("__FOLDER__", str(library.folder)).encode("utf-8")

    class Handler(BaseHTTPRequestHandler):
        def log_message(self, *args):
            pass

        def _send(self, code, body, ctype="text/plain; charset=utf-8"):
            self.send_response(code)
            self.send_header("Content-Type", ctype)
            self.send_header("Content-Length", str(len(body)))
            self.send_header("Cache-Control", "no-store")
            self.end_headers()
            self.wfile.write(body)

        def do_GET(self):
            url = urllib.parse.urlparse(self.path)
            if url.path == "/":
                self._send(200, page, "text/html; charset=utf-8")
            elif url.path == "/state":
                with library.lock:
                    sel = library.selected
                body = json.dumps({"selected": sel, "images": library.list()}).encode()
                self._send(200, body, "application/json")
            elif url.path.startswith("/images/"):
                name = Path(urllib.parse.unquote(url.path[len("/images/"):])).name
                path = library.folder / name
                if path.suffix.lower() in IMAGE_EXTS and path.is_file():
                    ctype = {".png": "image/png", ".webp": "image/webp", ".bmp": "image/bmp"}.get(
                        path.suffix.lower(), "image/jpeg")
                    self._send(200, path.read_bytes(), ctype)
                else:
                    self._send(404, b"not found")
            else:
                self._send(404, b"not found")

        def do_POST(self):
            url = urllib.parse.urlparse(self.path)
            length = int(self.headers.get("Content-Length") or 0)
            if length > MAX_UPLOAD_BYTES:
                self._send(413, b"file too large")
                return
            data = self.rfile.read(length)
            if url.path == "/select":
                try:
                    name = json.loads(data or b"{}").get("name")
                except ValueError:
                    name = None
                self._send(200 if library.select(name) else 404, b"ok")
            elif url.path == "/upload":
                name = urllib.parse.parse_qs(url.query).get("name", [""])[0]
                try:
                    saved = library.save_upload(name, data)
                    library.select(saved)
                    self._send(200, b"ok")
                except ValueError as e:
                    self._send(400, str(e).encode())
            else:
                self._send(404, b"not found")

    server = ThreadingHTTPServer(("127.0.0.1", port), Handler)  # local machine only
    threading.Thread(target=server.serve_forever, daemon=True).start()
    return server

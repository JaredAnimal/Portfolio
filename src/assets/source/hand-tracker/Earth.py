import math
from pathlib import Path

import cv2
import numpy as np

TEXTURE_PATH = Path(__file__).with_name("earth.jpg")


def rotation_matrix(spin_deg, tilt_deg):
    """Spin around the Earth's vertical axis, then tilt the north pole toward you."""
    s, t = math.radians(spin_deg), math.radians(tilt_deg)
    spin = np.array([[ math.cos(s), 0, math.sin(s)],
                     [ 0,           1, 0          ],
                     [-math.sin(s), 0, math.cos(s)]], dtype=np.float32)
    tilt = np.array([[1, 0,            0           ],
                     [0, math.cos(t), -math.sin(t)],
                     [0, math.sin(t),  math.cos(t)]], dtype=np.float32)
    return tilt @ spin


class EarthRenderer:
    def __init__(self, size=360, texture_path=TEXTURE_PATH, texture_width=2048):
        tex = cv2.imread(str(texture_path))
        if tex is None:
            raise FileNotFoundError(f"Could not load {texture_path}")
        if tex.shape[1] > texture_width:
            tex = cv2.resize(tex, (texture_width, texture_width // 2), interpolation=cv2.INTER_AREA)
        self.tex = tex
        self.tex_h, self.tex_w = tex.shape[:2]
        self.size = size

        # --- Precomputed once: screen pixel -> point on the front of a unit sphere ---
        c = (np.arange(size, dtype=np.float32) + 0.5) / size * 2 - 1   # pixel centers, -1..1
        u, v = np.meshgrid(c, c)
        r2 = u * u + v * v
        self.inside = r2 <= 1.0
        z = np.sqrt(np.clip(1.0 - r2, 0.0, 1.0))
        # 3 x N array of (x, y, z) for pixels inside the circle (y flipped: screen y points down)
        self.points = np.stack([u[self.inside], -v[self.inside], z[self.inside]])

        # Lighting: light from upper-left-front, plus some ambient so the dark side isn't pure black
        light = np.array([-0.5, 0.4, 0.75], dtype=np.float32)
        light /= np.linalg.norm(light)
        lambert = np.clip(light @ self.points, 0.0, 1.0)
        shade = np.zeros((size, size), np.float32)
        shade[self.inside] = 0.18 + 0.82 * lambert
        self.shade = shade[..., None]

        # Atmosphere: blue tint that gets stronger toward the edge (where z -> 0)
        rim = np.zeros((size, size), np.float32)
        rim[self.inside] = (1.0 - z[self.inside]) ** 3
        self.rim = rim[..., None] * np.array([255, 160, 80], np.float32)   # BGR light blue

        # Alpha mask with a ~1.5 px soft edge so the circle isn't jagged
        r = np.sqrt(r2)
        edge = 1.5 * 2 / size
        self.alpha = np.clip((1.0 - r) / edge, 0.0, 1.0).astype(np.float32)

        # Lookup tables for cv2.remap, filled in by render()
        self.map_x = np.zeros((size, size), np.float32)
        self.map_y = np.zeros((size, size), np.float32)

    def render(self, spin_deg=0.0, tilt_deg=0.0):
        """Returns (BGR image, alpha mask), both size x size."""
        # Screen point -> Earth point: inverse rotation, and R^-1 = R^T for rotations
        R = rotation_matrix(spin_deg, tilt_deg)
        x, y, z = R.T @ self.points

        # Earth point -> latitude/longitude -> texture pixel
        lon = np.arctan2(x, z)                       # -pi..pi, 0 = Greenwich facing you
        lat = np.arcsin(np.clip(y, -1.0, 1.0))       # -pi/2..pi/2
        self.map_x[self.inside] = (lon / (2 * np.pi) + 0.5) * self.tex_w - 0.5
        self.map_y[self.inside] = np.clip((0.5 - lat / np.pi) * self.tex_h - 0.5, 0, self.tex_h - 1)

        img = cv2.remap(self.tex, self.map_x, self.map_y, cv2.INTER_LINEAR,
                        borderMode=cv2.BORDER_WRAP)   # wrap so the 180° seam blends

        img = img.astype(np.float32) * self.shade + self.rim
        return np.clip(img, 0, 255).astype(np.uint8), self.alpha


    def render_at(self, size, spin_deg=0.0, tilt_deg=0.0):
        """
        Render at the renderer's fixed size, then shrink (or grow) to `size` pixels.
        Rebuilding the renderer for every new size would redo all the precomputation,
        while cv2.resize on a small image is nearly free.
        """
        img, alpha = self.render(spin_deg, tilt_deg)
        size = max(int(round(size)), 2)
        if size == self.size:
            return img, alpha
        interp = cv2.INTER_AREA if size < self.size else cv2.INTER_LINEAR
        return (cv2.resize(img, (size, size), interpolation=interp),
                cv2.resize(alpha, (size, size), interpolation=interp))


def overlay(frame, img, alpha, cx, cy):
    """Alpha-blend img onto frame, centered at (cx, cy). Clips at the frame edges."""
    H, W = frame.shape[:2]
    h, w = img.shape[:2]
    x0, y0 = int(round(cx - w / 2)), int(round(cy - h / 2))
    fx0, fy0 = max(x0, 0), max(y0, 0)
    fx1, fy1 = min(x0 + w, W), min(y0 + h, H)
    if fx0 >= fx1 or fy0 >= fy1:
        return
    sub = img[fy0 - y0:fy1 - y0, fx0 - x0:fx1 - x0].astype(np.float32)
    a = alpha[fy0 - y0:fy1 - y0, fx0 - x0:fx1 - x0, None]
    roi = frame[fy0:fy1, fx0:fx1].astype(np.float32)
    frame[fy0:fy1, fx0:fx1] = (sub * a + roi * (1 - a)).astype(np.uint8)


if __name__ == "__main__":
    # Test: render the Earth on a black background, no camera
    earth = EarthRenderer(size=500)
    img, alpha = earth.render(spin_deg=0, tilt_deg=15)
    canvas = np.zeros((600, 600, 3), np.uint8)
    overlay(canvas, img, alpha, 300, 300)
    cv2.imshow("earth test (any key to close)", canvas)
    cv2.waitKey(0)
    cv2.destroyAllWindows()
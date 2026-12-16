"""Pinchable: pinch with both hands, pull them apart, and a green square appears.

The square shows the image picked at http://127.0.0.1:8765 (files live in ./images), or green if none.
Controls in the preview window: q or Esc quits, n / p cycle to the next / previous image. Run with --max-frames N to exit on its own after N frames.
"""

import argparse
import math
import time
import urllib.request
import webbrowser
from pathlib import Path

import cv2
import mediapipe as mp
import numpy as np
import pyvirtualcam
from pyvirtualcam import PixelFormat
from mediapipe.tasks.python import BaseOptions, vision

from image_picker import ImageLibrary, start_server

# ---------------------------------------------------------------- tunables --
CAMERA_INDEX = 0
FRAME_WIDTH = 1280
FRAME_HEIGHT = 720
MIRROR = True                 # flip the image so it feels like a mirror

# Pinch = distance(thumb tip 4, index tip 8) / hand size (wrist 0 -> middle knuckle 9)
PINCH_START_RATIO = 0.25      # pinch begins below this
PINCH_END_RATIO = 0.40        # pinch ends above this (hysteresis)

ARM_DISTANCE_PX = 80          # both pinch points must start this close together to arm
CORNER_SCALE = 1.0            # the two pinches are opposite corners of the rectangle (scaled by this)
MIN_SIDE_PX = 12              # width/height never go below this, so a flat pull is still visible
SHOW_SIZE_PX = 130            # rectangle shows once its diagonal grows above this
HIDE_SIZE_PX = 85             # rectangle hides (and disarms) when its diagonal drops below this
KEEP_ON_RELEASE = True        # letting go leaves it in place; pinch both hands again to grab and resize it
GRAB_MARGIN_PX = None         # None = pinching both hands anywhere grabs a placed rectangle (it jumps to your fingers);
                              # a number = both pinches must be on it or within this many px of its edge

# Aspect snap: the shape stretches freely, but locks to the image's own aspect ratio (1:1 for the
# plain green square) when it gets within ASPECT_SNAP_IN of it, and unlocks past ASPECT_SNAP_OUT.
ASPECT_SNAP_IN = 0.40         # 40%
ASPECT_SNAP_OUT = 0.50        # 50% (hysteresis so it doesn't flicker at the edge)

SMOOTHING_ALPHA = 0.9        # exponential smoothing for center and size (1 = no smoothing; lower = steadier but laggier)
SQUARE_COLOR = (0, 200, 0)    # BGR green

# Raise these if faces or other objects get picked up as hands; lower them if real hands drop out.
MIN_DETECTION_CONFIDENCE = 0.8   # palm detector score needed to find a new hand
MIN_PRESENCE_CONFIDENCE = 0.8    # landmark model's "this is still a hand" score, checked every frame
MIN_TRACKING_CONFIDENCE = 0.7
VIRTUAL_CAMERA = True         # send the result to "OBS Virtual Camera" so Zoom can use it
VCAM_FPS = 30
SHOW_PREVIEW = True           # local preview window (overlays below appear only here, never in Zoom)
SHOW_DEBUG = False            # landmarks, pinch ratios and state text
SHOW_FPS = False              # frames per second readout at the top
FPS_SMOOTHING = 0.1           # exponential smoothing on the FPS readout

IMAGE_FOLDER = Path(__file__).with_name("images")  # images that can fill the square
PICKER_PORT = 8765            # image picker page at http://127.0.0.1:8765 (0 = off)
OPEN_PICKER_ON_START = False  # open the picker page in your browser when Pinchable starts

MODEL_URL = ("https://storage.googleapis.com/mediapipe-models/hand_landmarker/"
             "hand_landmarker/float16/latest/hand_landmarker.task")
MODEL_PATH = Path(__file__).with_name("hand_landmarker.task")
# ---------------------------------------------------------------------------

THUMB_TIP, INDEX_TIP, WRIST, MIDDLE_MCP = 4, 8, 0, 9


def dist(a, b):
    return math.hypot(a[0] - b[0], a[1] - b[1])


def ensure_model():
    if not MODEL_PATH.exists():
        print(f"Downloading hand model to {MODEL_PATH} ...")
        urllib.request.urlretrieve(MODEL_URL, MODEL_PATH)
    return str(MODEL_PATH)


class Hand:
    """One tracked hand with its own pinch hysteresis."""

    def __init__(self):
        self.pinched = False
        self.ratio = 1.0
        self.point = (0.0, 0.0)

    def update(self, pts):
        size = max(dist(pts[WRIST], pts[MIDDLE_MCP]), 1e-6)
        thumb, index = pts[THUMB_TIP], pts[INDEX_TIP]
        self.ratio = dist(thumb, index) / size
        self.point = ((thumb[0] + index[0]) / 2, (thumb[1] + index[1]) / 2)
        if self.pinched and self.ratio > PINCH_END_RATIO:
            self.pinched = False
        elif not self.pinched and self.ratio < PINCH_START_RATIO:
            self.pinched = True


class Square:
    """The rectangle the image is drawn in (a square when the aspect lock is on 1:1).

    IDLE -> ARMED (pinches close together) -> HELD (pulled apart, pinches are opposite corners)
    -> PLACED (pinches released, stays put) -> HELD again (pinch both hands to grab and resize it)
    -> IDLE (squeezed below HIDE_SIZE_PX)."""

    IDLE, ARMED, HELD, PLACED = "idle", "armed", "held", "placed"

    def __init__(self):
        self.state = self.IDLE
        self.center = None
        self.w = self.h = None
        self.locked = False  # aspect ratio snapped to the image's own

    @property
    def visible(self):
        return self.state in (self.HELD, self.PLACED)

    def _near(self, p):
        """True if point p is inside the rectangle or within GRAB_MARGIN_PX of its edge (always, if None)."""
        if GRAB_MARGIN_PX is None:
            return True
        half_w, half_h = self.w / 2 + GRAB_MARGIN_PX, self.h / 2 + GRAB_MARGIN_PX
        return abs(p[0] - self.center[0]) <= half_w and abs(p[1] - self.center[1]) <= half_h

    def _snap(self, w, h, aspect):
        """Lock w/h to `aspect` when close enough (with hysteresis), keeping the same area."""
        ratio = (w / h) / aspect
        err = max(ratio, 1 / ratio) - 1
        self.locked = err < (ASPECT_SNAP_OUT if self.locked else ASPECT_SNAP_IN)
        if self.locked:
            s = math.sqrt(w * h)
            w, h = s * math.sqrt(aspect), s / math.sqrt(aspect)
        return w, h

    def update(self, p1, p2, aspect=1.0):
        """p1/p2 are pinch points, or None when that hand isn't pinching. aspect = image width / height."""
        if p1 is None or p2 is None:
            if self.state == self.HELD:
                self.state = self.PLACED if KEEP_ON_RELEASE else self.IDLE
            elif self.state == self.ARMED:
                self.state = self.IDLE
            return
        gap = dist(p1, p2)
        mid = ((p1[0] + p2[0]) / 2, (p1[1] + p2[1]) / 2)
        dx, dy = abs(p1[0] - p2[0]) * CORNER_SCALE, abs(p1[1] - p2[1]) * CORNER_SCALE

        if self.state == self.IDLE:
            if gap < ARM_DISTANCE_PX:
                self.state = self.ARMED
        elif self.state == self.ARMED:
            if gap * CORNER_SCALE > SHOW_SIZE_PX:
                self.state = self.HELD
                self.locked = False
                self.center = mid
                self.w, self.h = self._snap(max(dx, MIN_SIDE_PX), max(dy, MIN_SIDE_PX), aspect)
                return
        elif self.state == self.PLACED:
            # Grab it again only if both pinches are on or near the rectangle; pinching elsewhere does nothing.
            if self._near(p1) and self._near(p2):
                self.state = self.HELD
        if self.state == self.HELD:
            # Corners sit on the pinch points. When aspect-locked, it keeps the same area and center instead.
            tw, th = self._snap(max(dx, MIN_SIDE_PX), max(dy, MIN_SIDE_PX), aspect)
            target_center = mid
            a = SMOOTHING_ALPHA
            self.center = (a * target_center[0] + (1 - a) * self.center[0],
                           a * target_center[1] + (1 - a) * self.center[1])
            self.w = a * tw + (1 - a) * self.w
            self.h = a * th + (1 - a) * self.h
            if math.hypot(self.w, self.h) < HIDE_SIZE_PX:
                self.state = self.IDLE  # gone; must be armed again

    def draw(self, frame, image=None):
        """Fill the rectangle with `image` (BGR/BGRA array, stretched to fit), or plain green if None."""
        if not self.visible:
            return
        rw, rh = max(int(self.w), 1), max(int(self.h), 1)
        x0, y0 = int(self.center[0] - rw / 2), int(self.center[1] - rh / 2)
        if image is None:
            cv2.rectangle(frame, (x0, y0), (x0 + rw, y0 + rh), SQUARE_COLOR, thickness=-1)
            return
        # Clip the rectangle to the frame, then paste the matching part of the resized image.
        fh, fw = frame.shape[:2]
        fx0, fy0, fx1, fy1 = max(x0, 0), max(y0, 0), min(x0 + rw, fw), min(y0 + rh, fh)
        if fx0 >= fx1 or fy0 >= fy1:
            return
        tile = cv2.resize(image, (rw, rh), interpolation=cv2.INTER_LINEAR)
        tile = tile[fy0 - y0:fy1 - y0, fx0 - x0:fx1 - x0]
        roi = frame[fy0:fy1, fx0:fx1]
        if tile.shape[2] == 4:  # PNG transparency
            alpha = tile[:, :, 3:4].astype(np.float32) / 255.0
            roi[:] = (tile[:, :, :3] * alpha + roi * (1 - alpha)).astype(np.uint8)
        else:
            roi[:] = tile


def main():
    parser = argparse.ArgumentParser()
    parser.add_argument("--max-frames", type=int, default=0, help="exit after N frames (0 = run forever)")
    parser.add_argument("--no-vcam", action="store_true", help="don't send to the OBS virtual camera")
    parser.add_argument("--no-preview", action="store_true", help="no preview window (stop with Ctrl+C)")
    args = parser.parse_args()

    options = vision.HandLandmarkerOptions(
        base_options=BaseOptions(model_asset_path=ensure_model()),
        running_mode=vision.RunningMode.VIDEO,
        num_hands=2,
        min_hand_detection_confidence=MIN_DETECTION_CONFIDENCE,
        min_hand_presence_confidence=MIN_PRESENCE_CONFIDENCE,
        min_tracking_confidence=MIN_TRACKING_CONFIDENCE,
    )

    # Default backend (Media Foundation on Windows). DirectShow only managed ~1 FPS at 720p on this webcam.
    cap = cv2.VideoCapture(CAMERA_INDEX)
    cap.set(cv2.CAP_PROP_FRAME_WIDTH, FRAME_WIDTH)
    cap.set(cv2.CAP_PROP_FRAME_HEIGHT, FRAME_HEIGHT)
    if not cap.isOpened():
        raise SystemExit(f"Could not open camera {CAMERA_INDEX}. Try another CAMERA_INDEX.")

    hands = {}          # key -> Hand, keyed by left/right position on screen
    square = Square()
    start = time.monotonic()
    last_ts = -1
    frames = 0
    fps = 0.0
    prev_time = time.monotonic()
    failed_reads = 0

    library = ImageLibrary(IMAGE_FOLDER)
    server = None
    if PICKER_PORT:
        try:
            server = start_server(library, PICKER_PORT)
            picker_url = f"http://127.0.0.1:{PICKER_PORT}"
            print(f"Image picker: {picker_url}  (images folder: {IMAGE_FOLDER})")
            if OPEN_PICKER_ON_START:
                webbrowser.open(picker_url)
        except OSError as e:
            print(f"Image picker not started (port {PICKER_PORT} busy?): {e}")

    use_vcam = VIRTUAL_CAMERA and not args.no_vcam
    show_preview = SHOW_PREVIEW and not args.no_preview
    vcam = None

    with vision.HandLandmarker.create_from_options(options) as landmarker:
        while True:
            ok, frame = cap.read()
            if not ok:
                # Webcams occasionally drop a frame; only give up after a sustained failure.
                failed_reads += 1
                if failed_reads > 60:
                    print("Camera stopped delivering frames.")
                    break
                time.sleep(0.05)
                continue
            failed_reads = 0
            if MIRROR:
                frame = cv2.flip(frame, 1)
            h, w = frame.shape[:2]

            if use_vcam and vcam is None:
                vcam = pyvirtualcam.Camera(width=w, height=h, fps=VCAM_FPS, fmt=PixelFormat.BGR, backend="obs")
                print(f"Sending video to '{vcam.device}'. Pick that camera in Zoom.")

            ts = max(int((time.monotonic() - start) * 1000), last_ts + 1)
            last_ts = ts
            rgb = cv2.cvtColor(frame, cv2.COLOR_BGR2RGB)
            result = landmarker.detect_for_video(mp.Image(image_format=mp.ImageFormat.SRGB, data=rgb), ts)

            # Pixel landmarks per detected hand, sorted left-to-right so keys stay stable.
            detected = sorted(([(lm.x * w, lm.y * h) for lm in hl] for hl in result.hand_landmarks),
                              key=lambda pts: pts[WRIST][0])
            keys = ["left", "right"] if len(detected) == 2 else ["solo"] * len(detected)
            seen = set()
            for key, pts in zip(keys, detected):
                hands.setdefault(key, Hand()).update(pts)
                seen.add(key)
            for key in list(hands):
                if key not in seen:
                    del hands[key]  # hand lost = pinch released

            image = library.current_image()
            aspect = image.shape[1] / image.shape[0] if image is not None else 1.0
            if len(detected) == 2:
                l, r = hands["left"], hands["right"]
                square.update(l.point if l.pinched else None, r.point if r.pinched else None, aspect)
            else:
                square.update(None, None, aspect)

            square.draw(frame, image)

            # The virtual camera gets the clean picture: camera feed + green square only.
            # It is sent un-mirrored, because Zoom mirrors your self-view on its own.
            if vcam is not None:
                vcam.send(cv2.flip(frame, 1) if MIRROR else frame)

            now = time.monotonic()
            dt = now - prev_time
            prev_time = now
            if dt > 0:
                fps = 1 / dt if fps == 0 else FPS_SMOOTHING * (1 / dt) + (1 - FPS_SMOOTHING) * fps

            frames += 1
            if args.max_frames and frames >= args.max_frames:
                break
            if not show_preview:
                continue

            # Local preview window only: optional FPS and debug overlays.
            if SHOW_DEBUG:
                for pts in detected:
                    for x, y in pts:
                        cv2.circle(frame, (int(x), int(y)), 3, (255, 255, 255), -1)
                for hand in hands.values():
                    color = (0, 255, 255) if hand.pinched else (0, 0, 255)
                    px, py = int(hand.point[0]), int(hand.point[1])
                    cv2.circle(frame, (px, py), 8, color, 2)
                    cv2.putText(frame, f"{hand.ratio:.2f}", (px + 10, py - 10),
                                cv2.FONT_HERSHEY_SIMPLEX, 0.6, color, 2)
                cv2.putText(frame, f"state: {square.state}{' (aspect locked)' if square.locked else ''}", (10, 30),
                            cv2.FONT_HERSHEY_SIMPLEX, 0.8, (255, 255, 255), 2)
            if SHOW_FPS:
                label = f"{fps:.0f} FPS"
                (tw, _), _ = cv2.getTextSize(label, cv2.FONT_HERSHEY_SIMPLEX, 0.8, 2)
                cv2.putText(frame, label, ((w - tw) // 2, 30),
                            cv2.FONT_HERSHEY_SIMPLEX, 0.8, (0, 255, 0), 2)

            cv2.imshow("Pinchable", frame)
            key = cv2.waitKey(1) & 0xFF
            if key in (ord("q"), 27):
                break
            if key == ord("n"):
                library.step(1)
            elif key == ord("p"):
                library.step(-1)

    if server is not None:
        server.shutdown()
    if vcam is not None:
        vcam.close()
    cap.release()
    cv2.destroyAllWindows()
    print(f"Exited cleanly after {frames} frames ({fps:.0f} FPS).")


if __name__ == "__main__":
    main()

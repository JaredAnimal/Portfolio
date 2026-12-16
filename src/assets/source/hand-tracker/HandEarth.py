import math
import threading
import time
import urllib.request
from dataclasses import dataclass, field
from pathlib import Path

import cv2
import mediapipe as mp
from mediapipe.tasks import python as mp_python
from mediapipe.tasks.python import vision

MODEL_URL = ("https://storage.googleapis.com/mediapipe-models/hand_landmarker/"
             "hand_landmarker/float16/latest/hand_landmarker.task")
MODEL_PATH = Path(__file__).with_name("hand_landmarker.task")
DETECT_WIDTH = 640   # hand tracking runs on a downscaled copy; landmarks are normalized so this is free accuracy-wise

# Landmark indices
WRIST, THUMB_TIP, INDEX_TIP = 0, 4, 8
MIDDLE_MCP = 9
PALM_POINTS = [0, 5, 9, 13, 17]
FINGER_TIPS = [8, 12, 16, 20]
FINGER_PIPS = [6, 10, 14, 18]

HAND_CONNECTIONS = [
    (0, 1), (1, 2), (2, 3), (3, 4),
    (0, 5), (5, 6), (6, 7), (7, 8),
    (5, 9), (9, 10), (10, 11), (11, 12),
    (9, 13), (13, 14), (14, 15), (15, 16),
    (13, 17), (17, 18), (18, 19), (19, 20),
    (0, 17),
]

LABELS = ("Left", "Right")
HAND_COLORS = {"Left": (255, 200, 0), "Right": (255, 255, 255)}  # BGR


@dataclass
class HandControl:
    label: str = ""
    present: bool = False
    x: float = 0.5
    y: float = 0.5
    pinch: float = 1.0
    roll: float = 0.0
    grab: bool = False


@dataclass
class Hands:
    left: HandControl = field(default_factory=lambda: HandControl(label="Left"))
    right: HandControl = field(default_factory=lambda: HandControl(label="Right"))
    both: bool = False
    spread: float = 0.0   # distance between palms, as a fraction of frame width


class Smoother:
    def __init__(self, alpha):
        self.alpha = alpha
        self.value = None

    def __call__(self, x):
        self.value = x if self.value is None else self.alpha * x + (1 - self.alpha) * self.value
        return self.value

    def reset(self):
        self.value = None


class HandState:
    """Per-hand smoothing, so the two hands never blend together."""
    def __init__(self, label, alpha):
        self.label = label
        self.sx, self.sy = Smoother(alpha), Smoother(alpha)
        self.spinch, self.sroll = Smoother(alpha), Smoother(alpha)

    def reset(self):
        for s in (self.sx, self.sy, self.spinch, self.sroll):
            s.reset()

    def update(self, pts, w, h):
        cx, cy, pinch, roll, grab = measure(pts)
        return HandControl(
            label=self.label, present=True,
            x=self.sx(cx / w), y=self.sy(cy / h),
            pinch=self.spinch(pinch), roll=self.sroll(roll), grab=grab,
        )


def measure(pts):
    """Raw geometry from 21 pixel-space landmarks."""
    def dist(a, b):
        return math.hypot(pts[a][0] - pts[b][0], pts[a][1] - pts[b][1])

    hand_size = max(dist(WRIST, MIDDLE_MCP), 1e-6)
    cx = sum(pts[i][0] for i in PALM_POINTS) / len(PALM_POINTS)
    cy = sum(pts[i][1] for i in PALM_POINTS) / len(PALM_POINTS)
    pinch = dist(THUMB_TIP, INDEX_TIP) / hand_size
    dx = pts[MIDDLE_MCP][0] - pts[WRIST][0]
    dy = pts[MIDDLE_MCP][1] - pts[WRIST][1]
    roll = math.degrees(math.atan2(dx, -dy))
    curled = sum(dist(t, WRIST) < dist(p, WRIST) for t, p in zip(FINGER_TIPS, FINGER_PIPS))
    return cx, cy, pinch, roll, curled >= 3


def ensure_model():
    if not MODEL_PATH.exists():
        print("Downloading hand landmark model...")
        urllib.request.urlretrieve(MODEL_URL, MODEL_PATH)


def open_camera(index=0, width=1280, height=720):
    """Default backend (MSMF on Windows). DSHOW stalls on this webcam."""
    cap = cv2.VideoCapture(index)
    cap.set(cv2.CAP_PROP_FRAME_WIDTH, width)
    cap.set(cv2.CAP_PROP_FRAME_HEIGHT, height)
    if not cap.isOpened():
        raise RuntimeError(f"Could not open webcam {index}")
    return cap


class ThreadedCamera:
    """Reads frames on a background thread so the main loop never waits on the camera."""
    def __init__(self, index=0, width=1280, height=720):
        self.cap = open_camera(index, width, height)
        self.frame = None
        self.frame_id = 0
        self.running = True
        self.lock = threading.Lock()
        self.thread = threading.Thread(target=self._loop, daemon=True)
        self.thread.start()

    def _loop(self):
        while self.running:
            ok, frame = self.cap.read()
            if not ok:
                time.sleep(0.01)
                continue
            with self.lock:
                self.frame = frame
                self.frame_id += 1

    def read(self, last_id=-1):
        """Wait for a frame newer than last_id. Returns (frame_id, frame)."""
        while self.running:
            with self.lock:
                if self.frame is not None and self.frame_id != last_id:
                    return self.frame_id, self.frame
            time.sleep(0.001)
        return last_id, None

    def release(self):
        self.running = False
        self.thread.join(timeout=1)
        self.cap.release()


class HandTracker:
    def __init__(self, alpha=0.35):
        ensure_model()
        options = vision.HandLandmarkerOptions(
            base_options=mp_python.BaseOptions(model_asset_path=str(MODEL_PATH)),
            running_mode=vision.RunningMode.VIDEO,
            num_hands=2,
            min_hand_detection_confidence=0.6,
            min_hand_presence_confidence=0.5,
            min_tracking_confidence=0.5,
        )
        self.landmarker = vision.HandLandmarker.create_from_options(options)
        self.states = {label: HandState(label, alpha) for label in LABELS}
        self.sspread = Smoother(alpha)
        self.last_ts = -1
        self.points = {}  # label -> pixel landmarks, for drawing

    def process(self, frame_bgr):
        h, w = frame_bgr.shape[:2]
        small = cv2.resize(frame_bgr, (DETECT_WIDTH, int(h * DETECT_WIDTH / w)), interpolation=cv2.INTER_AREA)
        rgb = cv2.cvtColor(small, cv2.COLOR_BGR2RGB)
        image = mp.Image(image_format=mp.ImageFormat.SRGB, data=rgb)

        ts = max(int(time.monotonic() * 1000), self.last_ts + 1)
        self.last_ts = ts
        result = self.landmarker.detect_for_video(image, ts)

        # Collect [label, pixel points] for each detected hand (scaled to the full-size frame)
        found = []
        for lm, handed in zip(result.hand_landmarks, result.handedness):
            pts = [(p.x * w, p.y * h) for p in lm]
            label = "Right" if handed[0].category_name == "Left" else "Left"  # MediaPipe's labels are reversed on our mirrored frame
            found.append([label, pts])

        # If both got the same label, fall back to screen position
        if len(found) == 2 and found[0][0] == found[1][0]:
            found.sort(key=lambda f: f[1][WRIST][0])
            found[0][0], found[1][0] = "Left", "Right"

        self.points = {label: pts for label, pts in found}

        out = Hands()
        for label in LABELS:
            state = self.states[label]
            if label in self.points:
                ctrl = state.update(self.points[label], w, h)
            else:
                state.reset()
                ctrl = HandControl(label=label)
            if label == "Left":
                out.left = ctrl
            else:
                out.right = ctrl

        out.both = out.left.present and out.right.present
        if out.both:
            out.spread = self.sspread(math.hypot(out.left.x - out.right.x,
                                                 (out.left.y - out.right.y) * h / w))
        else:
            self.sspread.reset()
        return out

    def draw(self, frame, hands):
        h, w = frame.shape[:2]

        for label, pts in self.points.items():
            color = HAND_COLORS[label]
            for a, b in HAND_CONNECTIONS:
                cv2.line(frame, tuple(map(int, pts[a])), tuple(map(int, pts[b])), color, 2)
            for p in pts:
                cv2.circle(frame, tuple(map(int, p)), 4, (0, 200, 255), -1)

        if hands.both:
            p1 = (int(hands.left.x * w), int(hands.left.y * h))
            p2 = (int(hands.right.x * w), int(hands.right.y * h))
            cv2.line(frame, p1, p2, (255, 0, 255), 2)

        for ctrl, x0 in ((hands.left, 20), (hands.right, w - 260)):
            if ctrl.present:
                cx, cy = int(ctrl.x * w), int(ctrl.y * h)
                color = (0, 0, 255) if ctrl.grab else (0, 255, 0)
                cv2.circle(frame, (cx, cy), 18, color, 2)
                cv2.drawMarker(frame, (cx, cy), color, cv2.MARKER_CROSS, 30, 2)
                bar = int(min(ctrl.pinch, 1.5) / 1.5 * 200)
                cv2.rectangle(frame, (x0, h - 40), (x0 + 200, h - 20), (80, 80, 80), 1)
                cv2.rectangle(frame, (x0, h - 40), (x0 + bar, h - 20), (255, 200, 0), -1)

            lines = [
                f"{ctrl.label}: {'yes' if ctrl.present else 'no'}",
                f"x, y:  {ctrl.x:.2f}, {ctrl.y:.2f}",
                f"pinch: {ctrl.pinch:.2f}",
                f"roll:  {ctrl.roll:+.0f} deg",
                f"grab:  {ctrl.grab}",
            ]
            for i, text in enumerate(lines):
                cv2.putText(frame, text, (x0, 30 + i * 26), cv2.FONT_HERSHEY_SIMPLEX,
                            0.7, (0, 255, 255), 2, cv2.LINE_AA)

        if hands.both:
            cv2.putText(frame, f"spread: {hands.spread:.2f}", (w // 2 - 90, h - 25),
                        cv2.FONT_HERSHEY_SIMPLEX, 0.8, (255, 0, 255), 2, cv2.LINE_AA)

    def close(self):
        self.landmarker.close()


def main():
    """Hand tracking only (no Earth). Run main.py for the full project."""
    cam = ThreadedCamera(0)
    tracker = HandTracker()
    frame_id = -1
    fps = 0.0
    prev = time.perf_counter()
    try:
        while True:
            frame_id, frame = cam.read(frame_id)
            if frame is None:
                break
            frame = cv2.flip(frame, 1)

            hands = tracker.process(frame)
            tracker.draw(frame, hands)

            now = time.perf_counter()
            fps = 0.9 * fps + 0.1 / max(now - prev, 1e-6)
            prev = now
            cv2.putText(frame, f"{fps:.0f} fps", (frame.shape[1] // 2 - 40, 30),
                        cv2.FONT_HERSHEY_SIMPLEX, 0.7, (255, 255, 255), 2)

            cv2.imshow("HandEarth (q to quit)", frame)
            if cv2.waitKey(1) & 0xFF in (ord("q"), 27):
                break
    finally:
        tracker.close()
        cam.release()
        cv2.destroyAllWindows()


if __name__ == "__main__":
    main()
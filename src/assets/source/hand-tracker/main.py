import time

import cv2

from HandEarth import HandTracker, ThreadedCamera
from Earth import EarthRenderer, overlay
from controls import EarthController, MAX_SIZE

EARTH_SIZE = 180      # starting diameter in pixels
EARTH_Y = 0.75        # starting height, fraction of screen height (0 = top, 1 = bottom)
EARTH_TILT = 15.0     # fixed viewing angle; + tips the north pole toward you


def draw_status(frame, state):
    """Earth-related HUD: current mode, size, spin speed, and the reset ring."""
    h, w = frame.shape[:2]
    cv2.putText(frame, f"mode: {state.mode}   size: {state.size:.0f}px   spin: {state.spin_speed:+.0f} deg/s",
                (w // 2 - 260, 60), cv2.FONT_HERSHEY_SIMPLEX, 0.6, (255, 255, 255), 2, cv2.LINE_AA)
    if state.reset_progress > 0:
        center = (int(state.x), int(state.y))
        radius = int(state.size / 2) + 14
        cv2.ellipse(frame, center, (radius, radius), -90, 0, 360 * state.reset_progress,
                    (0, 0, 255), 4, cv2.LINE_AA)


def main():
    cam = ThreadedCamera(0)
    tracker = HandTracker()
    # Rendered at the largest allowed size; render_at() shrinks it to the current size
    earth = EarthRenderer(size=MAX_SIZE)
    controller = None   # created on the first frame, once we know the frame size

    frame_id = -1
    fps = 0.0
    track_ms = 0.0
    prev = time.perf_counter()
    try:
        while True:
            frame_id, frame = cam.read(frame_id)   # waits for a NEW frame, never the same one twice
            if frame is None:
                break
            frame = cv2.flip(frame, 1)
            h, w = frame.shape[:2]

            now = time.perf_counter()
            dt = now - prev           # seconds since last frame: all motion is scaled by this
            prev = now
            fps = 0.9 * fps + 0.1 / max(dt, 1e-6)

            if controller is None:
                controller = EarthController(w, h, default_size=EARTH_SIZE, default_y=EARTH_Y)

            t0 = time.perf_counter()
            hands = tracker.process(frame)
            track_ms = 0.9 * track_ms + 0.1 * (time.perf_counter() - t0) * 1000

            state = controller.update(hands, dt)

            img, alpha = earth.render_at(state.size, state.spin, EARTH_TILT)
            overlay(frame, img, alpha, state.x, state.y)
            tracker.draw(frame, hands)
            draw_status(frame, state)

            cv2.putText(frame, f"{fps:.0f} fps  track {track_ms:.0f} ms", (w // 2 - 130, 30),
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

"""
controls.py - turns hand gestures into Earth movement.

The tracker (HandEarth.py) tells us WHAT the hands are doing each frame.
This file decides WHAT THAT MEANS for the Earth: where it is, how big it is,
and how it's spinning. main.py then just draws whatever this file says.

Every motion here is TIME-BASED (uses dt = seconds since the last frame),
so the Earth behaves the same at 15 fps or 30 fps.
"""
import math
from dataclasses import dataclass

# ---------------------------------------------------------------------------
# Tuning knobs. Change these to adjust how the controls feel.
# ---------------------------------------------------------------------------

# Pinch detection uses two thresholds ("hysteresis") so it doesn't flicker
# on/off when your fingers hover right at the edge:
PINCH_ON = 0.25     # pinch value below this -> start counting as pinched
PINCH_OFF = 0.40    # pinch value above this -> stop counting as pinched

# Size limits for the Earth (diameter in pixels)
MIN_SIZE = 80
MAX_SIZE = 480

# Spin (left open hand tilt)
SPIN_DEADZONE = 10.0     # degrees of tilt treated as "upright" (= brake)
SPIN_FULL_TILT = 50.0    # degrees of tilt that gives full speed
SPIN_MAX_SPEED = 1000.0   # degrees per second at full tilt
SPIN_RESPONSE = 6.0      # how fast the speed catches up to your hand (higher = snappier)
SPIN_BRAKE = 4.0         # how fast an upright open hand stops the spin
FLING_FRICTION = 0.4     # how fast a flung Earth coasts down (lower = longer coast)
SPIN_STOP_BELOW = 1.0    # deg/s; below this the spin snaps to a full stop

# Reset (both fists)
RESET_HOLD_TIME = 3.0    # seconds you must hold both fists


@dataclass
class EarthState:
    """Everything main.py needs to draw the Earth this frame."""
    x: float = 0.0               # center position on screen (pixels)
    y: float = 0.0
    size: float = 180.0          # diameter (pixels)
    spin: float = 0.0            # current rotation angle (degrees)
    spin_speed: float = 0.0      # degrees per second (+ = surface moves right / east)
    reset_progress: float = 0.0  # 0..1 while holding both fists, for the on-screen ring
    mode: str = "idle"           # what's happening right now, shown on screen for debugging


def approach(current, target, rate, dt):
    """
    Move `current` toward `target` smoothly, frame-rate independent.
    Each second, the remaining gap shrinks by a factor of e^rate.
    (Same idea as the Smoother class, but based on time instead of frames.)
    """
    return target + (current - target) * math.exp(-rate * dt)


class EarthController:
    def __init__(self, frame_w, frame_h, default_size=180, default_y=0.75):
        self.frame_w = frame_w
        self.frame_h = frame_h
        self.default_x = frame_w / 2
        self.default_y = frame_h * default_y
        self.default_size = default_size

        self.state = EarthState()
        self.reset()

        # --- memory between frames ---
        # Drag: the offset between your fist and the Earth's center when you grabbed it
        self.dragging = False
        self.drag_offset = (0.0, 0.0)

        # Resize: hand spread and Earth size at the moment both pinches started
        self.resizing = False
        self.resize_start_spread = 1.0
        self.resize_start_size = default_size

        # Pinch on/off per hand (needed for hysteresis: the answer depends on last frame's answer)
        self.left_pinched = False
        self.right_pinched = False

        # Reset: how long both fists have been held, and a lock so one long hold
        # only resets once (you have to let go before it can reset again)
        self.reset_timer = 0.0
        self.reset_locked = False

    # -----------------------------------------------------------------------
    def reset(self):
        """Put the Earth back in its starting spot, default size, not spinning."""
        s = self.state
        s.x, s.y = self.default_x, self.default_y
        s.size = self.default_size
        s.spin = 0.0
        s.spin_speed = 0.0

    # -----------------------------------------------------------------------
    def _update_pinch(self, was_pinched, hand):
        """
        Hysteresis pinch check. A fist also brings thumb and index close
        together, so a fist never counts as a pinch.
        """
        if not hand.present or hand.grab:
            return False
        if was_pinched:
            return hand.pinch < PINCH_OFF   # stay pinched until clearly open
        return hand.pinch < PINCH_ON        # only start when clearly closed

    # -----------------------------------------------------------------------
    def update(self, hands, dt):
        """Call once per frame with the tracker's Hands and the frame time. Returns EarthState."""
        s = self.state
        L, R = hands.left, hands.right
        dt = min(dt, 0.1)   # if the program hiccups, don't let one huge dt teleport the Earth

        self.left_pinched = self._update_pinch(self.left_pinched, L)
        self.right_pinched = self._update_pinch(self.right_pinched, R)

        # ===== 1. RESET: both fists held for RESET_HOLD_TIME =====
        # Checked first, and while it's happening nothing else runs
        # (otherwise your right fist would also be dragging the Earth).
        if L.present and R.present and L.grab and R.grab:
            self.dragging = False
            self.resizing = False
            if not self.reset_locked:
                self.reset_timer += dt
                s.reset_progress = min(self.reset_timer / RESET_HOLD_TIME, 1.0)
                if self.reset_timer >= RESET_HOLD_TIME:
                    self.reset()
                    self.reset_locked = True    # don't reset again until fists are released
                    s.reset_progress = 0.0
            s.mode = "reset"
            self._coast(dt)                     # spin still coasts while you hold
            self._apply_spin(dt)
            return s
        # Fists released: clear the timer and unlock
        self.reset_timer = 0.0
        self.reset_locked = False
        s.reset_progress = 0.0

        # ===== 2. RESIZE: both hands pinched, pull apart / push together =====
        if self.left_pinched and self.right_pinched and hands.both:
            if not self.resizing:
                # Pinch just started: remember where we began.
                # Size is always RELATIVE to this, so it never jumps.
                self.resizing = True
                self.resize_start_spread = max(hands.spread, 1e-3)
                self.resize_start_size = s.size
            ratio = hands.spread / self.resize_start_spread
            s.size = min(max(self.resize_start_size * ratio, MIN_SIZE), MAX_SIZE)
            self.dragging = False
            s.mode = "resize"
            self._coast(dt)                     # spin coasts, but hand spin input is paused
            self._apply_spin(dt)
            return s
        self.resizing = False

        # ===== 3. DRAG: right fist moves the Earth =====
        mode = "idle"
        if R.present and R.grab:
            hand_x, hand_y = R.x * self.frame_w, R.y * self.frame_h
            if not self.dragging:
                # Just grabbed: remember the gap between fist and Earth center,
                # so the Earth doesn't snap to your palm.
                self.dragging = True
                self.drag_offset = (s.x - hand_x, s.y - hand_y)
            s.x = hand_x + self.drag_offset[0]
            s.y = hand_y + self.drag_offset[1]
            # Keep the center on screen so you can't lose the Earth
            s.x = min(max(s.x, 0), self.frame_w)
            s.y = min(max(s.y, 0), self.frame_h)
            mode = "drag"
        else:
            self.dragging = False

        # ===== 4. SPIN: left open hand tilt sets spin speed =====
        if L.present and not L.grab and not self.left_pinched:
            tilt = L.roll
            if abs(tilt) < SPIN_DEADZONE:
                # Upright open hand = brake
                s.spin_speed = approach(s.spin_speed, 0.0, SPIN_BRAKE, dt)
                if abs(s.spin_speed) < SPIN_STOP_BELOW:
                    s.spin_speed = 0.0          # exponential decay never truly hits 0, so snap it
                spin_mode = "brake"
            else:
                # Map tilt past the deadzone to a speed:
                # deadzone -> 0, SPIN_FULL_TILT -> SPIN_MAX_SPEED, sign = direction
                amount = (abs(tilt) - SPIN_DEADZONE) / (SPIN_FULL_TILT - SPIN_DEADZONE)
                target = math.copysign(min(amount, 1.0) * SPIN_MAX_SPEED, tilt)
                s.spin_speed = approach(s.spin_speed, target, SPIN_RESPONSE, dt)
                spin_mode = "spin"
            mode = spin_mode if mode == "idle" else mode + "+" + spin_mode
        else:
            # ===== 5. FLING: no left hand (or a fist) = keep the speed and coast down =====
            self._coast(dt)
            if s.spin_speed != 0.0 and mode == "idle":
                mode = "coast"

        self._apply_spin(dt)
        s.mode = mode
        return s

    # -----------------------------------------------------------------------
    def _coast(self, dt):
        """Fling friction: let the spin speed slowly die off, then snap to a stop."""
        s = self.state
        s.spin_speed = approach(s.spin_speed, 0.0, FLING_FRICTION, dt)
        if abs(s.spin_speed) < SPIN_STOP_BELOW:
            s.spin_speed = 0.0          # exponential decay never truly hits 0, so snap it

    def _apply_spin(self, dt):
        """Advance the rotation angle: angle += speed * time (wraps at 360)."""
        s = self.state
        s.spin = (s.spin + s.spin_speed * dt) % 360.0
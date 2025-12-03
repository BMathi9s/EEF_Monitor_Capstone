from __future__ import annotations

from PyQt5.QtCore import Qt
from PyQt5.QtGui import QKeyEvent

from app.state import PoseState
from app.controllers.base import BaseController


class KeyboardController(BaseController):
    """
    Simple keyboard controller using QWERTY keys to move the EEF in 3D.

    Position increments:
      - 1 cm (0.01 m) per key press on x, y, z.

    Mapping (position):
      - A / D : -X / +X
      - W / S : +Y / -Y
      - R / F : +Z / -Z

    Orientation increments:
      - 5 degrees per key press (yaw, pitch, roll)

    Mapping (orientation):
      - Q / E : +yaw / -yaw
      - T / G : +pitch / -pitch
      - Y / H : +roll / -roll
    """

    def __init__(self, pos_step: float = 0.01, angle_step: float = 5.0):
        # 0.01 m = 1 cm
        self.pos_step = pos_step
        self.angle_step = angle_step

    def handle_key(self, event: QKeyEvent, state: PoseState) -> PoseState:
        key = event.key()
        new_state = state.copy()
        changed = False

        # --- Position controls (x, y, z) ---
        if key == Qt.Key_A:
            new_state.position[0] -= self.pos_step
            changed = True
        elif key == Qt.Key_D:
            new_state.position[0] += self.pos_step
            changed = True
        elif key == Qt.Key_W:
            new_state.position[1] += self.pos_step
            changed = True
        elif key == Qt.Key_S:
            new_state.position[1] -= self.pos_step
            changed = True
        elif key == Qt.Key_R:
            new_state.position[2] += self.pos_step
            changed = True
        elif key == Qt.Key_F:
            new_state.position[2] -= self.pos_step
            changed = True

        # --- Orientation controls (yaw, pitch, roll) ---
        # yaw (around Z)
        elif key == Qt.Key_Q:
            new_state.orientation_deg[0] += self.angle_step
            changed = True
        elif key == Qt.Key_E:
            new_state.orientation_deg[0] -= self.angle_step
            changed = True
        # pitch (around X)
        elif key == Qt.Key_T:
            new_state.orientation_deg[1] += self.angle_step
            changed = True
        elif key == Qt.Key_G:
            new_state.orientation_deg[1] -= self.angle_step
            changed = True
        # roll (around Y)
        elif key == Qt.Key_Y:
            new_state.orientation_deg[2] += self.angle_step
            changed = True
        elif key == Qt.Key_H:
            new_state.orientation_deg[2] -= self.angle_step
            changed = True

        return new_state if changed else state

    def update(self, state: PoseState) -> PoseState:
        """
        Keyboard controller is purely event-driven, so update() is a no-op.
        """
        return state

    def get_debug_info(self) -> str:
        """
        Short debug info for the keyboard controller.
        """
        return "Keyboard controller: event-driven, no incoming messages."

from __future__ import annotations

from abc import ABC
from typing import Any

from PyQt5.QtGui import QKeyEvent

from app.state import PoseState


class BaseController(ABC):
    """
    Base class for all controllers.

    - handle_key: for event-driven controllers (like keyboard).
    - update: for continuous / polled controllers (like WebSocket).
    - get_debug_info: optional debug string to show in the UI.
    """

    def handle_key(self, event: QKeyEvent, state: PoseState) -> PoseState:
        """
        Default implementation: ignore key events and return state unchanged.
        Override this in event-driven controllers.
        """
        return state

    def update(self, state: PoseState) -> PoseState:
        """
        Default implementation: no-op.
        Override this in controllers that receive external updates (e.g., WebSocket).
        """
        return state

    def get_debug_info(self) -> str:
        """
        Optional debug info about the controller. Default: empty string.
        The UI can call this to display controller-specific status.
        """
        return ""

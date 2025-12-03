from __future__ import annotations

from dataclasses import dataclass
import numpy as np


@dataclass
class PoseState:
    """
    Pose of the end-effector / duck-arrow.

    position: np.array([x, y, z])
    orientation_deg: np.array([yaw, pitch, roll]) in degrees
    """
    position: np.ndarray
    orientation_deg: np.ndarray

    @classmethod
    def home(cls) -> "PoseState":
        """Return the home pose at the origin with zero orientation."""
        return cls(
            position=np.zeros(3, dtype=float),
            orientation_deg=np.zeros(3, dtype=float),
        )

    def copy(self) -> "PoseState":
        return PoseState(
            position=self.position.copy(),
            orientation_deg=self.orientation_deg.copy(),
        )

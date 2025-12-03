from __future__ import annotations

import pyqtgraph as pg
from pyqtgraph.opengl import GLViewWidget, GLGridItem

from app.state import PoseState
from app.view.duck import create_duck


class Scene3D(GLViewWidget):
    """
    3D view that shows:
      - A grid (ground plane)
      - Our duck-arrow, whose pose we update via PoseState
      - Mouse-controlled camera (provided by GLViewWidget)
    """

    def __init__(self, parent=None):
        super().__init__(parent=parent)

        # Background & camera
        self.setWindowTitle("Duck EEF 3D Scene")
        self.setCameraPosition(distance=6, elevation=25, azimuth=45)
        self.opts["center"] = pg.Vector(0, 0, 0)

        # Grid in X-Y plane
        grid_xy = GLGridItem()
        grid_xy.setSize(4, 4)
        grid_xy.setSpacing(0.5, 0.5)
        self.addItem(grid_xy)

        # Optional: grid in Y-Z plane for extra reference
        grid_yz = GLGridItem()
        grid_yz.setSize(4, 4)
        grid_yz.setSpacing(0.5, 0.5)
        grid_yz.rotate(90, 0, 1, 0)  # rotate around Y axis
        self.addItem(grid_yz)

        # Optional: grid in X-Z plane
        grid_xz = GLGridItem()
        grid_xz.setSize(4, 4)
        grid_xz.setSpacing(0.5, 0.5)
        grid_xz.rotate(90, 1, 0, 0)  # rotate around X axis
        self.addItem(grid_xz)

        # Duck/arrow mesh parts
        self.duck_items = create_duck()
        for item in self.duck_items:
            self.addItem(item)

    def update_pose(self, pose: PoseState) -> None:
        """
        Apply pose (position + orientation) to the duck.

        - orientation_deg is [yaw, pitch, roll] in degrees
          yaw   : rotation around Z axis
          pitch : rotation around X axis
          roll  : rotation around Y axis
        """
        yaw, pitch, roll = pose.orientation_deg
        x, y, z = pose.position

        for item in self.duck_items:
            # Reset transform so we apply the pose fresh each frame
            item.resetTransform()

            # Order of rotations: yaw -> pitch -> roll
            item.rotate(yaw, 0, 0, 1)   # yaw about Z
            item.rotate(pitch, 1, 0, 0) # pitch about X
            item.rotate(roll, 0, 1, 0)  # roll about Y

            # Then translate to position
            item.translate(x, y, z)

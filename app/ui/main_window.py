from __future__ import annotations

from PyQt5.QtCore import Qt, QEvent, QTimer
from PyQt5.QtWidgets import (
    QMainWindow,
    QWidget,
    QVBoxLayout,
    QHBoxLayout,
    QLabel,
    QPushButton,
    QComboBox,
)

from app.state import PoseState
from app.controllers.keyboard_controller import KeyboardController
from app.controllers.websocket_controller import WebSocketController
from app.view.scene import Scene3D


class MainWindow(QMainWindow):
    """
    Main GUI window:
      - Top bar: pose display (top-left), controller selector, connection check,
                 Home button
      - Below: controller debug info (last received data, axis mapping, etc.)
      - Center: 3D scene
      - Keyboard events go through the active controller (for keyboard mode)
      - WebSocket controller updates pose automatically when selected
    """

    def __init__(self, parent=None):
        super().__init__(parent=parent)

        self.setWindowTitle("Duck EEF Controller")
        self.resize(1200, 800)

        # --- Controllers ---------------------------------------------------
        self.pose = PoseState.home()

        self.controllers = {
            "Keyboard": KeyboardController(),
            "3D Controller (WebSocket)": WebSocketController(),
        }
        self.controller_names = list(self.controllers.keys())
        self.controller = self.controllers["Keyboard"]

        # ------------------------------------------------------------------ #
        # EXAMPLE: axis swap for the 3D controller
        #
        # If you want incoming "x" to drive the internal Y axis, and incoming
        # "y" to drive the internal X axis, uncomment this:
        #
        # ws_ctrl = self.controllers["3D Controller (WebSocket)"]
        # ws_ctrl.swap_axes("x", "y")
        #
        # You can similarly swap any pair from:
        #   "x", "y", "z", "yaw", "pitch", "roll"
        # ------------------------------------------------------------------ #

        # --- 3D scene widget ----------------------------------------------
        self.scene = Scene3D(self)

        # Install event filter so we capture key presses when the scene has focus
        self.scene.installEventFilter(self)

        # --- Pose display label (top-left) --------------------------------
        self.pose_label = QLabel(self)
        self.pose_label.setAlignment(Qt.AlignLeft | Qt.AlignVCenter)
        self.pose_label.setStyleSheet(
            "color: white; "
            "background-color: rgba(0, 0, 0, 150); "
            "padding: 4px; "
            "border-radius: 4px;"
        )

        # --- Controller selector ------------------------------------------
        self.controller_label = QLabel("Controller:")
        self.controller_combo = QComboBox()
        self.controller_combo.addItems(self.controller_names)
        self.controller_combo.setCurrentText("Keyboard")
        self.controller_combo.currentTextChanged.connect(
            self._on_controller_changed
        )

        # --- Connection check button (for 3D controller) ------------------
        self.connection_button = QPushButton("Check 3D Connection")
        self.connection_button.clicked.connect(
            self._on_check_connection_clicked
        )

        # --- Home button (top-right) --------------------------------------
        self.home_button = QPushButton("Home (Center)")
        self.home_button.clicked.connect(self.rehome)

        # --- Controller debug info label ----------------------------------
        self.controller_debug_label = QLabel(self)
        self.controller_debug_label.setAlignment(Qt.AlignLeft | Qt.AlignTop)
        self.controller_debug_label.setWordWrap(True)
        self.controller_debug_label.setStyleSheet(
            "color: white; "
            "background-color: rgba(0, 0, 0, 130); "
            "padding: 4px; "
            "border-radius: 4px;"
        )

        # --- Layouts -------------------------------------------------------
        central = QWidget()
        self.setCentralWidget(central)

        main_layout = QVBoxLayout(central)
        main_layout.setContentsMargins(5, 5, 5, 5)
        main_layout.setSpacing(4)

        # Top bar: pose label (left) + stretch + controller selector + connection check + home
        top_bar = QHBoxLayout()
        top_bar.addWidget(self.pose_label)
        top_bar.addStretch(1)
        top_bar.addWidget(self.controller_label)
        top_bar.addWidget(self.controller_combo)
        top_bar.addWidget(self.connection_button)
        top_bar.addWidget(self.home_button)

        main_layout.addLayout(top_bar)
        main_layout.addWidget(self.controller_debug_label)
        main_layout.addWidget(self.scene, stretch=1)

        # Initialize pose in view & labels
        self.scene.update_pose(self.pose)
        self.update_pose_label()
        self._update_debug_label()

        # Keyboard focus
        self.setFocusPolicy(Qt.StrongFocus)
        self.setFocus()

        # Timer to poll controllers like WebSocket for updates
        self.update_timer = QTimer(self)
        self.update_timer.setInterval(20)  # ~50 Hz
        self.update_timer.timeout.connect(self._poll_controller_update)
        self.update_timer.start()

    # --------------------------------------------------------------------- #
    # Controller management
    # --------------------------------------------------------------------- #

    def _on_controller_changed(self, name: str) -> None:
        """
        Called when the user selects a different controller from the combo box.
        """
        if name in self.controllers:
            self.controller = self.controllers[name]
            self._update_debug_label()

    def _poll_controller_update(self) -> None:
        """
        Poll the active controller for any pose changes (used by WebSocket
        controller; keyboard controller will simply no-op).
        """
        new_pose = self.controller.update(self.pose)
        if new_pose is not self.pose:
            self.pose = new_pose
            self.scene.update_pose(self.pose)
            self.update_pose_label()
            self._update_debug_label()

    # --------------------------------------------------------------------- #
    # Pose & home logic
    # --------------------------------------------------------------------- #

    def rehome(self) -> None:
        """Re-center pose at home and update visualization."""
        self.pose = PoseState.home()
        self.scene.update_pose(self.pose)
        self.update_pose_label()
        self._update_debug_label()

    def update_pose_label(self) -> None:
        """Update the text in the top-left pose display."""
        p = self.pose.position
        o = self.pose.orientation_deg
        text = (
            f"Position (m):  x = {p[0]: .3f},  y = {p[1]: .3f},  z = {p[2]: .3f}\n"
            f"Orientation (deg):  yaw = {o[0]: .1f},  pitch = {o[1]: .1f}, roll = {o[2]: .1f}"
        )
        self.pose_label.setText(text)

    def _update_debug_label(self) -> None:
        """
        Update the controller debug label with whatever the current controller
        wants to expose (last WS message, axis mapping, etc.), plus connection
        status if it's the 3D controller.
        """
        info = self.controller.get_debug_info()
        if isinstance(self.controller, WebSocketController):
            status = self.controller.get_connection_status()
            display = status + "\n\n" + (info or "")
        else:
            display = info or "No controller info yet."
        self.controller_debug_label.setText(display)

    # --------------------------------------------------------------------- #
    # Connection check / retry button
    # --------------------------------------------------------------------- #

    def _on_check_connection_clicked(self) -> None:
        """
        When the user clicks "Check 3D Connection":

          - If the 3D controller is not selected, instruct them to select it.
          - If it is selected, show the latest connection status and debug info.
        """
        if not isinstance(self.controller, WebSocketController):
            self.controller_debug_label.setText(
                "3D Controller not selected.\n"
                "Select '3D Controller (WebSocket)' from the dropdown, "
                "then press 'Check 3D Connection' again."
            )
            return

        ws_ctrl: WebSocketController = self.controller
        status = ws_ctrl.get_connection_status()
        info = ws_ctrl.get_debug_info()
        display = status + "\n\n" + (info or "")
        self.controller_debug_label.setText(display)

    # --------------------------------------------------------------------- #
    # Centralized key handling
    # --------------------------------------------------------------------- #

    def _apply_key_event(self, event) -> None:
        """
        Apply a key event through the active controller and update pose/scene.
        (Keyboard controller uses this; WebSocket controller ignores keys.)
        """
        # ESC to close the app
        if event.key() == Qt.Key_Escape:
            self.close()
            return

        new_pose = self.controller.handle_key(event, self.pose)

        # Controller returns the *same* object if nothing changed
        if new_pose is not self.pose:
            self.pose = new_pose
            self.scene.update_pose(self.pose)
            self.update_pose_label()
            self._update_debug_label()

    # --------------------------------------------------------------------- #
    # Qt event hooks
    # --------------------------------------------------------------------- #

    def keyPressEvent(self, event):
        """
        Handle key presses when the main window has focus.
        """
        self._apply_key_event(event)
        super().keyPressEvent(event)

    def eventFilter(self, obj, event):
        """
        Capture key presses when the 3D scene has focus and route them through
        the same controller logic.
        """
        if obj is self.scene and event.type() == QEvent.KeyPress:
            self._apply_key_event(event)
            return True
        return super().eventFilter(obj, event)

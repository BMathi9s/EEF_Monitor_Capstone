from __future__ import annotations

import asyncio
import json
import threading
import queue
from typing import Optional, Dict, Tuple

import numpy as np
import websockets

from app.controllers.base import BaseController
from app.state import PoseState


class WebSocketController(BaseController):
    """
    3D controller that receives pose updates via WebSocket.

    It starts a small WebSocket server in a background thread:

      - Host: 127.0.0.1
      - Port: 8765

    You connect your own code as a WebSocket CLIENT to this server and send
    TEXT messages containing JSON.

    EXPECTED JSON PER MESSAGE (one pose per message):

        {
          "x": 0.10,      # meters
          "y": -0.02,     # meters
          "z": 0.25,      # meters
          "yaw": 10.0,    # degrees, rotation around Z
          "pitch": 5.0,   # degrees, rotation around X
          "roll": 0.0     # degrees, rotation around Y
        }

    - Units:
        - Position: meters (so 1 cm = 0.01)
        - Orientation: degrees

    - Interpretation:
        - These are ABSOLUTE end-effector pose values in the same world frame
          as the visualization.
        - Each valid message fully overwrites the current pose.

    -----------------------------------------------------------------------
    AXIS MAPPING / SWAP:

      Internally, the visualization uses axes:

          ["x", "y", "z", "yaw", "pitch", "roll"]

      By default, incoming keys map 1:1:

          incoming "x" -> internal "x"
          incoming "y" -> internal "y"
          ...

      You can call swap_axes(axis_a, axis_b) to swap which incoming axis
      drives which internal axis.

      Example (inside your Qt setup code):

          ws_ctrl = self.controllers["3D Controller (WebSocket)"]
          ws_ctrl.swap_axes("x", "y")

      After that, incoming "x" will control the internal Y axis, and incoming
      "y" will control the internal X axis.

      Valid axis names for swap_axes:
          "x", "y", "z", "yaw", "pitch", "roll"
    -----------------------------------------------------------------------
    CONNECTION STATUS:

      This controller tracks how many clients are currently connected.

      - is_client_connected() -> bool
      - get_connection_status() -> human-readable string

      The GUI can use this to show a "connected / not connected" state and
      let you manually check it via a button.
    """

    def __init__(self, host: str = "127.0.0.1", port: int = 8765):
        self.host = host
        self.port = port

        # Queue holds (PoseState, debug_str) tuples from the WS thread.
        self._pose_queue: "queue.Queue[Tuple[PoseState, str]]" = queue.Queue()

        # Axis mapping: internal_axis -> incoming_axis
        self.axis_map: Dict[str, str] = {
            "x": "x",
            "y": "y",
            "z": "z",
            "yaw": "yaw",
            "pitch": "pitch",
            "roll": "roll",
        }

        # Last debug string for the UI (about last pose / raw msg / mapping).
        self._last_debug_info: str = "No WebSocket data yet."

        # Count of currently connected clients (approximate; thread-safe enough).
        self._client_count: int = 0

        # Start WebSocket server in background thread
        self._server_thread = threading.Thread(
            target=self._run_server_thread, daemon=True
        )
        self._server_thread.start()

    # ------------------------------------------------------------------ #
    # Public controller interface
    # ------------------------------------------------------------------ #

    def update(self, state: PoseState) -> PoseState:
        """
        Called periodically from the GUI thread.

        If a new pose has been received over WebSocket, apply it. Otherwise,
        keep the state unchanged.
        """
        try:
            pose, debug_str = self._pose_queue.get_nowait()
        except queue.Empty:
            return state
        else:
            self._last_debug_info = debug_str
            return pose

    def get_debug_info(self) -> str:
        """
        Return a human-readable summary of the last received WebSocket message
        and the current axis mapping (without connection status).
        """
        return self._last_debug_info

    def is_client_connected(self) -> bool:
        """
        True if at least one WebSocket client is currently connected.
        """
        return self._client_count > 0

    def get_connection_status(self) -> str:
        """
        Human-readable connection status string for the UI.
        """
        if self._client_count > 0:
            return (
                f"3D Controller: {self._client_count} client(s) connected "
                f"on ws://{self.host}:{self.port}"
            )
        else:
            return (
                f"3D Controller: no client connected.\n"
                f"Waiting for a client on ws://{self.host}:{self.port}"
            )

    def swap_axes(self, axis_a: str, axis_b: str) -> None:
        """
        Swap which incoming axes control which internal axes.

        axis_a and axis_b must be in:
            "x", "y", "z", "yaw", "pitch", "roll"

        Example:
            swap_axes("x", "y")
        will make incoming "x" drive internal Y, and incoming "y" drive
        internal X.
        """
        valid = {"x", "y", "z", "yaw", "pitch", "roll"}
        if axis_a not in valid or axis_b not in valid:
            raise ValueError(
                f"Invalid axes for swap_axes: {axis_a}, {axis_b}. "
                f"Valid: {sorted(valid)}"
            )

        # Swap the mapping values
        self.axis_map[axis_a], self.axis_map[axis_b] = (
            self.axis_map[axis_b],
            self.axis_map[axis_a],
        )

    # ------------------------------------------------------------------ #
    # WebSocket server internals
    # ------------------------------------------------------------------ #

    def _run_server_thread(self) -> None:
        """
        Entry point for the background thread: run an asyncio loop with
        the WebSocket server.
        """
        try:
            asyncio.run(self._server_main())
        except RuntimeError:
            # If event loop fails for some reason, just exit the thread.
            return

    async def _server_main(self) -> None:
        """
        Coroutine that hosts the WebSocket server indefinitely.
        """
        async with websockets.serve(
            self._handle_client, self.host, self.port
        ):
            # Run forever
            await asyncio.Future()

    async def _handle_client(self, websocket) -> None:
        """
        Handle a single connected client. For each incoming message, try to
        parse a pose and push it into the queue along with debug info.

        NOTE: websockets >= 11 uses a handler signature of (websocket),
        so this method accepts a single argument.
        """
        # A client just connected
        self._client_count += 1
        try:
            async for message in websocket:
                # Keep the raw message text for debug
                raw_text = message

                try:
                    data = json.loads(message)
                except json.JSONDecodeError:
                    # Ignore malformed JSON
                    continue

                pose = self._pose_from_data(data)
                if pose is not None:
                    debug_str = self._build_debug_info(raw_text, pose)
                    self._pose_queue.put((pose, debug_str))
        finally:
            # Client disconnected
            self._client_count -= 1
            if self._client_count < 0:
                self._client_count = 0

    def _pose_from_data(self, data: dict) -> Optional[PoseState]:
        """
        Convert a JSON-like dict to PoseState, applying axis mapping.

        Expected keys (all required in the *incoming* data):
          - "x", "y", "z"          (position in meters)
          - "yaw", "pitch", "roll" (orientation in degrees)

        axis_map defines which incoming key drives which internal axis.

        Returns None if any required field is missing or invalid.
        """
        # First parse the incoming raw axes
        try:
            raw = {
                "x": float(data["x"]),
                "y": float(data["y"]),
                "z": float(data["z"]),
                "yaw": float(data["yaw"]),
                "pitch": float(data["pitch"]),
                "roll": float(data["roll"]),
            }
        except (KeyError, TypeError, ValueError):
            return None

        # Apply the axis mapping: internal_axis -> incoming_axis
        mapped = {}
        try:
            for internal_axis, incoming_axis in self.axis_map.items():
                mapped[internal_axis] = raw[incoming_axis]
        except KeyError:
            # If mapping points to a non-existent incoming axis
            return None

        position = np.array(
            [mapped["x"], mapped["y"], mapped["z"]], dtype=float
        )
        orientation_deg = np.array(
            [mapped["yaw"], mapped["pitch"], mapped["roll"]], dtype=float
        )

        return PoseState(position=position, orientation_deg=orientation_deg)

    def _build_debug_info(self, raw_text: str, pose: PoseState) -> str:
        """
        Build a human-readable debug string showing:

          - axis mapping
          - last raw JSON message
          - applied pose (x, y, z, yaw, pitch, roll)
        """
        p = pose.position
        o = pose.orientation_deg

        axis_map_str = ", ".join(
            f"{internal}->{incoming}"
            for internal, incoming in self.axis_map.items()
        )

        debug = (
            "3D Controller (WebSocket)\n"
            f"Axis mapping: {axis_map_str}\n"
            f"Last raw message: {raw_text}\n"
            "Applied pose:\n"
            f"  x = {p[0]:.3f} m, y = {p[1]:.3f} m, z = {p[2]:.3f} m\n"
            f"  yaw = {o[0]:.1f}°, pitch = {o[1]:.1f}°, roll = {o[2]:.1f}°"
        )
        return debug

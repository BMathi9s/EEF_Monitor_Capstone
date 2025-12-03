"""
Example WebSocket sender for the Duck EEF visualizer.

This script connects as a CLIENT to the visualizer's WebSocket SERVER:

    ws://127.0.0.1:8765

and keeps trying to connect forever. Once connected, it sends an all-zero pose
once per second until you stop it (Ctrl + C).

All-zero pose:

    x = 0.0    m
    y = 0.0    m
    z = 0.0    m
    yaw = 0.0  deg
    pitch = 0.0 deg
    roll = 0.0  deg

You can run this in a separate project, as long as you're using the same
conda environment that has the 'websockets' package installed.

---------------------------------------------------------------------
WHAT YOUR REAL CONTROLLER SHOULD DO (INSTEAD OF ZEROES):

Compute:

    - x, y, z    : end-effector position in meters (world frame)
    - yaw        : rotation about Z axis in degrees
    - pitch      : rotation about X axis in degrees
    - roll       : rotation about Y axis in degrees

Pack them into JSON:

    {
      "x": x,
      "y": y,
      "z": z,
      "yaw": yaw,
      "pitch": pitch,
      "roll": roll
    }

Send that as a text frame to:

    ws://127.0.0.1:8765
"""

import asyncio
import json

import websockets
from websockets.exceptions import ConnectionClosedError

WS_URL = "ws://127.0.0.1:8765"


async def send_zero_pose_forever():
    """
    Keep trying to connect to the visualizer.
    Once connected, send an all-zero pose every 1 second.
    If the connection fails or drops, retry after a short delay.
    """
    while True:
        print(f"[client] Attempting to connect to {WS_URL} ...")
        try:
            async with websockets.connect(WS_URL) as ws:
                print("[client] Connected to visualizer!")
                while True:
                    # All-zero pose: origin, no rotation
                    pose = {
                        "x": 1.0,
                        "y": 1.0,
                        "z": 0.0,
                        "yaw": 90.0,
                        "pitch": 90.0,
                        "roll": 0.0,
                    }

                    msg = json.dumps(pose)
                    await ws.send(msg)
                    print(f"[client] Sent pose: {msg}")

                    # Send once per second
                    await asyncio.sleep(1.0)

        except ConnectionRefusedError:
            print(
                "[client] Could not connect to visualizer "
                "(connection refused). Retrying in 2 seconds..."
            )
            await asyncio.sleep(2.0)

        except ConnectionClosedError as e:
            print(
                f"[client] Connection closed by server ({e}). "
                "Reconnecting in 2 seconds..."
            )
            await asyncio.sleep(2.0)

        except OSError as e:
            # Covers network errors like "No route to host" etc.
            print(
                f"[client] Network/OS error: {e}. "
                "Retrying in 2 seconds..."
            )
            await asyncio.sleep(2.0)


if __name__ == "__main__":
    try:
        asyncio.run(send_zero_pose_forever())
    except KeyboardInterrupt:
        print("\n[client] Stopped by user (Ctrl + C).")

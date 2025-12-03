from __future__ import annotations

from typing import List

import numpy as np
from pyqtgraph.opengl import GLMeshItem, MeshData


def _create_box(
    length: float,
    half_width: float,
    base_z: float,
    color=(1.0, 0.0, 0.0, 1.0),
) -> GLMeshItem:
    """
    Create a rectangular box (shaft) aligned along +Z.

    length: length along Z
    half_width: half of width in X and Y (square cross-section)
    base_z: starting z position for the box base
    """
    z0 = base_z
    z1 = base_z + length
    hw = half_width

    # 8 vertices of the box
    verts = np.array(
        [
            [-hw, -hw, z0],
            [hw, -hw, z0],
            [hw, hw, z0],
            [-hw, hw, z0],
            [-hw, -hw, z1],
            [hw, -hw, z1],
            [hw, hw, z1],
            [-hw, hw, z1],
        ],
        dtype=float,
    )

    # 12 triangles (2 per face * 6 faces)
    faces = np.array(
        [
            [0, 1, 2], [0, 2, 3],  # bottom
            [4, 5, 6], [4, 6, 7],  # top
            [0, 1, 5], [0, 5, 4],  # front
            [1, 2, 6], [1, 6, 5],  # right
            [2, 3, 7], [2, 7, 6],  # back
            [3, 0, 4], [3, 4, 7],  # left
        ],
        dtype=int,
    )

    face_colors = np.tile(color, (faces.shape[0], 1))
    mesh = MeshData(vertexes=verts, faces=faces, faceColors=face_colors)
    return GLMeshItem(meshdata=mesh, smooth=False, drawFaces=True, drawEdges=True)


def _create_pyramid(
    length: float,
    radius: float,
    base_z: float,
    color=(1.0, 0.0, 0.0, 1.0),
) -> GLMeshItem:
    """
    Simple 4-sided pyramid (square base) pointing in +Z for the arrow head.
    """
    verts = np.array(
        [
            [-radius, -radius, base_z],  # 0
            [radius, -radius, base_z],   # 1
            [radius, radius, base_z],    # 2
            [-radius, radius, base_z],   # 3
            [0.0, 0.0, base_z + length], # 4 tip
        ],
        dtype=float,
    )

    faces = np.array(
        [
            [0, 1, 4],
            [1, 2, 4],
            [2, 3, 4],
            [3, 0, 4],
            [0, 1, 2],
            [0, 2, 3],
        ],
        dtype=int,
    )

    face_colors = np.tile(color, (faces.shape[0], 1))
    mesh = MeshData(vertexes=verts, faces=faces, faceColors=face_colors)
    return GLMeshItem(meshdata=mesh, smooth=False, drawFaces=True, drawEdges=True)


def create_arrow() -> List[GLMeshItem]:
    """
    Create a small classic red arrow pointing in +Z.

    - Shaft: thin rectangular box from z=0.0 to z=0.6
    - Head: pyramid from z=0.6 to z=0.9

    All in local coordinates; world pose is applied in Scene3D.update_pose.
    """
    shaft = _create_box(
        length=0.6,
        half_width=0.02,
        base_z=0.0,
        color=(1.0, 0.0, 0.0, 1.0),
    )

    head = _create_pyramid(
        length=0.3,
        radius=0.06,
        base_z=0.6,
        color=(1.0, 0.0, 0.0, 1.0),
    )

    return [shaft, head]

from __future__ import annotations

import numpy as np
from typing import List

from pyqtgraph.opengl import GLMeshItem, MeshData


def _create_pyramid(
    length: float = 0.2,
    radius: float = 0.02,
    color=(1.0, 0.0, 0.0, 1.0),
    base_z: float = 0.0,
) -> GLMeshItem:
    """
    Simple 4-sided pyramid (square base) pointing in +Z.

    This is used for both the arrow body (long, thin) and head (short, wider).
    base_z lets us stack segments along Z.
    """
    # Vertices: 4 base corners + tip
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

    # Faces: 4 side triangles + 2 for the base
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
    item = GLMeshItem(meshdata=mesh, smooth=False, drawFaces=True, drawEdges=True)
    return item


def create_duck() -> List[GLMeshItem]:
    """
    Create a small classic red arrow, pointing in +Z.

    Local coordinates:
      - Tail at z = 0
      - Body from z = 0 to z ≈ 0.25
      - Head from z ≈ 0.25 to z ≈ 0.30
    """
    # Arrow body: long, thin red "shaft"
    body = _create_pyramid(
        length=0.25,
        radius=0.01,
        color=(0.9, 0.0, 0.0, 1.0),  # dark-ish red
        base_z=0.0,
    )

    # Arrow head: short, wider red "tip"
    head = _create_pyramid(
        length=0.05,
        radius=0.02,
        color=(1.0, 0.1, 0.1, 1.0),  # brighter red
        base_z=0.25,
    )

    return [body, head]

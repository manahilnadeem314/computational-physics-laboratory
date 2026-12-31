#!/usr/bin/env python3
"""White Dwarf Cutaway Simulation (Python Reference Implementation)."""

from __future__ import annotations

import argparse
import math
from dataclasses import dataclass
from typing import Dict, List, Tuple


@dataclass
class SimulationState:
    mode: str = "cutaway"  # "cutaway" or "full"
    paused: bool = False
    crystal: float = 78.0  # 10.0 to 100.0 (%)
    temp: float = 24500.0  # 8000.0 to 50000.0 (K)
    mass: float = 0.84  # 0.20 to 1.40 (M_sun)
    cutaway_angle: float = 115.0  # 30.0 to 180.0 (deg)
    speed: float = 1.0  # 0.0 to 3.0 (x)
    rotation_y: float = 0.55
    rotation_x: float = 0.22
    pulse_time: float = 0.0


def normalize(vec: Tuple[float, float, float]) -> Tuple[float, float, float]:
    x, y, z = vec
    length = math.hypot(x, y, z)
    if length == 0.0:
        return (0.0, 0.0, 0.0)
    return (x / length, y / length, z / length)


def build_core_mesh(subdivisions: int = 2) -> Tuple[List[Tuple[float, float, float]], List[Tuple[int, int, int]]]:
    phi = (1.0 + math.sqrt(5.0)) / 2.0
    raw_vertices: List[Tuple[float, float, float]] = [
        (-1.0, phi, 0.0), (1.0, phi, 0.0), (-1.0, -phi, 0.0), (1.0, -phi, 0.0),
        (0.0, -1.0, phi), (0.0, 1.0, phi), (0.0, -1.0, -phi), (0.0, 1.0, -phi),
        (phi, 0.0, -1.0), (phi, 0.0, 1.0), (-phi, 0.0, -1.0), (-phi, 0.0, 1.0),
    ]
    vertices: List[Tuple[float, float, float]] = [normalize(v) for v in raw_vertices]

    faces: List[Tuple[int, int, int]] = [
        (0, 11, 5), (0, 5, 1), (0, 1, 7), (0, 7, 10), (0, 10, 11),
        (1, 5, 9), (5, 11, 4), (11, 10, 2), (10, 7, 6), (7, 1, 8),
        (3, 9, 4), (3, 4, 2), (3, 2, 6), (3, 6, 8), (3, 8, 9),
        (4, 9, 5), (2, 4, 11), (6, 2, 10), (8, 6, 7), (9, 8, 1),
    ]

    mid_cache: Dict[Tuple[int, int], int] = {}

    def get_midpoint(i1: int, i2: int) -> int:
        key = (i1, i2) if i1 < i2 else (i2, i1)
        if key in mid_cache:
            return mid_cache[key]
        v1 = vertices[i1]
        v2 = vertices[i2]
        mid = normalize(((v1[0] + v2[0]) * 0.5, (v1[1] + v2[1]) * 0.5, (v1[2] + v2[2]) * 0.5))
        idx = len(vertices)
        vertices.append(mid)
        mid_cache[key] = idx
        return idx

    for _ in range(subdivisions):
        next_faces: List[Tuple[int, int, int]] = []
        for a, b, c in faces:
            ab = get_midpoint(a, b)
            bc = get_midpoint(b, c)
            ca = get_midpoint(c, a)
            next_faces.extend([(a, ab, ca), (b, bc, ab), (c, ca, bc), (ab, bc, ca)])
        faces = next_faces

    return vertices, faces


def rotate_point(
    point: Tuple[float, float, float], rot_x: float, rot_y: float
) -> Tuple[float, float, float]:
    x, y, z = point
    cos_y = math.cos(rot_y)
    sin_y = math.sin(rot_y)
    x1 = x * cos_y + z * sin_y
    z1 = -x * sin_y + z * cos_y

    cos_x = math.cos(rot_x)
    sin_x = math.sin(rot_x)
    y2 = y * cos_x - z1 * sin_x
    z2 = y * sin_x + z1 * cos_x
    return (x1, y2, z2)


def compute_mean_density_e6(mass: float) -> float:
    return 0.22 + (mass ** 2.05) * 1.75


def classify_core_phase(crystal_pct: float) -> str:
    if crystal_pct >= 75.0:
        return "BCC CRYSTAL LATTICE"
    if crystal_pct >= 40.0:
        return "PARTIAL CRYSTALLIZATION"
    return "COULOMB LIQUID / PLASMA"


def step_simulation(state: SimulationState, dt: float) -> None:
    clamped_dt = min(0.05, max(0.0, dt))
    if not state.paused:
        state.rotation_y += clamped_dt * 0.45 * state.speed
        state.pulse_time += clamped_dt * state.speed


def render_ascii(
    state: SimulationState,
    vertices: List[Tuple[float, float, float]],
    cols: int = 61,
    rows: int = 25,
) -> str:
    mass_scale = 0.86 + (1.4 - state.mass) * 0.16
    outer_r = min(cols * 0.42, rows * 0.44) * mass_scale
    shell_inner_r = outer_r * 0.78
    core_r = outer_r * 0.56
    cx = (cols - 1) * 0.5
    cy = (rows - 1) * 0.5

    grid = [[" " for _ in range(cols)] for _ in range(rows)]
    wedge_rad = math.radians(state.cutaway_angle)
    start_ang = -0.42 * math.pi

    def in_wedge(ang: float) -> bool:
        diff = (ang - start_ang + math.pi) % (2.0 * math.pi) - math.pi
        return 0.0 <= diff <= wedge_rad

    for r in range(rows):
        for c in range(cols):
            dx = (c - cx) * 0.62
            dy = r - cy
            dist = math.hypot(dx, dy)
            ang = math.atan2(dy, dx)
            cut_active = state.mode == "cutaway" and in_wedge(ang) and dist <= outer_r * 1.02
            if cut_active:
                if dist <= core_r:
                    grid[r][c] = "#"
                elif shell_inner_r <= dist <= outer_r:
                    grid[r][c] = "+"
                else:
                    grid[r][c] = "."
            elif dist <= outer_r:
                grid[r][c] = "@" if dist > outer_r * 0.85 else "*"

    for vx, vy, vz in vertices:
        rx, ry, rz = rotate_point((vx * core_r, vy * core_r, vz * core_r), state.rotation_x, state.rotation_y)
        if rz < 0.0:
            continue
        col = int(round(cx + rx / 0.62))
        row = int(round(cy + ry))
        if 0 <= row < rows and 0 <= col < cols:
            ang = math.atan2(row - cy, (col - cx) * 0.62)
            if state.mode == "full" or in_wedge(ang):
                grid[row][col] = "O"

    return "\n".join("".join(line) for line in grid)


def maybe_save_png(
    output_path: str,
    state: SimulationState,
    vertices: List[Tuple[float, float, float]],
    faces: List[Tuple[int, int, int]],
) -> None:
    try:
        import matplotlib.pyplot as plt
        from matplotlib.patches import Circle, Wedge
        from mpl_toolkits.mplot3d.art3d import Poly3DCollection
    except ImportError:
        print("Note: matplotlib not installed; skipping PNG export.")
        return

    fig = plt.figure(figsize=(7, 7), facecolor="#000000")
    ax = fig.add_subplot(111, projection="3d", facecolor="#000000")
    ax.set_axis_off()

    mass_scale = 0.86 + (1.4 - state.mass) * 0.16
    core_r = 0.56 * mass_scale

    rotated_verts = [
        rotate_point((vx * core_r, vy * core_r, vz * core_r), state.rotation_x, state.rotation_y)
        for vx, vy, vz in vertices
    ]
    polys = [[rotated_verts[i] for i in face] for face in faces]
    collection = Poly3DCollection(polys, facecolors="#88d4ff", edgecolors="#ffffff", linewidths=0.35, alpha=0.88)
    ax.add_collection3d(collection)

    limit = 1.0
    ax.set_xlim(-limit, limit)
    ax.set_ylim(-limit, limit)
    ax.set_zlim(-limit, limit)
    fig.savefig(output_path, dpi=150, facecolor="#000000")
    plt.close(fig)
    print(f"Saved PNG preview to {output_path}")


def main() -> None:
    parser = argparse.ArgumentParser(description="White Dwarf Cutaway Simulation")
    parser.add_argument("--mass", type=float, default=0.84, help="Mass in solar masses (0.20 - 1.40)")
    parser.add_argument("--crystal", type=float, default=78.0, help="Crystallization percentage (10 - 100)")
    parser.add_argument("--temp", type=float, default=24500.0, help="Envelope temperature in Kelvin")
    parser.add_argument("--cutaway", type=float, default=115.0, help="Cutaway angle in degrees")
    parser.add_argument("--mode", choices=["cutaway", "full"], default="cutaway", help="View mode")
    parser.add_argument("--steps", type=int, default=6, help="Simulation steps to advance")
    parser.add_argument("--save-png", type=str, default="", help="Optional output PNG path")
    args = parser.parse_args()

    state = SimulationState(
        mode=args.mode,
        crystal=args.crystal,
        temp=args.temp,
        mass=args.mass,
        cutaway_angle=args.cutaway,
    )
    vertices, faces = build_core_mesh(subdivisions=2)

    for _ in range(max(0, args.steps)):
        step_simulation(state, 0.033)

    density_e6 = compute_mean_density_e6(state.mass)
    phase = classify_core_phase(state.crystal)

    print(f"MEAN DENSITY : {density_e6:.2f}e6 g/cm^3")
    print(f"CORE PHASE   : {phase}")
    print(f"TEMPERATURE  : {int(state.temp):,} K")
    print(f"MASS         : {state.mass:.2f} M_sun")
    print(f"MESH COUNTS  : {len(vertices)} vertices, {len(faces)} faces")
    print()
    print(render_ascii(state, vertices))

    if args.save_png:
        maybe_save_png(args.save_png, state, vertices, faces)


if __name__ == "__main__":
    main()

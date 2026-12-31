"""
Asteroid Types Simulation (C-Type, S-Type, M-Type) — Python Version
------------------------------------------------------------------
Simulates rotational dynamics, faceted polyhedral surface sampling, and
composition profiles for C-Type (Carbon), S-Type (Stony), and M-Type (Metal)
asteroids. Uses standard library modules only, and optionally renders a 3D
wireframe/point preview if `matplotlib` is installed.
"""

from dataclasses import dataclass
import math
import random
import time
from typing import Dict, List, Tuple


@dataclass
class AsteroidProfile:
    code: str
    name: str
    summary: str
    look: str
    how_common: str
    spin_speed: Tuple[float, float, float]
    displacement_amp: float
    ridge_weight: float
    terrace_steps: int
    facet_snap: float
    seed: int


ASTEROID_PROFILES: Dict[str, AsteroidProfile] = {
    "C": AsteroidProfile(
        code="C-TYPE",
        name="Carbon Rock",
        summary="Made mostly of dark carbon and clay. Very dark like charcoal and barely reflects sunlight.",
        look="Charcoal black, dull matte finish, rough pits.",
        how_common="Most common (~75% of asteroids)",
        spin_speed=(0.0032, 0.0068, 0.0014),
        displacement_amp=0.30,
        ridge_weight=0.36,
        terrace_steps=6,
        facet_snap=0.38,
        seed=101,
    ),
    "S": AsteroidProfile(
        code="S-TYPE",
        name="Stony Rock",
        summary="Made of silicate minerals mixed with small bits of iron and nickel. Brighter than carbon asteroids.",
        look="Sandy brown and tan, dusty stony grain.",
        how_common="Second most common (~17%)",
        spin_speed=(-0.0024, 0.0082, 0.0021),
        displacement_amp=0.28,
        ridge_weight=0.44,
        terrace_steps=7,
        facet_snap=0.44,
        seed=202,
    ),
    "M": AsteroidProfile(
        code="M-TYPE",
        name="Metal Rock",
        summary="Packed with solid iron and nickel metal, likely left over from the cores of ancient shattered worlds.",
        look="Dark silver and steel gray, shiny metal edges.",
        how_common="Rare (~8% of asteroids)",
        spin_speed=(0.0041, -0.0074, 0.0019),
        displacement_amp=0.32,
        ridge_weight=0.52,
        terrace_steps=8,
        facet_snap=0.50,
        seed=303,
    ),
}


def snap_value(val: float, steps: int, strength: float) -> float:
    snapped = round(val * steps) / steps
    return val + (snapped - val) * strength


def generate_faceted_points(profile: AsteroidProfile, sharpness: float = 1.15, n_points: int = 120) -> List[Tuple[float, float, float]]:
    rng = random.Random(profile.seed + 42)
    sites = [
        (rng.uniform(-1, 1), rng.uniform(-1, 1), rng.uniform(-1, 1))
        for _ in range(16)
    ]
    norm_sites = []
    for x, y, z in sites:
        mag = math.sqrt(x * x + y * y + z * z) or 1.0
        norm_sites.append((x / mag, y / mag, z / mag))

    points: List[Tuple[float, float, float]] = []
    golden_angle = math.pi * (3.0 - math.sqrt(5.0))
    snap_strength = min(0.92, max(0.15, profile.facet_snap * (0.55 + sharpness * 0.45)))

    for i in range(n_points):
        y = 1.0 - (i / float(max(1, n_points - 1))) * 2.0
        radius_at_y = math.sqrt(max(0.0, 1.0 - y * y))
        theta = golden_angle * i
        x = math.cos(theta) * radius_at_y
        z = math.sin(theta) * radius_at_y

        dists = sorted(
            math.sqrt((x - sx) ** 2 + (y - sy) ** 2 + (z - sz) ** 2)
            for sx, sy, sz in norm_sites
        )
        d1, d2 = dists[0], dists[1]
        crease = math.exp(-max(0.0, d2 - d1) * (10.5 * sharpness))
        wave = snap_value(0.5 + 0.5 * math.sin(x * 3.1 + z * 2.7), profile.terrace_steps, snap_strength)
        scale = 1.55 * (
            1.0
            + (wave - 0.5) * profile.displacement_amp * (1.25 + 0.45 * sharpness)
            - crease * profile.ridge_weight * 0.16 * sharpness
        )
        points.append((x * scale, y * scale, z * scale))

    return points


class AsteroidSimulation:
    def __init__(self, view_mode: str = "all", speed_multiplier: float = 1.0, show_guides: bool = True):
        self.view_mode = view_mode if view_mode in ("all", "C", "S", "M") else "all"
        self.is_playing = True
        self.speed_multiplier = max(0.0, min(3.0, speed_multiplier))
        self.show_guides = show_guides
        self.rotations: Dict[str, List[float]] = {k: [0.0, 0.0, 0.0] for k in ASTEROID_PROFILES}
        self.step_count = 0

    def step(self, dt_ticks: float = 1.0) -> None:
        if not self.is_playing:
            return
        self.step_count += 1
        for key, profile in ASTEROID_PROFILES.items():
            sx, sy, sz = profile.spin_speed
            self.rotations[key][0] = (self.rotations[key][0] + sx * self.speed_multiplier * dt_ticks) % (2 * math.pi)
            self.rotations[key][1] = (self.rotations[key][1] + sy * self.speed_multiplier * dt_ticks) % (2 * math.pi)
            self.rotations[key][2] = (self.rotations[key][2] + sz * self.speed_multiplier * dt_ticks) % (2 * math.pi)

    def active_types(self) -> List[str]:
        return ["C", "S", "M"] if self.view_mode == "all" else [self.view_mode]

    def status_snapshot(self) -> str:
        lines = [
            f"Step: {self.step_count} | Mode: {self.view_mode.upper()} | "
            f"Spin: {'ON' if self.is_playing else 'PAUSED'} ({self.speed_multiplier:.2f}x) | "
            f"Guides: {'ON' if self.show_guides else 'OFF'}"
        ]
        for key in self.active_types():
            prof = ASTEROID_PROFILES[key]
            rx, ry, rz = self.rotations[key]
            lines.append(
                f"  [{prof.code} - {prof.name}] rot=({rx:.3f}, {ry:.3f}, {rz:.3f}) rad | {prof.how_common}"
            )
        return "\n".join(lines)


def try_matplotlib_preview(sim: AsteroidSimulation) -> None:
    try:
        import matplotlib.pyplot as plt
    except ImportError:
        print("Matplotlib not installed; ran headless simulation steps instead.")
        return

    fig = plt.figure(figsize=(10, 4))
    active = sim.active_types()
    for idx, key in enumerate(active, start=1):
        ax = fig.add_subplot(1, len(active), idx, projection="3d")
        pts = generate_faceted_points(ASTEROID_PROFILES[key])
        xs = [p[0] for p in pts]
        ys = [p[1] for p in pts]
        zs = [p[2] for p in pts]
        ax.scatter(xs, ys, zs, s=8)
        ax.set_title(f"{ASTEROID_PROFILES[key].code} ({ASTEROID_PROFILES[key].name})")
    plt.tight_layout()
    plt.show()


def main() -> None:
    sim = AsteroidSimulation(view_mode="all", speed_multiplier=1.0, show_guides=True)
    for _ in range(5):
        sim.step()
        print(sim.status_snapshot())
        time.sleep(0.05)


if __name__ == "__main__":
    main()

"""Europa tidal heating, interior structure, and landmark simulation."""

from __future__ import annotations

import argparse
import json
import math
from dataclasses import dataclass, asdict
from typing import List, Dict, Any


EUROPA_RADIUS_KM = 1560.8
ORBITAL_PERIOD_DAYS = 3.551181


@dataclass
class Landmark:
    id: str
    tag: str
    title: str
    u: float
    v: float
    description: str


LANDMARKS: List[Landmark] = [
    Landmark(
        id="ray-crater",
        tag="IMPACT & EJECTA",
        title="Bright Radial Ray Crater",
        u=0.62,
        v=0.68,
        description="Young impact structure surrounded by bright water-ice ejecta rays.",
    ),
    Landmark(
        id="chaos-terrain",
        tag="CHAOS TERRAIN",
        title="Conamara-Style Chaos Band",
        u=0.56,
        v=0.36,
        description="Jumbled ice blocks in a reddish-brown matrix warmed by tidal flexing.",
    ),
    Landmark(
        id="lineae-ridges",
        tag="LINEAE & RIDGES",
        title="Intersecting Lineae & Double Ridges",
        u=0.72,
        v=0.44,
        description="Linear fractures and twin ridges formed as Europa's ice shell flexes.",
    ),
    Landmark(
        id="polar-ice",
        tag="ICY CRUST",
        title="High-Latitude Cryosphere",
        u=0.45,
        v=0.16,
        description="Colder, brighter polar ice crust above a global saltwater ocean.",
    ),
    Landmark(
        id="subsurface-ocean",
        tag="SUBSURFACE OCEAN",
        title="Global Liquid Ocean & Hydrothermal Zone",
        u=0.38,
        v=0.58,
        description="Subsurface ocean (~60-150 km deep) beneath Europa's ice shell.",
    ),
]


@dataclass
class Telemetry:
    tidal_intensity: float
    tidal_percent: int
    status_label: str
    ice_shell_km: float
    ocean_depth_km: int
    surface_temp_k: int
    surface_temp_c: int
    heat_flux_mw_m2: int
    orbit_length_days: float


def clamp01(value: float) -> float:
    return max(0.0, min(1.0, float(value)))


def compute_telemetry(tidal_intensity: float) -> Telemetry:
    intensity = clamp01(tidal_intensity)
    pct = int(round(intensity * 100.0))

    if pct < 30:
        status = "Gentle"
    elif pct <= 70:
        status = "Normal"
    else:
        status = "Strong"

    ice_km = round(25.0 - intensity * 10.0, 1)
    ocean_km = int(round(75.0 + intensity * 65.0))
    temp_k = int(round(92.0 + intensity * 22.0))
    temp_c = temp_k - 273
    heat_mw = int(round(18.0 + intensity * 82.0))

    return Telemetry(
        tidal_intensity=intensity,
        tidal_percent=pct,
        status_label=status,
        ice_shell_km=ice_km,
        ocean_depth_km=ocean_km,
        surface_temp_k=temp_k,
        surface_temp_c=temp_c,
        heat_flux_mw_m2=heat_mw,
        orbit_length_days=round(ORBITAL_PERIOD_DAYS, 2),
    )


def uv_to_unit_sphere(u: float, v: float) -> Dict[str, float]:
    """Match Three.js SphereGeometry equirectangular mapping for (u, v) in [0, 1]."""
    phi = u * 2.0 * math.pi
    theta = v * math.pi
    sin_theta = math.sin(theta)
    return {
        "x": -math.cos(phi) * sin_theta,
        "y": math.cos(theta),
        "z": math.sin(phi) * sin_theta,
    }


class EuropaSimulation:
    def __init__(
        self,
        tidal_intensity: float = 0.5,
        rotation_speed: float = 1.0,
        playing: bool = True,
    ) -> None:
        self.tidal_intensity = clamp01(tidal_intensity)
        self.rotation_speed = max(0.0, float(rotation_speed))
        self.playing = bool(playing)
        self.rotation_rad = 0.0
        self.elapsed_s = 0.0

    def step(self, dt: float) -> None:
        dt = max(0.0, float(dt))
        if self.playing:
            effective_speed = max(0.2, self.rotation_speed)
            self.elapsed_s += dt * effective_speed
            self.rotation_rad = (self.rotation_rad + dt * 0.14 * self.rotation_speed) % (2.0 * math.pi)

    def snapshot(self) -> Dict[str, Any]:
        return {
            "rotation_rad": round(self.rotation_rad, 6),
            "rotation_deg": round(math.degrees(self.rotation_rad), 3),
            "elapsed_s": round(self.elapsed_s, 4),
            "playing": self.playing,
            "rotation_speed": self.rotation_speed,
            "telemetry": asdict(compute_telemetry(self.tidal_intensity)),
            "landmarks": [asdict(lm) for lm in LANDMARKS],
        }


def run_self_tests() -> None:
    t0 = compute_telemetry(0.0)
    assert t0.ice_shell_km == 25.0 and t0.ocean_depth_km == 75 and t0.heat_flux_mw_m2 == 18

    t1 = compute_telemetry(1.0)
    assert t1.ice_shell_km == 15.0 and t1.ocean_depth_km == 140 and t1.heat_flux_mw_m2 == 100

    sim = EuropaSimulation(tidal_intensity=0.5, rotation_speed=1.0, playing=True)
    for _ in range(10):
        sim.step(0.1)
    assert abs(sim.elapsed_s - 1.0) < 1e-9
    assert sim.rotation_rad > 0.0

    pt = uv_to_unit_sphere(0.62, 0.68)
    norm = math.sqrt(pt["x"] ** 2 + pt["y"] ** 2 + pt["z"] ** 2)
    assert abs(norm - 1.0) < 1e-9
    print("All Python simulation checks passed.")


def main() -> None:
    parser = argparse.ArgumentParser(description="Europa 3D Simulation — Python backend/model")
    parser.add_argument("--tidal", type=float, default=0.5, help="Tidal flexing intensity [0.0 - 1.0]")
    parser.add_argument("--speed", type=float, default=1.0, help="Rotation speed multiplier")
    parser.add_argument("--steps", type=int, default=5, help="Number of simulation steps")
    parser.add_argument("--dt", type=float, default=0.25, help="Timestep in seconds")
    parser.add_argument("--json", action="store_true", help="Output final snapshot as JSON")
    parser.add_argument("--test", action="store_true", help="Run self-tests")
    args = parser.parse_args()

    if args.test:
        run_self_tests()
        return

    sim = EuropaSimulation(tidal_intensity=args.tidal, rotation_speed=args.speed, playing=True)
    for _ in range(max(0, args.steps)):
        sim.step(args.dt)

    snap = sim.snapshot()
    if args.json:
        print(json.dumps(snap, indent=2))
        return

    tel = snap["telemetry"]
    print(f"Europa Simulation Snapshot (t = {snap['elapsed_s']}s, rot = {snap['rotation_deg']} deg)")
    print(f"  Tidal Flexing : {tel['tidal_percent']}% ({tel['status_label']})")
    print(f"  Ice Shell     : {tel['ice_shell_km']} km")
    print(f"  Ocean Depth   : {tel['ocean_depth_km']} km")
    print(f"  Surface Temp  : {tel['surface_temp_k']} K ({tel['surface_temp_c']} C)")
    print(f"  Heat Flux     : {tel['heat_flux_mw_m2']} mW/m^2")
    print(f"  Orbit Length  : {tel['orbit_length_days']} days")


if __name__ == "__main__":
    main()

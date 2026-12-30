"""Neptune 3D simulation model and orbital/rotational kinematics in Python."""

from __future__ import annotations

import json
import math
from dataclasses import dataclass, field
from typing import Dict, List

TRUE_TILT_DEG = 28.32
FULL_GLOBE_POS = (0.0, 0.7, 4.6)
SOUTHERN_BANDS_POS = (0.4, -1.65, 2.9)

PLANETARY_DATA: Dict[str, object] = {
    "classification": "Ice Giant",
    "mean_radius_km": 24622,
    "orbital_distance_au": 30.07,
    "sidereal_day": "16h 06m",
    "orbital_period_yr": 164.8,
    "axial_tilt_deg": TRUE_TILT_DEG,
    "cloud_top_temp": "~72 K (-201 °C)",
    "major_moon": "Triton (Retrograde)",
}


def seeded_random(seed: int):
    """Deterministic LCG matching the JavaScript `seededRandom` implementation."""
    state = seed & 0xFFFFFFFF

    def _next() -> float:
        nonlocal state
        state = (1664525 * state + 1013904223) & 0xFFFFFFFF
        return state / 4294967296.0

    return _next


@dataclass
class SimulationState:
    speed: float = 1.0
    tilt_deg: float = TRUE_TILT_DEG
    show_rings_and_triton: bool = True
    active_view: str = "full"
    spin_angle: float = 0.0
    triton_angle: float = 0.0
    ring_radii: List[float] = field(default_factory=lambda: [1.55, 1.82, 2.15])
    triton_orbit_radius: float = 2.65
    triton_inclination_deg: float = 23.0

    def triton_position(self) -> Dict[str, float]:
        inc_rad = math.radians(self.triton_inclination_deg)
        flat_x = math.cos(self.triton_angle) * self.triton_orbit_radius
        flat_z = math.sin(self.triton_angle) * self.triton_orbit_radius
        return {
            "x": round(flat_x, 5),
            "y": round(-flat_z * math.sin(inc_rad), 5),
            "z": round(flat_z * math.cos(inc_rad), 5),
        }

    def to_dict(self) -> Dict[str, object]:
        return {
            "planetary_data": PLANETARY_DATA,
            "active_view": self.active_view,
            "speed": round(self.speed, 3),
            "tilt_deg": round(self.tilt_deg, 2),
            "show_rings_and_triton": self.show_rings_and_triton,
            "spin_angle_rad": round(self.spin_angle % (2.0 * math.pi), 5),
            "triton_angle_rad": round(self.triton_angle % (2.0 * math.pi), 5),
            "triton_position": self.triton_position(),
        }

    def to_json(self) -> str:
        return json.dumps(self.to_dict(), indent=2)


class NeptuneSimulation:
    def __init__(self, state: SimulationState | None = None) -> None:
        self.state = state if state is not None else SimulationState()

    def set_speed(self, speed: float) -> None:
        if math.isnan(speed):
            self.state.speed = 1.0
            return
        self.state.speed = max(0.0, min(5.0, float(speed)))

    def set_tilt_deg(self, tilt_deg: float) -> None:
        if math.isnan(tilt_deg):
            self.state.tilt_deg = TRUE_TILT_DEG
            return
        self.state.tilt_deg = max(0.0, min(45.0, float(tilt_deg)))

    def set_view(self, view_name: str) -> None:
        self.state.active_view = "bands" if view_name in ("bands", "Southern Bands") else "full"

    def set_show_rings_and_triton(self, enabled: bool) -> None:
        self.state.show_rings_and_triton = bool(enabled)

    def step(self, dt: float) -> SimulationState:
        clamped_dt = max(0.0, min(0.05, float(dt)))
        self.state.spin_angle = (
            self.state.spin_angle + clamped_dt * 0.35 * self.state.speed
        ) % (2.0 * math.pi)
        self.state.triton_angle = (
            self.state.triton_angle - clamped_dt * 0.25 * (0.2 + self.state.speed * 0.8)
        ) % (2.0 * math.pi)
        return self.state

"""Uranus 3D Simulation — Python Reference & Interactive/Headless Runner."""

from dataclasses import dataclass, field
import math
from typing import Dict, List, Tuple


@dataclass
class MoonConfig:
    name: str
    distance: float
    radius: float
    speed: float
    phase: float
    color_hex: str
    angle: float = 0.0

    def __post_init__(self) -> None:
        self.angle = self.phase

    def position(self) -> Tuple[float, float, float]:
        return (
            math.cos(self.angle) * self.distance,
            0.0,
            math.sin(self.angle) * self.distance,
        )


@dataclass
class RingConfig:
    inner: float
    outer: float
    opacity: float
    color_hex: str


@dataclass
class UranusSimulationState:
    mode: str = "solo"  # "solo" | "system"
    is_playing: bool = True
    rotation_speed: float = 1.0
    axial_tilt_deg: float = 97.77
    hood_intensity: float = 1.0
    band_contrast: float = 1.0
    grain_intensity: float = 1.0
    spot_intensity: float = 1.0
    labels_enabled: bool = True
    show_rings: bool = False
    show_moons: bool = False
    show_pole: bool = False
    show_stars: bool = True

    sim_time: float = 0.0
    spin_angle_rad: float = 0.0
    planet_radius: float = 2.0
    moons: List[MoonConfig] = field(default_factory=list)
    rings: List[RingConfig] = field(default_factory=list)

    def __post_init__(self) -> None:
        if not self.moons:
            self.moons = [
                MoonConfig("Miranda", 5.1, 0.055, 1.45, 0.4, "#cbd5e1"),
                MoonConfig("Ariel", 6.4, 0.082, 1.05, 2.1, "#e2e8f0"),
                MoonConfig("Umbriel", 7.8, 0.080, 0.78, 4.0, "#94a3b8"),
                MoonConfig("Titania", 9.8, 0.105, 0.52, 1.2, "#f1f5f9"),
                MoonConfig("Oberon", 11.8, 0.100, 0.38, 5.1, "#dbeafe"),
            ]
        if not self.rings:
            self.rings = [
                RingConfig(3.26, 3.28, 0.16, "#7dd3fc"),
                RingConfig(3.30, 3.32, 0.18, "#7dd3fc"),
                RingConfig(3.33, 3.35, 0.18, "#7dd3fc"),
                RingConfig(3.49, 3.52, 0.28, "#bae6fd"),
                RingConfig(3.57, 3.60, 0.28, "#bae6fd"),
                RingConfig(3.69, 3.71, 0.22, "#93c5fd"),
                RingConfig(3.72, 3.74, 0.25, "#bae6fd"),
                RingConfig(3.78, 3.80, 0.26, "#bae6fd"),
                RingConfig(3.91, 3.925, 0.14, "#67e8f9"),
                RingConfig(3.98, 4.07, 0.56, "#e0f2fe"),
            ]

    def set_view_mode(self, mode: str) -> None:
        if mode == "solo":
            self.mode = "solo"
            self.show_rings = False
            self.show_moons = False
            self.show_pole = False
            self.show_stars = True
            self.axial_tilt_deg = 0.0
        elif mode == "system":
            self.mode = "system"
            self.show_rings = True
            self.show_moons = True
            self.show_pole = True
            self.show_stars = True
        else:
            raise ValueError(f"Unsupported mode: {mode}")

    def step(self, dt: float) -> None:
        dt = max(0.0, min(dt, 0.1))
        if not self.is_playing:
            return
        self.sim_time += dt * self.rotation_speed
        self.spin_angle_rad -= dt * 0.22 * self.rotation_speed
        for moon in self.moons:
            moon.angle -= dt * moon.speed * 0.35 * self.rotation_speed

    def snapshot(self) -> Dict[str, object]:
        return {
            "mode": self.mode,
            "sim_time": round(self.sim_time, 4),
            "axial_tilt_deg": self.axial_tilt_deg,
            "spin_angle_rad": round(self.spin_angle_rad, 4),
            "moons": {m.name: tuple(round(c, 4) for c in m.position()) for m in self.moons},
        }


def run_headless_demo() -> None:
    sim = UranusSimulationState()
    print("Uranus Python Simulation Initialized:", sim.snapshot())
    for _ in range(5):
        sim.step(0.1)
    sim.set_view_mode("system")
    sim.step(0.1)
    print("After System Mode Step:", sim.snapshot())


if __name__ == "__main__":
    run_headless_demo()

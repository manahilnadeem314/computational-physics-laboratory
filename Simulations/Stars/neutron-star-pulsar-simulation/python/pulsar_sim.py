"""Neutron Star and Pulsar Magnetosphere physics and telemetry simulation."""

from __future__ import annotations

import math
from dataclasses import dataclass
from typing import Tuple


SOLAR_MASS_KG = 1.98847e30
SPEED_OF_LIGHT_MS = 2.99792458e8


@dataclass
class PulsarConfig:
    mass_solar: float = 1.4
    radius_km: float = 12.0
    base_spin_hz: float = 30.2
    spin_multiplier: float = 1.0
    magnetic_tilt_deg: float = 28.0
    surface_field_gauss: float = 3.8e12

    def validate(self) -> None:
        if not (0.1 < self.mass_solar <= 3.5):
            raise ValueError("mass_solar must be in (0.1, 3.5]")
        if not (5.0 < self.radius_km <= 30.0):
            raise ValueError("radius_km must be in (5.0, 30.0]")
        if self.base_spin_hz <= 0.0:
            raise ValueError("base_spin_hz must be positive")
        if self.spin_multiplier <= 0.0:
            raise ValueError("spin_multiplier must be positive")


def _normalize(vec: Tuple[float, float, float]) -> Tuple[float, float, float]:
    x, y, z = vec
    mag = math.sqrt(x * x + y * y + z * z)
    if mag <= 1e-12:
        return (0.0, 1.0, 0.0)
    return (x / mag, y / mag, z / mag)


def _dot(a: Tuple[float, float, float], b: Tuple[float, float, float]) -> float:
    return a[0] * b[0] + a[1] * b[1] + a[2] * b[2]


class NeutronStarSimulation:
    def __init__(self, config: PulsarConfig | None = None) -> None:
        self.config = config if config is not None else PulsarConfig()
        self.config.validate()
        self.sim_time: float = 0.0
        self.spin_phase: float = 0.4

    def step(self, dt: float) -> None:
        if dt < 0.0:
            raise ValueError("dt must be non-negative")
        self.sim_time += dt * self.config.spin_multiplier
        omega = 2.0 * math.pi * self.spin_hz()
        self.spin_phase = (self.spin_phase + omega * dt) % (2.0 * math.pi)

    def spin_hz(self) -> float:
        return self.config.base_spin_hz * self.config.spin_multiplier

    def spin_down_luminosity_erg_s(self) -> float:
        radius_m = self.config.radius_km * 1000.0
        omega = 2.0 * math.pi * self.spin_hz()
        dipole_moment = self.config.surface_field_gauss * 1e-4 * (radius_m ** 3)
        watts = (2.0 * (dipole_moment ** 2) * (omega ** 4)) / (3.0 * (SPEED_OF_LIGHT_MS ** 3))
        return watts * 1e7

    def magnetic_axis(self) -> Tuple[float, float, float]:
        tilt_rad = math.radians(self.config.magnetic_tilt_deg)
        sin_t = math.sin(tilt_rad)
        cos_t = math.cos(tilt_rad)

        x_local = -sin_t
        y_local = cos_t
        z_local = 0.0

        cos_r = math.cos(self.spin_phase)
        sin_r = math.sin(self.spin_phase)
        return _normalize(
            (
                x_local * cos_r + z_local * sin_r,
                y_local,
                -x_local * sin_r + z_local * cos_r,
            )
        )

    def beam_pulse_intensity(self, line_of_sight: Tuple[float, float, float]) -> float:
        los = _normalize(line_of_sight)
        axis = self.magnetic_axis()
        alignment = abs(_dot(axis, los))
        return max(0.0, min(1.0, alignment)) ** 12

    def telemetry(self, line_of_sight: Tuple[float, float, float] = (0.25, 0.35, 0.90)) -> dict[str, float]:
        return {
            "sim_time_s": self.sim_time,
            "spin_hz": self.spin_hz(),
            "spin_phase_rad": self.spin_phase,
            "spin_down_luminosity_erg_s": self.spin_down_luminosity_erg_s(),
            "pulse_intensity": self.beam_pulse_intensity(line_of_sight),
        }


def run_demo() -> None:
    sim = NeutronStarSimulation()
    los = (0.25, 0.35, 0.90)
    for _ in range(10):
        sim.step(0.005)
        data = sim.telemetry(los)
        print(
            f"t={data['sim_time_s']:.4f}s | spin={data['spin_hz']:.1f} Hz | "
            f"phase={data['spin_phase_rad']:.2f} rad | "
            f"L_sd={data['spin_down_luminosity_erg_s']:.2e} erg/s | "
            f"pulse={data['pulse_intensity']:.3f}"
        )


if __name__ == "__main__":
    run_demo()

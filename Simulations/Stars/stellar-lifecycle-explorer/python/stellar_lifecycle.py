"""Standalone Python Stellar Lifecycle Explorer Simulation."""

from __future__ import annotations

import math
from dataclasses import dataclass
from typing import Dict, List, Tuple


STAGE_NOTES: Tuple[str, ...] = (
    "Protostar & Accretion",
    "Main Sequence",
    "Red Giant / Supergiant",
    "Stellar Remnant",
)


@dataclass
class StellarState:
    mass: float = 1.0
    progress: float = 1.35
    sim_time: float = 0.0


def get_remnant_type(mass: float) -> str:
    if mass < 8.0:
        return "White Dwarf"
    if mass < 20.0:
        return "Neutron Star"
    return "Black Hole"


def kelvin_to_rgb(kelvin: float) -> Tuple[int, int, int]:
    clamped_k = max(1800.0, min(40000.0, float(kelvin)))
    temp = clamped_k / 100.0
    if temp <= 66.0:
        r = 255.0
        g = 99.4708025861 * math.log(temp) - 161.1195681661
        b = 0.0 if temp <= 19.0 else (138.5177312231 * math.log(temp - 10.0) - 305.0447927307)
    else:
        r = 329.698727446 * ((temp - 60.0) ** -0.1332047592)
        g = 288.1221695283 * ((temp - 60.0) ** -0.0755148492)
        b = 255.0

    return (
        max(0, min(255, round(r))),
        max(0, min(255, round(g))),
        max(0, min(255, round(b))),
    )


def compute_stellar_physics(state: StellarState) -> Dict[str, object]:
    m = max(0.1, min(40.0, float(state.mass)))
    p = max(0.0, min(3.999, float(state.progress)))
    stage_idx = min(3, int(math.floor(p)))
    stage_frac = p - stage_idx

    log_norm = (math.log10(m) - math.log10(0.1)) / (math.log10(40.0) - math.log10(0.1))
    ms_temp = 3100.0 + (log_norm ** 1.15) * 31000.0
    ms_radius_solar = m ** 0.74
    ms_lum_solar = m ** 3.2
    remnant_type = get_remnant_type(m)

    temp = ms_temp
    radius_solar = ms_radius_solar
    lum_solar = ms_lum_solar
    visual_radius_3d = 1.05 + (log_norm ** 0.75) * 0.95

    if stage_idx == 0:
        temp = 2050.0 + (ms_temp * 0.72 - 2050.0) * stage_frac
        radius_solar = ms_radius_solar * (1.85 - 0.55 * stage_frac)
        lum_solar = ms_lum_solar * (0.45 + 0.55 * stage_frac)
        visual_radius_3d = (1.1 + log_norm * 0.7) * (1.35 - 0.25 * stage_frac)
    elif stage_idx == 1:
        radius_solar = ms_radius_solar * (1.0 + 0.08 * stage_frac)
        lum_solar = ms_lum_solar * (1.0 + 0.18 * stage_frac)
    elif stage_idx == 2:
        giant_temp = (3150.0 + log_norm * 550.0) if m < 3.0 else (3450.0 + log_norm * 1650.0)
        swell = math.sin(stage_frac * math.pi * 0.5)
        temp = ms_temp + (giant_temp - ms_temp) * min(1.0, stage_frac * 1.45)
        radius_solar = ms_radius_solar * (1.0 + swell * (14.0 + log_norm * 65.0))
        lum_solar = ms_lum_solar * (1.0 + swell * (18.0 + log_norm * 140.0))
        visual_radius_3d = (1.15 + log_norm * 0.85) * (1.45 + swell * 1.15)
    else:
        if remnant_type == "White Dwarf":
            temp = 26000.0 * (1.0 - stage_frac * 0.45) + 5500.0
            radius_solar = 0.012
            lum_solar = max(0.001, ms_lum_solar * 0.004 * (1.0 - stage_frac * 0.5))
            visual_radius_3d = 0.56
        elif remnant_type == "Neutron Star":
            temp = 40000.0
            radius_solar = 0.00002
            lum_solar = ms_lum_solar * 0.08
            visual_radius_3d = 0.44
        else:
            temp = 0.0
            radius_solar = max(0.01, m * 0.0043)
            lum_solar = ms_lum_solar * 0.25
            visual_radius_3d = 0.72 + log_norm * 0.45

    rgb = kelvin_to_rgb(temp if temp > 0.0 else 14000.0)

    return {
        "stage_index": stage_idx,
        "stage_fraction": round(stage_frac, 4),
        "stage_name": STAGE_NOTES[stage_idx],
        "remnant_type": remnant_type,
        "temperature_k": round(temp, 1),
        "radius_solar": radius_solar,
        "luminosity_solar": lum_solar,
        "visual_radius_3d": round(visual_radius_3d, 4),
        "rgb": rgb,
    }


def step_simulation(state: StellarState, dt: float = 0.016, stage_rate: float = 0.045) -> Dict[str, object]:
    state.sim_time += dt
    state.progress += dt * stage_rate
    if state.progress >= 4.0:
        state.progress -= 4.0
    return compute_stellar_physics(state)


if __name__ == "__main__":
    sample_masses: List[float] = [0.4, 1.0, 12.0, 32.0]
    for mass in sample_masses:
        telemetry = compute_stellar_physics(StellarState(mass=mass, progress=1.35))
        print(mass, telemetry)

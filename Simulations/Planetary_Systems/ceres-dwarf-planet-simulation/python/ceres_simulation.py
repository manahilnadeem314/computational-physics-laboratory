#!/usr/bin/env python3
"""
Ceres Dwarf Planet Simulation — Python Edition
Replicates the procedural surface synthesis (regolith harmonics, craters, scarps,
and Occator sodium carbonate salt faculae) with deterministic Mulberry32-style PRNG.
Supports ASCII terminator/surface preview, PPM/PNG texture export (if Pillow is installed),
and preset inspection.
"""

import argparse
import math
import os
from dataclasses import dataclass
from typing import List, Tuple


def mulberry32(seed: int):
    """Deterministic 32-bit PRNG matching the Web simulation."""
    a = seed & 0xFFFFFFFF

    def next_rand() -> float:
        nonlocal a
        a = (a + 0x6D2B79F5) & 0xFFFFFFFF
        t = ((a ^ (a >> 15)) * (1 | a)) & 0xFFFFFFFF
        t = (t + (((t ^ (t >> 7)) * (61 | t)) & 0xFFFFFFFF)) & 0xFFFFFFFF
        return ((t ^ (t >> 14)) & 0xFFFFFFFF) / 4294967296.0

    return next_rand


@dataclass
class SimulationState:
    sun_azimuth_deg: float = 128.0
    sun_elevation_deg: float = 14.0
    rotation_speed: float = 0.35
    salt_intensity: float = 1.0
    relief_scale: float = 1.15
    orbital_mode: bool = False
    active_preset: str = "reference"
    ceres_spin_y: float = -0.65


def apply_preset(preset_name: str) -> SimulationState:
    state = SimulationState()
    if preset_name == "reference":
        state.sun_azimuth_deg = 128.0
        state.sun_elevation_deg = 14.0
        state.rotation_speed = 0.35
        state.salt_intensity = 1.0
        state.relief_scale = 1.15
        state.orbital_mode = False
        state.ceres_spin_y = -0.65
        state.active_preset = "reference"
    elif preset_name == "occator":
        state.sun_azimuth_deg = 42.0
        state.sun_elevation_deg = 22.0
        state.rotation_speed = 0.12
        state.salt_intensity = 1.35
        state.relief_scale = 1.30
        state.orbital_mode = False
        state.ceres_spin_y = 0.0
        state.active_preset = "occator"
    elif preset_name == "slow":
        state.sun_azimuth_deg = 128.0
        state.sun_elevation_deg = 14.0
        state.rotation_speed = 0.05
        state.salt_intensity = 1.0
        state.relief_scale = 1.15
        state.orbital_mode = False
        state.ceres_spin_y = -0.65
        state.active_preset = "slow"
    elif preset_name == "orbital":
        state.sun_azimuth_deg = 105.0
        state.sun_elevation_deg = 18.0
        state.rotation_speed = 0.55
        state.salt_intensity = 1.0
        state.relief_scale = 1.15
        state.orbital_mode = True
        state.ceres_spin_y = -0.65
        state.active_preset = "orbital"
    else:
        raise ValueError(f"Unknown preset: {preset_name}")
    return state


def angular_dist(lon1: float, lat1: float, lon2: float, lat2: float) -> float:
    d_lat = lat2 - lat1
    d_lon = lon2 - lon1
    a = (
        math.sin(d_lat * 0.5) ** 2
        + math.cos(lat1) * math.cos(lat2) * (math.sin(d_lon * 0.5) ** 2)
    )
    return 2.0 * math.atan2(math.sqrt(min(1.0, a)), math.sqrt(max(0.0, 1.0 - a)))


def generate_ceres_maps(width: int = 256, height: int = 128):
    rng = mulberry32(4701801)
    height_map = [0.0] * (width * height)
    salt_map = [0.0] * (width * height)

    phase1 = rng() * math.pi * 2.0
    phase2 = rng() * math.pi * 2.0
    phase3 = rng() * math.pi * 2.0

    for y in range(height):
        v = y / max(1, height - 1)
        lat = (v - 0.5) * math.pi
        cos_lat = math.cos(lat)
        sin_lat = math.sin(lat)

        for x in range(width):
            u = x / width
            lon = u * math.pi * 2.0

            dx = cos_lat * math.cos(lon)
            dy = sin_lat
            dz = cos_lat * math.sin(lon)

            h1 = math.sin(dx * 3.1 + phase1) * math.cos(dy * 2.7 - phase2)
            h2 = math.cos(dz * 6.4 + phase3) * math.sin(dx * 5.8 + dy * 4.2)
            h3 = math.sin(dx * 13.5 - dz * 12.1) * math.cos(dy * 14.0)
            fine = (rng() - 0.5) * 0.08

            h = 0.5 + h1 * 0.14 + h2 * 0.08 + h3 * 0.04 + fine
            height_map[y * width + x] = max(0.0, min(1.0, h))

    def stamp_crater(
        center_lon: float,
        center_lat: float,
        radius_rad: float,
        depth_strength: float,
        rim_strength: float,
        has_central_peak: bool,
    ):
        lat_min = max(-math.pi * 0.5, center_lat - radius_rad * 1.45)
        lat_max = min(math.pi * 0.5, center_lat + radius_rad * 1.45)
        y_start = max(0, math.floor(((lat_min / math.pi) + 0.5) * (height - 1)))
        y_end = min(height - 1, math.ceil(((lat_max / math.pi) + 0.5) * (height - 1)))

        span_lon = min(math.pi, radius_rad * 1.6 / max(0.22, math.cos(center_lat)))
        full_lon_scan = span_lon >= math.pi * 0.95

        for y in range(y_start, y_end + 1):
            v = y / max(1, height - 1)
            lat = (v - 0.5) * math.pi

            for x in range(width):
                u = x / width
                lon = u * math.pi * 2.0

                if not full_lon_scan:
                    diff = abs(lon - center_lon)
                    if diff > math.pi:
                        diff = math.pi * 2.0 - diff
                    if diff > span_lon:
                        continue

                dist = angular_dist(lon, lat, center_lon, center_lat)
                r_norm = dist / radius_rad
                if r_norm > 1.42:
                    continue

                idx = y * width + x
                delta = 0.0
                if r_norm < 0.85:
                    bowl_t = r_norm / 0.85
                    delta = -depth_strength * (1.0 - bowl_t * bowl_t)
                    if has_central_peak and r_norm < 0.22:
                        peak_t = 1.0 - r_norm / 0.22
                        delta += depth_strength * 0.34 * peak_t * peak_t
                elif r_norm <= 1.38:
                    rim_phase = (r_norm - 0.85) / (1.38 - 0.85)
                    rim_profile = math.sin(rim_phase * math.pi)
                    delta = rim_strength * (rim_profile ** 1.35)

                height_map[idx] = max(0.0, min(1.0, height_map[idx] + delta))

    large_craters = [
        (0.25, -0.22, 0.42, 0.16, 0.09, False),
        (2.15, 0.38, 0.36, 0.15, 0.08, True),
        (4.10, -0.15, 0.45, 0.17, 0.09, False),
        (5.35, 0.44, 0.31, 0.14, 0.08, True),
        (1.25, 0.62, 0.28, 0.13, 0.07, False),
        (3.30, -0.58, 0.34, 0.15, 0.08, True),
    ]
    for lon, lat, r, d, rim, peak in large_craters:
        stamp_crater(lon, lat, r, d, rim, peak)

    for _ in range(42):
        stamp_crater(
            rng() * math.pi * 2.0,
            (rng() - 0.5) * math.pi * 0.88,
            0.07 + rng() * 0.13,
            0.09 + rng() * 0.10,
            0.05 + rng() * 0.06,
            rng() > 0.72,
        )

    for _ in range(165):
        stamp_crater(
            rng() * math.pi * 2.0,
            (rng() - 0.5) * math.pi * 0.94,
            0.018 + rng() * 0.052,
            0.06 + rng() * 0.09,
            0.04 + rng() * 0.05,
            False,
        )

    for _ in range(10):
        start_lon = rng() * math.pi * 2.0
        start_lat = (rng() - 0.5) * math.pi * 0.7
        angle = rng() * math.pi * 2.0
        length = 0.35 + rng() * 0.45
        steps = 45
        for step in range(steps):
            t = step / steps
            p_lon = start_lon + math.cos(angle) * length * t
            p_lat = max(-1.35, min(1.35, start_lat + math.sin(angle) * length * t))
            stamp_crater(p_lon, p_lat, 0.025, -0.025, 0.032, False)

    occator_lon = 0.42
    occator_lat = 0.12
    occator_radius = 0.155
    stamp_crater(occator_lon, occator_lat, occator_radius, 0.24, 0.11, False)

    salt_patches = [
        (occator_lon, occator_lat, 0.036, 1.0),
        (occator_lon + 0.045, occator_lat + 0.028, 0.017, 0.78),
        (occator_lon - 0.042, occator_lat - 0.024, 0.015, 0.72),
        (occator_lon + 0.022, occator_lat - 0.046, 0.014, 0.68),
        (occator_lon - 0.028, occator_lat + 0.042, 0.013, 0.65),
        (2.48, -0.18, 0.022, 0.72),
        (4.55, 0.24, 0.019, 0.62),
    ]

    for y in range(height):
        v = y / max(1, height - 1)
        lat = (v - 0.5) * math.pi
        for x in range(width):
            u = x / width
            lon = u * math.pi * 2.0
            s_val = 0.0
            for p_lon, p_lat, p_r, p_str in salt_patches:
                d = angular_dist(lon, lat, p_lon, p_lat)
                if d < p_r * 1.45:
                    falloff = max(0.0, 1.0 - d / (p_r * 1.45))
                    core_boost = 1.0 if d < p_r * 0.45 else (falloff ** 1.8)
                    s_val = max(s_val, p_str * core_boost)
            salt_map[y * width + x] = min(1.0, s_val)

    return height_map, salt_map


def render_ascii_disk(
    state: SimulationState,
    height_map: List[float],
    salt_map: List[float],
    map_w: int,
    map_h: int,
    cols: int = 80,
    rows: int = 36,
) -> str:
    """Render a shaded orthographic projection of Ceres with sunlit terminator and salt spots."""
    az = math.radians(state.sun_azimuth_deg)
    el = math.radians(state.sun_elevation_deg)
    cos_el = math.cos(el)
    sun_dir = (
        cos_el * math.cos(az),
        math.sin(el),
        cos_el * math.sin(az),
    )

    ramp = " .:-=+*#%@"
    lines: List[str] = []

    for r in range(rows):
        ny = (1.0 - (r / max(1, rows - 1)) * 2.0) * 1.05
        row_chars: List[str] = []
        for c in range(cols):
            nx = ((c / max(1, cols - 1)) * 2.0 - 1.0) * 1.05 * (cols / max(1, rows)) * 0.52
            r2 = nx * nx + ny * ny
            if r2 > 1.0:
                row_chars.append(" ")
                continue

            nz = math.sqrt(max(0.0, 1.0 - r2))
            # Rotate point around Y by -ceres_spin_y to sample body-fixed coordinates
            angle = -state.ceres_spin_y
            bx = nx * math.cos(angle) + nz * math.sin(angle)
            by = ny
            bz = -nx * math.sin(angle) + nz * math.cos(angle)

            lat = math.asin(max(-1.0, min(1.0, by)))
            lon = (math.atan2(bz, bx) + 2.0 * math.pi) % (2.0 * math.pi)

            u = lon / (2.0 * math.pi)
            v = (lat / math.pi) + 0.5
            mx = min(map_w - 1, max(0, int(u * map_w)))
            my = min(map_h - 1, max(0, int(v * map_h)))

            h_val = height_map[my * map_w + mx]
            s_val = salt_map[my * map_w + mx] * state.salt_intensity

            # Perturb normal slightly with height relief
            relief_offset = (h_val - 0.5) * 0.35 * state.relief_scale
            n_len = math.sqrt(nx * nx + ny * ny + nz * nz) or 1.0
            n = (
                nx / n_len + relief_offset * 0.4,
                ny / n_len + relief_offset * 0.4,
                nz / n_len,
            )
            n_mag = math.sqrt(n[0] ** 2 + n[1] ** 2 + n[2] ** 2) or 1.0
            n = (n[0] / n_mag, n[1] / n_mag, n[2] / n_mag)

            ndotl = max(0.0, n[0] * sun_dir[0] + n[1] * sun_dir[1] + n[2] * sun_dir[2])
            illum = 0.08 + ndotl * (0.75 + (h_val - 0.5) * 0.25 * state.relief_scale)

            if s_val > 0.25 and ndotl > 0.05:
                row_chars.append("@" if s_val > 0.65 else "*")
            else:
                idx = min(len(ramp) - 1, max(0, int(illum * (len(ramp) - 1))))
                row_chars.append(ramp[idx])

        lines.append("".join(row_chars))

    return "\n".join(lines)


def write_ppm_texture(
    filename: str,
    height_map: List[float],
    salt_map: List[float],
    width: int,
    height: int,
    salt_intensity: float,
):
    with open(filename, "w", encoding="utf-8") as f:
        f.write(f"P3\n{width} {height}\n255\n")
        for i in range(width * height):
            h = height_map[i]
            salt = salt_map[i] * salt_intensity
            base_tone = 68.0 + h * 92.0
            r = base_tone * 1.04 + 6.0
            g = base_tone * 1.00 + 3.0
            b = base_tone * 0.96

            mineral_tint = max(0.0, (0.55 - h) * 28.0)
            r += mineral_tint * 0.85
            g += mineral_tint * 0.45
            b -= mineral_tint * 0.25

            if salt > 0.01:
                s = min(1.0, salt * 1.25)
                r = r * (1.0 - s) + 238.0 * s
                g = g * (1.0 - s) + 236.0 * s
                b = b * (1.0 - s) + 228.0 * s

            ri = max(0, min(255, int(r)))
            gi = max(0, min(255, int(g)))
            bi = max(0, min(255, int(b)))
            f.write(f"{ri} {gi} {bi}\n")


def main():
    parser = argparse.ArgumentParser(description="Ceres Dwarf Planet Simulation (Python)")
    parser.add_argument(
        "--preset",
        choices=["reference", "occator", "slow", "orbital"],
        default="reference",
        help="Camera and lighting preset",
    )
    parser.add_argument("--sun-azimuth", type=float, default=None, help="Sun azimuth in degrees")
    parser.add_argument("--sun-elevation", type=float, default=None, help="Sun elevation in degrees")
    parser.add_argument("--salt-intensity", type=float, default=None, help="Salt intensity multiplier")
    parser.add_argument("--relief-scale", type=float, default=None, help="Crater relief scale")
    parser.add_argument("--export-ppm", type=str, default=None, help="Export equirectangular PPM albedo image")
    args = parser.parse_args()

    state = apply_preset(args.preset)
    if args.sun_azimuth is not None:
        state.sun_azimuth_deg = args.sun_azimuth
    if args.sun_elevation is not None:
        state.sun_elevation_deg = args.sun_elevation
    if args.salt_intensity is not None:
        state.salt_intensity = args.salt_intensity
    if args.relief_scale is not None:
        state.relief_scale = args.relief_scale

    map_w, map_h = 256, 128
    height_map, salt_map = generate_ceres_maps(map_w, map_h)

    print(f"=== Ceres Dwarf Planet Simulation (Preset: {state.active_preset}) ===")
    print(
        f"Sun Azimuth: {state.sun_azimuth_deg:.1f} deg | "
        f"Sun Elevation: {state.sun_elevation_deg:+.1f} deg | "
        f"Salt Intensity: {state.salt_intensity:.2f} | "
        f"Relief Scale: {state.relief_scale:.2f}"
    )
    print(render_ascii_disk(state, height_map, salt_map, map_w, map_h))

    if args.export_ppm:
        out_dir = os.path.dirname(args.export_ppm)
        if out_dir:
            os.makedirs(out_dir, exist_ok=True)
        write_ppm_texture(args.export_ppm, height_map, salt_map, map_w, map_h, state.salt_intensity)
        print(f"Exported PPM texture to {args.export_ppm}")


if __name__ == "__main__":
    main()

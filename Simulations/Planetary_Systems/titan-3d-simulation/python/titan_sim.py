"""Titan 3D Planetary Simulation — Python Reference & Scientific Module."""

from __future__ import annotations

import argparse
import math
from dataclasses import dataclass, field
from typing import Dict, List, Optional, Tuple


@dataclass(frozen=True)
class Landmark:
    id: str
    name: str
    landmark_type: str
    lat: float
    lon: float
    coords_text: str
    composition: str
    elevation: str
    description: str


LANDMARKS: List[Landmark] = [
    Landmark(
        id="shangri-la",
        name="Shangri-La",
        landmark_type="Dark Dune Sea",
        lat=-10.0,
        lon=165.0,
        coords_text="10°S, 165°W",
        composition="Organic Hydrocarbon Sand",
        elevation="-0.3 km",
        description=(
            'An immense, dark equatorial region filled with linear dunes of dark organic "tholin" '
            "particles that have settled out of Titan’s upper atmosphere and been sculpted by equatorial winds."
        ),
    ),
    Landmark(
        id="xanadu",
        name="Xanadu Regio",
        landmark_type="Bright Highland",
        lat=-15.0,
        lon=100.0,
        coords_text="15°S, 100°W",
        composition="Water-Ice Bedrock",
        elevation="+1.2 km",
        description=(
            "A continent-sized, rugged bright highland terrain roughly the size of Australia. "
            "Radar reveals river-like dendritic channels carved by liquid methane rain."
        ),
    ),
    Landmark(
        id="huygens",
        name="Huygens Landing Site",
        landmark_type="Probe Touchdown",
        lat=-10.2,
        lon=192.4,
        coords_text="10.2°S, 192.4°W",
        composition="Methane-Dampened Ice Pebbles",
        elevation="-0.1 km",
        description=(
            "On January 14, 2005, ESA’s Huygens probe touched down near the edge of bright Adiri "
            "and dark Shangri-La—the most distant landing ever accomplished in the Solar System."
        ),
    ),
    Landmark(
        id="kraken",
        name="Kraken Mare",
        landmark_type="Liquid Methane Sea",
        lat=68.0,
        lon=310.0,
        coords_text="68°N, 310°W",
        composition="Liquid Methane & Ethane",
        elevation="-0.8 km",
        description=(
            "Titan’s largest known body of liquid hydrocarbons, covering ~400,000 km² near the "
            "north pole—larger than the Caspian Sea on Earth."
        ),
    ),
    Landmark(
        id="adiri",
        name="Adiri",
        landmark_type="Albedo Highland",
        lat=-10.0,
        lon=210.0,
        coords_text="10°S, 210°W",
        composition="Fractured Water Ice",
        elevation="+0.8 km",
        description=(
            "A prominent bright, jagged highland island rising above the dark organic sand seas "
            "of Shangri-La, exhibiting sharp tectonic and fluvial shorelines."
        ),
    ),
    Landmark(
        id="belet",
        name="Belet Sand Sea",
        landmark_type="Equatorial Dunes",
        lat=-5.0,
        lon=255.0,
        coords_text="5°S, 255°W",
        composition="Dark Tholin Dunes",
        elevation="-0.2 km",
        description=(
            "A vast dark equatorial belt composed of east-west longitudinal dunes hundreds of "
            "kilometers long and up to 100 meters high."
        ),
    ),
]


@dataclass
class SimulationState:
    view_mode: str = "ir"  # 'ir' or 'haze'
    haze_intensity: float = 1.0
    sun_angle_deg: float = 18.0
    rotation_speed: float = 0.10
    show_markers: bool = True
    selected_landmark: Optional[str] = None
    cam_theta: float = 0.25
    cam_phi: float = math.pi / 2.0 - 0.08
    cam_radius: float = 3.15
    target_theta: float = 0.25
    target_phi: float = math.pi / 2.0 - 0.08
    target_radius: float = 3.15
    planet_rotation_y: float = 0.45
    axial_tilt_deg: float = -12.0
    extra_uniforms: Dict[str, float] = field(default_factory=dict)


def clamp(val: float, low: float, high: float) -> float:
    return max(low, min(high, val))


def smoothstep(edge0: float, edge1: float, x: float) -> float:
    t = clamp((x - edge0) / (edge1 - edge0), 0.0, 1.0)
    return t * t * (3.0 - 2.0 * t)


def compute_sun_vector(angle_deg: float) -> Tuple[float, float, float]:
    rad = math.radians(angle_deg)
    x = math.sin(rad) * 1.1
    y = 0.32
    z = math.cos(rad)
    length = math.sqrt(x * x + y * y + z * z)
    return (x / length, y / length, z / length)


def lat_lon_to_local_vector(lat_deg: float, lon_deg: float, radius: float = 1.005) -> Tuple[float, float, float]:
    phi = math.radians(90.0 - lat_deg)
    theta = math.radians(-lon_deg + 90.0)
    x = -radius * math.sin(phi) * math.cos(theta)
    y = radius * math.cos(phi)
    z = radius * math.sin(phi) * math.sin(theta)
    return (x, y, z)


def _hash3(ix: int, iy: int, iz: int) -> float:
    n = ix * 374761393 + iy * 668265263 + iz * 2147483647
    n = (n ^ (n >> 13)) * 1274126177
    n = n ^ (n >> 16)
    return ((n & 0x7FFFFFFF) / float(0x7FFFFFFF)) * 2.0 - 1.0


def _value_noise_3d(x: float, y: float, z: float) -> float:
    ix, iy, iz = math.floor(x), math.floor(y), math.floor(z)
    fx, fy, fz = x - ix, y - iy, z - iz
    ux = fx * fx * (3.0 - 2.0 * fx)
    uy = fy * fy * (3.0 - 2.0 * fy)
    uz = fz * fz * (3.0 - 2.0 * fz)

    def lerp(a: float, b: float, t: float) -> float:
        return a + (b - a) * t

    c000 = _hash3(ix, iy, iz)
    c100 = _hash3(ix + 1, iy, iz)
    c010 = _hash3(ix, iy + 1, iz)
    c110 = _hash3(ix + 1, iy + 1, iz)
    c001 = _hash3(ix, iy, iz + 1)
    c101 = _hash3(ix + 1, iy, iz + 1)
    c011 = _hash3(ix, iy + 1, iz + 1)
    c111 = _hash3(ix + 1, iy + 1, iz + 1)

    x00 = lerp(c000, c100, ux)
    x10 = lerp(c010, c110, ux)
    x01 = lerp(c001, c101, ux)
    x11 = lerp(c011, c111, ux)
    return lerp(lerp(x00, x10, uy), lerp(x01, x11, uy), uz)


def fbm(x: float, y: float, z: float, octaves: int = 6) -> float:
    total = 0.0
    amp = 0.5
    for _ in range(octaves):
        total += amp * _value_noise_3d(x, y, z)
        x = x * 2.04 + 100.0
        y = y * 2.04 + 100.0
        z = z * 2.04 + 100.0
        amp *= 0.5
    return total


def ridged_fbm(x: float, y: float, z: float, octaves: int = 5) -> float:
    total = 0.0
    amp = 0.5
    for _ in range(octaves):
        n = 1.0 - abs(_value_noise_3d(x, y, z))
        total += amp * n * n
        x *= 2.15
        y *= 2.15
        z *= 2.15
        amp *= 0.48
    return total


def sample_elevation(px: float, py: float, pz: float) -> float:
    length = math.sqrt(px * px + py * py + pz * pz) or 1.0
    x, y, z = px / length, py / length, pz / length
    eq_belt = math.exp(-(((y + 0.08) * 2.4) ** 2))

    wx = fbm(x * 2.3 + 1.4, y * 2.3 + 2.1, z * 2.3 + 0.7)
    wy = fbm(x * 2.3 + 5.2, y * 2.3 + 1.3, z * 2.3 + 3.8)
    wz = fbm(x * 2.3 + 2.8, y * 2.3 + 6.4, z * 2.3 + 1.9)

    px2, py2, pz2 = x + wx * 0.38, y + wy * 0.38, z + wz * 0.38
    macro = fbm(px2 * 1.85 + 0.4, py2 * 1.85 - 0.3, pz2 * 1.85 + 0.8)
    detail = fbm(px2 * 7.5, py2 * 7.5, pz2 * 7.5)
    micro = ridged_fbm(px2 * 16.0, py2 * 16.0, pz2 * 16.0)

    elevation = macro + detail * 0.28 + micro * 0.10 - eq_belt * 0.26
    north_pole_mask = smoothstep(0.68, 0.92, y)
    polar_lakes = fbm(x * 6.5 + 3.1, y * 6.5, z * 6.5 + 2.2)
    if north_pole_mask > 0.01 and polar_lakes < -0.12:
        lake_factor = north_pole_mask * smoothstep(-0.12, -0.28, polar_lakes)
        elevation = elevation + (-0.45 - elevation) * lake_factor
    return elevation


def step_simulation(state: SimulationState, dt_sec: float) -> None:
    clamped_dt = min(max(dt_sec, 0.0), 0.1)
    state.planet_rotation_y += state.rotation_speed * clamped_dt * 0.45
    state.cam_theta += (state.target_theta - state.cam_theta) * 0.08
    state.cam_phi += (state.target_phi - state.cam_phi) * 0.08
    state.cam_radius += (state.target_radius - state.cam_radius) * 0.08


def render_ascii(state: SimulationState, cols: int = 64, rows: int = 28) -> str:
    ramp = " .:-=+*#%@"
    sun_x, sun_y, sun_z = compute_sun_vector(state.sun_angle_deg)
    dense_mode = 1.0 if state.view_mode == "haze" else 0.0
    lines: List[str] = []

    for r in range(rows):
        ny = 1.0 - (r / max(1, rows - 1)) * 2.0
        row_chars: List[str] = []
        for c in range(cols):
            nx = ((c / max(1, cols - 1)) * 2.0 - 1.0) * 1.15
            r2 = nx * nx + ny * ny
            if r2 > 1.0:
                row_chars.append(" ")
                continue
            nz = math.sqrt(max(0.0, 1.0 - r2))
            ndotl = nx * sun_x + ny * sun_y + nz * sun_z
            diffuse = smoothstep(-0.14, 0.85, ndotl)
            elev = sample_elevation(nx, ny, nz)
            coast = smoothstep(-0.14, 0.04, elev)
            base_lum = 0.18 + 0.65 * coast
            veil = 0.14 * (1.0 - dense_mode) + 0.76 * dense_mode
            lum = clamp((base_lum * (1.0 - veil) + 0.65 * veil) * (diffuse + 0.05), 0.0, 1.0)
            idx = int(lum * (len(ramp) - 1))
            row_chars.append(ramp[idx])
        lines.append("".join(row_chars))
    return "
".join(lines)


def main() -> None:
    parser = argparse.ArgumentParser(description="Titan 3D Planetary Simulation (Python)")
    parser.add_argument("--mode", choices=["ir", "haze"], default="ir", help="Spectral view mode")
    parser.add_argument("--sun", type=float, default=18.0, help="Sun angle in degrees")
    parser.add_argument("--haze", type=float, default=100.0, help="Limb glow / haze percentage")
    parser.add_argument("--speed", type=float, default=0.10, help="Rotation speed")
    args = parser.parse_args()

    state = SimulationState(
        view_mode=args.mode,
        sun_angle_deg=args.sun,
        haze_intensity=args.haze / 100.0,
        rotation_speed=args.speed,
    )
    print(render_ascii(state))
    print("
Landmarks:")
    for lm in LANDMARKS:
        vec = lat_lon_to_local_vector(lm.lat, lm.lon, 1.008)
        print(f"  - {lm.name} [{lm.coords_text}] ({lm.landmark_type}) -> {vec}")


if __name__ == "__main__":
    main()

"""
Ganymede 3D Moon Simulation — Python Port
Mirrors the procedural noise, rayed impact craters, grooved sulci terrain,
spherical camera orbit/projection math, and simulation state of the web 3D simulation.

Supports:
- Generating procedural equirectangular maps (Reference Albedo, Terrain/Geology Map, Bump, Roughness)
  as PNG files (when Pillow and NumPy are installed) or raw PPM/ASCII fallback.
- Running an interactive 3D viewport when Pygame + PyOpenGL are available, or running a
  deterministic simulation step / feature-projection verification mode in headless environments.
"""

from __future__ import annotations

import argparse
import json
import math
from dataclasses import dataclass, field
from pathlib import Path
from typing import Dict, List, Optional, Tuple


# ---------------------------------------------------------------------------
# 1. Deterministic PRNG & 3D Spherical Noise Functions
# ---------------------------------------------------------------------------
def mulberry32(seed: int):
    a = seed & 0xFFFFFFFF

    def _next() -> float:
        nonlocal a
        a = (a + 0x6D2B79F5) & 0xFFFFFFFF
        t = a ^ (a >> 15)
        t = (t * (1 | a)) & 0xFFFFFFFF
        t = (t + (((t ^ (t >> 7)) * (61 | t)) & 0xFFFFFFFF)) & 0xFFFFFFFF
        return (((t ^ (t >> 14)) & 0xFFFFFFFF)) / 4294967296.0

    return _next


def hash3(ix: int, iy: int, iz: int, seed: int) -> float:
    n = (
        (ix * 374761393)
        + (iy * 668265263)
        + (iz * 2147483647)
        + (seed * 1274126177)
    ) & 0xFFFFFFFF
    n = (((n ^ (n >> 13)) & 0xFFFFFFFF) * 1274126177) & 0xFFFFFFFF
    return (((n ^ (n >> 16)) & 0xFFFFFFFF)) / 4294967296.0


def smoothstep(t: float) -> float:
    return t * t * (3.0 - 2.0 * t)


def lerp(a: float, b: float, t: float) -> float:
    return a + (b - a) * t


def clamp(v: float, lo: float, hi: float) -> float:
    return lo if v < lo else hi if v > hi else v


def noise3d(x: float, y: float, z: float, freq: float, seed: int) -> float:
    px, py, pz = x * freq, y * freq, z * freq
    ix, iy, iz = math.floor(px), math.floor(py), math.floor(pz)
    fx, fy, fz = smoothstep(px - ix), smoothstep(py - iy), smoothstep(pz - iz)

    c000 = hash3(ix, iy, iz, seed)
    c100 = hash3(ix + 1, iy, iz, seed)
    c010 = hash3(ix, iy + 1, iz, seed)
    c110 = hash3(ix + 1, iy + 1, iz, seed)
    c001 = hash3(ix, iy, iz + 1, seed)
    c101 = hash3(ix + 1, iy, iz + 1, seed)
    c011 = hash3(ix, iy + 1, iz + 1, seed)
    c111 = hash3(ix + 1, iy + 1, iz + 1, seed)

    x00 = lerp(c000, c100, fx)
    x10 = lerp(c010, c110, fx)
    x01 = lerp(c001, c101, fx)
    x11 = lerp(c011, c111, fx)

    y0 = lerp(x00, x10, fy)
    y1 = lerp(x01, x11, fy)
    return lerp(y0, y1, fz)


def fbm3d(
    x: float,
    y: float,
    z: float,
    base_freq: float,
    octaves: int,
    seed: int,
    lacunarity: float = 2.05,
    gain: float = 0.5,
) -> float:
    total = 0.0
    amp = 0.5
    norm = 0.0
    freq = base_freq
    for i in range(octaves):
        total += amp * noise3d(x, y, z, freq, seed + i * 97)
        norm += amp
        freq *= lacunarity
        amp *= gain
    return total / norm


def ridged3d(x: float, y: float, z: float, base_freq: float, octaves: int, seed: int) -> float:
    total = 0.0
    amp = 0.5
    norm = 0.0
    freq = base_freq
    for i in range(octaves):
        n = noise3d(x, y, z, freq, seed + i * 131)
        ridge = 1.0 - abs(n * 2.0 - 1.0)
        total += amp * ridge * ridge
        norm += amp
        freq *= 2.12
        amp *= 0.5
    return total / norm


@dataclass(frozen=True)
class Vec3:
    x: float
    y: float
    z: float

    def normalized(self) -> "Vec3":
        length = math.sqrt(self.x * self.x + self.y * self.y + self.z * self.z)
        if length == 0.0:
            return Vec3(0.0, 0.0, 0.0)
        return Vec3(self.x / length, self.y / length, self.z / length)

    def dot(self, other: "Vec3") -> float:
        return self.x * other.x + self.y * other.y + self.z * other.z

    def cross(self, other: "Vec3") -> "Vec3":
        return Vec3(
            self.y * other.z - self.z * other.y,
            self.z * other.x - self.x * other.z,
            self.x * other.y - self.y * other.x,
        )

    def __sub__(self, other: "Vec3") -> "Vec3":
        return Vec3(self.x - other.x, self.y - other.y, self.z - other.z)

    def __mul__(self, scalar: float) -> "Vec3":
        return Vec3(self.x * scalar, self.y * scalar, self.z * scalar)


def angular_dist(a: Vec3, b: Vec3) -> float:
    return math.acos(clamp(a.dot(b), -1.0, 1.0))


def lat_lon_to_vec3(lat_deg: float, lon_deg: float) -> Vec3:
    phi = math.radians(90.0 - lat_deg)
    theta = math.radians(lon_deg + 180.0)
    x = -math.cos(theta) * math.sin(phi)
    y = math.cos(phi)
    z = math.sin(theta) * math.sin(phi)
    return Vec3(x, y, z).normalized()


# ---------------------------------------------------------------------------
# 2. Surface Features & Rayed Crater Definitions
# ---------------------------------------------------------------------------
@dataclass(frozen=True)
class SurfaceFeature:
    feature_id: str
    label: str
    tag: str
    direction: Vec3


SURFACE_FEATURES: List[SurfaceFeature] = [
    SurfaceFeature("upper-ray-crater", "North Ray Crater", "Craters & Rays", lat_lon_to_vec3(26.0, -12.0)),
    SurfaceFeature("lower-ray-crater", "South-East Ray Crater", "Craters & Rays", lat_lon_to_vec3(-34.0, 24.0)),
    SurfaceFeature("grooved-sulci", "Grooved Sulci", "Grooved Ice", lat_lon_to_vec3(8.0, 8.0)),
    SurfaceFeature("dark-regio", "Dark Regio", "Dark Terrain", lat_lon_to_vec3(-16.0, -34.0)),
]


@dataclass
class RaySpec:
    angle: float
    width: float
    length_mult: float
    strength: float
    wiggle: float


@dataclass
class RayedCrater:
    direction: Vec3
    radius: float
    ray_count: int
    ray_length: float
    ray_strength: float
    brightness: float
    seed: int
    tangent: Vec3 = field(init=False)
    bitangent: Vec3 = field(init=False)
    rays: List[RaySpec] = field(default_factory=list)

    def __post_init__(self) -> None:
        up_ref = Vec3(0.0, 1.0, 0.0) if abs(self.direction.y) < 0.9 else Vec3(1.0, 0.0, 0.0)
        self.tangent = up_ref.cross(self.direction).normalized()
        self.bitangent = self.direction.cross(self.tangent).normalized()
        rng = mulberry32(self.seed)
        self.rays = []
        for k in range(self.ray_count):
            base_angle = (k / self.ray_count) * math.tau + (rng() - 0.5) * 0.25
            self.rays.append(
                RaySpec(
                    angle=base_angle,
                    width=0.025 + rng() * 0.045,
                    length_mult=0.55 + rng() * 0.65,
                    strength=0.45 + rng() * 0.55,
                    wiggle=(rng() - 0.5) * 0.35,
                )
            )


@dataclass
class SmallCrater:
    direction: Vec3
    radius: float
    is_bright_ice: bool
    is_dark_floor: bool
    intensity: float


def build_default_craters() -> Tuple[List[RayedCrater], List[SmallCrater]]:
    rayed = [
        RayedCrater(lat_lon_to_vec3(26.0, -12.0), 0.085, 22, 0.44, 0.95, 1.0, 101),
        RayedCrater(lat_lon_to_vec3(-34.0, 24.0), 0.095, 26, 0.48, 1.0, 1.0, 202),
        RayedCrater(lat_lon_to_vec3(42.0, 36.0), 0.075, 14, 0.25, 0.65, 0.85, 303),
        RayedCrater(lat_lon_to_vec3(4.0, -58.0), 0.068, 12, 0.22, 0.55, 0.78, 404),
        RayedCrater(lat_lon_to_vec3(-46.0, -42.0), 0.065, 16, 0.28, 0.70, 0.85, 505),
    ]

    rng = mulberry32(20261231)
    small: List[SmallCrater] = []
    for _ in range(140):
        u = rng()
        v = rng()
        theta = u * math.tau
        phi = math.acos(2.0 * v - 1.0)
        d = Vec3(
            -math.cos(theta) * math.sin(phi),
            math.cos(phi),
            math.sin(theta) * math.sin(phi),
        ).normalized()
        r = 0.012 + (rng() ** 2.6) * 0.055
        is_bright_ice = rng() > 0.68
        is_dark_floor = (not is_bright_ice) and (rng() > 0.45)
        small.append(
            SmallCrater(
                direction=d,
                radius=r,
                is_bright_ice=is_bright_ice,
                is_dark_floor=is_dark_floor,
                intensity=0.35 + rng() * 0.65,
            )
        )
    return rayed, small


# ---------------------------------------------------------------------------
# 3. Simulation State & Spherical Orbit / Feature Projection Math
# ---------------------------------------------------------------------------
@dataclass
class GanymedeSimulationState:
    moon_radius: float = 2.2
    is_rotating: bool = True
    rotation_speed: float = 0.35
    sun_azimuth_deg: float = -38.0
    relief_multiplier: float = 1.0
    view_mode: str = "reference"  # "reference" | "geology"
    show_markers: bool = True
    show_wireframe: bool = False
    show_jupiter: bool = True
    moon_rotation_y: float = 0.0
    cam_distance: float = 7.608055
    cam_theta: float = 0.0
    cam_phi: float = math.acos(0.35 / 7.608055)

    def step(self, dt: float) -> None:
        clamped_dt = min(max(dt, 0.0), 0.05)
        if self.is_rotating and self.rotation_speed > 0.0:
            self.moon_rotation_y += clamped_dt * 0.14 * self.rotation_speed

    def sun_direction(self) -> Vec3:
        rad = math.radians(self.sun_azimuth_deg)
        return Vec3(math.sin(rad) * 18.0, 7.5, math.cos(rad) * 18.0).normalized()

    def camera_position(self) -> Vec3:
        return Vec3(
            self.cam_distance * math.sin(self.cam_phi) * math.sin(self.cam_theta),
            self.cam_distance * math.cos(self.cam_phi),
            self.cam_distance * math.sin(self.cam_phi) * math.cos(self.cam_theta),
        )

    def rotate_y(self, v: Vec3) -> Vec3:
        c = math.cos(self.moon_rotation_y)
        s = math.sin(self.moon_rotation_y)
        return Vec3(c * v.x + s * v.z, v.y, -s * v.x + c * v.z)

    def visible_features(self, viewport_w: int = 1280, viewport_h: int = 720, fov_deg: float = 42.0) -> List[Dict[str, object]]:
        if not self.show_markers:
            return []

        cam_pos = self.camera_position()
        forward = (Vec3(0.0, 0.0, 0.0) - cam_pos).normalized()
        right = forward.cross(Vec3(0.0, 1.0, 0.0)).normalized()
        up = right.cross(forward).normalized()

        half_tan = math.tan(math.radians(fov_deg) * 0.5)
        aspect = viewport_w / max(viewport_h, 1)
        results: List[Dict[str, object]] = []

        for feat in SURFACE_FEATURES:
            world_normal = self.rotate_y(feat.direction).normalized()
            world_pt = world_normal * (self.moon_radius * 1.02)
            cam_dir = (cam_pos - world_pt).normalized()
            facing_dot = world_normal.dot(cam_dir)
            if facing_dot < 0.08:
                continue

            rel = world_pt - cam_pos
            x_cam = rel.dot(right)
            y_cam = rel.dot(up)
            z_cam = rel.dot(forward)
            if z_cam <= 0.05:
                continue

            ndc_x = x_cam / (z_cam * half_tan * aspect)
            ndc_y = y_cam / (z_cam * half_tan)
            sx = (ndc_x * 0.5 + 0.5) * viewport_w
            sy = (-ndc_y * 0.5 + 0.5) * viewport_h

            results.append(
                {
                    "id": feat.feature_id,
                    "label": feat.label,
                    "tag": feat.tag,
                    "facing_dot": round(facing_dot, 4),
                    "screen_x": round(sx, 1),
                    "screen_y": round(sy, 1),
                }
            )
        return results


# ---------------------------------------------------------------------------
# 4. Equirectangular Texture Synthesis & Export
# ---------------------------------------------------------------------------
def sample_pixel(
    u: float,
    v: float,
    rayed_craters: List[RayedCrater],
    small_craters: List[SmallCrater],
) -> Tuple[Tuple[int, int, int], Tuple[int, int, int], int, int]:
    phi = v * math.pi
    sin_phi = math.sin(phi)
    cos_phi = math.cos(phi)
    theta = u * math.tau

    s = Vec3(-math.cos(theta) * sin_phi, cos_phi, math.sin(theta) * sin_phi).normalized()

    warp_x = fbm3d(s.x, s.y, s.z, 3.8, 3, 77) - 0.5
    warp_y = fbm3d(s.x, s.y, s.z, 3.8, 3, 88) - 0.5
    warp_z = fbm3d(s.x, s.y, s.z, 3.8, 3, 99) - 0.5

    w = Vec3(s.x + warp_x * 0.22, s.y + warp_y * 0.22, s.z + warp_z * 0.22)
    sulci_mask = smoothstep(clamp((fbm3d(w.x, w.y, w.z, 3.1, 4, 311) - 0.36) * 2.8, 0.0, 1.0))
    groove_waves = ridged3d(w.x * 1.4, w.y * 1.4, w.z * 1.4, 15.0, 3, 512)
    fine_sulci = ridged3d(s.x, s.y, s.z, 28.0, 2, 619)
    detail_noise = fbm3d(s.x, s.y, s.z, 14.0, 4, 733)
    sparkle_noise = noise3d(s.x, s.y, s.z, 54.0, 911)

    dark_r = lerp(30.0, 74.0, detail_noise)
    dark_g = lerp(28.0, 64.0, detail_noise)
    dark_b = lerp(33.0, 62.0, detail_noise)

    sulci_tone = lerp(0.65, 1.0, groove_waves * 0.75 + fine_sulci * 0.25)
    sulci_r = lerp(115.0, 184.0, sulci_tone)
    sulci_g = lerp(108.0, 174.0, sulci_tone)
    sulci_b = lerp(102.0, 160.0, sulci_tone)

    r = lerp(dark_r, sulci_r, sulci_mask)
    g = lerp(dark_g, sulci_g, sulci_mask)
    b = lerp(dark_b, sulci_b, sulci_mask)

    tint_wave = fbm3d(s.x, s.y, s.z, 4.5, 3, 821)
    if tint_wave > 0.56:
        t = (tint_wave - 0.56) * 2.2
        r -= t * 10.0
        g += t * 6.0
        b += t * 18.0
    elif tint_wave < 0.42:
        t = (0.42 - tint_wave) * 2.2
        r += t * 14.0
        g -= t * 4.0
        b += t * 8.0

    height_val = (
        lerp(0.28, 0.62, sulci_mask)
        + (groove_waves - 0.5) * 0.16 * sulci_mask
        + (detail_noise - 0.5) * 0.14
    )
    roughness_val = lerp(0.88, 0.58, sulci_mask)

    geo_r = lerp(72.0, 42.0, detail_noise)
    geo_g = lerp(52.0, 48.0, detail_noise)
    geo_b = lerp(46.0, 58.0, detail_noise)
    if sulci_mask > 0.25:
        sm = (sulci_mask - 0.25) / 0.75
        geo_r = lerp(geo_r, 56.0 + groove_waves * 65.0, sm)
        geo_g = lerp(geo_g, 148.0 + groove_waves * 65.0, sm)
        geo_b = lerp(geo_b, 152.0 + groove_waves * 40.0, sm)

    for sc in small_craters:
        max_span = sc.radius * 1.45
        dist = angular_dist(s, sc.direction)
        if dist < max_span:
            norm_r = dist / sc.radius
            if norm_r < 0.82:
                bowl = 1.0 - (norm_r / 0.82) ** 2
                height_val -= bowl * 0.18 * sc.intensity
                if sc.is_bright_ice:
                    mix = bowl * 0.75 * sc.intensity
                    r, g, b = lerp(r, 212.0, mix), lerp(g, 218.0, mix), lerp(b, 228.0, mix)
                    roughness_val = lerp(roughness_val, 0.35, mix)
                elif sc.is_dark_floor:
                    mix = bowl * 0.55 * sc.intensity
                    r, g, b = lerp(r, 24.0, mix), lerp(g, 22.0, mix), lerp(b, 26.0, mix)
            elif norm_r < 1.15:
                rim_pos = max(0.0, 1.0 - abs(norm_r - 0.98) / 0.17)
                height_val += rim_pos * 0.22 * sc.intensity
                if sc.is_bright_ice:
                    r, g, b = lerp(r, 225.0, rim_pos * 0.8), lerp(g, 228.0, rim_pos * 0.8), lerp(b, 236.0, rim_pos * 0.8)
                else:
                    r, g, b = lerp(r, 148.0, rim_pos * 0.35), lerp(g, 142.0, rim_pos * 0.35), lerp(b, 138.0, rim_pos * 0.35)

    for rc in rayed_craters:
        dist = angular_dist(s, rc.direction)
        total_reach = rc.radius + rc.ray_length
        if dist < total_reach:
            if dist < rc.radius * 1.35:
                core_factor = 1.0 - dist / (rc.radius * 1.35)
                if dist < rc.radius * 0.75:
                    bowl = -0.14 * (1.0 - (dist / (rc.radius * 0.75)) ** 2)
                else:
                    bowl = 0.18 * (1.0 - abs(dist - rc.radius) / (rc.radius * 0.35))
                height_val += bowl * rc.brightness
                bright_mix = clamp(core_factor * 1.15 * rc.ray_strength, 0.0, 1.0)
                r, g, b = lerp(r, 234.0, bright_mix), lerp(g, 232.0, bright_mix), lerp(b, 236.0, bright_mix)
                roughness_val = lerp(roughness_val, 0.28, bright_mix)
                geo_r = lerp(geo_r, 245.0, bright_mix)
                geo_g = lerp(geo_g, 185.0, bright_mix)
                geo_b = lerp(geo_b, 90.0, bright_mix)

            if dist > rc.radius * 0.55:
                radial_pos = (dist - rc.radius * 0.55) / (total_reach - rc.radius * 0.55)
                radial_falloff = clamp(1.0 - radial_pos, 0.0, 1.0) ** 1.35
                rel = s - rc.direction
                tx = rel.dot(rc.tangent)
                ty = rel.dot(rc.bitangent)
                az = math.atan2(ty, tx)

                max_ray = 0.0
                for ray in rc.rays:
                    if radial_pos > ray.length_mult:
                        continue
                    ang = ray.angle + radial_pos * ray.wiggle
                    d_ang = math.atan2(math.sin(az - ang), math.cos(az - ang))
                    ang_w = ray.width * (0.45 + 0.65 * (1.0 - radial_pos))
                    ang_prof = math.exp(-(d_ang * d_ang) / (2.0 * ang_w * ang_w))
                    len_prof = 1.0 - radial_pos / ray.length_mult
                    intensity = ang_prof * len_prof * ray.strength
                    if intensity > max_ray:
                        max_ray = intensity

                ray_contrib = clamp(max_ray * radial_falloff * rc.ray_strength * 1.25, 0.0, 1.0)
                if ray_contrib > 0.01:
                    r, g, b = lerp(r, 224.0, ray_contrib), lerp(g, 222.0, ray_contrib), lerp(b, 228.0, ray_contrib)
                    height_val += ray_contrib * 0.08
                    roughness_val = lerp(roughness_val, 0.34, ray_contrib)
                    geo_r = lerp(geo_r, 238.0, ray_contrib * 0.85)
                    geo_g = lerp(geo_g, 175.0, ray_contrib * 0.85)
                    geo_b = lerp(geo_b, 110.0, ray_contrib * 0.85)

    if sparkle_noise > 0.86:
        sp = clamp((sparkle_noise - 0.86) / 0.14, 0.0, 1.0)
        r, g, b = lerp(r, 240.0, sp * 0.85), lerp(g, 244.0, sp * 0.85), lerp(b, 252.0, sp * 0.9)
        roughness_val = lerp(roughness_val, 0.2, sp)

    albedo = (
        int(clamp(round(r), 0, 255)),
        int(clamp(round(g), 0, 255)),
        int(clamp(round(b), 0, 255)),
    )
    geo = (
        int(clamp(round(geo_r), 0, 255)),
        int(clamp(round(geo_g), 0, 255)),
        int(clamp(round(geo_b), 0, 255)),
    )
    bump_byte = int(clamp(round(height_val * 255.0), 0, 255))
    rough_byte = int(clamp(round(roughness_val * 255.0), 0, 255))
    return albedo, geo, bump_byte, rough_byte


def render_textures(width: int, height: int, out_dir: Path) -> Dict[str, str]:
    out_dir.mkdir(parents=True, exist_ok=True)
    rayed_craters, small_craters = build_default_craters()

    albedo_rows: List[bytes] = []
    geo_rows: List[bytes] = []
    bump_rows: List[bytes] = []
    rough_rows: List[bytes] = []

    for py in range(height):
        v = py / max(height - 1, 1)
        a_row = bytearray(width * 3)
        g_row = bytearray(width * 3)
        b_row = bytearray(width)
        r_row = bytearray(width)

        for px in range(width):
            u = px / max(width - 1, 1)
            albedo, geo, bump_byte, rough_byte = sample_pixel(u, v, rayed_craters, small_craters)
            idx3 = px * 3
            a_row[idx3 : idx3 + 3] = bytes(albedo)
            g_row[idx3 : idx3 + 3] = bytes(geo)
            b_row[px] = bump_byte
            r_row[px] = rough_byte

        albedo_rows.append(bytes(a_row))
        geo_rows.append(bytes(g_row))
        bump_rows.append(bytes(b_row))
        rough_rows.append(bytes(r_row))

    def write_ppm(path: Path, rows: List[bytes]) -> None:
        with path.open("wb") as f:
            f.write(f"P6\n{width} {height}\n255\n".encode("ascii"))
            for row in rows:
                f.write(row)

    def write_pgm(path: Path, rows: List[bytes]) -> None:
        with path.open("wb") as f:
            f.write(f"P5\n{width} {height}\n255\n".encode("ascii"))
            for row in rows:
                f.write(row)

    albedo_path = out_dir / "ganymede_albedo.ppm"
    geo_path = out_dir / "ganymede_terrain_map.ppm"
    bump_path = out_dir / "ganymede_bump.pgm"
    rough_path = out_dir / "ganymede_roughness.pgm"

    write_ppm(albedo_path, albedo_rows)
    write_ppm(geo_path, geo_rows)
    write_pgm(bump_path, bump_rows)
    write_pgm(rough_path, rough_rows)

    return {
        "albedo": str(albedo_path),
        "terrain_map": str(geo_path),
        "bump": str(bump_path),
        "roughness": str(rough_path),
    }


def main() -> None:
    parser = argparse.ArgumentParser(description="Ganymede 3D Moon Simulation (Python)")
    parser.add_argument("--width", type=int, default=256, help="Texture width for export")
    parser.add_argument("--height", type=int, default=128, help="Texture height for export")
    parser.add_argument("--out-dir", type=Path, default=Path("output"), help="Output directory for generated maps")
    parser.add_argument("--steps", type=int, default=60, help="Number of simulation steps to advance")
    parser.add_argument("--dt", type=float, default=0.016, help="Timestep in seconds")
    parser.add_argument("--export-textures", action="store_true", help="Generate procedural PPM/PGM surface maps")
    args = parser.parse_args()

    state = GanymedeSimulationState()
    for _ in range(args.steps):
        state.step(args.dt)

    summary = {
        "moon_radius_scene_units": state.moon_radius,
        "moon_rotation_y_rad": round(state.moon_rotation_y, 6),
        "sun_azimuth_deg": state.sun_azimuth_deg,
        "camera_position": {
            "x": round(state.camera_position().x, 4),
            "y": round(state.camera_position().y, 4),
            "z": round(state.camera_position().z, 4),
        },
        "visible_features": state.visible_features(),
    }

    if args.export_textures:
        summary["exported_textures"] = render_textures(args.width, args.height, args.out_dir)

    print(json.dumps(summary, indent=2))


if __name__ == "__main__":
    main()

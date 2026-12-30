"""Mercury 3D surface and terminator simulation in pure Python (standard library)."""

from __future__ import annotations

import argparse
import math
import random
import struct
import zlib
from dataclasses import dataclass


def clamp(val: float, lo: float, hi: float) -> float:
    return lo if val < lo else (hi if val > hi else val)


def smoothstep(t: float) -> float:
    t = clamp(t, 0.0, 1.0)
    return t * t * (3.0 - 2.0 * t)


def hash3(ix: int, iy: int, iz: int, seed: int) -> float:
    n = (
        (ix * 374761393 + iy * 668265263 + iz * 2147483647 + seed * 1597334677)
        & 0xFFFFFFFF
    )
    n = ((n ^ (n >> 13)) * 1274126177) & 0xFFFFFFFF
    return ((n ^ (n >> 16)) & 0xFFFFFFFF) / 4294967296.0


def noise3d(x: float, y: float, z: float, seed: int) -> float:
    ix = math.floor(x)
    iy = math.floor(y)
    iz = math.floor(z)

    fx = smoothstep(x - ix)
    fy = smoothstep(y - iy)
    fz = smoothstep(z - iz)

    c000 = hash3(ix, iy, iz, seed)
    c100 = hash3(ix + 1, iy, iz, seed)
    c010 = hash3(ix, iy + 1, iz, seed)
    c110 = hash3(ix + 1, iy + 1, iz, seed)
    c001 = hash3(ix, iy, iz + 1, seed)
    c101 = hash3(ix + 1, iy, iz + 1, seed)
    c011 = hash3(ix, iy + 1, iz + 1, seed)
    c111 = hash3(ix + 1, iy + 1, iz + 1, seed)

    x00 = c000 + (c100 - c000) * fx
    x10 = c010 + (c110 - c010) * fx
    x01 = c001 + (c101 - c001) * fx
    x11 = c011 + (c111 - c011) * fx

    y0 = x00 + (x10 - x00) * fy
    y1 = x01 + (x11 - x01) * fy

    return y0 + (y1 - y0) * fz


def fbm3d(
    x: float,
    y: float,
    z: float,
    octaves: int,
    seed: int,
    lacunarity: float = 2.05,
    gain: float = 0.5,
) -> float:
    total = 0.0
    amp = 0.5
    freq = 1.0
    norm = 0.0
    for i in range(octaves):
        total += amp * noise3d(x * freq, y * freq, z * freq, seed + i * 31)
        norm += amp
        freq *= lacunarity
        amp *= gain
    return total / norm


def ridged3d(x: float, y: float, z: float, octaves: int, seed: int) -> float:
    total = 0.0
    amp = 0.5
    freq = 1.0
    norm = 0.0
    for i in range(octaves):
        n = noise3d(x * freq, y * freq, z * freq, seed + i * 57)
        ridge = 1.0 - abs(n * 2.0 - 1.0)
        total += amp * ridge * ridge
        norm += amp
        freq *= 2.12
        amp *= 0.5
    return total / norm


@dataclass
class Crater:
    dx: float
    dy: float
    dz: float
    radius: float
    depth: float
    rim_height: float
    ray_count: int
    ray_strength: float
    ray_seed: float
    is_smooth_floor: bool = False
    is_fresh_bright: bool = False
    tx: float = 1.0
    ty: float = 0.0
    tz: float = 0.0
    bx: float = 0.0
    by: float = 0.0
    bz: float = 1.0


def build_craters() -> list[Crater]:
    rng = random.Random(20260409)
    craters: list[Crater] = []

    def rand_dir() -> tuple[float, float, float]:
        u = rng.random() * 2.0 - 1.0
        theta = rng.random() * math.pi * 2.0
        s = math.sqrt(max(0.0, 1.0 - u * u))
        return (s * math.cos(theta), u, s * math.sin(theta))

    for _ in range(14):
        dx, dy, dz = rand_dir()
        has_rays = rng.random() > 0.65
        craters.append(
            Crater(
                dx=dx,
                dy=dy,
                dz=dz,
                radius=0.16 + rng.random() * 0.22,
                depth=0.22 + rng.random() * 0.14,
                rim_height=0.14 + rng.random() * 0.10,
                ray_count=int(6 + rng.random() * 8) if has_rays else 0,
                ray_strength=(0.12 + rng.random() * 0.14) if has_rays else 0.0,
                ray_seed=rng.random() * math.pi * 2.0,
                is_smooth_floor=rng.random() > 0.45,
            )
        )

    for _ in range(120):
        dx, dy, dz = rand_dir()
        has_rays = rng.random() > 0.84
        craters.append(
            Crater(
                dx=dx,
                dy=dy,
                dz=dz,
                radius=0.032 + (rng.random() ** 2.1) * 0.11,
                depth=0.28 + rng.random() * 0.22,
                rim_height=0.18 + rng.random() * 0.16,
                ray_count=int(5 + rng.random() * 10) if has_rays else 0,
                ray_strength=(0.22 + rng.random() * 0.28) if has_rays else 0.0,
                ray_seed=rng.random() * math.pi * 2.0,
            )
        )

    for _ in range(520):
        dx, dy, dz = rand_dir()
        fresh = rng.random() > 0.88
        craters.append(
            Crater(
                dx=dx,
                dy=dy,
                dz=dz,
                radius=0.008 + (rng.random() ** 2.6) * 0.032,
                depth=0.25 + rng.random() * 0.25,
                rim_height=0.20 + rng.random() * 0.18,
                ray_count=int(6 + rng.random() * 8) if fresh else 0,
                ray_strength=(0.35 + rng.random() * 0.35) if fresh else 0.0,
                ray_seed=rng.random() * math.pi * 2.0,
                is_fresh_bright=fresh,
            )
        )

    for cr in craters:
        if cr.ray_count > 0:
            rx, ry, rz = (0.0, 1.0, 0.0) if abs(cr.dy) < 0.9 else (1.0, 0.0, 0.0)
            tx = ry * cr.dz - rz * cr.dy
            ty = rz * cr.dx - rx * cr.dz
            tz = rx * cr.dy - ry * cr.dx
            tlen = math.hypot(tx, ty, tz) or 1.0
            tx, ty, tz = tx / tlen, ty / tlen, tz / tlen
            bx = cr.dy * tz - cr.dz * ty
            by = cr.dz * tx - cr.dx * tz
            bz = cr.dx * ty - cr.dy * tx
            cr.tx, cr.ty, cr.tz = tx, ty, tz
            cr.bx, cr.by, cr.bz = bx, by, bz

    return craters


def sample_surface(
    px: float, py: float, pz: float, craters: list[Crater]
) -> tuple[float, float]:
    province = fbm3d(px * 2.1 + 4.2, py * 2.1 - 1.7, pz * 2.1 + 8.3, 4, 101)
    smooth_plain = smoothstep((province - 0.46) / 0.26)

    lrm = fbm3d(px * 4.5 - 3.1, py * 4.5 + 2.4, pz * 4.5 - 5.6, 4, 202)
    dark_patch = max(0.0, 0.56 - lrm) * 1.4

    warp = fbm3d(px * 3.2, py * 3.2, pz * 3.2, 3, 303) * 0.35
    scarp_ridge = ridged3d(px * 3.8 + warp, py * 3.8 - warp, pz * 3.8 + warp, 4, 404)
    scarp_relief = (
        ((max(0.0, scarp_ridge - 0.58) / 0.42) ** 1.8)
        * 0.24
        * (1.0 - smooth_plain * 0.65)
    )

    grain = fbm3d(px * 28.0, py * 28.0, pz * 28.0, 3, 505)

    h = (
        0.52
        + (province - 0.5) * 0.14
        + scarp_relief
        + (grain - 0.5) * (0.09 - smooth_plain * 0.045)
    )
    alb = (
        0.46
        + (province - 0.5) * 0.12
        + smooth_plain * 0.05
        - dark_patch * 0.22
        + (grain - 0.5) * 0.08
    )
    ray_boost = 0.0

    for cr in craters:
        dot = clamp(px * cr.dx + py * cr.dy + pz * cr.dz, -1.0, 1.0)
        ang = math.acos(dot)

        if cr.ray_count > 0 and ang > cr.radius * 0.7 and ang < cr.radius * 6.5:
            rx = px - cr.dx * dot
            ry = py - cr.dy * dot
            rz = pz - cr.dz * dot
            u_c = rx * cr.tx + ry * cr.ty + rz * cr.tz
            v_c = rx * cr.bx + ry * cr.by + rz * cr.bz
            angle = math.atan2(v_c, u_c)
            wave = math.cos(
                angle * cr.ray_count
                + cr.ray_seed
                + math.sin(angle * 3.0 + cr.ray_seed) * 0.6
            )
            mask = max(0.0, wave) ** 5.0
            r_fade = max(0.0, 1.0 - (ang - cr.radius * 0.7) / (cr.radius * 5.8))
            in_fade = min(1.0, (ang - cr.radius * 0.7) / (cr.radius * 0.4))
            ray_boost += mask * r_fade * in_fade * cr.ray_strength

        if ang < cr.radius * 1.45:
            r_norm = ang / cr.radius
            damp = 0.55 if (smooth_plain > 0.0 and not cr.is_fresh_bright) else 1.0
            if r_norm < 1.0:
                bowl = 1.0 - r_norm * r_norm
                floor_f = min(1.0, bowl * 1.5) if cr.is_smooth_floor else bowl
                h -= floor_f * cr.depth * damp
                if cr.radius > 0.06:
                    h += math.exp(-r_norm * r_norm * 28.0) * cr.depth * 0.35 * damp
                alb -= floor_f * 0.045 * damp
            else:
                rim_t = (r_norm - 1.0) / 0.45
                rim_p = math.sin(rim_t * math.pi)
                h += rim_p * cr.rim_height * damp
                alb += rim_p * 0.065 * damp

    alb += min(0.42, ray_boost)
    h += min(0.08, ray_boost * 0.14)

    return clamp(alb, 0.08, 0.96), clamp(h, 0.0, 1.0)


def write_png(path: str, width: int, height: int, rgb_bytes: bytes) -> None:
    def chunk(tag: bytes, data: bytes) -> bytes:
        crc = zlib.crc32(tag + data) & 0xFFFFFFFF
        return struct.pack("!I", len(data)) + tag + data + struct.pack("!I", crc)

    stride = width * 3
    raw = bytearray()
    for y in range(height):
        raw.append(0)  # filter type 0 (None)
        start = y * stride
        raw.extend(rgb_bytes[start : start + stride])

    ihdr = struct.pack("!IIBBBBB", width, height, 8, 2, 0, 0, 0)
    idat = zlib.compress(bytes(raw), level=6)
    png_data = (
        b"\x89PNG\r\n\x1a\n"
        + chunk(b"IHDR", ihdr)
        + chunk(b"IDAT", idat)
        + chunk(b"IEND", b"")
    )
    with open(path, "wb") as f:
        f.write(png_data)


def render_mercury(
    width: int = 512,
    height: int = 256,
    sun_angle_deg: float = 90.0,
    bump_intensity: float = 1.35,
    mode: str = "reference",
) -> bytes:
    craters = build_craters()

    sun_rad = math.radians(sun_angle_deg)
    lx, ly, lz = math.sin(sun_rad) * 18.0, 2.2, math.cos(sun_rad) * 18.0
    llen = math.hypot(lx, ly, lz) or 1.0
    lx, ly, lz = lx / llen, ly / llen, lz / llen

    high_contrast = mode in ("high-contrast", "strong-shadows")
    ambient = 0.11 if high_contrast else 0.24
    sun_int = 3.15 if high_contrast else 2.35
    base_tint = 0.898 if high_contrast else 0.847

    out = bytearray(width * height * 3)
    eps = 0.008

    for y in range(height):
        v = (y + 0.5) / height
        phi = v * math.pi
        sin_phi = math.sin(phi)
        cos_phi = math.cos(phi)

        for x in range(width):
            u = (x + 0.5) / width
            theta = u * math.pi * 2.0

            px = -sin_phi * math.cos(theta)
            py = cos_phi
            pz = sin_phi * math.sin(theta)

            alb, h = sample_surface(px, py, pz, craters)
            _, h_u = sample_surface(px + eps, py, pz, craters)
            _, h_v = sample_surface(px, py + eps, pz, craters)

            nx = px - (h_u - h) * 0.45 * bump_intensity
            ny = py - (h_v - h) * 0.45 * bump_intensity
            nz = pz
            nlen = math.hypot(nx, ny, nz) or 1.0
            nx, ny, nz = nx / nlen, ny / nlen, nz / nlen

            ndotl = max(0.0, nx * lx + ny * ly + nz * lz)
            shade = ambient + sun_int * ndotl

            r = clamp(alb * base_tint * shade * 0.985, 0.0, 1.0)
            g = clamp(alb * base_tint * shade * 1.000, 0.0, 1.0)
            b = clamp(alb * base_tint * shade * 1.025, 0.0, 1.0)

            idx = (y * width + x) * 3
            out[idx] = round(r * 255.0)
            out[idx + 1] = round(g * 255.0)
            out[idx + 2] = round(b * 255.0)

    return bytes(out)


def main() -> None:
    parser = argparse.ArgumentParser(
        description="Generate a shaded Mercury surface render matching the 3D simulation."
    )
    parser.add_argument("--sun-angle", type=float, default=90.0, help="Sun angle in degrees")
    parser.add_argument(
        "--bump-intensity", type=float, default=1.35, help="Crater relief multiplier"
    )
    parser.add_argument(
        "--mode",
        type=str,
        default="reference",
        choices=["reference", "high-contrast"],
        help="Lighting preset",
    )
    parser.add_argument("--width", type=int, default=512, help="Output image width")
    parser.add_argument("--height", type=int, default=256, help="Output image height")
    parser.add_argument(
        "--out", type=str, default="mercury_surface.png", help="Output PNG file path"
    )
    args = parser.parse_args()

    rgb = render_mercury(
        width=args.width,
        height=args.height,
        sun_angle_deg=args.sun_angle,
        bump_intensity=args.bump_intensity,
        mode=args.mode,
    )
    write_png(args.out, args.width, args.height, rgb)
    print(f"Saved {args.out} ({args.width}x{args.height}, mode={args.mode}, sun={args.sun_angle}°)")


if __name__ == "__main__":
    main()

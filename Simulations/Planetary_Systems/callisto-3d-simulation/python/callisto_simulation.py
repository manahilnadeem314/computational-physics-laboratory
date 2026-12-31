"""
Callisto Planetary Simulation (Python Edition)
Mirrors the procedural spherical noise, geological landmarks, crater/basin synthesis,
and orbital/solar illumination parameters from the Callisto 3D simulation.
"""

from dataclasses import dataclass
import math
from typing import List, Tuple


@dataclass(frozen=True)
class CallistoFeature:
    feature_id: str
    name: str
    feature_type: str
    lat_deg: float
    lon_deg: float
    description: str


CALLISTO_FEATURES: List[CallistoFeature] = [
    CallistoFeature(
        "valhalla",
        "Valhalla",
        "Basin",
        15.0,
        -56.0,
        "Large multi-ring impact basin with concentric rings.",
    ),
    CallistoFeature(
        "asgard",
        "Asgard",
        "Basin",
        32.0,
        -140.0,
        "Multi-ring basin with a bright central crater.",
    ),
    CallistoFeature(
        "burr",
        "Burr Crater",
        "Crater",
        -42.0,
        12.0,
        "Bright crater with radiating icy ejecta.",
    ),
    CallistoFeature(
        "lofn",
        "Lofn Crater",
        "Crater",
        -56.5,
        -22.0,
        "Shallow impact crater with a bright icy floor.",
    ),
    CallistoFeature(
        "gipul",
        "Gipul Catena",
        "Crater Chain",
        68.0,
        -54.0,
        "Linear chain of impact craters.",
    ),
]


class Mulberry32:
    """Deterministic 32-bit PRNG matching the web simulation's Mulberry32 generator."""

    def __init__(self, seed: int) -> None:
        self.state = seed & 0xFFFFFFFF

    def next(self) -> float:
        self.state = (self.state + 0x6D2B79F5) & 0xFFFFFFFF
        t = self.state
        t = ((t ^ (t >> 15)) * (1 | t)) & 0xFFFFFFFF
        t = (t + (((t ^ (t >> 7)) * (61 | t)) & 0xFFFFFFFF)) & 0xFFFFFFFF
        return ((t ^ (t >> 14)) & 0xFFFFFFFF) / 4294967296.0


class SphericalNoise:
    """3D value noise and fractional Brownian motion (fBm) on a unit sphere."""

    def __init__(self, seed: int = 1337) -> None:
        rng = Mulberry32(seed)
        p = list(range(256))
        for i in range(255, 0, -1):
            j = int(rng.next() * (i + 1))
            p[i], p[j] = p[j], p[i]
        self.perm = p * 2

    @staticmethod
    def _fade(t: float) -> float:
        return t * t * t * (t * (t * 6.0 - 15.0) + 10.0)

    @staticmethod
    def _lerp(a: float, b: float, t: float) -> float:
        return a + t * (b - a)

    def _hash(self, x: int, y: int, z: int) -> float:
        idx1 = self.perm[(x & 255) + (y & 255)]
        idx2 = self.perm[(idx1 + (z & 255)) & 511]
        return self.perm[idx2] / 255.0

    def noise3d(self, x: float, y: float, z: float) -> float:
        xi = math.floor(x)
        yi = math.floor(y)
        zi = math.floor(z)

        xf = x - xi
        yf = y - yi
        zf = z - zi

        u = self._fade(xf)
        v = self._fade(yf)
        w = self._fade(zf)

        c000 = self._hash(xi, yi, zi)
        c100 = self._hash(xi + 1, yi, zi)
        c010 = self._hash(xi, yi + 1, zi)
        c110 = self._hash(xi + 1, yi + 1, zi)
        c001 = self._hash(xi, yi, zi + 1)
        c101 = self._hash(xi + 1, yi, zi + 1)
        c011 = self._hash(xi, yi + 1, zi + 1)
        c111 = self._hash(xi + 1, yi + 1, zi + 1)

        x00 = self._lerp(c000, c100, u)
        x10 = self._lerp(c010, c110, u)
        x01 = self._lerp(c001, c101, u)
        x11 = self._lerp(c011, c111, u)

        y0 = self._lerp(x00, x10, v)
        y1 = self._lerp(x01, x11, v)

        return self._lerp(y0, y1, w)

    def fbm(self, x: float, y: float, z: float, octaves: int = 5) -> float:
        value = 0.0
        amp = 0.5
        freq = 1.0
        for _ in range(octaves):
            value += amp * self.noise3d(x * freq, y * freq, z * freq)
            freq *= 2.05
            amp *= 0.5
        return value


def lat_lon_to_unit_vec3(lat_deg: float, lon_deg: float) -> Tuple[float, float, float]:
    """Convert latitude/longitude in degrees to a 3D unit vector."""
    lat_rad = math.radians(lat_deg)
    lon_rad = math.radians(lon_deg)
    cos_lat = math.cos(lat_rad)
    x = cos_lat * math.cos(lon_rad)
    y = math.sin(lat_rad)
    z = cos_lat * math.sin(lon_rad)
    return (x, y, z)


def angular_distance_deg(lat1: float, lon1: float, lat2: float, lon2: float) -> float:
    """Great-circle angular distance in degrees between two points on Callisto."""
    v1 = lat_lon_to_unit_vec3(lat1, lon1)
    v2 = lat_lon_to_unit_vec3(lat2, lon2)
    dot = max(-1.0, min(1.0, v1[0] * v2[0] + v1[1] * v2[1] + v1[2] * v2[2]))
    return math.degrees(math.acos(dot))


def sample_surface_albedo(
    lat_deg: float,
    lon_deg: float,
    noise_macro: SphericalNoise,
    noise_meso: SphericalNoise,
    noise_micro: SphericalNoise,
) -> Tuple[int, int, int]:
    """Sample RGB regolith albedo at a given latitude and longitude."""
    theta = math.radians(90.0 - lat_deg)
    phi = math.radians(lon_deg + 180.0)
    sin_t = math.sin(theta)
    cos_t = math.cos(theta)

    sx = sin_t * math.cos(phi)
    sy = cos_t
    sz = sin_t * math.sin(phi)

    n_macro = noise_macro.fbm(sx * 2.4, sy * 2.4, sz * 2.4, 5)
    n_meso = noise_meso.fbm(sx * 6.5 + 3.1, sy * 6.5 - 1.4, sz * 6.5 + 2.2, 4)
    n_micro = noise_micro.fbm(sx * 24.0, sy * 24.0, sz * 24.0, 3)

    warm_mask = max(0.0, min(1.0, (n_macro - 0.32) * 2.4 + (0.25 - sx * 0.25)))
    olive_mask = max(0.0, min(1.0, (n_meso - 0.38) * 2.2 + (sy * 0.22)))
    dark_slate_mask = max(0.0, min(1.0, (0.55 - n_macro) * 1.9 + (-sy * 0.25)))

    r = 64.0 + n_micro * 26.0 + warm_mask * 44.0 + olive_mask * 28.0 - dark_slate_mask * 24.0
    g = 58.0 + n_micro * 24.0 + warm_mask * 21.0 + olive_mask * 32.0 - dark_slate_mask * 18.0
    b = 55.0 + n_micro * 22.0 + warm_mask * 14.0 + olive_mask * 18.0 - dark_slate_mask * 10.0

    grain = (noise_micro.noise3d(sx * 68.0, sy * 68.0, sz * 68.0) - 0.5) * 18.0
    return (
        max(16, min(245, int(round(r + grain)))),
        max(16, min(245, int(round(g + grain)))),
        max(18, min(245, int(round(b + grain)))),
    )


def simulate_rotation_step(
    rotation_rad: float,
    dt_seconds: float,
    rotation_speed_multiplier: float = 0.35,
) -> float:
    """Advance Callisto's spin angle in radians."""
    return rotation_rad + dt_seconds * 0.12 * rotation_speed_multiplier


def run_simulation(steps: int = 5, dt: float = 0.5, sun_angle_deg: float = 18.0, rotation_speed: float = 0.35) -> None:
    n_macro = SphericalNoise(4021)
    n_meso = SphericalNoise(8819)
    n_micro = SphericalNoise(1923)

    print("Callisto Planetary Simulation (Python)")
    print(f"Sun Angle: {sun_angle_deg:.1f} deg | Rotation Speed: {rotation_speed:.2f}x")
    print("-" * 64)

    for feat in CALLISTO_FEATURES:
        rgb = sample_surface_albedo(feat.lat_deg, feat.lon_deg, n_macro, n_meso, n_micro)
        dist_from_burr = angular_distance_deg(feat.lat_deg, feat.lon_deg, -42.0, 12.0)
        print(
            f"{feat.name:14s} [{feat.feature_type:12s}] "
            f"({feat.lat_deg:+6.1f}°, {feat.lon_deg:+7.1f}°) "
            f"RGB={rgb} | Dist to Burr={dist_from_burr:5.1f}°"
        )

    print("-" * 64)
    rot = 0.0
    for step in range(1, steps + 1):
        rot = simulate_rotation_step(rot, dt, rotation_speed)
        print(f"Step {step}: Spin = {rot:.4f} rad ({math.degrees(rot) % 360.0:6.2f}°)")


if __name__ == "__main__":
    run_simulation()

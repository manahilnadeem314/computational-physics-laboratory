"""Standalone Python 3D Barred Spiral Milky Way Galaxy Simulation."""

from __future__ import annotations

import math
import random
from dataclasses import dataclass
from typing import Dict, List, Tuple


@dataclass
class GalaxyConfig:
    radius: float = 360.0
    arms: int = 4
    arm_twist: float = 4.1
    bar_length: float = 105.0
    bar_width: float = 34.0
    star_count: int = 3800
    solar_radius: float = 238.0
    solar_arm_index: int = 1
    solar_angle_offset: float = 1.12
    solar_height_offset: float = 2.2
    solar_angular_factor: float = 0.42


@dataclass
class Star:
    x: float
    y: float
    z: float
    size: float
    alpha: float
    category: str


class MilkyWaySimulation:
    def __init__(self, config: GalaxyConfig | None = None, seed: int = 42) -> None:
        self.config = config or GalaxyConfig()
        self.rng = random.Random(seed)
        self.sim_time = 0.0
        self.galactic_phase = 0.0
        self.stars: List[Star] = []
        self._generate_stars()

    def get_spiral_angle(self, radius_norm: float, arm_index: int, spur_offset: float = 0.0) -> float:
        base_arm_angle = (arm_index / self.config.arms) * math.tau
        twist = (max(0.0, radius_norm) ** 0.72) * self.config.arm_twist
        return base_arm_angle + twist + spur_offset

    def _generate_stars(self) -> None:
        cfg = self.config
        self.stars.clear()

        for i in range(cfg.star_count):
            roll = self.rng.random()
            if roll < 0.22:
                t = self.rng.gauss(0.0, 0.45)
                w = self.rng.gauss(0.0, 0.35)
                bar_angle = 0.52
                bx = t * cfg.bar_length
                bz = w * cfg.bar_width
                x = bx * math.cos(bar_angle) - bz * math.sin(bar_angle)
                z = bx * math.sin(bar_angle) + bz * math.cos(bar_angle)
                y = self.rng.gauss(0.0, 11.0 * math.exp(-abs(t) * 0.8))
                self.stars.append(
                    Star(
                        x=x,
                        y=y,
                        z=z,
                        size=self.rng.uniform(1.0, 2.5),
                        alpha=self.rng.uniform(0.55, 0.98),
                        category="core_bar",
                    )
                )
            else:
                r_norm = self.rng.random() ** 0.78
                r = 24.0 + r_norm * (cfg.radius - 24.0)
                arm_idx = i % cfg.arms
                spread = 0.14 + r_norm * 0.22
                angle_offset = self.rng.gauss(0.0, spread)
                theta = self.get_spiral_angle(r_norm, arm_idx, angle_offset)

                x = math.cos(theta) * r
                z = math.sin(theta) * r
                y = self.rng.gauss(0.0, 4.5 + r_norm * 9.5)

                if r_norm < 0.34:
                    category = "core_bar"
                elif abs(angle_offset) < 0.16 and self.rng.random() < 0.65:
                    category = "young_star"
                elif self.rng.random() < 0.18:
                    category = "hii_nebula"
                else:
                    category = "halo_star"

                self.stars.append(
                    Star(
                        x=x,
                        y=y,
                        z=z,
                        size=self.rng.uniform(0.8, 2.4),
                        alpha=self.rng.uniform(0.38, 0.96),
                        category=category,
                    )
                )

    def step(self, dt: float, rotation_speed: float = 0.65) -> None:
        self.sim_time += dt * rotation_speed
        self.galactic_phase += dt * 0.14 * rotation_speed

    def get_solar_system_position(self) -> Tuple[float, float, float]:
        cfg = self.config
        r_norm = cfg.solar_radius / cfg.radius
        base_theta = self.get_spiral_angle(r_norm, cfg.solar_arm_index, cfg.solar_angle_offset)
        theta = base_theta + self.galactic_phase * cfg.solar_angular_factor
        return (
            math.cos(theta) * cfg.solar_radius,
            cfg.solar_height_offset,
            math.sin(theta) * cfg.solar_radius,
        )

    def project_point(
        self,
        x: float,
        y: float,
        z: float,
        galaxy_angle: float,
        yaw: float = 0.25,
        pitch: float = 0.96,
        zoom: float = 1.0,
        width: int = 120,
        height: int = 40,
    ) -> Tuple[float, float, float, float]:
        cos_g, sin_g = math.cos(galaxy_angle), math.sin(galaxy_angle)
        gx = x * cos_g - z * sin_g
        gz = x * sin_g + z * cos_g
        gy = y

        cos_y, sin_y = math.cos(yaw), math.sin(yaw)
        yx = gx * cos_y - gz * sin_y
        yz = gx * sin_y + gz * cos_y

        cos_p, sin_p = math.cos(pitch), math.sin(pitch)
        py = gy * cos_p - yz * sin_p
        pz = gy * sin_p + yz * cos_p

        camera_distance = 760.0
        clamped_depth = max(140.0, camera_distance + pz)
        perspective_scale = (camera_distance / clamped_depth) * zoom

        min_dim = min(width, height)
        responsive_factor = max(0.55, min_dim / 78.0)
        final_scale = perspective_scale * responsive_factor

        sx = (width * 0.5) + yx * final_scale * 1.6
        sy = (height * 0.52) + py * final_scale * 0.85
        return sx, sy, final_scale, pz

    def render_ascii(self, cols: int = 96, rows: int = 34, yaw: float = 0.25, pitch: float = 0.96, zoom: float = 1.0) -> str:
        grid = [[" " for _ in range(cols)] for _ in range(rows)]
        glyphs: Dict[str, str] = {
            "core_bar": "*",
            "young_star": "+",
            "hii_nebula": "o",
            "halo_star": ".",
        }

        ordered = sorted(
            self.stars,
            key=lambda s: self.project_point(
                s.x,
                s.y,
                s.z,
                self.galactic_phase * (1.35 - (math.hypot(s.x, s.z) / self.config.radius) * 0.72),
                yaw,
                pitch,
                zoom,
                cols,
                rows,
            )[3],
            reverse=True,
        )

        for star in ordered:
            r_norm = math.hypot(star.x, star.z) / self.config.radius
            local_angle = self.galactic_phase * (1.35 - r_norm * 0.72)
            sx, sy, _, _ = self.project_point(star.x, star.y, star.z, local_angle, yaw, pitch, zoom, cols, rows)
            ix, iy = int(round(sx)), int(round(sy))
            if 0 <= ix < cols and 0 <= iy < rows:
                grid[iy][ix] = glyphs.get(star.category, ".")

        sol_x, sol_y, sol_z = self.get_solar_system_position()
        ssx, ssy, _, _ = self.project_point(sol_x, sol_y, sol_z, 0.0, yaw, pitch, zoom, cols, rows)
        isx, isy = int(round(ssx)), int(round(ssy))
        if 0 <= isx < cols and 0 <= isy < rows:
            grid[isy][isx] = "S"

        return "\n".join("".join(row) for row in grid)

    def telemetry(self) -> Dict[str, float]:
        sx, sy, sz = self.get_solar_system_position()
        orbit_angle_deg = (math.degrees(math.atan2(sz, sx)) + 360.0) % 360.0
        return {
            "galactic_age_gyr": round(13.61 + self.sim_time * 0.002, 2),
            "galactic_phase_rad": round(self.galactic_phase, 4),
            "solar_orbit_deg": round(orbit_angle_deg, 1),
            "solar_x": round(sx, 2),
            "solar_y": round(sy, 2),
            "solar_z": round(sz, 2),
        }


if __name__ == "__main__":
    sim = MilkyWaySimulation()
    for _ in range(120):
        sim.step(0.016, rotation_speed=0.65)

    print("Telemetry:", sim.telemetry())
    print(sim.render_ascii())

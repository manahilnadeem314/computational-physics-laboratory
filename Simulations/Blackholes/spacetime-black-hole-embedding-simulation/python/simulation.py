"""Spacetime Black Hole Embedding Simulation (Python)."""

from __future__ import annotations

import csv
import math
from dataclasses import dataclass, field
from pathlib import Path
from typing import List, Optional, Tuple


@dataclass
class SimConfig:
    mass: float = 1.25
    launch_speed: float = 1.0
    aim_offset: float = 0.35
    sheet_half_size: float = 14.5
    throat_radius: float = 1.65
    funnel_bottom_y: float = -14.5
    dt: float = 0.016
    max_age: float = 14.0


@dataclass
class Particle:
    particle_id: int
    x: float
    y: float
    z: float
    vx: float
    vz: float
    captured: bool = False
    active: bool = True
    age: float = 0.0
    trail: List[Tuple[float, float, float]] = field(default_factory=list)


class EmbeddingSimulation:
    def __init__(self, config: Optional[SimConfig] = None) -> None:
        self.config = config or SimConfig()
        self.particles: List[Particle] = []
        self._next_id = 1

    def get_embedding_y(self, r: float) -> float:
        cfg = self.config
        safe_r = max(0.001, r)
        mass_scale = cfg.mass ** 0.72

        rim_r = cfg.throat_radius * (0.95 + 0.12 * (cfg.mass - 1.0))
        normalized_dist = max(0.0, (safe_r - rim_r * 0.45) / (2.4 + 0.8 * mass_scale))

        funnel_well = -6.2 * mass_scale / (1.0 + (normalized_dist ** 1.45))

        throat_drop = 0.0
        if safe_r < rim_r * 1.45:
            t = 1.0 - min(1.0, safe_r / (rim_r * 1.45))
            throat_drop = -7.8 * (t ** 1.35) * min(1.35, 0.75 + 0.35 * cfg.mass)

        outer_curve = -0.35 * mass_scale / (1.0 + (safe_r * safe_r) / 55.0)
        raw_y = funnel_well + throat_drop + outer_curve
        return max(cfg.funnel_bottom_y, raw_y)

    def get_embedding_slope(self, r: float) -> float:
        eps = 0.04
        y_plus = self.get_embedding_y(r + eps)
        y_minus = self.get_embedding_y(max(0.02, r - eps))
        return (y_plus - y_minus) / (2.0 * eps)

    def get_event_horizon_info(self) -> Tuple[float, float]:
        cfg = self.config
        horizon_radius = cfg.throat_radius * 0.82
        horizon_y = self.get_embedding_y(horizon_radius) * 0.68
        return horizon_radius, horizon_y

    def reset_particles(self) -> None:
        self.particles.clear()
        self._next_id = 1
        self.spawn_particle(0.18, 0.95)
        self.spawn_particle(-0.22, 1.05)
        self.spawn_particle(0.72, 1.15)

    def spawn_particle(self, aim_offset: Optional[float] = None, speed_mult: Optional[float] = None) -> Particle:
        cfg = self.config
        aim = cfg.aim_offset if aim_offset is None else aim_offset
        speed = cfg.launch_speed if speed_mult is None else speed_mult

        start_x = -cfg.sheet_half_size * 0.88
        start_z = aim * 6.2
        base_speed = 4.6 * speed
        vx = base_speed
        vz = -aim * 1.15 * speed

        r = math.hypot(start_x, start_z)
        y = self.get_embedding_y(r) + 0.09

        p = Particle(
            particle_id=self._next_id,
            x=start_x,
            y=y,
            z=start_z,
            vx=vx,
            vz=vz,
            trail=[(start_x, y, start_z)],
        )
        self._next_id += 1
        self.particles.append(p)
        return p

    def step(self, dt: Optional[float] = None) -> None:
        cfg = self.config
        step_dt = min(cfg.dt if dt is None else dt, 0.04)
        gravity_strength = 14.5 * cfg.mass

        for p in self.particles:
            if not p.active:
                continue

            p.age += step_dt
            r = math.hypot(p.x, p.z)
            safe_r = max(0.18, r)
            slope = self.get_embedding_slope(safe_r)

            radial_x = -p.x / safe_r
            radial_z = -p.z / safe_r
            tangent_x = -radial_z
            tangent_z = radial_x

            steepness_boost = 1.0 + min(3.5, abs(slope) * 0.45)
            pull_accel = (gravity_strength / (safe_r * safe_r + 1.8)) * steepness_boost

            swirl_accel = 0.0
            if r < cfg.throat_radius * 2.2:
                funnel_factor = 1.0 - min(1.0, r / (cfg.throat_radius * 2.2))
                swirl_accel = (4.2 + 3.5 * cfg.mass) * funnel_factor
                p.captured = True

            p.vx += (radial_x * pull_accel + tangent_x * swirl_accel) * step_dt
            p.vz += (radial_z * pull_accel + tangent_z * swirl_accel) * step_dt

            if r < cfg.throat_radius * 0.9:
                drag = 0.68 ** (step_dt * 5.0)
                p.vx *= drag
                p.vz *= drag
                p.vx += tangent_x * 2.2 * step_dt
                p.vz += tangent_z * 2.2 * step_dt

            speed = math.hypot(p.vx, p.vz)
            max_speed = 16.0
            if speed > max_speed:
                p.vx = (p.vx / speed) * max_speed
                p.vz = (p.vz / speed) * max_speed

            p.x += p.vx * step_dt
            p.z += p.vz * step_dt

            new_r = math.hypot(p.x, p.z)
            surface_y = self.get_embedding_y(new_r)
            p.y = surface_y + 0.08
            p.trail.append((p.x, p.y, p.z))

            out_of_bounds = (
                abs(p.x) > cfg.sheet_half_size * 1.15
                or abs(p.z) > cfg.sheet_half_size * 1.15
            )
            reached_bottom = p.y <= cfg.funnel_bottom_y + 0.45

            if out_of_bounds or reached_bottom or p.age > cfg.max_age:
                p.active = False

    def run_for(self, duration: float) -> None:
        steps = int(math.ceil(duration / self.config.dt))
        for _ in range(steps):
            self.step(self.config.dt)

    def export_csv(self, output_path: str | Path = "trajectories_python.csv") -> Path:
        path = Path(output_path)
        with path.open("w", newline="", encoding="utf-8") as f:
            writer = csv.writer(f)
            writer.writerow(["particle_id", "step_index", "x", "y", "z", "radius"])
            for p in self.particles:
                for idx, (px, py, pz) in enumerate(p.trail):
                    writer.writerow([p.particle_id, idx, f"{px:.5f}", f"{py:.5f}", f"{pz:.5f}", f"{math.hypot(px, pz):.5f}"])
        return path

    def plot_3d(self, save_path: Optional[str | Path] = None) -> None:
        try:
            import matplotlib.pyplot as plt
            import numpy as np
        except ImportError as exc:
            raise RuntimeError("Install matplotlib and numpy to render the 3D plot: pip install matplotlib numpy") from exc

        cfg = self.config
        lin = np.linspace(-cfg.sheet_half_size, cfg.sheet_half_size, 90)
        xx, zz = np.meshgrid(lin, lin)
        rr = np.hypot(xx, zz)
        yy = np.vectorize(self.get_embedding_y)(rr)

        fig = plt.figure(figsize=(10, 7))
        ax = fig.add_subplot(111, projection="3d")
        ax.plot_surface(xx, zz, yy, cmap="Blues_r", alpha=0.65, edgecolor="none")

        for p in self.particles:
            if len(p.trail) > 1:
                tx = [pt[0] for pt in p.trail]
                tz = [pt[2] for pt in p.trail]
                ty = [pt[1] for pt in p.trail]
                ax.plot(tx, tz, ty, linewidth=2.0, label=f"Particle #{p.particle_id}")

        horizon_r, horizon_y = self.get_event_horizon_info()
        theta = np.linspace(0, 2 * np.pi, 100)
        ax.plot(horizon_r * np.cos(theta), horizon_r * np.sin(theta), np.full_like(theta, horizon_y), color="white", linewidth=2.5, label="Event Horizon")

        ax.set_title("Spacetime Curvature Embedding")
        ax.set_xlabel("X")
        ax.set_ylabel("Z")
        ax.set_zlabel("Y (Curvature)")
        ax.legend()
        plt.tight_layout()

        if save_path:
            plt.savefig(save_path, dpi=160)
        else:
            plt.show()


def main() -> None:
    sim = EmbeddingSimulation(SimConfig(mass=1.25, launch_speed=1.0, aim_offset=0.35))
    sim.reset_particles()

    horizon_r, horizon_y = sim.get_event_horizon_info()
    print("Spacetime Black Hole Embedding Simulation (Python)")
    print(f"Mass: {sim.config.mass:.2f} M_sun | Event Horizon: r={horizon_r:.3f}, y={horizon_y:.3f}")

    sim.run_for(8.0)
    for p in sim.particles:
        print(
            f"  Particle #{p.particle_id}: pos=({p.x:.2f}, {p.y:.2f}, {p.z:.2f}), "
            f"captured={p.captured}, active={p.active}, points={len(p.trail)}"
        )

    csv_file = sim.export_csv("trajectories_python.csv")
    print(f"Exported trajectories to {csv_file}")


if __name__ == "__main__":
    main()

import argparse
import math
from dataclasses import dataclass
from typing import List, Tuple


@dataclass
class SimConfig:
    width: float = 1280.0
    height: float = 720.0
    sim_time: float = 0.0
    tilt_deg: float = 74.0
    diag_angle_deg: float = -34.0
    yaw_offset: float = 0.0
    pan_x: float = 0.0
    pan_y: float = 0.0
    zoom: float = 1.0


@dataclass
class StarParticle:
    r: float
    theta: float
    z: float
    angular_speed: float
    population: str


class LcgRng:
    def __init__(self, seed: int = 3101931) -> None:
        self.state = seed & 0xFFFFFFFF

    def next01(self) -> float:
        self.state = (1664525 * self.state + 1013904223) & 0xFFFFFFFF
        return self.state / 4294967296.0

    def gaussian(self, mean: float = 0.0, std_dev: float = 1.0) -> float:
        u1 = max(1e-7, self.next01())
        u2 = self.next01()
        z0 = math.sqrt(-2.0 * math.log(u1)) * math.cos(2.0 * math.pi * u2)
        return mean + z0 * std_dev


def spiral_arm_angle(r: float, arm_index: int, num_arms: int = 4, tightness: float = 5.2) -> float:
    base_angle = (arm_index * 2.0 * math.pi) / num_arms
    return base_angle + tightness * (max(0.02, r) ** 0.72)


def get_base_galaxy_radius(cfg: SimConfig) -> float:
    min_dim = min(cfg.width, cfg.height)
    max_dim = max(cfg.width, cfg.height)
    return max(min_dim * 0.46, max_dim * 0.34) * cfg.zoom


def project_galaxy_point(
    gx: float, gy: float, gz: float, cfg: SimConfig
) -> Tuple[float, float, float, float]:
    center_x = cfg.width * 0.5
    center_y = cfg.height * 0.5
    base_radius = get_base_galaxy_radius(cfg)

    cos_yaw = math.cos(cfg.yaw_offset)
    sin_yaw = math.sin(cfg.yaw_offset)
    rx = gx * cos_yaw - gy * sin_yaw
    ry = gx * sin_yaw + gy * cos_yaw

    tilt_rad = math.radians(cfg.tilt_deg)
    cos_tilt = math.cos(tilt_rad)
    sin_tilt = math.sin(tilt_rad)

    tilted_y = ry * cos_tilt - gz * sin_tilt
    depth_z = ry * sin_tilt + gz * cos_tilt

    persp = 1.0 / (1.0 - depth_z * 0.16)
    px = rx * base_radius * persp
    py = tilted_y * base_radius * persp

    diag_rad = math.radians(cfg.diag_angle_deg)
    cos_diag = math.cos(diag_rad)
    sin_diag = math.sin(diag_rad)

    sx = center_x + cfg.pan_x + (px * cos_diag - py * sin_diag)
    sy = center_y + cfg.pan_y + (px * sin_diag + py * cos_diag)
    return sx, sy, depth_z, persp


def generate_particles(seed: int = 3101931) -> List[StarParticle]:
    rng = LcgRng(seed)
    particles: List[StarParticle] = []

    # 1. Central bulge stars
    for _ in range(1500):
        r_raw = min(0.68, abs(rng.gaussian(0.0, 0.21)))
        theta_raw = rng.next01() * 2.0 * math.pi
        x = math.cos(theta_raw) * r_raw * 1.18
        y = math.sin(theta_raw) * r_raw * 0.88
        z = rng.gaussian(0.0, 0.085 * (1.0 - r_raw * 0.7))
        r = math.hypot(x, y)
        theta = math.atan2(y, x)
        angular_speed = 0.42 / (0.22 + r * 1.15)
        particles.append(StarParticle(r=r, theta=theta, z=z, angular_speed=angular_speed, population="bulge"))

    # 2. Spiral disc stars
    for i in range(4600):
        r = 0.12 + (rng.next01() ** 0.78) * 0.88
        arm_index = i % 4
        spread = (0.22 + r * 0.24) * rng.gaussian(0.0, 0.65)
        theta = spiral_arm_angle(r, arm_index, 4, 5.2) + spread
        z = rng.gaussian(0.0, 0.022 * (1.0 - r * 0.35))
        angular_speed = 0.34 / (0.24 + r * 0.95)
        particles.append(StarParticle(r=r, theta=theta, z=z, angular_speed=angular_speed, population="disc"))

    return particles


def render_ascii(particles: List[StarParticle], cfg: SimConfig, cols: int = 80, rows: int = 28) -> str:
    grid = [[0 for _ in range(cols)] for _ in range(rows)]
    for p in particles:
        angle = p.theta + cfg.sim_time * p.angular_speed
        gx = math.cos(angle) * p.r
        gy = math.sin(angle) * p.r
        sx, sy, _, _ = project_galaxy_point(gx, gy, p.z, cfg)
        col = int((sx / cfg.width) * cols)
        row = int((sy / cfg.height) * rows)
        if 0 <= col < cols and 0 <= row < rows:
            grid[row][col] += 2 if p.population == "bulge" else 1

    ramp = " .:-=+*#%@"
    lines = [
        f"--- Andromeda (M31) ASCII Projection | t={cfg.sim_time:.2f}s | tilt={cfg.tilt_deg:.1f} deg ---"
    ]
    for row_vals in grid:
        lines.append("".join(ramp[min(9, v)] for v in row_vals))
    return "\n".join(lines)


def try_plot_matplotlib(particles: List[StarParticle], cfg: SimConfig) -> bool:
    try:
        import matplotlib.pyplot as plt
    except ImportError:
        return False

    xs, ys, colors = [], [], []
    for p in particles:
        angle = p.theta + cfg.sim_time * p.angular_speed
        gx = math.cos(angle) * p.r
        gy = math.sin(angle) * p.r
        sx, sy, _, _ = project_galaxy_point(gx, gy, p.z, cfg)
        xs.append(sx)
        ys.append(cfg.height - sy)
        colors.append("#fde68a" if p.population == "bulge" else "#93c5fd")

    plt.figure(figsize=(10, 6))
    plt.style.use("dark_background")
    plt.scatter(xs, ys, c=colors, s=1.2, alpha=0.75)
    plt.title(f"Andromeda Galaxy (M31) — t={cfg.sim_time:.2f}s, tilt={cfg.tilt_deg:.0f}°")
    plt.xlim(0, cfg.width)
    plt.ylim(0, cfg.height)
    plt.axis("off")
    plt.tight_layout()
    plt.show()
    return True


def main() -> None:
    parser = argparse.ArgumentParser(description="Andromeda Galaxy (M31) Python Simulation")
    parser.add_argument("--time", type=float, default=0.0, help="Simulation time in seconds")
    parser.add_argument("--tilt", type=float, default=74.0, help="Disc inclination angle in degrees")
    parser.add_argument("--plot", action="store_true", help="Display scatter plot via matplotlib if installed")
    args = parser.parse_args()

    cfg = SimConfig(sim_time=args.time, tilt_deg=args.tilt)
    particles = generate_particles(3101931)

    if args.plot and try_plot_matplotlib(particles, cfg):
        return

    print(f"Generated {len(particles)} M31 stellar particles (seed 3101931).")
    for dt in (0.0, 1.5, 3.0):
        step_cfg = SimConfig(sim_time=cfg.sim_time + dt, tilt_deg=cfg.tilt_deg)
        print(render_ascii(particles, step_cfg))


if __name__ == "__main__":
    main()

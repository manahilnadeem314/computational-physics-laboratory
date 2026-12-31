"""
Dwarf Irregular Galaxy Simulation (Python)

Simulates a tilted irregular galaxy bar, pulsing H-II star-forming knots,
young blue star clusters, outer halo stars, and optional foreground stars.
Supports interactive Matplotlib viewing with sliders/buttons as well as
headless frame rendering (--save-png).
"""

import argparse
import math
import random
from dataclasses import dataclass
from typing import List

import matplotlib.pyplot as plt
from matplotlib.animation import FuncAnimation
from matplotlib.widgets import Button, Slider
import numpy as np


@dataclass
class H2Knot:
    bx: float
    by: float
    radius: float
    base_intensity: float
    pulse_speed: float
    pulse_phase: float
    drift_radius: float
    burst_boost: float = 0.0
    current_activity: float = 1.0


class DwarfGalaxySim:
    def __init__(
        self,
        star_formation_rate: float = 0.65,
        drift_speed: float = 1.0,
        nebula_glow: float = 0.85,
        show_foreground: bool = True,
        seed: int = 42,
    ) -> None:
        self.rng = np.random.default_rng(seed)
        random.seed(seed)

        self.star_formation_rate = float(np.clip(star_formation_rate, 0.0, 1.0))
        self.drift_speed = float(np.clip(drift_speed, 0.0, 3.0))
        self.nebula_glow = float(np.clip(nebula_glow, 0.0, 1.5))
        self.show_foreground = bool(show_foreground)
        self.sim_time = 0.0

        self.base_scale = 1.0
        self.tilt = -0.24
        self.h2_knots: List[H2Knot] = []
        self._build_galaxy()

    def _build_galaxy(self) -> None:
        tilt = self.tilt
        cos_t, sin_t = math.cos(tilt), math.sin(tilt)
        scale = self.base_scale

        knot_specs = [
            (-0.28, 0.04, 0.095, 1.25, 0.3),
            (-0.21, -0.02, 0.062, 0.92, 1.7),
            (-0.32, 0.11, 0.055, 0.80, 2.9),
            (-0.14, -0.17, 0.052, 0.72, 4.1),
            (0.12, -0.06, 0.048, 0.68, 0.9),
            (0.24, 0.08, 0.045, 0.58, 5.2),
            (-0.04, 0.18, 0.046, 0.62, 2.2),
            (0.35, -0.24, 0.042, 0.55, 3.6),
        ]

        self.h2_knots = [
            H2Knot(
                bx=ox * scale * 1.45,
                by=oy * scale * 1.15,
                radius=r * scale,
                base_intensity=inten,
                pulse_speed=float(self.rng.uniform(0.9, 1.8)),
                pulse_phase=phase,
                drift_radius=float(self.rng.uniform(0.004, 0.016)) * scale,
                current_activity=inten,
            )
            for ox, oy, r, inten, phase in knot_specs
        ]

        n_stars = 1550
        rolls = self.rng.random(n_stars)
        self.populations = np.empty(n_stars, dtype=object)
        xs = np.zeros(n_stars)
        ys = np.zeros(n_stars)
        colors = []
        sizes = np.zeros(n_stars)
        base_alphas = np.zeros(n_stars)

        for i in range(n_stars):
            r_roll = rolls[i]
            if r_roll < 0.48:
                self.populations[i] = "core"
                u = self.rng.normal(0.0, 0.21)
                v = self.rng.normal(0.0, 0.068)
                lx = (u + math.sin(u * 14.0) * 0.015) * scale * 1.65
                ly = (v + math.cos(v * 18.0) * 0.012) * scale * 1.10
                xs[i] = lx * cos_t - ly * sin_t
                ys[i] = lx * sin_t + ly * cos_t

                c_roll = random.random()
                colors.append("#fff5e4" if c_roll < 0.45 else ("#ffd9b3" if c_roll < 0.8 else "#ffffff"))
                sizes[i] = random.uniform(2.0, 9.0)
                base_alphas[i] = random.uniform(0.4, 0.95)
            elif r_roll < 0.77:
                self.populations[i] = "youngBlue"
                knot = self.h2_knots[random.randrange(len(self.h2_knots))]
                scatter = 0.55 if random.random() < 0.65 else 1.55
                xs[i] = knot.bx + self.rng.normal(0.0, knot.radius * scatter)
                ys[i] = knot.by + self.rng.normal(0.0, knot.radius * scatter)

                b_roll = random.random()
                colors.append("#93c5fd" if b_roll < 0.55 else ("#dbeafe" if b_roll < 0.85 else "#fda4af"))
                sizes[i] = random.uniform(3.0, 12.0)
                base_alphas[i] = random.uniform(0.45, 1.0)
            else:
                self.populations[i] = "halo"
                angle = random.uniform(0.0, 2.0 * math.pi)
                radial = (random.random() ** 0.72) * scale * 1.15
                xs[i] = math.cos(angle) * radial * 1.35 + self.rng.normal(0.0, scale * 0.06)
                ys[i] = math.sin(angle) * radial * 0.88 + self.rng.normal(0.0, scale * 0.06)

                h_roll = random.random()
                colors.append("#fdba74" if h_roll < 0.5 else ("#fca5a5" if h_roll < 0.8 else "#e2e8f0"))
                sizes[i] = random.uniform(1.8, 6.5)
                base_alphas[i] = random.uniform(0.18, 0.65)

        self.star_x = xs
        self.star_y = ys
        self.star_r = np.hypot(xs, ys)
        self.star_theta = np.arctan2(ys, xs)
        self.star_ang_vel = (0.032 / (0.28 + self.star_r / (scale * 0.85))) * np.where(
            self.rng.random(n_stars) < 0.88, 1.0, -0.35
        )
        self.star_colors = colors
        self.star_sizes = sizes
        self.star_base_alphas = base_alphas
        self.star_twinkle_speed = self.rng.uniform(1.2, 4.5, n_stars)
        self.star_twinkle_phase = self.rng.uniform(0.0, 2.0 * math.pi, n_stars)
        self.star_irreg_phase = self.rng.uniform(0.0, 2.0 * math.pi, n_stars)
        self.star_irreg_amp = self.rng.uniform(0.001, 0.006, n_stars) * scale

        # Foreground field stars
        n_fg = 220
        self.fg_x = self.rng.uniform(-1.35, 1.35, n_fg)
        self.fg_y = self.rng.uniform(-1.05, 1.05, n_fg)
        self.fg_sizes = self.rng.uniform(2.0, 14.0, n_fg)
        self.fg_alphas = self.rng.uniform(0.25, 0.9, n_fg)
        self.fg_colors = [
            "#fed7aa" if r < 0.28 else ("#bae6fd" if r < 0.45 else ("#fde68a" if r < 0.55 else "#f8fafc"))
            for r in self.rng.random(n_fg)
        ]

    def trigger_starburst_knot(self) -> None:
        for knot in self.h2_knots:
            knot.burst_boost += float(self.rng.uniform(0.45, 0.95))

    def step(self, dt: float) -> None:
        dt = min(max(dt, 0.0), 0.05)
        self.sim_time += dt * self.drift_speed

        sfr_factor = 0.35 + self.star_formation_rate * 1.15
        for knot in self.h2_knots:
            knot.burst_boost = max(0.0, knot.burst_boost - dt * 0.45)
            wave = 0.72 + 0.28 * math.sin(self.sim_time * knot.pulse_speed + knot.pulse_phase)
            knot.current_activity = (knot.base_intensity * sfr_factor + knot.burst_boost) * wave

        self.star_theta += self.star_ang_vel * dt * self.drift_speed
        irreg = np.sin(self.sim_time * 0.65 + self.star_irreg_phase) * self.star_irreg_amp
        radial_pulse = 1.0 + 0.035 * np.sin(self.sim_time * 0.4 + self.star_theta * 2.0 + self.star_irreg_phase)
        eff_r = self.star_r * radial_pulse + irreg

        self.star_x = np.cos(self.star_theta) * eff_r
        self.star_y = np.sin(self.star_theta) * eff_r * 0.82


def render_to_axes(sim: DwarfGalaxySim, ax: plt.Axes) -> None:
    ax.clear()
    ax.set_facecolor("#05070c")
    ax.set_xlim(-1.35, 1.35)
    ax.set_ylim(-1.0, 1.0)
    ax.set_aspect("equal")
    ax.axis("off")

    # H-II emission knots
    nebula_strength = sim.nebula_glow * (0.4 + sim.star_formation_rate * 0.85)
    for knot in sim.h2_knots:
        kx = knot.bx + math.cos(sim.sim_time * 0.35 + knot.pulse_phase) * knot.drift_radius
        ky = knot.by + math.sin(sim.sim_time * 0.35 + knot.pulse_phase) * knot.drift_radius
        alpha = float(np.clip(knot.current_activity * nebula_strength * 0.28, 0.0, 0.65))
        if alpha > 0.01:
            ax.scatter(
                [kx],
                [ky],
                s=(knot.radius * 420.0) ** 1.35,
                c="#ff8fa3",
                alpha=alpha,
                edgecolors="none",
            )

    # Galaxy stars
    twinkle = 0.72 + 0.28 * np.sin(sim.sim_time * sim.star_twinkle_speed + sim.star_twinkle_phase)
    pop_boost = np.ones_like(sim.star_base_alphas)
    pop_boost[sim.populations == "youngBlue"] = 0.35 + sim.star_formation_rate * 1.15
    pop_boost[sim.populations == "core"] = 0.85 + sim.star_formation_rate * 0.25
    alphas = np.clip(sim.star_base_alphas * twinkle * pop_boost, 0.0, 1.0)

    # Plot in small color/alpha batches for fast Matplotlib rendering
    for idx in range(0, len(sim.star_x), 25):
        sl = slice(idx, idx + 25)
        ax.scatter(
            sim.star_x[sl],
            sim.star_y[sl],
            s=sim.star_sizes[sl],
            c=sim.star_colors[sl],
            alpha=float(np.mean(alphas[sl])),
            edgecolors="none",
        )

    if sim.show_foreground:
        ax.scatter(
            sim.fg_x,
            sim.fg_y,
            s=sim.fg_sizes,
            c=sim.fg_colors,
            alpha=0.55,
            edgecolors="none",
        )

    ax.set_title(
        f"Dwarf Irregular Galaxy  |  SFR: {int(sim.star_formation_rate * 100)}%  |  "
        f"Drift: {sim.drift_speed:.1f}x  |  H-II: {int(sim.nebula_glow * 100)}%",
        color="#f8fafc",
        fontsize=11,
        pad=10,
    )


def run_interactive(sim: DwarfGalaxySim) -> None:
    fig = plt.figure(figsize=(11, 7.5), facecolor="#05070c")
    ax = fig.add_axes([0.03, 0.18, 0.94, 0.76])

    ax_sfr = fig.add_axes([0.14, 0.08, 0.22, 0.03], facecolor="#111827")
    ax_drift = fig.add_axes([0.45, 0.08, 0.22, 0.03], facecolor="#111827")
    ax_neb = fig.add_axes([0.76, 0.08, 0.18, 0.03], facecolor="#111827")
    ax_btn = fig.add_axes([0.84, 0.02, 0.10, 0.035])

    sfr_slider = Slider(ax_sfr, "SFR %", 0, 100, valinit=sim.star_formation_rate * 100, color="#e8a0b5")
    drift_slider = Slider(ax_drift, "Drift", 0.0, 3.0, valinit=sim.drift_speed, color="#e8a0b5")
    neb_slider = Slider(ax_neb, "H-II %", 0, 150, valinit=sim.nebula_glow * 100, color="#e8a0b5")
    knot_btn = Button(ax_btn, "Knot Burst", color="#111827", hovercolor="#1f2937")
    knot_btn.label.set_color("#ffffff")

    def on_change(_val: float) -> None:
        sim.star_formation_rate = sfr_slider.val / 100.0
        sim.drift_speed = drift_slider.val
        sim.nebula_glow = neb_slider.val / 100.0

    sfr_slider.on_changed(on_change)
    drift_slider.on_changed(on_change)
    neb_slider.on_changed(on_change)
    knot_btn.on_clicked(lambda _event: sim.trigger_starburst_knot())

    def update_frame(_frame: int) -> None:
        sim.step(0.033)
        render_to_axes(sim, ax)

    _anim = FuncAnimation(fig, update_frame, interval=33, cache_frame_data=False)
    plt.show()


def main() -> None:
    parser = argparse.ArgumentParser(description="Dwarf Irregular Galaxy Simulation")
    parser.add_argument("--sfr", type=float, default=0.65, help="Star formation rate (0.0 - 1.0)")
    parser.add_argument("--drift", type=float, default=1.0, help="Drift speed multiplier (0.0 - 3.0)")
    parser.add_argument("--nebula", type=float, default=0.85, help="H-II nebula glow (0.0 - 1.5)")
    parser.add_argument("--no-foreground", action="store_true", help="Disable foreground stars")
    parser.add_argument("--steps", type=int, default=60, help="Simulation steps before saving PNG")
    parser.add_argument("--save-png", type=str, default="", help="Save a single frame PNG instead of opening GUI")
    args = parser.parse_args()

    sim = DwarfGalaxySim(
        star_formation_rate=args.sfr,
        drift_speed=args.drift,
        nebula_glow=args.nebula,
        show_foreground=not args.no_foreground,
    )

    if args.save_png:
        for _ in range(max(0, args.steps)):
            sim.step(0.033)
        fig, ax = plt.subplots(figsize=(10, 7.5), facecolor="#05070c")
        render_to_axes(sim, ax)
        fig.savefig(args.save_png, dpi=150, facecolor="#05070c")
        plt.close(fig)
        print(f"Saved simulation frame to {args.save_png}")
    else:
        run_interactive(sim)


if __name__ == "__main__":
    main()

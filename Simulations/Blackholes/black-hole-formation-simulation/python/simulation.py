"""Black Hole Formation Simulation — Python Version."""

import argparse
import math
import time
from dataclasses import dataclass


@dataclass
class StageInfo:
    index: int
    name: str
    summary: str


STAGES = [
    StageInfo(
        1,
        "1. Massive Supergiant",
        "A star much heavier than our Sun runs out of fuel. Without outward heat pressure, gravity starts pulling the core inward.",
    ),
    StageInfo(
        2,
        "2. Supernova Collapse",
        "Outer layers blast outward in a supernova while the dense core collapses inward fast.",
    ),
    StageInfo(
        3,
        "3. Event Horizon & Disk",
        "Once crushed past its Schwarzschild radius, a black hole forms with a dark shadow, glowing light ring, and spinning gas disk.",
    ),
    StageInfo(
        4,
        "4. Tidal Disruption",
        "Strong gravity stretches a passing star into a thin stream of gas and pulls it across the event horizon.",
    ),
]


@dataclass
class Telemetry:
    progress: float
    stage: StageInfo
    core_mass_solar: float
    radius_label: str
    escape_velocity_c: float
    tidal_star_distance: float | None
    tidal_stretch_factor: float | None


def compute_telemetry(progress: float) -> Telemetry:
    p = max(0.0, min(1.0, progress))

    if p < 0.26:
        t = p / 0.26
        stage = STAGES[0]
        mass = 28.0
        radius_label = f"{round(680 - t * 140)} R☉"
        escape_c = 0.002 + t * 0.004
        tidal_dist = None
        tidal_stretch = None
    elif p < 0.48:
        t = (p - 0.26) / 0.22
        stage = STAGES[1]
        mass = round(28.0 - t * 16.5, 1)
        radius_label = "Core Imploding" if t < 0.5 else "42 km"
        escape_c = round(0.18 + t * 0.75, 2)
        tidal_dist = None
        tidal_stretch = None
    elif p < 0.74:
        stage = STAGES[2]
        mass = 11.5
        radius_label = "33.9 km (Rs)"
        escape_c = 1.000
        tidal_dist = None
        tidal_stretch = None
    else:
        t = (p - 0.74) / 0.26
        stage = STAGES[3]
        mass = round(11.5 + t * 0.85, 2)
        radius_label = f"{33.9 + t * 2.5:.1f} km (Rs)"
        escape_c = 1.000
        tidal_dist = round(max(0.6, 5.6 * (1.0 - t * 0.88)), 2)
        tidal_stretch = round(1.0 + t * 1.45, 2)

    return Telemetry(
        progress=p,
        stage=stage,
        core_mass_solar=mass,
        radius_label=radius_label,
        escape_velocity_c=escape_c,
        tidal_star_distance=tidal_dist,
        tidal_stretch_factor=tidal_stretch,
    )


def format_line(tel: Telemetry) -> str:
    pct = int(round(tel.progress * 100))
    bar_len = 24
    filled = int(round((pct / 100.0) * bar_len))
    bar = "#" * filled + "-" * (bar_len - filled)
    extra = ""
    if tel.tidal_star_distance is not None and tel.tidal_stretch_factor is not None:
        extra = f" | Star r={tel.tidal_star_distance:.2f} stretch={tel.tidal_stretch_factor:.2f}x"
    return (
        f"[{bar}] {pct:3d}% | {tel.stage.name} | "
        f"Mass: {tel.core_mass_solar:.2f} M☉ | Radius: {tel.radius_label} | "
        f"Escape: {tel.escape_velocity_c:.3f} c{extra}"
    )


def run_cli(steps: int = 25, delay: float = 0.08, speed: float = 1.0) -> None:
    print("Black Hole Formation Simulation (Python)")
    print("-" * 78)
    for i in range(steps + 1):
        p = i / max(1, steps)
        tel = compute_telemetry(p)
        print(format_line(tel))
        if delay > 0 and i < steps:
            time.sleep(delay / max(0.1, speed))
    print("-" * 78)
    print(STAGES[-1].summary)


def run_matplotlib() -> None:
    try:
        import matplotlib.pyplot as plt
        from matplotlib.widgets import Button, Slider
    except ImportError:
        print("matplotlib is not installed. Running text simulation instead.")
        run_cli()
        return

    fig, ax = plt.subplots(figsize=(8, 8), facecolor="black")
    ax.set_facecolor("black")
    plt.subplots_adjust(bottom=0.22)

    initial_p = 0.58
    state = {"progress": initial_p, "playing": True}

    def draw(p: float) -> None:
        ax.clear()
        ax.set_facecolor("black")
        tel = compute_telemetry(p)
        ax.set_xlim(-6.5, 6.5)
        ax.set_ylim(-6.5, 6.5)
        ax.set_aspect("equal")
        ax.axis("off")

        theta = [k * 2.0 * math.pi / 180.0 for k in range(181)]

        if p < 0.26:
            t = p / 0.26
            r = 2.6 * (1.0 - ((t - 0.78) / 0.22) * 0.42 if t > 0.78 else 1.0)
            xs = [r * math.cos(a) for a in theta]
            ys = [r * math.sin(a) for a in theta]
            ax.fill(xs, ys, color="#ea580c", alpha=0.9)
            ax.plot(xs, ys, color="#fed7aa", linewidth=2)
        elif p < 0.48:
            t = (p - 0.26) / 0.22
            r = 0.8 + t * 4.5
            xs = [r * math.cos(a) for a in theta]
            ys = [r * math.sin(a) for a in theta]
            ax.plot(xs, ys, color="#c4b5fd", linewidth=2.5)
        else:
            # Accretion disk ellipse
            for ring_r, col, lw in [
                (4.4, "#9a3412", 6),
                (3.1, "#ea580c", 8),
                (2.0, "#fed7aa", 5),
            ]:
                xs = [ring_r * math.cos(a) for a in theta]
                ys = [0.35 * ring_r * math.sin(a) for a in theta]
                ax.plot(xs, ys, color=col, linewidth=lw, alpha=0.85)

            # Photon ring & black hole shadow
            pr_x = [1.32 * math.cos(a) for a in theta]
            pr_y = [1.32 * math.sin(a) for a in theta]
            ax.plot(pr_x, pr_y, color="#fffbeb", linewidth=2.2)

            bh_x = [1.15 * math.cos(a) for a in theta]
            bh_y = [1.15 * math.sin(a) for a in theta]
            ax.fill(bh_x, bh_y, color="black", zorder=5)

            if p >= 0.74 and tel.tidal_star_distance is not None:
                td = (p - 0.74) / 0.26
                ang = 2.45 - td * 3.65
                sx = math.cos(ang) * tel.tidal_star_distance
                sy = math.sin(ang) * tel.tidal_star_distance * 0.55
                ax.scatter([sx], [sy], color="#fef08a", s=70, zorder=6)

        ax.set_title(
            f"{tel.stage.name} ({int(round(p * 100))}%)
"
            f"Mass: {tel.core_mass_solar:.2f} M☉  |  Radius: {tel.radius_label}  |  Escape: {tel.escape_velocity_c:.3f} c",
            color="#f1f5f9",
            fontsize=10,
            pad=12,
        )
        fig.canvas.draw_idle()

    ax_slider = plt.axes([0.15, 0.08, 0.55, 0.03], facecolor="#171717")
    slider = Slider(ax_slider, "Progress", 0.0, 1.0, valinit=initial_p, color="#a3a3a3")
    slider.label.set_color("#d4d4d4")
    slider.valtext.set_color("#d4d4d4")

    ax_btn = plt.axes([0.75, 0.075, 0.14, 0.04], facecolor="#171717")
    btn = Button(ax_btn, "Pause / Play", color="#171717", hovercolor="#262626")
    btn.label.set_color("#f1f5f9")

    def on_slide(val: float) -> None:
        state["progress"] = float(val)
        draw(state["progress"])

    def on_btn(_event) -> None:
        state["playing"] = not state["playing"]

    slider.on_changed(on_slide)
    btn.on_clicked(on_btn)

    timer = fig.canvas.new_timer(interval=60)

    def on_timer() -> None:
        if state["playing"]:
            state["progress"] = (state["progress"] + 0.004) % 1.0
            slider.set_val(state["progress"])

    timer.add_callback(on_timer)
    timer.start()

    draw(initial_p)
    plt.show()


def main() -> None:
    parser = argparse.ArgumentParser(description="Black Hole Formation Simulation")
    parser.add_argument("--gui", action="store_true", help="Open matplotlib visual window if available")
    parser.add_argument("--steps", type=int, default=25, help="Number of CLI steps")
    parser.add_argument("--delay", type=float, default=0.05, help="Delay between CLI steps in seconds")
    parser.add_argument("--speed", type=float, default=1.0, help="Playback speed multiplier")
    args = parser.parse_args()

    if args.gui:
        run_matplotlib()
    else:
        run_cli(steps=args.steps, delay=args.delay, speed=args.speed)


if __name__ == "__main__":
    main()

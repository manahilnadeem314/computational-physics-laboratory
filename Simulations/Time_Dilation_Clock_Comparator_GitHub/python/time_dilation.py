"""
Time Dilation & Clock Comparator
Numerical companion to the browser visualization.

Models Schwarzschild gravitational time dilation in units r_s = 1.
"""
from __future__ import annotations
import argparse
import csv
import math
from pathlib import Path

def rate(r_over_rs: float, mode: str) -> float:
    r = max(1.001, r_over_rs)
    g = max(0.0, 1.0 - 1.0 / r)
    if mode == "hover":
        return math.sqrt(g)
    # Radial geodesic released from rest at infinity:
    # dτ/dt = 1 - r_s/r in Schwarzschild coordinates.
    return max(0.015, g)

def simulate(duration: float, dt: float, radius: float, speed: float,
             mode: str, output: Path) -> None:
    t = tau = elapsed = 0.0
    r = radius
    rows = []
    while elapsed <= duration + 1e-12:
        rows.append((elapsed, t, tau, r, rate(r, mode), max(0.0, t - tau)))
        step = min(dt, duration - elapsed)
        if step <= 0:
            break
        coordinate_step = step * speed
        t += coordinate_step
        tau += coordinate_step * rate(r, mode)
        if mode == "infall":
            # Same pedagogical radial drift prescription used by the web version.
            slowdown = max(0.06, 1.0 - 1.0 / max(1.005, r))
            r = max(1.02, r - coordinate_step * 0.55 * math.sqrt(slowdown))
        elapsed += step

    output.parent.mkdir(parents=True, exist_ok=True)
    with output.open("w", newline="", encoding="utf-8") as f:
        writer = csv.writer(f)
        writer.writerow(["elapsed_wall_s", "coordinate_time_s", "proper_time_s",
                         "radius_over_rs", "d_tau_over_d_t", "clock_lag_s"])
        writer.writerows(rows)
    print(f"Wrote {len(rows)} samples to {output}")
    print(f"Final coordinate time: {t:.4f} s")
    print(f"Final probe proper time: {tau:.4f} s")
    print(f"Final radius: {r:.4f} r_s")

def main() -> None:
    p = argparse.ArgumentParser(description="Schwarzschild gravitational time-dilation model")
    p.add_argument("--duration", type=float, default=30.0, help="wall-clock simulation duration (s)")
    p.add_argument("--dt", type=float, default=0.02, help="integration time step (s)")
    p.add_argument("--radius", type=float, default=2.0, help="initial radius in Schwarzschild radii")
    p.add_argument("--speed", type=float, default=1.0, help="coordinate-time playback multiplier")
    p.add_argument("--mode", choices=("hover", "infall"), default="hover")
    p.add_argument("--output", type=Path, default=Path("time_dilation_output.csv"))
    a = p.parse_args()
    if a.duration <= 0 or a.dt <= 0 or a.speed <= 0 or a.radius <= 1.02:
        p.error("duration, dt and speed must be positive; radius must exceed 1.02 r_s")
    simulate(a.duration, a.dt, a.radius, a.speed, a.mode, a.output)

if __name__ == "__main__":
    main()

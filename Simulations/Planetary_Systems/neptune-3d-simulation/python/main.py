"""Command-line runner for the Python Neptune simulation."""

from __future__ import annotations

import argparse
from neptune_sim import NeptuneSimulation, TRUE_TILT_DEG


def main() -> None:
    parser = argparse.ArgumentParser(description="Run Neptune simulation steps.")
    parser.add_argument("--steps", type=int, default=10, help="Number of simulation steps")
    parser.add_argument("--dt", type=float, default=0.05, help="Delta time per step in seconds")
    parser.add_argument("--speed", type=float, default=1.0, help="Rotation speed multiplier (0.0 to 5.0)")
    parser.add_argument("--tilt", type=float, default=TRUE_TILT_DEG, help="Axial tilt in degrees (0 to 45)")
    parser.add_argument("--view", type=str, default="full", choices=["full", "bands"], help="Camera view preset")
    parser.add_argument("--no-triton", action="store_true", help="Hide rings and Triton orbit")
    args = parser.parse_args()

    sim = NeptuneSimulation()
    sim.set_speed(args.speed)
    sim.set_tilt_deg(args.tilt)
    sim.set_view(args.view)
    sim.set_show_rings_and_triton(not args.no_triton)

    for _ in range(max(1, args.steps)):
        sim.step(args.dt)

    print(sim.state.to_json())


if __name__ == "__main__":
    main()

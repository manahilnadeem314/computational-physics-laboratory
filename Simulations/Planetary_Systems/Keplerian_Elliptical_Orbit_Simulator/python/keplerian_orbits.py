#!/usr/bin/env python3
"""
Keplerian Elliptical Orbit Simulator
------------------------------------
A compact numerical companion to the browser simulation.

Model:
  - Solve Kepler's equation M = E - e sin(E) with Newton iteration.
  - Convert eccentric anomaly E into heliocentric Cartesian coordinates.
  - Use Kepler's third law for relative orbital periods (P^2 proportional to a^3).

The displayed orbital eccentricities are exaggerated for visual clarity, as in
the browser version. Set VISUAL_ECCENTRICITY = False to use actual values.
This is a simplified two-body model; planetary perturbations and inclinations
are not included.
"""
from dataclasses import dataclass
from math import cos, sin, sqrt, pi
import argparse
import csv

@dataclass
class Body:
    name: str
    a_au: float
    eccentricity: float
    period_years: float
    color: str

PLANETS = [
    ("Mercury", 0.387, 0.206, 0.240, "#9e9e9e"),
    ("Venus",   0.723, 0.007, 0.615, "#e3bb76"),
    ("Earth",   1.000, 0.0167, 1.000, "#4ba3e3"),
    ("Mars",    1.524, 0.093, 1.881, "#cf593c"),
    ("Jupiter", 5.203, 0.048, 11.86, "#d4a373"),
    ("Saturn",  9.537, 0.054, 29.46, "#eae2b7"),
    ("Uranus", 19.191, 0.047, 84.01, "#a8dadc"),
    ("Neptune",30.069, 0.009,164.8, "#457b9d"),
]

VISUAL_ECCENTRICITY = False

def solve_kepler(mean_anomaly: float, eccentricity: float,
                 tolerance: float = 1e-12, max_iterations: int = 30) -> float:
    """Return eccentric anomaly E for M = E - e sin(E)."""
    M = mean_anomaly % (2*pi)
    E = M if eccentricity < 0.8 else pi
    for _ in range(max_iterations):
        f = E - eccentricity*sin(E) - M
        derivative = 1 - eccentricity*cos(E)
        step = f / derivative
        E -= step
        if abs(step) < tolerance:
            break
    return E

def orbital_position(body: Body, time_years: float, phase: float = 0.0):
    """Return (x, y, radius) in AU, with the Sun at one focus."""
    mean_motion = 2*pi/body.period_years
    M = (phase + mean_motion*time_years) % (2*pi)
    E = solve_kepler(M, body.eccentricity)
    x = body.a_au*(cos(E)-body.eccentricity)
    y = body.a_au*sqrt(1-body.eccentricity**2)*sin(E)
    radius = body.a_au*(1-body.eccentricity*cos(E))
    return x, y, radius

def make_bodies():
    bodies = []
    for name, a, e, period, color in PLANETS:
        if VISUAL_ECCENTRICITY:
            e = min(e*3.0, 0.75)
        bodies.append(Body(name, a, e, period, color))
    return bodies

def export_csv(filename: str, duration: float, step: float):
    bodies = make_bodies()
    with open(filename, "w", newline="", encoding="utf-8") as f:
        writer = csv.writer(f)
        writer.writerow(["time_years", "body", "x_AU", "y_AU", "r_AU"])
        n = int(duration/step) + 1
        for i in range(n):
            t = i*step
            for body in bodies:
                x, y, r = orbital_position(body, t)
                writer.writerow([f"{t:.6f}", body.name, f"{x:.9f}",
                                 f"{y:.9f}", f"{r:.9f}"])
    print(f"Wrote orbital positions to {filename}")

def print_demo():
    for body in make_bodies():
        x, y, r = orbital_position(body, 0.25*body.period_years)
        print(f"{body.name:8s}  x={x:9.4f} AU  y={y:9.4f} AU  r={r:9.4f} AU")

def main():
    parser = argparse.ArgumentParser(description="Keplerian planetary orbit model")
    parser.add_argument("--export", metavar="FILE", help="export positions to CSV")
    parser.add_argument("--duration", type=float, default=1.0, help="simulation duration in years")
    parser.add_argument("--step", type=float, default=0.01, help="time step in years")
    args = parser.parse_args()
    if args.step <= 0 or args.duration < 0:
        parser.error("duration must be non-negative and step must be positive")
    if args.export:
        export_csv(args.export, args.duration, args.step)
    else:
        print_demo()

if __name__ == "__main__":
    main()

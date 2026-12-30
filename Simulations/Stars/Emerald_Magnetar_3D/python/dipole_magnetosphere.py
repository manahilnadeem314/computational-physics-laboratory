#!/usr/bin/env python3
"""
Emerald Magnetar: ideal dipole magnetosphere model
==================================================

Numerical companion to the Three.js visualization.

This script traces magnetic field lines by integrating the normalized
axisymmetric dipole field in Cartesian coordinates. It exports the resulting
3D coordinates to CSV for plotting or further analysis.

Model assumptions:
- An ideal, static magnetic dipole outside a spherical star.
- No plasma currents, rotation-induced field distortion, or GR corrections.
- Coordinates are in units of the stellar radius R_*.
- The magnetic field magnitude scales as r^-3.

Run:
    python dipole_magnetosphere.py
    python dipole_magnetosphere.py --output field_lines.csv --lines 32
"""
from __future__ import annotations
import argparse
import csv
import math
from pathlib import Path

STAR_RADIUS = 1.0
DIPOLE_STRENGTH = 1.0

def dipole_field(x: float, y: float, z: float):
    """Return the ideal dipole vector B at (x,y,z), with dipole axis +y."""
    r2 = x*x + y*y + z*z
    if r2 <= STAR_RADIUS*STAR_RADIUS:
        return (0.0, 0.0, 0.0)
    r = math.sqrt(r2)
    # B = (3 r_hat (m·r_hat) - m) / r^3, with m along +y.
    inv_r5 = 1.0 / (r2*r2*r)
    return (3.0*DIPOLE_STRENGTH*x*y*inv_r5,
            DIPOLE_STRENGTH*(3.0*y*y-r2)*inv_r5,
            3.0*DIPOLE_STRENGTH*z*y*inv_r5)

def unit_field(p):
    b = dipole_field(*p)
    mag = math.sqrt(sum(v*v for v in b))
    if mag == 0.0:
        return (0.0, 0.0, 0.0)
    return tuple(v/mag for v in b)

def add(a,b,scale):
    return tuple(a[i]+scale*b[i] for i in range(3))

def rk4_step(p, h):
    """One RK4 step along the normalized magnetic-field direction."""
    k1=unit_field(p)
    k2=unit_field(add(p,k1,h*.5))
    k3=unit_field(add(p,k2,h*.5))
    k4=unit_field(add(p,k3,h))
    return tuple(p[i]+h*(k1[i]+2*k2[i]+2*k3[i]+k4[i])/6 for i in range(3))

def trace_line(seed, step=0.025, max_steps=5000, direction=1):
    """Trace one field line from a seed point until it hits the star or escapes."""
    p=seed
    points=[p]
    for _ in range(max_steps):
        # Integrate both directions from near the magnetic equator.
        p=rk4_step(p,step*direction)
        r=math.sqrt(sum(v*v for v in p))
        if r <= STAR_RADIUS*1.002:
            points.append(p)
            break
        if r >= 18.0:
            points.append(p)
            break
        points.append(p)
    return points

def build_lines(count: int):
    """Create dipole loops from seeds on an equatorial ring."""
    lines=[]
    seed_radius=2.0
    for i in range(count):
        phi=2.0*math.pi*i/count
        seed=(seed_radius*math.cos(phi),0.0,seed_radius*math.sin(phi))
        # A dipole field line has two legs. Trace one way and reverse the other
        # so the joined polyline runs from one stellar footpoint to the other.
        northward=trace_line(seed,direction=1)
        southward=trace_line(seed,direction=-1)
        joined=list(reversed(southward))+northward[1:]
        lines.append(joined)
    return lines

def export_csv(filename: Path, count: int):
    lines=build_lines(count)
    with filename.open("w",newline="",encoding="utf-8") as f:
        writer=csv.writer(f)
        writer.writerow(["line_id","point_index","x_Rstar","y_Rstar","z_Rstar",
                         "B_x_relative","B_y_relative","B_z_relative","B_magnitude_relative"])
        for line_id,line in enumerate(lines):
            for point_id,p in enumerate(line):
                b=dipole_field(*p)
                mag=math.sqrt(sum(v*v for v in b))
                writer.writerow([line_id,point_id,*[f"{v:.9f}" for v in p],
                                 *[f"{v:.9e}" for v in b],f"{mag:.9e}"])
    print(f"Exported {len(lines)} field lines to {filename}")

def main():
    parser=argparse.ArgumentParser(description="Trace an ideal dipole magnetosphere")
    parser.add_argument("--output",default="magnetar_dipole_field.csv")
    parser.add_argument("--lines",type=int,default=24)
    args=parser.parse_args()
    if args.lines<4 or args.lines>200:
        parser.error("--lines must be between 4 and 200")
    export_csv(Path(args.output),args.lines)

if __name__=="__main__":
    main()

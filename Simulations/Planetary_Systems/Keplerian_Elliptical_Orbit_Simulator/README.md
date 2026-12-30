# Keplerian Elliptical Orbit Simulator

A planetary-orbit visualization with a numerical Python companion.

## Contents

- `web/index.html` — browser-based animated visualization.
- `python/keplerian_orbits.py` — numerical Keplerian model and CSV exporter.

## Physics

The Python model solves Kepler's equation,

`M = E - e sin(E)`,

using Newton iteration. It then calculates heliocentric coordinates relative to the Sun at one focus:

`x = a(cos(E) - e)`

`y = a sqrt(1 - e^2) sin(E)`.

The mean anomaly advances uniformly in time. This naturally produces faster motion near perihelion and slower motion near aphelion, consistent with Kepler's second law. The orbital periods follow Kepler's third-law relationship.

## Run the browser version

Open `web/index.html` in a modern browser. No external libraries are required.

## Run the Python version

Requires Python 3.8+; it uses only the standard library.

```bash
python python/keplerian_orbits.py
```

Export orbital positions to CSV:

```bash
python python/keplerian_orbits.py --export orbit_positions.csv --duration 2 --step 0.01
```

## Scientific scope and limitations

- The Python implementation uses the planets' approximate semi-major axes, eccentricities, and orbital periods.
- The browser version uses scaled display distances and exaggerated eccentricities to make the ellipses easier to see.
- Both are simplified Keplerian two-body visualizations. They do not include orbital inclinations, planetary perturbations, relativistic corrections, or a full N-body integration.
- Planet sizes and displayed distances are not to scale.
- The asteroid and Kuiper belts are illustrative populations, not an ephemeris of individually identified objects.

This repository contains original simulation code; no Astropy-derived source module is included in this project package.

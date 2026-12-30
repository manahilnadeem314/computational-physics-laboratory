# Photon Ring & Shadow Explorer — multi-language editions

This repository bundle adds Python and C++ editions alongside the supplied HTML explorer.

## Included

- `python/photon_explorer.py` — interactive desktop visualization using Tkinter controls.
- `cpp/photon_explorer.cpp` — C++17 command-line renderer that writes a standalone SVG.
- `README.md` — build and run instructions.

## Python

Requires Python 3 and Tkinter.

```bash
python python/photon_explorer.py
```

On some Linux distributions Tkinter is installed separately (often via the `python3-tk` package).

## C++

Requires a C++17 compiler.

```bash
cd cpp
g++ -std=c++17 -O2 photon_explorer.cpp -o photon_explorer
./photon_explorer
```

Customize the generated SVG:

```bash
./photon_explorer --spin 0.92 --rays 44 --spread 9.2 --focus 0.45 --mode geodesic --output photon.svg
./photon_explorer --spin 0.70 --mode shadow --output shadow.svg
```

Options:
- `--spin`: dimensionless spin, clamped to 0–0.98
- `--rays`: photon bundle count, clamped to 16–80
- `--spread`: impact-parameter spread
- `--focus`: critical-shell sampling focus
- `--mode`: `geodesic` or `shadow`
- `--output`: SVG output filename

## Model and scope

Both editions follow the educational numerical model and parameter definitions in the supplied HTML file: the horizon and photon-orbit expressions, a critical impact parameter, and an RK4-style integration of an approximate equatorial photon path. The shadow mode uses the same illustrative weak-field point-source lens mapping and a stylized spin-dependent outline.

**Scientific limitation:** this is a visualization/teaching model, not a precision general-relativistic Kerr geodesic solver. In particular, the trajectory acceleration is an effective approximation rather than the full separated Kerr null-geodesic equations. Results should not be presented as precision astrophysical predictions.

The Python version is interactive. The C++ version is intentionally dependency-free and exports SVG; it does not provide a live GUI equivalent to the HTML controls.

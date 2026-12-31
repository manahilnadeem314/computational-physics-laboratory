# Europa Simulation

An interactive simulation of Jupiter's icy moon **Europa**, featuring surface terrain/landmarks, internal structure layers (ice crust, subsurface ocean, rocky mantle, metal core), and tidal heating telemetry driven by gravitational flexing.

## Repository Structure

```text
europa-simulation/
├── web/       # Interactive 3D WebGL simulation (Three.js + Tailwind CSS)
├── python/    # Python tidal heating, interior structure & surface/texture simulation
├── cpp/       # C++17 simulation engine & telemetry/terrain model
└── README.md
```

## Subfolders

- **`web/`**: Self-contained browser simulation (`index.html` and `europa_3d_simulation.html`) with Surface View, Inside Cutaway, Landmarks & Labels, rotation speed/play controls, and tidal flexing sliders. Open directly in a modern web browser or serve over HTTP.
- **`python/`**: Pure Python (standard library + optional `numpy`/`matplotlib`/`pillow` support) tidal heating and interior model (`europa_sim.py`), CLI tool, unit tests, and optional 2D/equirectangular map exporter.
- **`cpp/`**: Modern C++17 simulation library and CLI (`CMakeLists.txt`, `include/europa_sim.hpp`, `src/europa_sim.cpp`, `src/main.cpp`) implementing the same tidal flexing equations, interior layer thicknesses, and deterministic surface/landmark queries.

## Tidal & Interior Model

Given normalized tidal flexing intensity $I \in [0, 1]$:
- **Ice shell thickness**: $25.0 - 10.0 \cdot I$ km
- **Subsurface ocean depth**: $75 + 65 \cdot I$ km
- **Surface temperature**: $92 + 22 \cdot I$ K ($T_K - 273$ °C)
- **Tidal heat flux**: $18 + 82 \cdot I$ mW/m²

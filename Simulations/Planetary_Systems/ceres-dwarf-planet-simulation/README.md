# Ceres — Dwarf Planet Simulation

An interactive simulation of the dwarf planet **1 Ceres**, featuring procedural regolith heightmaps, impact craters, tectonic scarps, and reflective sodium carbonate (`Na₂CO₃`) salt deposits inspired by Occator Crater and Cerealia Facula.

## Repository Structure

```text
ceres-dwarf-planet-simulation/
├── web/
│   └── ceres_dwarf_planet_simulation.html   # Interactive 3D WebGL (Three.js) simulation
├── cpp/
│   ├── ceres_simulation.cpp                 # C++17 procedural surface & terminator simulation
│   ├── CMakeLists.txt
│   └── README.md
└── python/
    ├── ceres_simulation.py                  # Python 3 procedural surface & terminator simulation
    └── README.md
```

## Subfolders

- **`web/`**: Contains `ceres_dwarf_planet_simulation.html` as-is with interactive camera presets (`Reference Lighting`, `Occator Bright Spots`, `Slow Rotation`, `Orbital View`), sun/terminator sliders, rotation speed, bright salt intensity, and crater relief controls.
- **`cpp/`**: C++17 console/PPM implementation matching the procedural terrain and preset parameters.
- **`python/`**: Python 3 console/PPM implementation matching the procedural terrain and preset parameters.

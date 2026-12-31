# Callisto 3D Simulation

A multi-language repository containing the interactive 3D Callisto simulation alongside C++17 and Python implementations of its procedural noise, surface feature coordinates, and planetary rotation model.

## Repository Structure

```text
callisto-3d-simulation/
├── README.md
├── .gitignore
├── web/
│   └── 3d_callisto_simulation.html
├── cpp/
│   ├── callisto_sim.cpp
│   ├── CMakeLists.txt
│   └── README.md
└── python/
    ├── callisto_simulation.py
    └── README.md
```

## Subfolders

- **`web/`**: Contains `3d_callisto_simulation.html` as-is (interactive Three.js + Tailwind CSS simulation). Open it in a modern web browser.
- **`cpp/`**: C++17 simulation of Callisto's procedural spherical noise, landmarks, and rotation model.
- **`python/`**: Python simulation of Callisto's procedural spherical noise, landmarks, and rotation model.

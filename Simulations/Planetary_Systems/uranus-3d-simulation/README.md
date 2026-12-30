# Uranus 3D Simulation

A multi-language repository containing the interactive Three.js 3D Uranus simulation along with companion C++ and Python simulation implementations and shader/parameter definitions.

## Repository Structure

- `web/` — Exact interactive 3D WebGL simulation (`uranus_3d_planet_simulation.html`).
- `cpp/` — Standalone C++17 simulation core (`CMakeLists.txt`, `uranus_sim.hpp`, `main.cpp`).
- `python/` — Python simulation module and runner (`uranus_sim.py`, `requirements.txt`).
- `shaders/` — GLSL vertex/fragment shaders and shared simulation parameters (`parameters.json`).

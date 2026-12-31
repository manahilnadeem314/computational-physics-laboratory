# Spacetime Black Hole Embedding Simulation

A repository containing the interactive 3D web simulation alongside C++17 and Python implementations of the spacetime curvature embedding model and particle trajectory dynamics.

## Repository Structure

- `web/` — Contains the unmodified interactive Three.js / WebGL simulation (`spacetime_black_hole_embedding_simulation.html`).
- `cpp/` — Standalone C++17 simulation engine (`main.cpp`, `CMakeLists.txt`, and `README.md`) with CSV trajectory export.
- `python/` — Python simulation module (`simulation.py` and `README.md`) with CSV trajectory export and optional `matplotlib` 3D surface/path plotting.

## Quick Start

- **Web:** Open `web/spacetime_black_hole_embedding_simulation.html` in any modern web browser.
- **C++:** See `cpp/README.md` to build and run `cpp/main.cpp`.
- **Python:** Run `python python/simulation.py` (see `python/README.md`).

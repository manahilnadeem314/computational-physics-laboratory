# Saturn Simulation

A multi-language Saturn planet and Keplerian ring simulation repository containing four subfolders:

- `web/` — Interactive WebGL / Three.js browser simulation (`index.html`) with custom GLSL shaders, collapsible black-and-white panels, thin Montserrat typography, and hand-drawn play triangles.
- `cpp/` — C++17 / SFML implementation (`src/main.cpp`, `CMakeLists.txt`).
- `python/` — Interactive Python / NumPy / Matplotlib implementation (`saturn_sim.py`, `requirements.txt`).
- `docs/` — Project notes and initial parameter defaults (`SIMULATION_NOTES.md`).

### Initial Defaults
- **Bloom Intensity:** `0.00` (lowest setting on load)
- **Sparkle:** `0.00x` (lowest setting on load)

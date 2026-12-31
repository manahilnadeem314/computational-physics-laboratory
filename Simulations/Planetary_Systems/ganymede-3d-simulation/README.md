# Ganymede 3D Moon Simulation

An interactive 3D simulation of Jupiter's moon **Ganymede**, organized into web, C++, and Python folders for GitHub distribution.

## Repository Structure

* `web/ganymede_3d_simulation.html` — Complete standalone browser simulation (Three.js + Tailwind CSS) with procedural textures, interactive orbit/zoom, light angle control, terrain map mode, relief slider, and clickable surface feature markers.
* `cpp/` — C++17 simulation engine, procedural noise and crater generator, camera orbit model, PPM texture exporter, and `CMakeLists.txt`.
* `python/` — Python simulation module and CLI tool with procedural texture map export (PPM/PGM) and surface feature screen-space projection.

# Mercury 3D Simulation

A multi-language Mercury surface and lighting simulation organized for GitHub:

- **`web/`** — Interactive Three.js / WebGL 3D Mercury simulation (`mercury_3d_planet_simulation.html`), kept as is with controls for sun angle, crater depth, spin speed, axial tilt, lighting mode, and camera views.
- **`cpp/`** — C++17 command-line surface & terminator lighting generator (`src/main.cpp`, `CMakeLists.txt`) outputting PPM images.
- **`python/`** — Standard-library Python surface & terminator lighting generator (`mercury_sim.py`) outputting PNG images with no external dependencies.

## Quick Start

### Web (Browser)
Open `web/mercury_3d_planet_simulation.html` in any modern web browser (or serve the folder with a static HTTP server).

### C++
```bash
cd cpp
cmake -B build
cmake --build build
./build/mercury_sim --sun-angle 90 --bump-intensity 1.35 --out mercury_surface.ppm
```

### Python
```bash
cd python
python mercury_sim.py --sun-angle 90 --bump-intensity 1.35 --out mercury_surface.png
```

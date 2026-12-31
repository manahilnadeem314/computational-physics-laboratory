# Jupiter 3D Planet Simulation

An interactive 3D procedural planet simulation of Jupiter featuring zonal cloud belts, turbulent eddies, festoons, the Great Red Spot with anticyclonic swirl, trailing wake, oblate planetary geometry, deep-space starfield, dynamic solar illumination, atmospheric limb scattering, and camera presets.

## Repository Structure

```text
jupiter-3d-simulation/
├── web/        # Standalone HTML/Three.js WebGL version (original)
├── python/     # Python OpenGL (PyGame + PyOpenGL + NumPy) desktop port
├── cpp/        # C++ OpenGL (GLFW + GLAD + GLM) native desktop port
├── .gitignore
└── README.md
```

## Quick Start

### 1. Web (`web/`)
Open `web/interactive_3d_jupiter_simulation.html` directly in any modern browser, or serve locally:
```bash
cd web
python3 -m http.server 8000
```

### 2. Python (`python/`)
```bash
cd python
pip install -r requirements.txt
python jupiter_simulation.py
```

### 3. C++ (`cpp/`)
Requires CMake (3.16+), a C++17 compiler, OpenGL 3.3+, GLFW, and GLM (GLAD loader included or fetched via CMake):
```bash
cd cpp
mkdir build && cd build
cmake ..
cmake --build .
./jupiter_simulation
```

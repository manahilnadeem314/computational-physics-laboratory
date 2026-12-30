# Mars Planet Simulation

An interactive Mars planetary simulation with procedural terrain, craters, polar frost, variable solar azimuth lighting, surface landmarks, and planetary telemetry.

## Repository Structure (4 Subfolders)

1. **`web/`** — Original standalone HTML/CSS/JavaScript canvas simulation (`interactive_3d_mars_planet_simulation.html`).
2. **`cpp-console/`** — Standard C++17 console/terminal simulation (`mars_simulation_console.cpp` + `CMakeLists.txt`).
3. **`cpp-sdl2/`** — C++17 SDL2 real-time windowed simulation (`mars_simulation_sdl2.cpp` + `CMakeLists.txt`).
4. **`python/`** — Python simulation module (`mars_simulation.py`) supporting ASCII/CLI rendering, optional Pillow image export, and optional interactive Pygame mode.

## Quick Start

### Web
Open `web/interactive_3d_mars_planet_simulation.html` in any modern web browser.

### C++ Console
```bash
cd cpp-console
cmake -B build && cmake --build build
./build/mars_console
```

### C++ SDL2
```bash
cd cpp-sdl2
cmake -B build && cmake --build build
./build/mars_sdl2
```

### Python
```bash
cd python
python3 mars_simulation.py
```

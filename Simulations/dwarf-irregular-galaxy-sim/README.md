# Dwarf Irregular Galaxy Simulation

An astrophysical visualization and simulation of a star-forming **dwarf irregular galaxy**, featuring:
- An elongated, tilted central bar/core of warm cream, gold, and white stars
- Pulsing H-II emission knots (star-forming nebulae) and young blue OB star associations
- Differential and chaotic irregular orbital motion with a reddish/amber outer halo
- Optional foreground Milky Way field stars and starburst presets

## Repository Structure

```text
dwarf-irregular-galaxy-sim/
├── README.md
├── .gitignore
├── web/
│   └── dwarf_irregular_galaxy_simulation.html   # Interactive HTML5 Canvas + JS simulation
├── python/
│   ├── galaxy_sim.py                            # Python simulation (interactive Matplotlib + CLI/PNG export)
│   ├── requirements.txt
│   └── README.md
└── cpp/
    ├── main.cpp                                 # C++17 simulation engine + PPM image/telemetry output
    ├── CMakeLists.txt
    └── README.md
```

## Quick Start

- **Web (`web/`)**: Open `web/dwarf_irregular_galaxy_simulation.html` directly in any modern web browser.
- **Python (`python/`)**: Install dependencies (`pip install -r requirements.txt`) and run `python galaxy_sim.py`.
- **C++ (`cpp/`)**: Build with CMake or `g++ -std=c++17 -O2 main.cpp -o galaxy_sim` and run `./galaxy_sim`.

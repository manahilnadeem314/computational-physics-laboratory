# Astrophysical Simulations

Interactive real-time simulations of compact and substellar astrophysical objects, including an **Emerald Magnetar**, a **Brown Dwarf**, and a **Quark Star**.

## Repository Structure

```text
astrophysical-simulations/
├── README.md
├── .gitignore
├── web/
│   ├── emerald_magnetar_simulation.html
│   ├── brown_dwarf_simulation.html
│   └── quark_star_simulation.html
├── python/
│   ├── brown_dwarf.py
│   └── requirements.txt
└── cpp/
    └── brown_dwarf.cpp
```

## Simulations Overview

- **Brown Dwarf (`web/brown_dwarf_simulation.html`, `python/brown_dwarf.py`, `cpp/brown_dwarf.cpp`)**
  - True 3D spherical lighting with limb darkening and localized horizon scattering.
  - Deep crimson-to-rust atmospheric bands with zonal wind shear.
  - Incandescent gold-orange convective rifts and an upper-right anticyclonic oval storm.
- **Emerald Magnetar (`web/emerald_magnetar_simulation.html`)**
  - Relativistic polar jets, twisted dipole/multipole magnetic field lines, and dynamic plasma corona in emerald and teal hues.
- **Quark Star (`web/quark_star_simulation.html`)**
  - Ultra-dense quark-gluon surface granulation, luminous surface filaments, and radiating blue-cyan limb corona.

## Running the Simulations

### Web (HTML5 Canvas)
Open any `.html` file inside `web/` directly in a modern browser—no build step or local server required.

### Python (Pygame + NumPy)
```bash
cd python
pip install -r requirements.txt
python brown_dwarf.py
```

**Controls:**
- `SPACE`: Pause / Resume rotation
- `LEFT / RIGHT`: Decrease / Increase rotation speed
- `UP / DOWN`: Adjust storm activity
- `W / S`: Adjust axial tilt

### C++ (SDL2)
```bash
cd cpp
g++ -O3 -std=c++17 brown_dwarf.cpp -o brown_dwarf $(sdl2-config --cflags --libs)
./brown_dwarf
```

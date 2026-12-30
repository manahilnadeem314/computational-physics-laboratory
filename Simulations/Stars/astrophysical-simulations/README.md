# Brown Dwarf

Interactive real-time simulation of a Brown Dwarf
## Repository Structure

## Simulations Overview

- **Brown Dwarf (`web/brown_dwarf_simulation.html`, `python/brown_dwarf.py`, `cpp/brown_dwarf.cpp`)**
  - True 3D spherical lighting with limb darkening and localized horizon scattering.
  - Deep crimson-to-rust atmospheric bands with zonal wind shear.
  - Incandescent gold-orange convective rifts and an upper-right anticyclonic oval storm.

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

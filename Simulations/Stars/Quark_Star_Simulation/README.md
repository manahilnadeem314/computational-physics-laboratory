# Quark Star Simulation

Interactive real-time 3D visualization of an ultra-dense **Quark Star** featuring strange-quark matter surface granulation, luminous plasma filaments, a fuzzy radiating blue-cyan limb corona, and drifting interstellar dust wisps.

## Repository Structure

```text
Quark_Star_Simulation/
├── README.md
├── .gitignore
├── web/
│   └── quark_star_simulation.html
├── python/
│   ├── quark_star.py
│   └── requirements.txt
└── cpp/
    └── quark_star.cpp
```

## Features

- **3D Spherical Quark Matter Rendering:** Granular strange-quark surface cells with rotational shear and depth shading.
- **Luminous Surface Filaments:** High-energy electromagnetic/gluon plasma veins pulsing across the crust.
- **Radiating Limb Corona:** Fuzzy, anisotropic blue-cyan plasma halo extending past the stellar limb.
- **Interactive Controls:** Real-time adjustment of spin speed, plasma/filament pulse, corona glow, and axial tilt.

## Running the Simulations

### Web (HTML5 Canvas)
Open `web/quark_star_simulation.html` directly in any modern web browser—no build step or local server required.

### Python (Pygame + NumPy)
```bash
cd python
pip install -r requirements.txt
python quark_star.py
```

**Controls:**
- `SPACE`: Pause / Resume rotation
- `LEFT / RIGHT`: Decrease / Increase rotation speed
- `UP / DOWN`: Adjust filament & plasma pulse intensity
- `W / S`: Adjust axial tilt

### C++ (SDL2)
```bash
cd cpp
g++ -O3 -std=c++17 quark_star.cpp -o quark_star $(sdl2-config --cflags --libs)
./quark_star
```

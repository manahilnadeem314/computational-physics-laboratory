# Jupiter 3D Simulation — Python (OpenGL)

Desktop OpenGL port of the Jupiter 3D Planet Simulation using **PyGame**, **PyOpenGL**, and **NumPy**, preserving the exact procedural GLSL cloud shaders, atmospheric limb glow, oblateness (`0.935`), axial tilt (`-2.5°`), starfield, smooth camera damping, and interactive controls.

## Installation

```bash
pip install -r requirements.txt
```

## Running

```bash
python jupiter_simulation.py
```

## Controls

| Input | Action |
| :--- | :--- |
| **Left Mouse Drag** | Orbit camera around Jupiter |
| **Mouse Wheel** | Zoom in / out |
| **Space** | Toggle auto-rotation (`ON` / `OFF`) |
| **Up / Down Arrows** | Increase / decrease rotation speed |
| **Left / Right Arrows** | Adjust Sun Azimuth (`-165°` to `+165°`) |
| **W / S** | Adjust Sun Elevation (`-45°` to `+75°`) |
| **A** | Toggle atmospheric limb glow (`ON` / `OFF`) |
| **H** | Toggle HUD overlay |
| **1 / 2 / 3 / 4** | Camera Presets: `Default`, `Great Red Spot`, `North Pole`, `Full Spin` |
| **Esc** | Quit |

# VENUS Simulation

Multi-language simulation of Venus featuring procedural Magellan-style radar and relief synthesis, retrograde rotation, sun angle lighting, atmospheric limb glow, toggleable sulfuric cloud veil, and feature presets.

## Repository Structure

- `web/` — Browser 3D simulation (`index.html`) using Three.js with sharp black-and-white controls, Calibri typography, unenclosed `VENUS` heading, bold black unboxed planet labels, circular feature buttons, and bottom-left coordinate/region readout.
- `cpp/` — C++17 procedural radar and relief renderer (`main.cpp`, `CMakeLists.txt`).
- `python/` — Interactive desktop simulation in Python (`venus_simulation.py`).

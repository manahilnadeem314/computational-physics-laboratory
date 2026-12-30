# Polaris Star System Simulation

GitHub-ready package based on the supplied Polaris HTML simulation.

## Files
- `index.html` — original interactive Three.js/Tailwind project, preserved unchanged.
- `python/polaris_star_system.py` — interactive Tkinter 2D educational adaptation.
- `cpp/polaris_star_system.cpp` — C++17 command-line SVG snapshot renderer.

## Browser version
Open `index.html` in a modern browser with an internet connection. Three.js and Tailwind are loaded from CDNs.

## Python version
Requires Python 3 and Tkinter:
```bash
python python/polaris_star_system.py
```
Drag to look around, scroll to zoom, click Polaris A or Polaris Ab for notes, and use the controls to change pulse speed, labels, and playback.

## C++ version
Requires a C++17 compiler:
```bash
cd cpp
g++ -std=c++17 -O2 polaris_star_system.cpp -o polaris_star_system
./polaris_star_system
```
Optional arguments: pulse phase, pulse scale, and label visibility:
```bash
./polaris_star_system 1.2 1.3 0
```
The program writes `polaris_snapshot.svg` in the current directory.

## Notes
The original HTML is the interactive 3D version. Python and C++ are separate educational adaptations, not line-by-line ports. Python is a 2D interactive schematic; C++ produces a static SVG snapshot. Star sizes, positions, and pulsation visuals are illustrative and not a physically scaled orbital or stellar-structure simulation. Displayed classification and distance labels are retained from the supplied project.

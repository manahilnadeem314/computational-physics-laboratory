# Sirius Star System Simulation

A GitHub-ready adaptation of the supplied interactive HTML project.

## Contents

- `index.html` — original Three.js/Tailwind browser simulation, preserved unchanged.
- `python/sirius_star_system.py` — standalone Tkinter 2D educational adaptation.
- `cpp/sirius_star_system.cpp` — C++17 command-line SVG snapshot renderer.

## Run the browser version

Open `index.html` in a modern browser with an internet connection. The page loads Three.js and Tailwind from CDNs.

## Run the Python version

Requires Python 3 and Tkinter (usually included with standard desktop Python installations):

```bash
python python/sirius_star_system.py
```

Drag to look around, scroll to zoom, click either star to show its notes, and use the controls to change glow, orbit speed, companion visibility, and playback.

## Build and run the C++ version

Requires a C++17 compiler:

```bash
cd cpp
g++ -std=c++17 -O2 sirius_star_system.cpp -o sirius_star_system
./sirius_star_system
```

Optional arguments are orbital angle in radians, glow scale, and companion visibility:

```bash
./sirius_star_system 1.2 1.4 0
```

The program writes `sirius_snapshot.svg` in the current directory. Open that SVG in a browser.

## Scientific and implementation notes

The HTML file is the original interactive 3D implementation. The Python and C++ versions are independent educational adaptations, not line-by-line ports of the Three.js renderer. The Python version is an interactive 2D schematic; the C++ version renders a static SVG snapshot. Star positions, sizes, and glow effects are illustrative and are not a scale-accurate orbital or radiative-transfer model. The displayed stellar classifications and approximate temperatures are informational labels from the supplied project.

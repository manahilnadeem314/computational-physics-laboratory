# Elementary Spinning Black Hole

A small, multi-language visualisation project showing an idealised rotating black hole, its dark central shadow, a blue accretion structure, a photon-ring-like rim, a diffuse lensing halo, and a twinkling background starfield.

## Implementations

- **Web:** HTML, CSS and JavaScript Canvas animation. Open `web/index.html` in a modern browser.
- **Python:** Tkinter Canvas animation using only the Python standard library. Run `python/main.py` with Python 3.
- **C++:** Standard-library C++17 renderer that writes numbered PPM image frames. Build with CMake or compile `cpp/src/main.cpp` directly. The output can be opened by common image viewers or converted into a video with an external tool.
- **MATLAB:** Animated figure using built-in graphics. Run `matlab/main.m` in MATLAB.

## Physics and scope

This is an **illustrative visual model**, not a numerical solution of the Kerr metric. The rotating disk, brightness asymmetry, halo, and star displacement are stylised visual effects. The labels identify familiar black-hole concepts, but the code does not integrate photon geodesics, calculate a Kerr shadow, or solve the Einstein field equations. Treat it as an introductory visualisation rather than a research-grade relativistic simulation.

## Suggested exploration

Try changing the spin rate, disk inclination, ring radii, and starfield density in each implementation. Keep a note of which changes are purely visual and which would require a physical model to justify.

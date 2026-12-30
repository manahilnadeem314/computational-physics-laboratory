# SGR-G Emerald Magnetar — 3D Web Simulation

A browser-based Three.js/WebGL visualization of a magnetar and its surrounding dipolar magnetosphere.

## Run
Open `web/index.html` in a modern browser with an internet connection. Three.js and Montserrat are loaded from CDNs.

## Interaction
- Drag to orbit the camera.
- Scroll to zoom.
- Adjust magnetic field strength, rotation rate, and polar outflow intensity.
- Pause or resume the animation; reset the camera view.

## Run the Python model

Requires Python 3.8+ and uses only the standard library.

```bash
python python/dipole_magnetosphere.py
python python/dipole_magnetosphere.py --output field_lines.csv --lines 32
```

The CSV contains field-line point coordinates and the corresponding ideal-dipole magnetic-field vector and magnitude, in stellar-radius units.

## Visual and scientific scope
The neutron star is represented by a shaded 3D sphere with procedural surface filaments and luminous active regions. Curved dipole field lines are generated as 3D tube geometry, and the two polar outflows are represented by layered tapered volumes. The simulation is an explanatory visualization, not a full general-relativistic magnetohydrodynamics solver. The field geometry is an idealized dipole; plasma, emission, and jet effects are illustrative.

The interface uses Montserrat Light (weight 300) for panel text and IBM Plex Mono for numerical readouts.

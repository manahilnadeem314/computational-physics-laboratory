# Ganymede 3D Moon Simulation — Python

This folder contains a Python implementation of the Ganymede 3D moon simulation, matching the procedural spherical noise, rayed icy craters, grooved sulci terrain, orbital camera math, and surface feature projection logic from `web/ganymede_3d_simulation.html`.

## Usage

Run a simulation step check and print visible surface feature projections:

```bash
python ganymede_simulation.py --steps 120
```

Export procedural equirectangular texture maps (`ganymede_albedo.ppm`, `ganymede_terrain_map.ppm`, `ganymede_bump.pgm`, `ganymede_roughness.pgm`):

```bash
python ganymede_simulation.py --export-textures --width 512 --height 256 --out-dir output
```

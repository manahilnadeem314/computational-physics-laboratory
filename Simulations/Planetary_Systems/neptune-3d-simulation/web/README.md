# Web Simulation (`web/`)

This folder contains the standalone browser simulation (`neptune_3d_simulation.html`) built with HTML5, CSS3, Three.js (`OrbitControls`), and an automatic 2D spherical canvas fallback when WebGL or external CDN scripts are unavailable.

## Usage
Open `neptune_3d_simulation.html` directly in a modern web browser or serve the `web/` directory with any static HTTP server:

```bash
python3 -m http.server --directory web 8080
```

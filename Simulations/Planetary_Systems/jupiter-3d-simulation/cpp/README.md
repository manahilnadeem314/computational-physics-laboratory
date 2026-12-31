# Jupiter 3D Simulation — C++ (OpenGL 3.3 Core)

Native C++17 / OpenGL 3.3 Core implementation of the Jupiter 3D Planet Simulation using **GLFW** and **GLM**. It faithfully reproduces the procedural GLSL Jovian cloud bands, zonal wind shear, Great Red Spot anticyclone, atmospheric limb scattering, deep-space starfield, oblateness (`0.935`), axial tilt (`-2.5°`), and damped spherical camera controls.

## Dependencies

- **CMake** >= 3.16
- **C++17** compiler (GCC, Clang, or MSVC)
- **OpenGL** 3.3+
- **GLFW3** (`libglfw3-dev` on Ubuntu/Debian, `brew install glfw` on macOS)
- **GLM** (`libglm-dev` on Ubuntu/Debian, `brew install glm` on macOS)

## Build & Run

```bash
mkdir build && cd build
cmake ..
cmake --build .
./jupiter_simulation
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
| **1 / 2 / 3 / 4** | Camera Presets: `Default`, `Great Red Spot`, `North Pole`, `Full Spin` |
| **Esc** | Quit |

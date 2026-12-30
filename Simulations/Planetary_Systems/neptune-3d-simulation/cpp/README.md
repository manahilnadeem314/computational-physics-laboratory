# C++ Simulation Engine (`cpp/`)

A standard C++17 simulation core modeling Neptune's rotation, axial tilt (`28.32°` default), ring radii (`1.55`, `1.82`, `2.15`), and retrograde Triton orbit (`23°` inclination).

## Build & Run

```bash
cmake -S . -B build
cmake --build build
./build/neptune_sim --steps 60 --dt 0.016 --speed 1.0 --tilt 28.32
```

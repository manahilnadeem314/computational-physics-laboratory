# Ganymede 3D Moon Simulation — C++17

This folder contains a self-contained C++17 implementation of the Ganymede simulation engine, procedural spherical noise, rayed icy craters, grooved sulci terrain, orbital camera kinematics, and PPM texture exporter.

## Build & Run

```bash
cmake -S . -B build
cmake --build build
./build/ganymede_sim --steps 120 --export-albedo --out ganymede_albedo.ppm
```

Or compile directly with `g++`:

```bash
g++ -std=c++17 -O2 ganymede_simulation.cpp -o ganymede_sim -lm
./ganymede_sim --steps 120
```

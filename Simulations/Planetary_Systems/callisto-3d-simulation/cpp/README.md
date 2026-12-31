# Callisto Simulation — C++17

A standalone C++17 simulation implementing Callisto's `Mulberry32` PRNG, 3D spherical value noise / fBm (`SphericalNoise`), surface albedo sampling, great-circle distances, and planetary spin steps.

## Build & Run

```bash
g++ -std=c++17 -O2 callisto_sim.cpp -o callisto_sim
./callisto_sim
```

Or using CMake:

```bash
cmake -B build && cmake --build build
./build/callisto_sim
```

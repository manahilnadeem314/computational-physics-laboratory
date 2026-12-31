# C++ Dwarf Irregular Galaxy Simulation

A dependency-free C++17 simulation engine that models the tilted irregular bar,
pulsing H-II knots, young blue clusters, and halo stars, exporting a PPM image
and CSV telemetry.

## Build & Run

### Using g++ / clang++

```bash
g++ -std=c++17 -O2 main.cpp -o galaxy_sim
./galaxy_sim --steps 60 --ppm galaxy_output.ppm --csv galaxy_telemetry.csv
```

### Using CMake

```bash
mkdir -p build && cd build
cmake ..
cmake --build .
./galaxy_sim
```

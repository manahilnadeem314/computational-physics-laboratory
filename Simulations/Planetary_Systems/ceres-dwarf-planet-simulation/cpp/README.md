# Ceres Dwarf Planet Simulation — C++ Edition

A standalone C++17 implementation of the Ceres procedural regolith, crater, scarp, and bright salt deposit generator.

## Build & Run

```bash
mkdir -p build && cd build
cmake ..
cmake --build .
./ceres_simulation --preset reference
./ceres_simulation --preset occator --export-ppm ceres_albedo.ppm
```

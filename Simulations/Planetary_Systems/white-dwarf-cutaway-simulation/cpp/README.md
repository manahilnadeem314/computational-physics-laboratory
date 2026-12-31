# C++ White Dwarf Cutaway Simulation

Standalone C++17 implementation of the white dwarf simulation physics, icosahedral mesh subdivision, 3D rotation, telemetry readouts, and ASCII cutaway renderer.

## Build & Run

```bash
mkdir -p build && cd build
cmake ..
cmake --build .
./white_dwarf_sim
```

Or compile directly with `g++` / `clang++`:

```bash
g++ -std=c++17 -O2 white_dwarf_sim.cpp -lm -o white_dwarf_sim
./white_dwarf_sim
```

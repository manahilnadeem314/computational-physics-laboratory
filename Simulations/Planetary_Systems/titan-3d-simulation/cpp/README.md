# C++ Simulation (`cpp/`)

A standalone C++17 simulation module mirroring the planetary state, solar illumination vector, coordinate projection, procedural terrain elevation sampling, and Cassini-Huygens landmark catalog from `web/titan_3d_simulation.html`.

## Build and Run

```bash
cmake -S . -B build
cmake --build build
./build/titan_sim --mode ir --sun 18 --haze 100 --speed 0.10
```

Or compile directly with `g++`:

```bash
g++ -std=c++17 -O2 src/main.cpp -o titan_sim
./titan_sim --mode haze --sun 35 --haze 140
```

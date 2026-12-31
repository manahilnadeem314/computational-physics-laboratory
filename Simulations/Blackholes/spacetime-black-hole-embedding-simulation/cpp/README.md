# Spacetime Black Hole Embedding Simulation (C++17)

A standalone C++17 simulation engine implementing the radial embedding profile y(r), event horizon ring geometry, and helical particle trajectory integration from the simulation.

## Build & Run

### Using CMake
```bash
mkdir -p build && cd build
cmake ..
cmake --build .
./black_hole_sim
```

### Using `g++` / `clang++` directly
```bash
g++ -std=c++17 -O2 main.cpp -o black_hole_sim -lm
./black_hole_sim
```

## Output
Running `./black_hole_sim` prints sample radial embedding depths `y(r)`, particle capture/flyby statuses, and writes `trajectories_cpp.csv` with `(particle_id, step_index, x, y, z, radius)` rows.

# C++ Simulation (`cpp/moon_formation_sim.cpp`)

A standalone C++17 simulation of all six Moon formation stages that renders monochrome ASCII previews to standard output and exports grayscale `.pgm` images (`stage_01.pgm`–`stage_06.pgm`).

## Build & Run

```bash
g++ -std=c++17 -O2 moon_formation_sim.cpp -o moon_formation_sim
./moon_formation_sim        # Render all 6 stages
./moon_formation_sim 2      # Render Stage 2 (Earth-Theia Impact)
```

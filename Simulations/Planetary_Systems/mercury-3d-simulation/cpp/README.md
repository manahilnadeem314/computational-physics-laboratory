# Mercury 3D Simulation — C++ (C++17)

Command-line 3D surface and terminator shading generator for Mercury, using the same seeded multi-scale crater field, bright ejecta rays, low-reflectance patches, lobate scarps, sun angle, and crater relief parameters as the web simulation.

## Build

```bash
cd cpp
cmake -B build
cmake --build build
```

Or compile directly without CMake:

```bash
g++ -std=c++17 -O2 -Wall -Wextra src/main.cpp -o mercury_sim
```

## Run

```bash
./mercury_sim --sun-angle 90 --bump-intensity 1.35 --mode reference --out mercury_surface.ppm
```

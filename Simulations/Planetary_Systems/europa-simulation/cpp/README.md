# Europa Simulation — C++17

## Build & Run (CMake)

```bash
cmake -S . -B build -DCMAKE_BUILD_TYPE=Release
cmake --build build
./build/europa_sim --tidal 0.5 --steps 10 --dt 0.1
```

Or compile directly with a C++17 compiler:

```bash
g++ -std=c++17 -O2 -Iinclude src/europa_sim.cpp src/main.cpp -o europa_sim
./europa_sim --test
```

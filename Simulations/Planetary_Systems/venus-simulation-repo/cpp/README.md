# VENUS Simulation — C++ Version

Standard C++17 procedural Magellan-style radar and elevation relief renderer that generates equirectangular PPM maps with configurable surface mode (`--radar` or `--relief`), sulfuric cloud veil (`--clouds`), rotation rate, sun angle, and limb glow.

## Build and Run

```bash
mkdir build && cd build
cmake ..
cmake --build .
./venus_sim --radar --clouds --out venus_output.ppm
```

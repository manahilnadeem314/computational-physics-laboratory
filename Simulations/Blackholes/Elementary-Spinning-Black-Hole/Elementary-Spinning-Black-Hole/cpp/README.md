# C++ implementation

Requires a C++17 compiler. The renderer uses only the C++ standard library and writes PPM frames to an `output` directory.

Build with CMake:

```bash
cmake -S . -B build
cmake --build build --config Release
```

Run the executable from this directory (or the generated build folder):

```bash
./build/elementary_black_hole
```

On Windows, the executable may be under `build/Release/`. The output is a sequence of `frame_0000.ppm`, etc. This implementation is an illustrative renderer, not a Kerr geodesic solver.

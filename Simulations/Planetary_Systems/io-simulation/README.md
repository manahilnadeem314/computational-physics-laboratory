# Io Volcanic Simulation

A repository containing the Io volcanic plume simulation across three folders:

- `web/` — Original browser simulation (`io_simulation.html`)
- `cpp/` — C++17 simulation engine and CLI runner (`CMakeLists.txt`, `include/io_sim.hpp`, `src/io_sim.cpp`, `src/main.cpp`)
- `python/` — Python simulation engine and CLI runner (`io_sim.py`, `main.py`, `README.md`)

## Quick Start

### Web
Open `web/io_simulation.html` in a modern web browser.

### C++
```bash
cd cpp
cmake -B build
cmake --build build
./build/io_sim
```

### Python
```bash
cd python
python main.py
```

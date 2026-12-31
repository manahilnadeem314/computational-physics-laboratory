# Lunar Phases Simulation

Interactive top-down orbital geometry and Earth-view lunar phase simulation across a 29.53-day synodic cycle (`29.530588` days), implemented across **Web**, **Python**, and **C++**.

## Repository Structure

```text
lunar-phases-simulation/
├── web/
│   └── lunar_phases_observation_notes.html   # Original standalone HTML/Canvas web simulation
├── python/
│   └── lunar_phases.py                       # Interactive Tkinter GUI simulation (stdlib only)
├── cpp/
│   ├── lunar_phases.cpp                      # Interactive C++17 simulation (stdlib only)
│   └── CMakeLists.txt                        # CMake build configuration
├── .gitignore
└── README.md
```

## Quick Start

### 1. Web (`web/`)
Open `web/lunar_phases_observation_notes.html` directly in any modern web browser.

### 2. Python (`python/`)
Requires Python 3.8+ with standard library `tkinter` support (no third-party packages required):
```bash
cd python
python3 lunar_phases.py
```

### 3. C++ (`cpp/`)
Compile with any C++17-compatible compiler (`g++`, `clang++`, or CMake):
```bash
cd cpp
g++ -std=c++17 -O2 lunar_phases.cpp -o lunar_phases
./lunar_phases
```
Or with CMake:
```bash
cd cpp
cmake -B build && cmake --build build
./build/lunar_phases
```

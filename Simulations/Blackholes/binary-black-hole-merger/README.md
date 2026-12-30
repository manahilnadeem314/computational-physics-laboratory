# Binary Black Hole Inspiral & Merger Simulation

An interactive real-time gravitational lensing and binary black hole merger simulation available in three implementations: **Web (WebGL2)**, **Python (ModernGL + Pygame)**, and **C++ (OpenGL 3.3 + GLFW)**.

## Repository Structure

```text
binary-black-hole-merger/
├── web/
│   └── index.html          # Standalone WebGL2 visualization with collapsible rectangular HUD
├── python/
│   ├── main.py             # GPU raymarched simulation with Pygame HUD & GW strain trace
│   └── requirements.txt    # Python dependencies (moderngl, pygame, numpy)
├── cpp/
│   ├── main.cpp            # Native C++17 / OpenGL 3.3 core raymarcher
│   └── CMakeLists.txt      # CMake build configuration
└── README.md
```

## Quick Start

### 1. Web Version (`web/`)
Open `web/index.html` directly in any modern WebGL2-enabled browser (Chrome, Edge, Firefox, Safari). No build step required.
- Press **`H`** or click **Hide / Controls** to toggle the rectangular control panel.

### 2. Python Version (`python/`)
```bash
cd python
pip install -r requirements.txt
python main.py
```

### 3. C++ Version (`cpp/`)
Requires CMake, a C++17 compiler, OpenGL, and GLFW3:
```bash
cd cpp
cmake -B build
cmake --build build
./build/bbh_merger
```

## Physics & Model Notes
- **Gravitational Lensing:** Real-time 124-step curved-spacetime raymarching with photon-ring lensing, relativistic Doppler beaming, and smooth horizon merging.
- **Orbital Dynamics:** Quadrupole-inspired radiation-reaction inspiral followed by an illustrative quasinormal-mode ringdown and gravitational-wave strain readout $h_+(t)$.

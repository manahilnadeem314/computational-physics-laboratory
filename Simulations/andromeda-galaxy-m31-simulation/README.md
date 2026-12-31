# Andromeda Galaxy (M31) Simulation

Multi-implementation repository for exploring the **Andromeda Galaxy (Messier 31)** simulation across Web, C++, and Python.

## Repository Structure

```text
andromeda-galaxy-m31-simulation/
├── .gitignore
├── README.md
├── web/
│   ├── index.html          # Original interactive browser simulation (as-is)
│   └── README.md
├── cpp/
│   ├── src/main.cpp        # C++17 simulation & ASCII projection
│   ├── Makefile
│   ├── CMakeLists.txt
│   └── README.md
└── python/
    ├── andromeda_sim.py    # Python 3 simulation (ASCII + optional matplotlib plot)
    ├── requirements.txt
    └── README.md
```

## Quick Start

- **Web (`web/index.html`)**: Open `web/index.html` in a browser for the interactive canvas view, camera presets (`Reference`, `Face-On`, `Edge-Tilted`), sliders, layer toggles, and clickable feature inspector.
- **C++ (`cpp/`)**: Run `make && ./andromeda_sim` inside `cpp/`.
- **Python (`python/`)**: Run `python3 andromeda_sim.py` inside `python/`.

## Uploading to GitHub

1. Create a new repository on GitHub.
2. Extract this folder and initialize Git inside `andromeda-galaxy-m31-simulation/`:
   ```bash
   git init
   git add .
   git commit -m "Initial commit: Andromeda Galaxy (M31) Web, C++, and Python simulations"
   git branch -M main
   git remote add origin https://github.com/<your-username>/<your-repo-name>.git
   git push -u origin main
   ```

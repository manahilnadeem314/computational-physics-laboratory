# White Dwarf Cutaway Simulation

An interactive white dwarf cutaway simulation modeling degenerate matter density scaling, core crystallization phase transitions (Coulomb liquid/plasma, partial crystallization, and BCC crystal lattice), envelope temperature, cutaway sector geometry, and a subdivided icosahedral 3D core mesh.

## Repository Structure

```text
white-dwarf-cutaway-simulation/
├── README.md
├── .gitignore
├── web/
│   └── white_dwarf_cutaway_simulation.html
├── cpp/
│   ├── README.md
│   ├── CMakeLists.txt
│   └── white_dwarf_sim.cpp
└── python/
    ├── README.md
    └── white_dwarf_sim.py
```

### Subfolders
- **`web/`**: Contains the standalone HTML5 Canvas + JavaScript simulation (`white_dwarf_cutaway_simulation.html`) as-is.
- **`cpp/`**: Standalone C++17 simulation engine with icosahedral core mesh subdivision, 3D rotation, telemetry calculation, and ASCII cutaway rendering.
- **`python/`**: Standalone Python 3 simulation engine with identical physics/mesh logic, CLI telemetry & ASCII cutaway rendering, and optional PNG/visual export support.

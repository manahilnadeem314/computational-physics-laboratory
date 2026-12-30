# Rigel — Blue Supergiant Field Study

A small multi-language repository based on the supplied **Rigel — Blue Supergiant Field Study** HTML visualization.

## Repository contents

```text
Rigel_Blue_Supergiant_Field_Study/
├── README.md
├── index.html                  # Original supplied Three.js study
├── python/
│   └── rigel_field_study.py    # Interactive Python/Tkinter edition
└── cpp/
    └── rigel_field_study.cpp   # Dependency-free C++17 SVG renderer
```

## 1. HTML edition

Open `index.html` in a modern browser. The original uses Three.js r128 and Tailwind via CDN, so an internet connection is needed for those libraries.

## 2. Python edition

Requirements: Python 3 with Tkinter.

```bash
python python/rigel_field_study.py
```

The Python version provides an interactive desktop view with:
- Procedural blue/cyan stellar surface patches and a starfield.
- Surface-motion speed control.
- Pause/resume.
- Show/hide the Rigel label.
- Drag-to-look and scroll-to-zoom.
- Click the photosphere or outer rim to change the field-note description.

On some Linux distributions, Tkinter may need to be installed separately (for example, the `python3-tk` package).

## 3. C++ edition

Requirements: a C++17 compiler such as GCC or Clang. No third-party C++ libraries are required.

Build:

```bash
g++ -std=c++17 -O2 cpp/rigel_field_study.cpp -o rigel_study
```

Render an SVG snapshot:

```bash
./rigel_study
```

Customize a frame:

```bash
./rigel_study --time 12 --speed 1.4 --yaw 0.6 --zoom 1.2 --output rigel_frame.svg
./rigel_study --time 24 --speed 0.8 --no-label --output rigel_frame_2.svg
```

Options:
- `--time`: simulation time used to offset the surface pattern.
- `--speed`: surface-pattern motion multiplier (0.2–2.5).
- `--yaw`: horizontal pattern/view offset in radians.
- `--zoom`: visual scale (0.65–1.8).
- `--no-label`: hide the RIGEL title.
- `--output`: output SVG path.

The C++ program renders a static SVG frame per run. It is not a real-time GUI and does not reproduce browser drag/zoom interactions.

## Scientific scope and limitations

The visual represents Rigel as a blue-white B8 Ia supergiant and uses the descriptive values and interface concepts in the supplied HTML study, including an approximate temperature of 12,100 K and a photosphere described as nearly eighty solar widths across.

The blue/cyan surface pattern is procedural artwork designed to communicate a dynamic stellar surface. It is **not** a numerical simulation of Rigel's actual convection, magnetohydrodynamics, radiation transport, stellar winds, or time-variable temperature. The temperature display is a contextual readout, not a measured or model-derived prediction. The visual should therefore be described as an educational visualization, not a physically validated stellar-physics simulation.

## Suggested GitHub setup

Use the supplied HTML file as `index.html` at the repository root, then add the `python/`, `cpp/`, and `README.md` files from this package. Keep the original HTML content unchanged unless you intend to revise it.

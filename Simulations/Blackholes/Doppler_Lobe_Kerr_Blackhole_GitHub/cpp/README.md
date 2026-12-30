# C++ implementation — Doppler Lobe Kerr-Blackhole

A native C++17 CPU renderer, built independently from the browser version. The program writes numbered BMP frames and a preview image.

## Build with MinGW-w64 on Windows

Install MinGW-w64 and make sure `g++` works from Command Prompt. Open this `cpp` folder and run:

```bash
g++ -O3 -std=c++17 -Wall -Wextra -pedantic src/main.cpp -o doppler_kerr.exe
```

Or double-click `build_windows.bat`.

## Render a short animation

```bash
doppler_kerr.exe --width 480 --height 270 --frames 48 --fps 24 --output frames
```

Or double-click `run_example.bat` after building.

The output directory contains `preview.bmp`, `frame_0000.bmp`, `frame_0001.bmp`, and `render-info.txt`.

## Parameters

- `--spin 0.92` — dimensionless spin parameter, from 0 to 0.995.
- `--jet 0.0` — polar jet power, from 0 to 1.5 (default zero).
- `--amber 0.62` — amber colour blend, from 0 to 1.
- `--lobe 1.25` — Doppler lobe intensity, from 0 to 2.
- `--inclination 85` — viewing inclination in degrees, from 65 to 90.
- `--width 480 --height 270` — output resolution.
- `--frames 48 --fps 24` — sequence length and playback rate.
- `--output frames` — output folder.

You can combine them, for example:

```bash
doppler_kerr.exe --spin 0.92 --jet 0.75 --amber 0.62 --lobe 1.4 --frames 48 --fps 24 --output jet_frames
```

## Optional MP4 conversion

If FFmpeg is separately installed, run:

```bash
ffmpeg -framerate 24 -i frames/frame_%04d.bmp -c:v libx264 -pix_fmt yuv420p Doppler_Lobe_Kerr_CPP.mp4
```

## Physical model and limitations

The renderer uses an approximate ray update with an effective weak-field gravitational deflection term and a heuristic Lense–Thirring-like frame-dragging contribution. It calculates a Kerr-inspired outer-horizon reference and prograde ISCO radius, then uses procedural disk emission, Doppler weighting, a moving specular-like highlight, and optional polar jets.

It does **not** numerically integrate the full Kerr null-geodesic equations in Boyer–Lindquist coordinates, solve magnetohydrodynamics, or perform full radiative transfer. The visual ring lanes, shine, star twinkling, and jet structure are artistic/procedural treatments. It is suitable as an educational computational visualization, not as a research-grade GR solver or an observational prediction.

The faster animation cadence represents visual time. It does not mean the dimensionless Kerr spin parameter has been physically increased.

## Relationship to the web version

The HTML version is the browser-based interactive presentation, using JavaScript and WebGL2/GLSL. This native C++ version is an independent CPU implementation that reproduces the main concepts and appearance at a lower resolution. They are related visualizations, not pixel-identical or numerically equivalent implementations.

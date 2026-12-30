# Time Dilation & Clock Comparator

An interactive Schwarzschild-spacetime clock comparison experiment, presented as a browser simulation with numerical companion implementations in Python, C++17, and MATLAB.

## Project layout

```text
Time_Dilation_Clock_Comparator/
├── web/
│   └── index.html
├── python/
│   └── time_dilation.py
├── cpp/
│   ├── CMakeLists.txt
│   └── src/main.cpp
├── matlab/
│   └── time_dilation.m
└── README.md
```

## Physics model

The browser visualization uses Schwarzschild-radius units, with the event horizon at `r = r_s`. For a static observer held at radius `r`, the gravitational time-dilation factor is

`dτ/dt = sqrt(1 - r_s/r)`.

For a radial geodesic released from rest at infinity, the Schwarzschild-coordinate relation is

`dτ/dt = 1 - r_s/r`.

Here `t` is the time coordinate measured by a distant observer and `τ` is the probe clock's accumulated proper time. The displayed clock lag is `t - τ`.

The infall animation in the browser and companion numerical scripts uses a deliberately simplified radial drift rule to make the approach visible and controllable. It is **not** a full numerical integration of the exact radial geodesic equation. The clock-rate relation above is kept separate from that illustrative trajectory rule.

## Run the browser simulation

Open `web/index.html` in a modern browser. The page loads Tailwind CSS and the Montserrat font from their public CDNs, so an internet connection is needed for those external resources. The simulation canvas and controls are implemented in the page.

## Run the Python model

Python 3.9+; no third-party packages are required.

```bash
python python/time_dilation.py --mode hover --radius 2.0 --duration 30
python python/time_dilation.py --mode infall --radius 4.5 --duration 30 --output infall.csv
```

The script writes a CSV containing coordinate time, proper time, radius, instantaneous rate, and clock lag.

## Run the C++ model

Requires a C++17 compiler.

```bash
cmake -S cpp -B build
cmake --build build
./build/time_dilation --mode hover --radius 2.0 --duration 30
```

On Windows, the executable is typically `build\Debug\time_dilation.exe` when using a multi-configuration generator.

## Run the MATLAB model

Open `matlab/time_dilation.m` in MATLAB and run it. It writes `time_dilation_output.csv` and creates plots of the clock readings and probe trajectory/rate.

## Numerical assumptions and limitations

- The spacetime is non-rotating and described by the Schwarzschild solution.
- Radius is expressed in units of the Schwarzschild radius.
- The hovering observer is idealized as being held at a fixed radius; the required acceleration becomes unbounded as the horizon is approached.
- The infall path uses a visualization-oriented drift prescription rather than a high-accuracy geodesic solver.
- The browser version is an educational visualization, not a precision relativistic navigation or research code.

## GitHub Pages

In the repository, open **Settings → Pages**. Select the `main` branch and `/ (root)` only if you move `web/index.html` to the repository root. With the structure above, the simplest setup is to set the Pages source to `main` and `/docs` after copying `web/index.html` into a `docs/` directory, or keep the project structure and link directly to the HTML file in the repository. For a clean Pages deployment, create `docs/index.html` as a copy of `web/index.html`, then select `main` and `/docs`.

## Reproducibility

The Python, C++, and MATLAB companions implement the same clock-rate equations and the same simplified infall drift prescription. Their CSV outputs can be compared for matching parameter values and time steps.

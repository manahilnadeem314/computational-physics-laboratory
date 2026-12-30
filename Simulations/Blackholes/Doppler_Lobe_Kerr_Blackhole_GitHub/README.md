# Doppler Lobe Kerr-Blackhole

An interactive WebGL2 visualization of a spinning, Kerr-inspired black-hole scene, paired with an independently written C++17 CPU renderer.

## Project structure

- `web/index.html` — main interactive browser visualization.
- `docs/index.html` — identical copy prepared for GitHub Pages deployment from the `/docs` folder.
- `cpp/src/main.cpp` — native C++17 renderer that writes numbered BMP frames and a preview image.
- `cpp/README.md` — C++ build instructions, parameters, and model limitations.
- `cpp/CMakeLists.txt` — CMake build configuration.

## Browser version

Open `web/index.html` in a WebGL2-capable browser. The control panel includes polar jet power, disk inclination, Doppler lobe intensity, amber ring mix, and pointer-driven camera controls.

## C++ version

From the `cpp` directory, compile with a C++17 compiler:

```bash
g++ -O3 -std=c++17 -Wall -Wextra -pedantic src/main.cpp -o doppler_kerr
```

Then render a short sequence:

```bash
./doppler_kerr --width 480 --height 270 --frames 48 --fps 24 --output frames
```

On Windows, the executable name can be `doppler_kerr.exe`.

## Physics and computational approach

The browser visualization combines an effective-potential ray-bending approximation, procedural accretion-disk emission, a relativistic Doppler-beaming-inspired brightness weighting, and an animated starfield. The C++ program is a separate CPU implementation of the scene and exports image frames.

This is an educational visualization, not a full numerical solution of Kerr null geodesics, general-relativistic magnetohydrodynamics, or radiative transfer. The visual appearance and some physical effects are represented using approximations; see `cpp/README.md` for further details.

## GitHub Pages

To publish the browser version, open **Settings → Pages**, choose **Deploy from a branch**, select `main` and `/docs`, then save. The `docs/index.html` file is already included for this purpose.

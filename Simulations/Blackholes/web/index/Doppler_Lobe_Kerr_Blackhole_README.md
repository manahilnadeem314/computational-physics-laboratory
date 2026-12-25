# Doppler Lobe Kerr-Blackhole

A self-contained WebGL2 visualization of a stylized Kerr black-hole scene.

## Run

Open `index.html` in a modern browser with WebGL2 enabled. The Google Fonts used by the control panel require an internet connection; system fallbacks are provided.

## Controls

- **Polar Jet Power** — controls the bipolar outflows (default: 0.00).
- **Disk Inclination** — changes the viewing angle.
- **Doppler Lobe Intensity** — adjusts the bright approaching-side lobe.
- **Amber Ring Mix** — adjusts the balance of the disk's warm bands.
- **Cursor Glide & Hover** — enables pointer-driven camera movement.
- **Hover Tilt / Zoom** — adjusts pointer response.
- **Match / Reset** — restores the intended showcase framing or default state.

## Rendering notes

This build adds a moving specular highlight to the inner accretion disk, faster animated disk circulation, and a procedural spherical starfield with independent twinkling. The control panel uses Montserrat Light for its title and labels and Share Tech Mono for numerical readouts.

The source shader uses an effective-potential ray-bending approximation and procedural emission. It is a real-time educational visualization, not a full integration of exact Kerr null geodesics or a general-relativistic magnetohydrodynamics solver. The dimensionless spin parameter remains fixed at `a/M = 0.92`; the faster setting changes the visual animation rate, not the physical Kerr parameter.

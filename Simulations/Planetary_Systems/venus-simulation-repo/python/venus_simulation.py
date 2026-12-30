"""
VENUS Planet Simulation (Python)
Synthesizes procedural Magellan-style radar and elevation relief textures for Venus,
including retrograde rotation, sun lighting angle, atmospheric limb glow,
toggleable sulfuric cloud veil, and feature presets.

Dependencies:
    pip install numpy pillow
"""

import math
import tkinter as tk
from tkinter import ttk
import numpy as np
from PIL import Image, ImageTk


def make_perm_table(seed: int = 42) -> np.ndarray:
    rng = np.random.default_rng(seed)
    perm = np.arange(256, dtype=np.int32)
    rng.shuffle(perm)
    return np.concatenate([perm, perm])


PERM = make_perm_table(137)


def fade(t: np.ndarray) -> np.ndarray:
    return t * t * t * (t * (t * 6.0 - 15.0) + 10.0)


def value_noise_3d(x: np.ndarray, y: np.ndarray, z: np.ndarray) -> np.ndarray:
    ix = np.floor(x).astype(np.int32) & 255
    iy = np.floor(y).astype(np.int32) & 255
    iz = np.floor(z).astype(np.int32) & 255

    fx = x - np.floor(x)
    fy = y - np.floor(y)
    fz = z - np.floor(z)

    u = fade(fx)
    v = fade(fy)
    w = fade(fz)

    def h(a, b, c):
        return PERM[(PERM[(PERM[a & 255] + (b & 255)) & 255] + (c & 255)) & 255] / 255.0

    n000 = h(ix, iy, iz)
    n100 = h(ix + 1, iy, iz)
    n010 = h(ix, iy + 1, iz)
    n110 = h(ix + 1, iy + 1, iz)
    n001 = h(ix, iy, iz + 1)
    n101 = h(ix + 1, iy, iz + 1)
    n011 = h(ix, iy + 1, iz + 1)
    n111 = h(ix + 1, iy + 1, iz + 1)

    nx00 = n000 + (n100 - n000) * u
    nx10 = n010 + (n110 - n010) * u
    nx01 = n001 + (n101 - n001) * u
    nx11 = n011 + (n111 - n011) * u

    nxy0 = nx00 + (nx10 - nx00) * v
    nxy1 = nx01 + (nx11 - nx01) * v

    return nxy0 + (nxy1 - nxy0) * w


def fbm_3d(x: np.ndarray, y: np.ndarray, z: np.ndarray, octaves: int = 4) -> np.ndarray:
    acc = np.zeros_like(x, dtype=np.float32)
    amp = 0.5
    freq = 1.0
    for _ in range(octaves):
        acc += amp * value_noise_3d(x * freq, y * freq, z * freq)
        freq *= 2.05
        amp *= 0.5
    return acc


def ridged_3d(x: np.ndarray, y: np.ndarray, z: np.ndarray, octaves: int = 3) -> np.ndarray:
    acc = np.zeros_like(x, dtype=np.float32)
    amp = 0.5
    freq = 1.0
    for _ in range(octaves):
        n = 1.0 - np.abs(value_noise_3d(x * freq, y * freq, z * freq) * 2.0 - 1.0)
        acc += (n * n) * amp
        freq *= 2.1
        amp *= 0.5
    return acc


def build_surface_map(width: int = 240, height: int = 120, mode: str = "radar") -> np.ndarray:
    us = np.linspace(0.0, 1.0, width, endpoint=False, dtype=np.float32)[None, :]
    vs = np.linspace(0.0, 1.0, height, endpoint=False, dtype=np.float32)[:, None]

    theta = us * (2.0 * math.pi)
    phi = (1.0 - vs) * math.pi

    sin_phi = np.sin(phi)
    cos_phi = np.cos(phi)

    nx = sin_phi * np.cos(theta)
    ny = cos_phi * np.ones_like(theta)
    nz = sin_phi * np.sin(theta)

    base = fbm_3d(nx * 2.6, ny * 2.6, nz * 2.6, octaves=4)
    ridges = ridged_3d(nx * 4.0 + base * 1.3, ny * 4.0, nz * 4.0 - base * 1.1, octaves=3)

    rift_wave = np.sin(theta * 2.0 + base * 4.0) * 0.16
    rift_factor = np.clip(1.0 - np.abs(ny - rift_wave) / 0.24, 0.0, 1.0)

    tessera_field = fbm_3d(nx * 3.1 + 4.5, ny * 3.1 - 2.1, nz * 3.1 + 1.7, octaves=3)
    tessera_mask = np.clip((tessera_field - 0.52) / 0.48, 0.0, 1.0) ** 1.4

    basin_field = value_noise_3d(nx * 5.0 - 3.2, ny * 5.0 + 1.8, nz * 5.0 - 4.4)
    basin_mask = np.where(basin_field < 0.24, (0.24 - basin_field) / 0.24, 0.0)

    ret = np.clip(
        base * 0.58 + ridges * 0.35 + tessera_mask * 0.42 - basin_mask * 0.45 - rift_factor * 0.15,
        0.0,
        1.0,
    )

    if mode == "radar":
        r = 56.0 + ret * 199.0
        g = 22.0 + (ret ** 1.15) * 182.0
        b = 6.0 + (ret ** 2.2) * 86.0
    else:
        r = 42.0 + ret * 213.0
        g = 34.0 + (ret ** 0.95) * 204.0
        b = 18.0 + (ret ** 1.6) * 145.0

    rgb = np.stack([r, g, b], axis=-1)
    return np.clip(rgb, 0, 255).astype(np.uint8)


class VenusSimulationApp:
    FEATURES = {
        "overview": {
            "label": "Global",
            "lat": 0.0,
            "lon": 0.0,
            "desc": "Drag to orbit smoothly or select a radar feature to inspect tesserae, chasmata, and volcanic plains.",
        },
        "tesserae": {
            "label": "Highland Tesserae",
            "lat": 28.0,
            "lon": 24.0,
            "desc": "Highland Tesserae: Complex radar-bright fractured plateaus elevated above surrounding volcanic plains.",
        },
        "chasma": {
            "label": "Rift Chasma",
            "lat": -10.0,
            "lon": 48.0,
            "desc": "Rift Chasma: Deep tectonic trough belts and extensional fault valleys cutting across equatorial terrain.",
        },
        "plains": {
            "label": "Volcanic Plains",
            "lat": -24.0,
            "lon": -35.0,
            "desc": "Volcanic Plains: Broad basaltic lowlands and shield fields shaped by extensive lava flooding.",
        },
    }

    def __init__(self, root: tk.Tk):
        self.root = root
        self.root.title("VENUS")
        self.root.configure(bg="#000000")
        self.root.geometry("1080x720")

        self.mode = "radar"
        self.clouds_enabled = False
        self.rotation_rate = -0.06
        self.sun_angle_deg = 38.0
        self.limb_glow = 0.75
        self.show_labels = True
        self.view_lat = 0.0
        self.view_lon = 0.0
        self.spin_phase = 0.0
        self.drag_start = None

        self.tex_h, self.tex_w = 120, 240
        self.surface_rgb = build_surface_map(self.tex_w, self.tex_h, self.mode)
        self.cloud_alpha = self._build_cloud_alpha(self.tex_w, self.tex_h)

        # Precompute disk projection grid (360x360)
        self.disk_size = 360
        ys, xs = np.mgrid[0:self.disk_size, 0:self.disk_size].astype(np.float32)
        cx = (self.disk_size - 1) * 0.5
        cy = (self.disk_size - 1) * 0.5
        radius = self.disk_size * 0.44
        self.nx = (xs - cx) / radius
        self.ny = (cy - ys) / radius
        r2 = self.nx * self.nx + self.ny * self.ny
        self.inside = r2 <= 1.0
        self.nz = np.where(self.inside, np.sqrt(np.maximum(0.0, 1.0 - r2)), 0.0)
        self.rim_factor = np.clip(r2, 0.0, 1.0) ** 2.6

        self._build_ui()
        self._tick()

    def _build_cloud_alpha(self, width: int, height: int) -> np.ndarray:
        us = np.linspace(0.0, 1.0, width, endpoint=False, dtype=np.float32)[None, :]
        vs = np.linspace(0.0, 1.0, height, endpoint=False, dtype=np.float32)[:, None]
        theta = us * (2.0 * math.pi)
        phi = (1.0 - vs) * math.pi
        sin_phi = np.sin(phi)
        cos_phi = np.cos(phi)
        chevron = np.sin(theta * 2.0 + cos_phi * 3.2) * 0.12
        n = fbm_3d(
            sin_phi * np.cos(theta + chevron) * 3.0,
            cos_phi * 5.2,
            sin_phi * np.sin(theta + chevron) * 3.0,
            octaves=3,
        )
        return np.clip((n - 0.34) * 1.55, 0.0, 1.0) * 0.42

    def _build_ui(self):
        title_lbl = tk.Label(
            self.root,
            text="VENUS",
            font=("Calibri", 36, "bold"),
            fg="#ffffff",
            bg="#000000",
        )
        title_lbl.place(x=24, y=18)

        self.canvas = tk.Canvas(
            self.root,
            width=680,
            height=520,
            bg="#000000",
            highlightthickness=0,
        )
        self.canvas.place(x=24, y=86)
        self.canvas.bind("<ButtonPress-1>", self._on_press)
        self.canvas.bind("<B1-Motion>", self._on_drag)

        panel = tk.Frame(self.root, bg="#000000", highlightbackground="#ffffff", highlightthickness=1, padx=14, pady=14)
        panel.place(x=730, y=24, width=324, height=580)

        tk.Label(panel, text="SURFACE VIEW MODE", font=("Calibri", 10, "bold"), fg="#ffffff", bg="#000000").pack(anchor="w")
        mode_row = tk.Frame(panel, bg="#000000")
        mode_row.pack(fill="x", pady=(6, 8))
        tk.Button(mode_row, text="RADAR SURFACE", font=("Calibri", 10), fg="#ffffff", bg="#000000", relief="solid", bd=1, command=lambda: self._set_mode("radar")).pack(side="left", expand=True, fill="x", padx=(0, 4))
        tk.Button(mode_row, text="RELIEF TINT", font=("Calibri", 10), fg="#ffffff", bg="#000000", relief="solid", bd=1, command=lambda: self._set_mode("relief")).pack(side="left", expand=True, fill="x", padx=(4, 0))

        tk.Checkbutton(
            panel,
            text="Sulfuric Cloud Veil",
            font=("Calibri", 11),
            fg="#ffffff",
            bg="#000000",
            selectcolor="#000000",
            activebackground="#000000",
            activeforeground="#ffffff",
            command=self._toggle_clouds,
        ).pack(anchor="w", pady=(2, 12))

        tk.Label(panel, text="ROTATION AND MOTION", font=("Calibri", 10, "bold"), fg="#ffffff", bg="#000000").pack(anchor="w")
        rot_row = tk.Frame(panel, bg="#000000")
        rot_row.pack(fill="x", pady=(6, 6))
        tk.Button(rot_row, text="RETROGRADE SLOW", font=("Calibri", 10), fg="#ffffff", bg="#000000", relief="solid", bd=1, command=lambda: self._set_rotation(-0.06)).pack(side="left", expand=True, fill="x", padx=(0, 4))
        tk.Button(rot_row, text="SHOWCASE SPIN", font=("Calibri", 10), fg="#ffffff", bg="#000000", relief="solid", bd=1, command=lambda: self._set_rotation(0.35)).pack(side="left", expand=True, fill="x", padx=(4, 0))

        self.rot_scale = tk.Scale(panel, from_=-1.0, to=1.0, resolution=0.02, orient="horizontal", label="Rotation Rate", fg="#ffffff", bg="#000000", troughcolor="#222222", highlightthickness=0, command=lambda v: setattr(self, "rotation_rate", float(v)))
        self.rot_scale.set(self.rotation_rate)
        self.rot_scale.pack(fill="x")

        self.sun_scale = tk.Scale(panel, from_=-180, to=180, resolution=1, orient="horizontal", label="Sun Light Angle", fg="#ffffff", bg="#000000", troughcolor="#222222", highlightthickness=0, command=lambda v: setattr(self, "sun_angle_deg", float(v)))
        self.sun_scale.set(self.sun_angle_deg)
        self.sun_scale.pack(fill="x")

        self.limb_scale = tk.Scale(panel, from_=0, to=100, resolution=1, orient="horizontal", label="Atmospheric Limb Glow (%)", fg="#ffffff", bg="#000000", troughcolor="#222222", highlightthickness=0, command=lambda v: setattr(self, "limb_glow", float(v) / 100.0))
        self.limb_scale.set(int(self.limb_glow * 100))
        self.limb_scale.pack(fill="x", pady=(0, 10))

        tk.Label(panel, text="RADAR FEATURES", font=("Calibri", 10, "bold"), fg="#ffffff", bg="#000000").pack(anchor="w", pady=(4, 6))
        preset_frame = tk.Frame(panel, bg="#000000")
        preset_frame.pack(fill="x")
        for key, item in self.FEATURES.items():
            btn = tk.Button(
                preset_frame,
                text=item["label"],
                font=("Calibri", 9, "bold"),
                fg="#ffffff",
                bg="#000000",
                relief="solid",
                bd=1,
                width=14,
                height=3,
                command=lambda k=key: self._select_feature(k),
            )
            btn.pack(side="left", padx=2, pady=2)

        self.coord_var = tk.StringVar(value="0°N, 0°E")
        self.desc_var = tk.StringVar(value=self.FEATURES["overview"]["desc"])

        tk.Label(self.root, textvariable=self.coord_var, font=("Calibri", 11, "bold"), fg="#ffffff", bg="#000000").place(x=24, y=624)
        tk.Label(self.root, textvariable=self.desc_var, font=("Calibri", 10), fg="#ffffff", bg="#000000", wraplength=660, justify="left").place(x=24, y=648)

    def _set_mode(self, mode: str):
        self.mode = mode
        self.surface_rgb = build_surface_map(self.tex_w, self.tex_h, mode)

    def _toggle_clouds(self):
        self.clouds_enabled = not self.clouds_enabled

    def _set_rotation(self, rate: float):
        self.rotation_rate = rate
        self.rot_scale.set(rate)

    def _select_feature(self, key: str):
        item = self.FEATURES[key]
        self.view_lat = item["lat"]
        self.view_lon = item["lon"]
        self.desc_var.set(item["desc"])

    def _on_press(self, event):
        self.drag_start = (event.x, event.y)

    def _on_drag(self, event):
        if not self.drag_start:
            return
        dx = event.x - self.drag_start[0]
        dy = event.y - self.drag_start[1]
        self.drag_start = (event.x, event.y)
        self.view_lon -= dx * 0.45
        self.view_lat = max(-85.0, min(85.0, self.view_lat + dy * 0.45))

    def _render_frame(self):
        lat_rad = math.radians(self.view_lat)
        lon_rad = math.radians(self.view_lon) + self.spin_phase

        # Rotate view ray (nx, ny, nz) into world coordinates
        cos_lat, sin_lat = math.cos(lat_rad), math.sin(lat_rad)
        cos_lon, sin_lon = math.cos(lon_rad), math.sin(lon_rad)

        y_rot = self.ny * cos_lat + self.nz * sin_lat
        z_tmp = -self.ny * sin_lat + self.nz * cos_lat
        x_rot = self.nx * cos_lon + z_tmp * sin_lon
        z_rot = -self.nx * sin_lon + z_tmp * cos_lon

        u = (np.arctan2(z_rot, x_rot) / (2.0 * math.pi)) % 1.0
        v = 1.0 - (np.arccos(np.clip(y_rot, -1.0, 1.0)) / math.pi)

        tx = np.clip((u * self.tex_w).astype(np.int32), 0, self.tex_w - 1)
        ty = np.clip((v * self.tex_h).astype(np.int32), 0, self.tex_h - 1)

        img_arr = self.surface_rgb[ty, tx].astype(np.float32)

        if self.clouds_enabled:
            c_u = ((u + self.spin_phase * 0.15) % 1.0)
            c_tx = np.clip((c_u * self.tex_w).astype(np.int32), 0, self.tex_w - 1)
            alpha = self.cloud_alpha[ty, c_tx][..., None]
            cloud_col = np.array([246.0, 214.0, 148.0], dtype=np.float32)
            img_arr = img_arr * (1.0 - alpha) + cloud_col * alpha

        sun_rad = math.radians(self.sun_angle_deg)
        sun_dir = np.array([math.sin(sun_rad) * 0.85, 0.28, math.cos(sun_rad) * 0.85], dtype=np.float32)
        sun_dir /= np.linalg.norm(sun_dir)

        ndotl = np.clip(
            self.nx * sun_dir[0] + self.ny * sun_dir[1] + self.nz * sun_dir[2],
            0.0,
            1.0,
        )
        shade = (0.28 + 0.92 * ndotl)[..., None]
        limb = (self.rim_factor * self.limb_glow * 70.0)[..., None]

        out = np.clip(img_arr * shade + limb, 0, 255).astype(np.uint8)
        out[~self.inside] = 0

        pil_img = Image.fromarray(out, mode="RGB").resize((460, 460), Image.Resampling.BILINEAR)
        self.tk_img = ImageTk.PhotoImage(pil_img)

        self.canvas.delete("all")
        self.canvas.create_image(340, 250, image=self.tk_img)

        if self.show_labels:
            for key, item in self.FEATURES.items():
                if key == "overview":
                    continue
                f_lat = math.radians(item["lat"])
                f_lon = math.radians(item["lon"]) - lon_rad
                fx = math.cos(f_lat) * math.cos(f_lon)
                fy = math.sin(f_lat)
                fz = math.cos(f_lat) * math.sin(f_lon)
                if fz > 0.05:
                    sx = 340 + fx * (460 * 0.44)
                    sy = 250 - fy * (460 * 0.44)
                    self.canvas.create_text(
                        sx,
                        sy,
                        text=item["label"],
                        fill="#000000",
                        font=("Calibri", 10, "bold"),
                    )

        lat_hem = "N" if self.view_lat >= 0 else "S"
        lon_norm = ((self.view_lon + 180.0) % 360.0) - 180.0
        lon_hem = "E" if lon_norm >= 0 else "W"
        self.coord_var.set(f"{abs(self.view_lat):.0f}°{lat_hem}, {abs(lon_norm):.0f}°{lon_hem}")

    def _tick(self):
        self.spin_phase += self.rotation_rate * 0.03
        self._render_frame()
        self.root.after(40, self._tick)


def main():
    root = tk.Tk()
    app = VenusSimulationApp(root)
    root.mainloop()


if __name__ == "__main__":
    main()

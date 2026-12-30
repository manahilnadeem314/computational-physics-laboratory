"""
BW Formation of the Moon - Python Simulation
Simulates the six stages of Moon formation in a black-and-white tkinter GUI:
1. Proto-Earth
2. Earth-Theia Impact
3. Debris Ring Around Earth
4. Debris Coalesces
5. Earth and Moon Fully Formed
6. Present Day
"""

import math
import random
import tkinter as tk

STAGES = [
    {
        "title": "Proto-Earth",
        "description": (
            "An early molten Earth with hot interior patches and dark cooling crust "
            "rotating in space before a giant collision."
        ),
        "points": [
            "Dark crust broken by bright thermal fissures",
            "Steady axial rotation",
            "Initial state from the reference diagram",
        ],
    },
    {
        "title": "Earth-Theia Impact",
        "description": (
            "A Mars-sized body (Theia) strikes Proto-Earth at an angle, sending out "
            "an impact burst and rocky debris."
        ),
        "points": [
            "Oblique collision between Theia and Proto-Earth",
            "Expanding impact ring and ejected fragments",
            "Intense heating across both bodies",
        ],
    },
    {
        "title": "Debris Ring Around Earth",
        "description": (
            "Ejected rock and hot material form a tilted ring orbiting a glowing, "
            "heated Earth."
        ),
        "points": [
            "Tilted ring of fine dust and larger rock clasts",
            "Bright thermal core and mottled surface on Earth",
            "Continuous orbital motion around the planet",
        ],
    },
    {
        "title": "Debris Coalesces",
        "description": (
            "Material in orbit gathers together into a growing Moon while Earth cools "
            "and a banded ring remains."
        ),
        "points": [
            "Accreting Moon moving along the outer ring path",
            "Concentric ring bands and drifting fragments",
            "Gradual cooling of Earth's outer surface",
        ],
    },
    {
        "title": "Earth and Moon Fully Formed",
        "description": (
            "The debris disk has cleared, leaving a cooled pale Earth and a smaller "
            "Moon orbiting nearby."
        ),
        "points": [
            "Cooled Earth with light tonal surface variation",
            "Smaller rocky Moon in orbit",
            "Clean separation after accretion finishes",
        ],
    },
    {
        "title": "Present Day",
        description": (
            "Modern Earth and the Moon shown in black-and-white tonal contrast with "
            "continents, cloud bands, and craters."
        ),
        "points": [
            "Landmasses, oceans, and cloud bands in grayscale",
            "Cratered Moon at present relative scale",
            "Final stage of the formation sequence",
        ],
    },
]

UNITS_PER_STAGE = 100
TOTAL_UNITS = len(STAGES) * UNITS_PER_STAGE


def gray_hex(value: float) -> str:
    clamped = max(0.0, min(1.0, value))
    c = int(round(clamped * 255))
    return f"#{c:02x}{c:02x}{c:02x}"


class MoonFormationSim:
    def __init__(self, root: tk.Tk) -> None:
        self.root = root
        self.root.title("Formation of the Moon")
        self.root.configure(bg="#ffffff")
        self.root.geometry("1040x680")

        self.timeline_pos = 0.0
        self.is_playing = True
        self.playback_speed = 1.0
        self.sim_time = 0.0
        self.canvas_w = 680
        self.canvas_h = 460

        self._init_procedural_data()
        self._build_ui()
        self._sync_ui()
        self._tick()

    def _init_procedural_data(self) -> None:
        rng_stars = random.Random(101)
        self.stars = [
            (
                rng_stars.random(),
                rng_stars.random(),
                0.8 + rng_stars.random() * 1.4,
                0.25 + rng_stars.random() * 0.45,
            )
            for _ in range(65)
        ]

        rng_patches = random.Random(202)
        self.surface_patches = [
            {
                "lon": (rng_patches.random() - 0.5) * math.pi * 1.6,
                "lat": (rng_patches.random() - 0.5) * math.pi * 0.75,
                "rad": 0.08 + rng_patches.random() * 0.15,
                "phase": rng_patches.random() * math.pi * 2,
            }
            for _ in range(20)
        ]

        rng_debris = random.Random(303)
        self.debris_items = [
            {
                "angle": rng_debris.random() * math.pi * 2,
                "norm_r": 0.2 + rng_debris.random() * 0.85,
                "speed": 0.4 + rng_debris.random() * 0.8,
                "size": 1.2 + rng_debris.random() * 2.6,
                "is_rock": rng_debris.random() > 0.85,
                "y_off": (rng_debris.random() - 0.5) * 0.16,
            }
            for _ in range(150)
        ]

        rng_impact = random.Random(404)
        self.impact_fragments = [
            {
                "angle": -0.9 + rng_impact.random() * 1.1,
                "speed": 70 + rng_impact.random() * 170,
                "size": 1.8 + rng_impact.random() * 3.0,
                "delay": rng_impact.random() * 0.25,
            }
            for _ in range(48)
        ]

        rng_craters = random.Random(505)
        self.moon_craters = [
            {
                "dx": (rng_craters.random() - 0.5) * 1.0,
                "dy": (rng_craters.random() - 0.5) * 1.0,
                "r": 0.08 + rng_craters.random() * 0.12,
                "shade": 0.25 + rng_craters.random() * 0.25,
            }
            for _ in range(14)
        ]

    def _build_ui(self) -> None:
        outer = tk.Frame(self.root, bg="#ffffff", padx=18, pady=16)
        outer.pack(fill=tk.BOTH, expand=True)

        header = tk.Frame(outer, bg="#ffffff", highlightbackground="#000000", highlightthickness=1)
        header.pack(fill=tk.X, pady=(0, 12))
        tk.Label(
            header,
            text="Formation of the Moon",
            font=("Helvetica", 24, "normal"),
            bg="#ffffff",
            fg="#000000",
            anchor="w",
            padx=12,
            pady=10,
        ).pack(fill=tk.X)

        nav_frame = tk.Frame(outer, bg="#ffffff")
        nav_frame.pack(fill=tk.X, pady=(0, 12))
        self.stage_buttons = []
        for idx, st in enumerate(STAGES):
            btn = tk.Button(
                nav_frame,
                text=f"0{idx + 1} | {st['title']}",
                font=("Helvetica", 9),
                relief=tk.SOLID,
                bd=1,
                bg="#ffffff",
                fg="#000000",
                activebackground="#000000",
                activeforeground="#ffffff",
                command=lambda i=idx: self.jump_to_stage(i),
            )
            btn.pack(side=tk.LEFT, fill=tk.X, expand=True, padx=(0 if idx == 0 else 4, 0))
            self.stage_buttons.append(btn)

        main_body = tk.Frame(outer, bg="#ffffff")
        main_body.pack(fill=tk.BOTH, expand=True)

        left_panel = tk.Frame(
            main_body,
            bg="#ffffff",
            highlightbackground="#000000",
            highlightthickness=1,
        )
        left_panel.pack(side=tk.LEFT, fill=tk.BOTH, expand=True, padx=(0, 10))

        top_bar = tk.Frame(
            left_panel,
            bg="#ffffff",
            highlightbackground="#000000",
            highlightthickness=1,
        )
        top_bar.pack(fill=tk.X)
        self.counter_var = tk.StringVar(value="Stage 1 of 6")
        self.stage_name_var = tk.StringVar(value=STAGES[0]["title"])
        tk.Label(
            top_bar,
            textvariable=self.counter_var,
            font=("Helvetica", 9),
            bg="#ffffff",
            fg="#000000",
            padx=10,
            pady=6,
        ).pack(side=tk.LEFT)
        tk.Label(
            top_bar,
            textvariable=self.stage_name_var,
            font=("Helvetica", 9),
            bg="#ffffff",
            fg="#000000",
            padx=10,
            pady=6,
        ).pack(side=tk.RIGHT)

        self.canvas = tk.Canvas(left_panel, bg="#ffffff", highlightthickness=0)
        self.canvas.pack(fill=tk.BOTH, expand=True)
        self.canvas.bind("<Configure>", self._on_resize)

        controls = tk.Frame(
            left_panel,
            bg="#ffffff",
            highlightbackground="#000000",
            highlightthickness=1,
            padx=12,
            pady=10,
        )
        controls.pack(fill=tk.X)

        slider_row = tk.Frame(controls, bg="#ffffff")
        slider_row.pack(fill=tk.X, pady=(0, 8))
        tk.Label(slider_row, text="Timeline", font=("Helvetica", 9), bg="#ffffff", fg="#000000").pack(
            side=tk.LEFT
        )
        self.timeline_scale = tk.Scale(
            slider_row,
            from_=0,
            to=TOTAL_UNITS - 1,
            orient=tk.HORIZONTAL,
            showvalue=False,
            bg="#ffffff",
            fg="#000000",
            troughcolor="#ffffff",
            highlightthickness=0,
            bd=1,
            command=self._on_timeline_slide,
        )
        self.timeline_scale.pack(side=tk.LEFT, fill=tk.X, expand=True, padx=8)
        self.pct_var = tk.StringVar(value="0%")
        tk.Label(
            slider_row,
            textvariable=self.pct_var,
            font=("Helvetica", 9),
            bg="#ffffff",
            fg="#000000",
            width=5,
            anchor="e",
        ).pack(side=tk.RIGHT)

        btn_row = tk.Frame(controls, bg="#ffffff")
        btn_row.pack(fill=tk.X)

        tk.Button(
            btn_row,
            text="Previous",
            font=("Helvetica", 9),
            relief=tk.SOLID,
            bd=1,
            bg="#ffffff",
            fg="#000000",
            padx=10,
            pady=4,
            command=self.prev_stage,
        ).pack(side=tk.LEFT, padx=(0, 6))

        self.play_btn = tk.Button(
            btn_row,
            text="Pause",
            font=("Helvetica", 9),
            relief=tk.SOLID,
            bd=1,
            bg="#000000",
            fg="#ffffff",
            padx=14,
            pady=4,
            command=self.toggle_play,
        )
        self.play_btn.pack(side=tk.LEFT, padx=(0, 6))

        tk.Button(
            btn_row,
            text="Next",
            font=("Helvetica", 9),
            relief=tk.SOLID,
            bd=1,
            bg="#ffffff",
            fg="#000000",
            padx=10,
            pady=4,
            command=self.next_stage,
        ).pack(side=tk.LEFT)

        tk.Label(btn_row, text="Speed", font=("Helvetica", 9), bg="#ffffff", fg="#000000").pack(
            side=tk.LEFT, padx=(24, 6)
        )
        self.speed_scale = tk.Scale(
            btn_row,
            from_=0.25,
            to=3.0,
            resolution=0.25,
            orient=tk.HORIZONTAL,
            showvalue=False,
            length=100,
            bg="#ffffff",
            fg="#000000",
            troughcolor="#ffffff",
            highlightthickness=0,
            bd=1,
            command=self._on_speed_change,
        )
        self.speed_scale.set(1.0)
        self.speed_scale.pack(side=tk.LEFT)
        self.speed_var = tk.StringVar(value="1.0x")
        tk.Label(
            btn_row,
            textvariable=self.speed_var,
            font=("Helvetica", 9),
            bg="#ffffff",
            fg="#000000",
            width=5,
            anchor="e",
        ).pack(side=tk.LEFT, padx=(4, 0))

        right_panel = tk.Frame(
            main_body,
            width=310,
            bg="#ffffff",
            highlightbackground="#000000",
            highlightthickness=1,
            padx=14,
            pady=14,
        )
        right_panel.pack(side=tk.RIGHT, fill=tk.Y)
        right_panel.pack_propagate(False)

        self.meta_var = tk.StringVar(value="STAGE 01")
        tk.Label(
            right_panel,
            textvariable=self.meta_var,
            font=("Helvetica", 8),
            bg="#ffffff",
            fg="#444444",
            anchor="w",
        ).pack(fill=tk.X)

        self.title_var = tk.StringVar(value=STAGES[0]["title"])
        tk.Label(
            right_panel,
            textvariable=self.title_var,
            font=("Helvetica", 16),
            bg="#ffffff",
            fg="#000000",
            anchor="w",
            pady=4,
        ).pack(fill=tk.X)

        tk.Frame(right_panel, height=1, bg="#000000").pack(fill=tk.X, pady=(4, 10))

        self.desc_label = tk.Label(
            right_panel,
            text=STAGES[0]["description"],
            font=("Helvetica", 10),
            bg="#ffffff",
            fg="#111111",
            justify=tk.LEFT,
            wraplength=275,
            anchor="w",
        )
        self.desc_label.pack(fill=tk.X, pady=(0, 12))

        tk.Frame(right_panel, height=1, bg="#888888").pack(fill=tk.X, pady=(0, 10))

        self.points_label = tk.Label(
            right_panel,
            text="",
            font=("Helvetica", 9),
            bg="#ffffff",
            fg="#222222",
            justify=tk.LEFT,
            wraplength=275,
            anchor="w",
        )
        self.points_label.pack(fill=tk.X)

    def _on_resize(self, event: tk.Event) -> None:
        self.canvas_w = max(240, event.width)
        self.canvas_h = max(200, event.height)
        self.render()

    def _on_timeline_slide(self, val: str) -> None:
        self.timeline_pos = float(val)
        self._sync_ui()
        self.render()

    def _on_speed_change(self, val: str) -> None:
        self.playback_speed = float(val)
        self.speed_var.set(
            f"{self.playback_speed:.2f}x" if self.playback_speed % 1 else f"{self.playback_speed:.1f}x"
        )

    def toggle_play(self) -> None:
        self.is_playing = not self.is_playing
        self._sync_ui()

    def jump_to_stage(self, index: int) -> None:
        clamped = max(0, min(len(STAGES) - 1, index))
        self.timeline_pos = clamped * UNITS_PER_STAGE + 0.01
        self._sync_ui()
        self.render()

    def prev_stage(self) -> None:
        curr = int(self.timeline_pos // UNITS_PER_STAGE)
        self.jump_to_stage((curr - 1 + len(STAGES)) % len(STAGES))

    def next_stage(self) -> None:
        curr = int(self.timeline_pos // UNITS_PER_STAGE)
        self.jump_to_stage((curr + 1) % len(STAGES))

    def _sync_ui(self) -> None:
        idx = min(len(STAGES) - 1, int(self.timeline_pos // UNITS_PER_STAGE))
        stage = STAGES[idx]
        pct = max(0, min(100, round((self.timeline_pos / (TOTAL_UNITS - 1)) * 100)))

        self.timeline_scale.set(int(self.timeline_pos))
        self.pct_var.set(f"{pct}%")
        self.counter_var.set(f"Stage {idx + 1} of {len(STAGES)}")
        self.stage_name_var.set(stage["title"])
        self.meta_var.set(f"STAGE 0{idx + 1}")
        self.title_var.set(stage["title"])
        self.desc_label.config(text=stage["description"])
        self.points_label.config(text="
".join(f"• {pt}" for pt in stage["points"]))
        self.play_btn.config(text="Pause" if self.is_playing else "Play")

        for b_idx, btn in enumerate(self.stage_buttons):
            if b_idx == idx:
                btn.config(bg="#000000", fg="#ffffff")
            else:
                btn.config(bg="#ffffff", fg="#000000")

    def _draw_sphere(self, cx: float, cy: float, r: float, rotation: float, style: str, t: float) -> None:
        base_gray = (
            0.9
            if style == "present"
            else (0.8 if style == "early-cooled" else (0.4 if style == "hot" else 0.15))
        )
        self.canvas.create_oval(
            cx - r,
            cy - r,
            cx + r,
            cy + r,
            fill=gray_hex(base_gray),
            outline="#000000",
            width=2,
        )

        if style == "present":
            continents = [
                (-0.32, -0.22, 0.30, 0.24, 0.20),
                (-0.20, 0.26, 0.22, 0.32, 0.14),
                (0.26, -0.12, 0.35, 0.25, 0.27),
                (0.22, 0.28, 0.24, 0.20, 0.33),
            ]
            for ox, oy, rx_f, ry_f, g in continents:
                shift_x = (((ox + rotation * 0.3 + 1.5) % 2.0) - 1.0) * r * 1.1
                px = cx + shift_x
                py = cy + oy * r
                if (px - cx) ** 2 + (py - cy) ** 2 < (r * 0.72) ** 2:
                    self.canvas.create_oval(
                        px - r * rx_f,
                        py - r * ry_f,
                        px + r * rx_f,
                        py + r * ry_f,
                        fill=gray_hex(g),
                        outline="",
                    )
            for i in range(-2, 3):
                y = cy + i * r * 0.25
                off = math.sin(rotation + i) * r * 0.15
                self.canvas.create_line(
                    cx - r * 0.75 + off,
                    y,
                    cx + r * 0.75 + off,
                    y,
                    fill="#ffffff",
                    width=max(2, int(r * 0.05)),
                )
        elif style == "early-cooled":
            for i in range(6):
                ang = rotation * 0.35 + i * 1.05
                px = cx + math.cos(ang) * r * 0.35
                py = cy + math.sin(ang) * r * 0.35
                self.canvas.create_oval(
                    px - r * 0.2,
                    py - r * 0.13,
                    px + r * 0.2,
                    py + r * 0.13,
                    fill=gray_hex(0.68),
                    outline="",
                )
        else:
            bright_factor = 0.9 if style == "hot" else (0.45 if style == "cooling" else 0.7)
            for p in self.surface_patches:
                lon_wrap = ((p["lon"] + rotation + math.pi) % (math.pi * 2)) - math.pi
                if math.cos(lon_wrap) > -0.2:
                    px = cx + math.sin(lon_wrap) * math.cos(p["lat"]) * r * 0.85
                    py = cy + math.sin(p["lat"]) * r * 0.85
                    pulse = 0.75 + 0.25 * math.sin(t * 2.5 + p["phase"])
                    pr = r * p["rad"] * pulse
                    tone = min(1.0, base_gray + 0.45 * bright_factor * pulse)
                    self.canvas.create_oval(
                        px - pr,
                        py - pr,
                        px + pr,
                        py + pr,
                        fill=gray_hex(tone),
                        outline="",
                    )

        self.canvas.create_oval(cx - r, cy - r, cx + r, cy + r, outline="#000000", width=2)

    def _draw_moon(self, cx: float, cy: float, r: float, cratered: bool) -> None:
        self.canvas.create_oval(
            cx - r,
            cy - r,
            cx + r,
            cy + r,
            fill=gray_hex(0.83),
            outline="#000000",
            width=1,
        )
        if cratered:
            for c in self.moon_craters:
                cr = max(1.5, c["r"] * r)
                self.canvas.create_oval(
                    cx + c["dx"] * r - cr,
                    cy + c["dy"] * r - cr,
                    cx + c["dx"] * r + cr,
                    cy + c["dy"] * r + cr,
                    fill=gray_hex(0.55),
                    outline="#000000",
                    width=1,
                )

    def _draw_ring(
        self,
        cx: float,
        cy: float,
        inner_rx: float,
        outer_rx: float,
        tilt: float,
        squash_y: float,
        banded: bool,
        t: float,
    ) -> None:
        cos_t = math.cos(tilt)
        sin_t = math.sin(tilt)

        def rot_pt(lx: float, ly: float) -> tuple[float, float]:
            return cx + lx * cos_t - ly * sin_t, cy + lx * sin_t + ly * cos_t

        radii_factors = [0.25, 0.45, 0.65, 0.85, 1.0] if banded else [i / 9.0 for i in range(10)]
        for f in radii_factors:
            rx = inner_rx + f * (outer_rx - inner_rx)
            ry = rx * squash_y
            pts = []
            steps = 48
            for s in range(steps):
                a = (s / steps) * math.pi * 2
                px, py = rot_pt(math.cos(a) * rx, math.sin(a) * ry)
                pts.extend([px, py])
            if len(pts) >= 4:
                self.canvas.create_polygon(pts, outline=gray_hex(0.35), fill="", width=2)

        for item in self.debris_items:
            rx = inner_rx + item["norm_r"] * (outer_rx - inner_rx)
            ry = rx * squash_y
            ang = item["angle"] + t * item["speed"] * 0.35
            lx = math.cos(ang) * rx
            ly = math.sin(ang) * ry + item["y_off"] * ry
            px, py = rot_pt(lx, ly)
            rad = item["size"] * (0.9 if item["is_rock"] else 0.55)
            col = "#000000" if item["is_rock"] else gray_hex(0.45)
            self.canvas.create_oval(px - rad, py - rad, px + rad, py + rad, fill=col, outline="")

    def render(self) -> None:
        self.canvas.delete("all")
        t = self.sim_time

        for sx, sy, sr, sa in self.stars:
            self.canvas.create_oval(
                sx * self.canvas_w - sr,
                sy * self.canvas_h - sr,
                sx * self.canvas_w + sr,
                sy * self.canvas_h + sr,
                fill=gray_hex(1.0 - sa),
                outline="",
            )

        stage_idx = min(len(STAGES) - 1, int(self.timeline_pos // UNITS_PER_STAGE))
        frac = (self.timeline_pos % UNITS_PER_STAGE) / UNITS_PER_STAGE
        min_dim = min(self.canvas_w, self.canvas_h)
        cx = self.canvas_w * 0.5
        cy = self.canvas_h * 0.5

        if stage_idx == 0:
            self._draw_sphere(cx, cy, min_dim * 0.24, t * 0.4, "proto", t)
        elif stage_idx == 1:
            earth_r = min_dim * 0.21
            theia_r = min_dim * 0.11
            hit_x = cx - earth_r * 0.55
            hit_y = cy + earth_r * 0.35
            approach = min(1.0, frac / 0.45)
            impact = max(0.0, (frac - 0.45) / 0.55)
            start_x = hit_x - min_dim * 0.42
            start_y = hit_y + min_dim * 0.22
            tx = start_x + (hit_x - start_x) * approach if frac < 0.45 else hit_x + impact * earth_r * 0.1
            ty = start_y + (hit_y - start_y) * approach if frac < 0.45 else hit_y + impact * earth_r * 0.04

            self._draw_sphere(
                cx + earth_r * 0.16,
                cy - earth_r * 0.06,
                earth_r,
                t * 0.6,
                "hot" if frac > 0.4 else "proto",
                t,
            )
            self._draw_sphere(tx, ty, theia_r, -t * 0.9, "hot", t)

            if frac >= 0.4:
                wave_r = min_dim * (0.08 + impact * 0.36)
                self.canvas.create_oval(
                    hit_x - wave_r,
                    hit_y - wave_r,
                    hit_x + wave_r,
                    hit_y + wave_r,
                    outline="#000000",
                    width=2,
                )
                for frag in self.impact_fragments:
                    age = max(0.0, impact - frag["delay"] * 0.4)
                    if age > 0.0:
                        dist = age * frag["speed"] * (min_dim / 460.0)
                        fx = hit_x + math.cos(frag["angle"] - 0.3) * dist
                        fy = hit_y + math.sin(frag["angle"] - 0.3) * dist - 40.0 * age * age
                        fr = frag["size"] * 0.65
                        self.canvas.create_oval(fx - fr, fy - fr, fx + fr, fy + fr, fill="#000000", outline="")
        elif stage_idx == 2:
            earth_r = min_dim * 0.18
            inner_rx = earth_r * 1.25
            outer_rx = min(self.canvas_w * 0.44, min_dim * 0.5)
            self._draw_ring(cx, cy, inner_rx, outer_rx, -0.32, 0.35, False, t)
            self._draw_sphere(cx, cy, earth_r, t * 0.75, "hot", t)
        elif stage_idx == 3:
            earth_r = min_dim * 0.18
            inner_rx = earth_r * 1.25
            outer_rx = min(self.canvas_w * 0.44, min_dim * 0.48)
            tilt = -0.30
            squash_y = 0.34
            self._draw_ring(cx, cy, inner_rx, outer_rx, tilt, squash_y, True, t)
            self._draw_sphere(cx, cy, earth_r, t * 0.55, "cooling", t)

            ang = -0.3 + frac * 0.7 + t * 0.15
            mx = cx + math.cos(ang) * outer_rx * 0.96 * math.cos(tilt)
            my = (
                cy
                + math.cos(ang) * outer_rx * 0.96 * math.sin(tilt)
                + math.sin(ang) * outer_rx * squash_y * 0.96
            )
            self._draw_moon(mx, my, min_dim * (0.045 + frac * 0.015), False)
        elif stage_idx == 4:
            earth_r = min_dim * 0.21
            moon_r = min_dim * 0.068
            ex = cx + min_dim * 0.05
            ey = cy
            ang = 2.4 + frac * 0.6 + math.sin(t * 0.4) * 0.06
            mx = ex + math.cos(ang) * min_dim * 0.25
            my = ey + math.sin(ang) * min_dim * 0.11
            self._draw_sphere(ex, ey, earth_r, t * 0.4, "early-cooled", t)
            self._draw_moon(mx, my, moon_r, True)
        else:
            earth_r = min_dim * 0.22
            moon_r = min_dim * 0.065
            ex = cx + min_dim * 0.05
            ey = cy
            ang = 2.5 + frac * 0.6 + math.sin(t * 0.35) * 0.05
            mx = ex + math.cos(ang) * min_dim * 0.27
            my = ey + math.sin(ang) * min_dim * 0.12
            self._draw_sphere(ex, ey, earth_r, t * 0.35, "present", t)
            self._draw_moon(mx, my, moon_r, True)

    def _tick(self) -> None:
        dt_raw = 0.033
        self.sim_time += dt_raw * (self.playback_speed if self.is_playing else 0.2)
        if self.is_playing:
            self.timeline_pos += dt_raw * self.playback_speed * 16.0
            if self.timeline_pos >= TOTAL_UNITS:
                self.timeline_pos = 0.0
            self._sync_ui()
        self.render()
        self.root.after(33, self._tick)


def main() -> None:
    root = tk.Tk()
    MoonFormationSim(root)
    root.mainloop()


if __name__ == "__main__":
    main()

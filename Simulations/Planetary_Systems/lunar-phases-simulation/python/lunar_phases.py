#!/usr/bin/env python3
"""
Lunar Phases — Observation Notes (Python / Tkinter Simulation)
Top-down orbit geometry and Earth-view lunar phase simulation over a 29.53-day synodic cycle.
Requires only Python's standard library (tkinter, math, time).
"""

import math
import time
import tkinter as tk
from tkinter import ttk

SYNODIC_DAYS = 29.530588

PHASES = [
    {
        "id": "new",
        "name": "New Moon",
        "short": "New",
        "angle": 0.0,
        "note": "The Moon is nearly between the Sun and Earth, with its sunlit half turned away from Earth.",
    },
    {
        "id": "wax-crescent",
        "name": "Waxing Crescent",
        "short": "Wax. Crescent",
        "angle": 45.0,
        "note": "A narrow lit arc appears along the right edge (Northern Hemisphere view) as the Moon moves ahead of the Sun.",
    },
    {
        "id": "first-qtr",
        "name": "First Quarter",
        "short": "First Quarter",
        "angle": 90.0,
        "note": "The Sun, Earth, and Moon form about a 90° angle, showing half of the Moon's Earth-facing side illuminated.",
    },
    {
        "id": "wax-gibbous",
        "name": "Waxing Gibbous",
        "short": "Wax. Gibbous",
        "angle": 135.0,
        "note": "More than half of the visible face is sunlit and still growing toward Full Moon.",
    },
    {
        "id": "full",
        "name": "Full Moon",
        "short": "Full",
        "angle": 180.0,
        "note": "The Moon is roughly opposite the Sun from Earth, so its near side is fully lit.",
    },
    {
        "id": "wan-gibbous",
        "name": "Waning Gibbous",
        "short": "Wan. Gibbous",
        "angle": 225.0,
        "note": "Past Full Moon, illumination decreases while more than half of the near side remains lit.",
    },
    {
        "id": "third-qtr",
        "name": "Third Quarter",
        "short": "Third Quarter",
        "angle": 270.0,
        "note": "Three-quarters of the cycle is complete; half of the visible disk is lit on the opposite side from First Quarter.",
    },
    {
        "id": "wan-crescent",
        "name": "Waning Crescent",
        "short": "Wan. Crescent",
        "angle": 315.0,
        "note": "A thin crescent remains before the cycle returns to New Moon.",
    },
]

STARS = [
    (0.15, 0.20), (0.32, 0.14), (0.74, 0.19), (0.85, 0.36),
    (0.20, 0.72), (0.78, 0.75), (0.55, 0.12), (0.12, 0.48),
]


def norm_angle(deg: float) -> float:
    m = deg % 360.0
    return m + 360.0 if m < 0 else m


def illumination_frac(angle_deg: float) -> float:
    return (1.0 - math.cos(math.radians(norm_angle(angle_deg)))) / 2.0


def cycle_day(angle_deg: float) -> float:
    return (norm_angle(angle_deg) / 360.0) * SYNODIC_DAYS


def describe_angle(angle_deg: float) -> dict:
    a = norm_angle(angle_deg)
    nearest = PHASES[0]
    best = 360.0
    for p in PHASES:
        d = abs(a - p["angle"])
        if d > 180.0:
            d = 360.0 - d
        if d < best:
            best = d
            nearest = p

    name = nearest["name"]
    if a < 3.0 or a > 357.0:
        name = "New Moon"
    elif abs(a - 90.0) < 2.5:
        name = "First Quarter"
    elif abs(a - 180.0) < 2.5:
        name = "Full Moon"
    elif abs(a - 270.0) < 2.5:
        name = "Third Quarter"
    elif 3.0 < a < 87.5:
        name = "Waxing Crescent"
    elif 87.5 <= a < 177.5:
        name = "Waxing Gibbous"
    elif 182.5 < a < 267.5:
        name = "Waning Gibbous"
    elif 272.5 <= a < 357.0:
        name = "Waning Crescent"

    trend = "New / Full Alignment"
    if 0.0 < a < 180.0:
        trend = "Waxing"
    elif 180.0 < a < 360.0:
        trend = "Waning"

    return {
        "name": name,
        "nearest_id": nearest["id"],
        "trend": trend,
        "note": nearest["note"],
    }


def angle_to_orbit_xy(phase_deg: float, cx: float, cy: float, r: float):
    rad = math.radians(norm_angle(phase_deg))
    return cx - math.cos(rad) * r, cy - math.sin(rad) * r


def lit_moon_polygon(cx: float, cy: float, r: float, angle_deg: float, steps: int = 48):
    """Build polygon vertices matching the terminator ellipse used in the HTML canvas."""
    a = norm_angle(angle_deg)
    rad = math.radians(a)
    rx = max(0.25, abs(math.cos(rad)) * r)
    is_waxing = 0.0 < a < 180.0
    pts = []

    if is_waxing:
        # Outer right semicircle from -pi/2 to +pi/2
        for i in range(steps + 1):
            t = -math.pi / 2.0 + (math.pi * i) / steps
            pts.extend([cx + math.cos(t) * r, cy + math.sin(t) * r])
        # Terminator ellipse from +pi/2 back to -pi/2
        sign = 1.0 if a < 90.0 else -1.0
        for i in range(steps + 1):
            t = math.pi / 2.0 - (math.pi * i) / steps
            pts.extend([cx + sign * math.cos(t) * rx, cy + math.sin(t) * r])
    else:
        # Outer left semicircle from +pi/2 to 3*pi/2
        for i in range(steps + 1):
            t = math.pi / 2.0 + (math.pi * i) / steps
            pts.extend([cx + math.cos(t) * r, cy + math.sin(t) * r])
        # Terminator ellipse from -pi/2 to +pi/2
        sign = -1.0 if a > 270.0 else 1.0
        for i in range(steps + 1):
            t = -math.pi / 2.0 + (math.pi * i) / steps
            pts.extend([cx + sign * math.cos(t) * rx, cy + math.sin(t) * r])

    return pts


class LunarPhasesApp:
    def __init__(self, root: tk.Tk):
        self.root = root
        self.root.title("Lunar Phases — Observation Notes")
        self.root.configure(bg="#09090b")
        self.root.geometry("1120x740")
        self.root.minsize(920, 620)

        self.angle_deg = 45.0
        self.playing = True
        self.speed = 1.0
        self.show_rays = True
        self.show_guides = True
        self.dragging = False
        self.last_ts = time.perf_counter()

        self.orbit_geom = {"cx": 250.0, "cy": 210.0, "radius": 130.0}
        self.marker_hits = []
        self._updating_slider = False

        self._build_ui()
        self._sync_readouts()
        self._tick()

    def _build_ui(self):
        # Header
        header = tk.Frame(self.root, bg="#09090b", padx=16, pady=10)
        header.pack(fill=tk.X)

        left_hdr = tk.Frame(header, bg="#09090b")
        left_hdr.pack(side=tk.LEFT)
        tk.Label(
            left_hdr,
            text="Lunar Phases",
            font=("Helvetica", 18, "bold"),
            fg="#f4f4f5",
            bg="#09090b",
        ).pack(anchor="w")
        tk.Label(
            left_hdr,
            text="Top-down orbit geometry and what appears from Earth over a 29.53-day cycle.",
            font=("Helvetica", 10),
            fg="#a1a1aa",
            bg="#09090b",
        ).pack(anchor="w")

        self.header_clock_var = tk.StringVar()
        tk.Label(
            header,
            textvariable=self.header_clock_var,
            font=("Courier", 11),
            fg="#a1a1aa",
            bg="#09090b",
        ).pack(side=tk.RIGHT, anchor="s")

        tk.Frame(self.root, height=1, bg="#27272a").pack(fill=tk.X, padx=16)

        # Main observation area
        main_frame = tk.Frame(self.root, bg="#09090b", padx=16, pady=12)
        main_frame.pack(fill=tk.BOTH, expand=True)
        main_frame.columnconfigure(0, weight=7)
        main_frame.columnconfigure(1, weight=5)
        main_frame.rowconfigure(0, weight=1)

        # Left Panel: Orbit Plane
        orbit_card = tk.Frame(
            main_frame, bg="#0c0d10", highlightbackground="#27272a", highlightthickness=1, padx=12, pady=10
        )
        orbit_card.grid(row=0, column=0, sticky="nsew", padx=(0, 8))

        orbit_top = tk.Frame(orbit_card, bg="#0c0d10")
        orbit_top.pack(fill=tk.X, pady=(0, 8))

        orbit_titles = tk.Frame(orbit_top, bg="#0c0d10")
        orbit_titles.pack(side=tk.LEFT)
        tk.Label(
            orbit_titles,
            text="ORBIT PLANE (TOP VIEW)",
            font=("Helvetica", 10, "bold"),
            fg="#e4e4e7",
            bg="#0c0d10",
        ).pack(anchor="w")
        tk.Label(
            orbit_titles,
            text="Sun on the left; Moon orbits counter-clockwise. Drag the Moon or click a mark.",
            font=("Helvetica", 9),
            fg="#a1a1aa",
            bg="#0c0d10",
        ).pack(anchor="w")

        toggles = tk.Frame(orbit_top, bg="#0c0d10")
        toggles.pack(side=tk.RIGHT)
        self.rays_btn = tk.Button(
            toggles,
            text="Rays: On",
            command=self._toggle_rays,
            bg="#18181b",
            fg="#e4e4e7",
            activebackground="#27272a",
            activeforeground="#f4f4f5",
            relief=tk.FLAT,
            padx=8,
            pady=3,
            font=("Helvetica", 9),
        )
        self.rays_btn.pack(side=tk.LEFT, padx=(0, 6))

        self.guides_btn = tk.Button(
            toggles,
            text="Marks: On",
            command=self._toggle_guides,
            bg="#18181b",
            fg="#e4e4e7",
            activebackground="#27272a",
            activeforeground="#f4f4f5",
            relief=tk.FLAT,
            padx=8,
            pady=3,
            font=("Helvetica", 9),
        )
        self.guides_btn.pack(side=tk.LEFT)

        self.orbit_canvas = tk.Canvas(
            orbit_card, bg="#050507", highlightbackground="#27272a", highlightthickness=1, cursor="hand2"
        )
        self.orbit_canvas.pack(fill=tk.BOTH, expand=True)
        self.orbit_canvas.bind("<ButtonPress-1>", self._on_orbit_press)
        self.orbit_canvas.bind("<B1-Motion>", self._on_orbit_drag)
        self.orbit_canvas.bind("<ButtonRelease-1>", self._on_orbit_release)

        # Right Panel: View from Earth
        earth_card = tk.Frame(
            main_frame, bg="#0c0d10", highlightbackground="#27272a", highlightthickness=1, padx=12, pady=10
        )
        earth_card.grid(row=0, column=1, sticky="nsew", padx=(8, 0))

        earth_top = tk.Frame(earth_card, bg="#0c0d10")
        earth_top.pack(fill=tk.X, pady=(0, 8))
        tk.Label(
            earth_top,
            text="VIEW FROM EARTH",
            font=("Helvetica", 10, "bold"),
            fg="#e4e4e7",
            bg="#0c0d10",
        ).pack(side=tk.LEFT)
        self.trend_var = tk.StringVar()
        tk.Label(
            earth_top,
            textvariable=self.trend_var,
            font=("Helvetica", 9),
            fg="#a1a1aa",
            bg="#0c0d10",
        ).pack(side=tk.RIGHT)

        self.earth_canvas = tk.Canvas(
            earth_card,
            height=220,
            bg="#050507",
            highlightbackground="#27272a",
            highlightthickness=1,
        )
        self.earth_canvas.pack(fill=tk.X, pady=(0, 10))

        # Readouts
        readouts_frame = tk.Frame(earth_card, bg="#0c0d10")
        readouts_frame.pack(fill=tk.X, pady=(0, 8))

        self.phase_var = tk.StringVar()
        self.illum_var = tk.StringVar()
        self.day_var = tk.StringVar()
        self.angle_var = tk.StringVar()

        rows = [
            ("Phase", self.phase_var, True),
            ("Illuminated", self.illum_var, False),
            ("Cycle Day", self.day_var, False),
            ("Angle from Sun", self.angle_var, False),
        ]
        for label_txt, var, is_bold in rows:
            tk.Frame(readouts_frame, height=1, bg="#27272a").pack(fill=tk.X)
            row = tk.Frame(readouts_frame, bg="#0c0d10", pady=5)
            row.pack(fill=tk.X)
            tk.Label(row, text=label_txt, font=("Helvetica", 10), fg="#a1a1aa", bg="#0c0d10").pack(side=tk.LEFT)
            tk.Label(
                row,
                textvariable=var,
                font=("Helvetica", 10, "bold") if is_bold else ("Courier", 10),
                fg="#f4f4f5",
                bg="#0c0d10",
            ).pack(side=tk.RIGHT)
        tk.Frame(readouts_frame, height=1, bg="#27272a").pack(fill=tk.X)

        self.note_var = tk.StringVar()
        tk.Label(
            earth_card,
            textvariable=self.note_var,
            font=("Helvetica", 9),
            fg="#d4d4d8",
            bg="#0c0d10",
            wraplength=340,
            justify=tk.LEFT,
        ).pack(fill=tk.X, pady=(4, 0))

        # Controls Bar
        controls_card = tk.Frame(
            self.root, bg="#0c0d10", highlightbackground="#27272a", highlightthickness=1, padx=12, pady=10
        )
        controls_card.pack(fill=tk.X, padx=16, pady=(0, 12))

        top_ctrl = tk.Frame(controls_card, bg="#0c0d10")
        top_ctrl.pack(fill=tk.X)

        # Play / Reset
        play_box = tk.Frame(top_ctrl, bg="#0c0d10")
        play_box.pack(side=tk.LEFT, padx=(0, 16))
        self.play_btn = tk.Button(
            play_box,
            text="Pause",
            width=9,
            command=self._toggle_play,
            bg="#f4f4f5",
            fg="#09090b",
            relief=tk.FLAT,
            font=("Helvetica", 10, "bold"),
            pady=4,
        )
        self.play_btn.pack(side=tk.LEFT, padx=(0, 6))

        tk.Button(
            play_box,
            text="0°",
            width=5,
            command=lambda: self._set_angle(0.0, False),
            bg="#18181b",
            fg="#e4e4e7",
            relief=tk.FLAT,
            font=("Helvetica", 10),
            pady=4,
        ).pack(side=tk.LEFT)

        # Angle Slider
        slider_box = tk.Frame(top_ctrl, bg="#0c0d10")
        slider_box.pack(side=tk.LEFT, fill=tk.X, expand=True, padx=(0, 16))
        slider_hdr = tk.Frame(slider_box, bg="#0c0d10")
        slider_hdr.pack(fill=tk.X)
        tk.Label(slider_hdr, text="Orbit angle", font=("Helvetica", 9), fg="#a1a1aa", bg="#0c0d10").pack(side=tk.LEFT)
        self.slider_lbl_var = tk.StringVar()
        tk.Label(
            slider_hdr, textvariable=self.slider_lbl_var, font=("Courier", 9), fg="#a1a1aa", bg="#0c0d10"
        ).pack(side=tk.RIGHT)

        self.angle_slider = ttk.Scale(
            slider_box, from_=0.0, to=360.0, orient=tk.HORIZONTAL, command=self._on_slider
        )
        self.angle_slider.pack(fill=tk.X, pady=(2, 0))

        # Speed Buttons
        speed_box = tk.Frame(top_ctrl, bg="#0c0d10")
        speed_box.pack(side=tk.RIGHT)
        speed_hdr = tk.Frame(speed_box, bg="#0c0d10")
        speed_hdr.pack(fill=tk.X)
        tk.Label(speed_hdr, text="Speed", font=("Helvetica", 9), fg="#a1a1aa", bg="#0c0d10").pack(side=tk.LEFT)
        self.speed_lbl_var = tk.StringVar(value="1x")
        tk.Label(
            speed_hdr, textvariable=self.speed_lbl_var, font=("Courier", 9), fg="#a1a1aa", bg="#0c0d10"
        ).pack(side=tk.RIGHT)

        btns_row = tk.Frame(speed_box, bg="#0c0d10")
        btns_row.pack()
        self.speed_btns = {}
        for s in (0.25, 1, 5, 20):
            lbl = f"{s}x"
            b = tk.Button(
                btns_row,
                text=lbl,
                width=5,
                command=lambda val=s: self._set_speed(val),
                font=("Courier", 9),
                relief=tk.FLAT,
                pady=3,
            )
            b.pack(side=tk.LEFT, padx=2)
            self.speed_btns[s] = b
        self._set_speed(1)

        # Phase Jump Buttons
        tk.Frame(controls_card, height=1, bg="#27272a").pack(fill=tk.X, pady=(10, 8))
        tk.Label(
            controls_card, text="Jump to phase", font=("Helvetica", 9), fg="#a1a1aa", bg="#0c0d10"
        ).pack(anchor="w", pady=(0, 6))

        jumps_row = tk.Frame(controls_card, bg="#0c0d10")
        jumps_row.pack(fill=tk.X)
        self.phase_btns = {}
        for i, p in enumerate(PHASES):
            jumps_row.columnconfigure(i, weight=1)
            b = tk.Button(
                jumps_row,
                text=p["short"],
                command=lambda ang=p["angle"]: self._set_angle(ang, False),
                font=("Helvetica", 9),
                relief=tk.FLAT,
                pady=5,
            )
            b.grid(row=0, column=i, sticky="ew", padx=2)
            self.phase_btns[p["id"]] = b

    def _toggle_play(self):
        self.playing = not self.playing
        self.last_ts = time.perf_counter()
        self.play_btn.config(text="Pause" if self.playing else "Play")

    def _toggle_rays(self):
        self.show_rays = not self.show_rays
        self.rays_btn.config(text=f"Rays: {'On' if self.show_rays else 'Off'}")

    def _toggle_guides(self):
        self.show_guides = not self.show_guides
        self.guides_btn.config(text=f"Marks: {'On' if self.show_guides else 'Off'}")

    def _set_speed(self, s: float):
        self.speed = float(s)
        self.speed_lbl_var.set(f"{s}x")
        for val, btn in self.speed_btns.items():
            if val == s:
                btn.config(bg="#f4f4f5", fg="#09090b")
            else:
                btn.config(bg="#18181b", fg="#e4e4e7")

    def _set_angle(self, deg: float, pause_if_playing: bool):
        self.angle_deg = norm_angle(deg)
        if pause_if_playing and self.playing:
            self.playing = False
            self.play_btn.config(text="Play")
        self._sync_readouts()

    def _on_slider(self, val_str: str):
        if self._updating_slider:
            return
        v = float(val_str)
        if self.playing:
            self.playing = False
            self.play_btn.config(text="Play")
        self._set_angle(v, False)

    def _pointer_to_angle(self, x: float, y: float) -> float:
        dx = x - self.orbit_geom["cx"]
        dy = y - self.orbit_geom["cy"]
        return norm_angle(math.degrees(math.atan2(-dy, -dx)))

    def _on_orbit_press(self, event):
        if self.show_guides:
            for m in self.marker_hits:
                if math.hypot(event.x - m["x"], event.y - m["y"]) <= m["r"]:
                    self._set_angle(m["angle"], True)
                    return
        self.dragging = True
        if self.playing:
            self.playing = False
            self.play_btn.config(text="Play")
        self._set_angle(self._pointer_to_angle(event.x, event.y), False)

    def _on_orbit_drag(self, event):
        if self.dragging:
            self._set_angle(self._pointer_to_angle(event.x, event.y), False)

    def _on_orbit_release(self, _event):
        self.dragging = False

    def _sync_readouts(self):
        a = norm_angle(self.angle_deg)
        day = cycle_day(a)
        illum = illumination_frac(a) * 100.0
        info = describe_angle(a)

        self.header_clock_var.set(f"Day {day:.1f} · {a:.1f}°")
        self.trend_var.set(info["trend"])
        self.phase_var.set(info["name"])
        self.illum_var.set(f"{illum:.1f}%")
        self.day_var.set(f"{day:.1f} / {SYNODIC_DAYS:.1f} d")
        self.angle_var.set(f"{a:.1f}°")
        self.note_var.set(info["note"])
        self.slider_lbl_var.set(f"{a:.1f}°")

        self._updating_slider = True
        self.angle_slider.set(a)
        self._updating_slider = False

        for pid, btn in self.phase_btns.items():
            if pid == info["nearest_id"]:
                btn.config(bg="#f4f4f5", fg="#09090b")
            else:
                btn.config(bg="#18181b", fg="#e4e4e7")

    def _render_orbit(self):
        c = self.orbit_canvas
        w = c.winfo_width()
        h = c.winfo_height()
        if w < 10 or h < 10:
            return
        c.delete("all")

        left_margin = min(95.0, max(54.0, w * 0.14))
        cx = left_margin + (w - left_margin - 16.0) * 0.5
        cy = h * 0.5
        orbit_r = max(62.0, min((w - left_margin - 48.0) * 0.42, h * 0.34, 165.0))
        earth_r = max(14.0, min(24.0, orbit_r * 0.17))
        moon_r = max(8.0, min(13.0, orbit_r * 0.1))
        self.orbit_geom = {"cx": cx, "cy": cy, "radius": orbit_r}

        # Sunlight rays
        if self.show_rays:
            lines = 7
            for i in range(lines):
                y = 24.0 + ((h - 48.0) * i) / (lines - 1)
                c.create_line(28, y, w - 14, y, fill="#423508", dash=(5, 5))

        # Sun semicircle on left
        c.create_arc(8 - 24, cy - 24, 8 + 24, cy + 24, start=-90, extent=180, fill="#eab308", outline="")
        c.create_text(12, cy + 36, text="Sun", fill="#d1d5db", font=("Helvetica", 9), anchor="w")

        # Orbit circle
        c.create_oval(cx - orbit_r, cy - orbit_r, cx + orbit_r, cy + orbit_r, outline="#4b5563", width=1.2)

        # Phase markers
        self.marker_hits = []
        info = describe_angle(self.angle_deg)
        if self.show_guides:
            for p in PHASES:
                px, py = angle_to_orbit_xy(p["angle"], cx, cy, orbit_r)
                self.marker_hits.append({"x": px, "y": py, "r": 12.0, "angle": p["angle"]})
                active = p["id"] == info["nearest_id"]
                mr = 4.5 if active else 3.0
                c.create_oval(
                    px - mr,
                    py - mr,
                    px + mr,
                    py + mr,
                    fill="#f3f4f6" if active else "#6b7280",
                    outline="",
                )
                ux = (px - cx) / orbit_r
                uy = (py - cy) / orbit_r
                lx = cx + ux * (orbit_r + 20.0)
                ly = cy + uy * (orbit_r + 16.0)
                anchor = "center" if abs(ux) < 0.2 else ("e" if ux < 0 else "w")
                c.create_text(
                    lx,
                    ly,
                    text=p["short"],
                    fill="#f9fafb" if active else "#9ca3af",
                    font=("Helvetica", 8, "bold") if active else ("Helvetica", 8),
                    anchor=anchor,
                )

        # Sightline
        mx, my = angle_to_orbit_xy(self.angle_deg, cx, cy, orbit_r)
        if self.show_guides:
            c.create_line(cx, cy, mx, my, fill="#52525b", dash=(3, 3))

        # Moon in orbit (left hemisphere lit)
        c.create_oval(mx - moon_r, my - moon_r, mx + moon_r, my + moon_r, fill="#262930", outline="")
        c.create_arc(
            mx - moon_r,
            my - moon_r,
            mx + moon_r,
            my + moon_r,
            start=90,
            extent=180,
            fill="#e7dfd0",
            outline="",
        )
        c.create_oval(mx - moon_r, my - moon_r, mx + moon_r, my + moon_r, outline="#f3f4f6", width=1.2)

        # Earth at center (left hemisphere lit)
        c.create_oval(cx - earth_r, cy - earth_r, cx + earth_r, cy + earth_r, fill="#1e293b", outline="")
        c.create_arc(
            cx - earth_r,
            cy - earth_r,
            cx + earth_r,
            cy + earth_r,
            start=90,
            extent=180,
            fill="#60a5fa",
            outline="",
        )
        c.create_oval(cx - earth_r, cy - earth_r, cx + earth_r, cy + earth_r, outline="#cbd5e1", width=1.2)
        c.create_text(cx, cy + earth_r + 13, text="Earth", fill="#d1d5db", font=("Helvetica", 9))

    def _render_earth_view(self):
        c = self.earth_canvas
        w = c.winfo_width()
        h = c.winfo_height()
        if w < 10 or h < 10:
            return
        c.delete("all")

        for sx, sy in STARS:
            x, y = sx * w, sy * h
            c.create_oval(x - 1, y - 1, x + 1, y + 1, fill="#71717a", outline="")

        cx, cy = w * 0.5, h * 0.5
        r = min(w, h) * 0.34

        # Dark Moon disk
        c.create_oval(cx - r, cy - r, cx + r, cy + r, fill="#262930", outline="")

        # Lit fraction
        frac = illumination_frac(self.angle_deg)
        if frac > 0.001:
            poly = lit_moon_polygon(cx, cy, r, self.angle_deg)
            c.create_polygon(poly, fill="#e7dfd0", outline="")

        # Rim
        c.create_oval(cx - r, cy - r, cx + r, cy + r, outline="#9ca3af", width=1.3)

    def _tick(self):
        now = time.perf_counter()
        if self.playing:
            dt = min(0.1, now - self.last_ts)
            self.angle_deg = norm_angle(self.angle_deg + 45.0 * self.speed * dt)
            self._sync_readouts()
        self.last_ts = now

        self._render_orbit()
        self._render_earth_view()
        self.root.after(16, self._tick)


def main():
    root = tk.Tk()
    LunarPhasesApp(root)
    root.mainloop()


if __name__ == "__main__":
    main()

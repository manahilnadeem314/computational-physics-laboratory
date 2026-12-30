"""
Abyssal Slingshot - Python Simulation (Tkinter)
Matches the multi-black-hole gravity + spin frame-dragging physics,
neon pipe segments, and checkpoint gates of the web simulation.
"""

import math
import tkinter as tk


STAGES = [
    {
        "id": 1,
        "name": "Stage 1",
        "launcher": {"x": 0.13, "y": 0.54, "angle": -18.0, "speed": 620.0},
        "black_holes": [
            {
                "id": "bh1-a",
                "x": 0.54,
                "y": 0.48,
                "mass": 115000.0,
                "spin": 0.24,
                "horizon_radius": 19.0,
                "influence_radius": 230.0,
                "color": "#38bdf8",
            }
        ],
        "gates": [
            {"x": 0.34, "y": 0.39, "radius": 48.0, "angle": -0.45},
            {"x": 0.62, "y": 0.34, "radius": 48.0, "angle": 0.15},
            {"x": 0.82, "y": 0.52, "radius": 50.0, "angle": 0.95},
        ],
    },
    {
        "id": 2,
        "name": "Stage 2",
        "launcher": {"x": 0.12, "y": 0.56, "angle": -22.0, "speed": 660.0},
        "black_holes": [
            {
                "id": "bh2-a",
                "x": 0.44,
                "y": 0.33,
                "mass": 120000.0,
                "spin": -0.28,
                "horizon_radius": 18.0,
                "influence_radius": 225.0,
                "color": "#f472b6",
            },
            {
                "id": "bh2-b",
                "x": 0.68,
                "y": 0.64,
                "mass": 125000.0,
                "spin": 0.28,
                "horizon_radius": 19.0,
                "influence_radius": 235.0,
                "color": "#22d3ee",
            },
        ],
        "gates": [
            {"x": 0.29, "y": 0.43, "radius": 47.0, "angle": -0.60},
            {"x": 0.55, "y": 0.47, "radius": 48.0, "angle": 0.25},
            {"x": 0.77, "y": 0.38, "radius": 48.0, "angle": -0.25},
            {"x": 0.89, "y": 0.55, "radius": 50.0, "angle": 0.70},
        ],
    },
    {
        "id": 3,
        "name": "Stage 3",
        "launcher": {"x": 0.11, "y": 0.50, "angle": -15.0, "speed": 700.0},
        "black_holes": [
            {
                "id": "bh3-a",
                "x": 0.38,
                "y": 0.65,
                "mass": 115000.0,
                "spin": 0.30,
                "horizon_radius": 18.0,
                "influence_radius": 220.0,
                "color": "#34d399",
            },
            {
                "id": "bh3-b",
                "x": 0.58,
                "y": 0.29,
                "mass": 125000.0,
                "spin": -0.30,
                "horizon_radius": 19.0,
                "influence_radius": 230.0,
                "color": "#c084fc",
            },
            {
                "id": "bh3-c",
                "x": 0.76,
                "y": 0.61,
                "mass": 120000.0,
                "spin": 0.26,
                "horizon_radius": 18.0,
                "influence_radius": 225.0,
                "color": "#38bdf8",
            },
        ],
        "gates": [
            {"x": 0.26, "y": 0.39, "radius": 46.0, "angle": -0.45},
            {"x": 0.49, "y": 0.46, "radius": 46.0, "angle": -0.05},
            {"x": 0.70, "y": 0.42, "radius": 47.0, "angle": 0.35},
            {"x": 0.88, "y": 0.49, "radius": 50.0, "angle": 0.10},
        ],
    },
]


class AbyssalSlingshotPython:
    def __init__(self, root: tk.Tk):
        self.root = root
        self.root.title("Abyssal Slingshot")
        self.root.configure(bg="#020912")

        self.width = 1120
        self.height = 660
        self.stage_index = 0
        self.phase = "aiming"  # aiming | flying | won | lost
        self.time = 0.0
        self.slingshot_count = 0
        self.attempts = 1
        self.streak = 0
        self.peak_speed = 0.0

        self.launcher_pos = (150.0, 350.0)
        self.muzzle_pos = (200.0, 330.0)
        self.aim_angle_deg = -18.0
        self.launch_speed = 620.0

        self.black_holes = []
        self.gates = []
        self.probe = None
        self.trail = []

        self._build_ui()
        self.load_stage(0, reset_attempts=True)
        self._tick()

    def _build_ui(self):
        panel_bg = "#bae6fd"
        panel_border = "#0284c7"
        btn_bg = "#7dd3fc"
        fg_dark = "#082f49"
        font_main = ("Arial", 10, "bold")
        font_mono = ("Courier New", 10, "bold")

        top_bar = tk.Frame(
            self.root,
            bg=panel_bg,
            highlightbackground=panel_border,
            highlightthickness=2,
            padx=10,
            pady=6,
        )
        top_bar.pack(fill=tk.X, padx=8, pady=(8, 4))

        tk.Label(top_bar, text="ABYSSAL SLINGSHOT", bg=panel_bg, fg=fg_dark, font=("Arial", 12, "bold")).pack(
            side=tk.LEFT, padx=(0, 12)
        )

        self.stage_btns = []
        for idx, st in enumerate(STAGES):
            b = tk.Button(
                top_bar,
                text=st["name"],
                bg=btn_bg,
                fg=fg_dark,
                font=font_main,
                relief=tk.SOLID,
                bd=1,
                padx=8,
                pady=2,
                command=lambda i=idx: self.load_stage(i, reset_attempts=True),
            )
            b.pack(side=tk.LEFT, padx=2)
            self.stage_btns.append(b)

        self.lbl_gates = tk.Label(top_bar, text="Gates: 0/3", bg=panel_bg, fg=fg_dark, font=font_mono)
        self.lbl_gates.pack(side=tk.RIGHT, padx=6)

        self.lbl_streak = tk.Label(top_bar, text="Streak: 0", bg=panel_bg, fg=fg_dark, font=font_mono)
        self.lbl_streak.pack(side=tk.RIGHT, padx=6)

        self.lbl_slingshots = tk.Label(top_bar, text="Slingshots: 0", bg=panel_bg, fg=fg_dark, font=font_mono)
        self.lbl_slingshots.pack(side=tk.RIGHT, padx=6)

        self.lbl_attempts = tk.Label(top_bar, text="Attempts: 1", bg=panel_bg, fg=fg_dark, font=font_mono)
        self.lbl_attempts.pack(side=tk.RIGHT, padx=6)

        self.canvas = tk.Canvas(
            self.root,
            width=self.width,
            height=self.height,
            bg="#051827",
            highlightthickness=2,
            highlightbackground=panel_border,
        )
        self.canvas.pack(fill=tk.BOTH, expand=True, padx=8, pady=4)
        self.canvas.bind("<Configure>", self._on_resize)
        self.canvas.bind("<Button-1>", self._on_canvas_pointer)
        self.canvas.bind("<B1-Motion>", self._on_canvas_pointer)

        bottom_bar = tk.Frame(
            self.root,
            bg=panel_bg,
            highlightbackground=panel_border,
            highlightthickness=2,
            padx=10,
            pady=6,
        )
        bottom_bar.pack(fill=tk.X, padx=8, pady=(4, 8))

        tk.Label(bottom_bar, text="Angle", bg=panel_bg, fg=fg_dark, font=font_main).pack(side=tk.LEFT)
        self.angle_var = tk.DoubleVar(value=-18.0)
        self.angle_scale = tk.Scale(
            bottom_bar,
            from_=-85,
            to=85,
            resolution=1,
            orient=tk.HORIZONTAL,
            variable=self.angle_var,
            bg=panel_bg,
            fg=fg_dark,
            troughcolor="#e0f2fe",
            highlightthickness=0,
            length=150,
            command=self._on_slider_change,
        )
        self.angle_scale.pack(side=tk.LEFT, padx=(4, 10))
        self.lbl_angle = tk.Label(bottom_bar, text="-18°", bg=panel_bg, fg=fg_dark, font=font_mono, width=5)
        self.lbl_angle.pack(side=tk.LEFT, padx=(0, 12))

        tk.Label(bottom_bar, text="Speed", bg=panel_bg, fg=fg_dark, font=font_main).pack(side=tk.LEFT)
        self.speed_var = tk.DoubleVar(value=620.0)
        self.speed_scale = tk.Scale(
            bottom_bar,
            from_=260,
            to=1050,
            resolution=5,
            orient=tk.HORIZONTAL,
            variable=self.speed_var,
            bg=panel_bg,
            fg=fg_dark,
            troughcolor="#e0f2fe",
            highlightthickness=0,
            length=150,
            command=self._on_slider_change,
        )
        self.speed_scale.pack(side=tk.LEFT, padx=(4, 10))
        self.lbl_speed = tk.Label(bottom_bar, text="620", bg=panel_bg, fg=fg_dark, font=font_mono, width=5)
        self.lbl_speed.pack(side=tk.LEFT, padx=(0, 12))

        tk.Button(
            bottom_bar,
            text="Launch",
            bg="#38bdf8",
            fg=fg_dark,
            font=font_main,
            relief=tk.SOLID,
            bd=1,
            padx=12,
            pady=4,
            command=self.launch_probe,
        ).pack(side=tk.RIGHT, padx=3)

        tk.Button(
            bottom_bar,
            text="Reset",
            bg=btn_bg,
            fg=fg_dark,
            font=font_main,
            relief=tk.SOLID,
            bd=1,
            padx=10,
            pady=4,
            command=lambda: self.reset_probe(increment_attempt=True),
        ).pack(side=tk.RIGHT, padx=3)

        tk.Button(
            bottom_bar,
            text="Snap Line",
            bg=btn_bg,
            fg=fg_dark,
            font=font_main,
            relief=tk.SOLID,
            bd=1,
            padx=10,
            pady=4,
            command=self.snap_to_solution,
        ).pack(side=tk.RIGHT, padx=3)

        self.root.bind("<space>", lambda _e: self.launch_probe())
        self.root.bind("<r>", lambda _e: self.reset_probe(increment_attempt=True))
        self.root.bind("<R>", lambda _e: self.reset_probe(increment_attempt=True))

    def _on_resize(self, event):
        if event.width > 50 and event.height > 50:
            self.width = event.width
            self.height = event.height
            self._layout_stage()

    def _layout_stage(self):
        st = STAGES[self.stage_index]
        scale = max(0.62, min(1.18, min(self.width / 1280.0, self.height / 760.0)))

        self.launcher_pos = (self.width * st["launcher"]["x"], self.height * st["launcher"]["y"])
        self._update_muzzle()

        old_bh = {bh["id"]: bh for bh in self.black_holes}
        self.black_holes = []
        for idx, bh in enumerate(st["black_holes"]):
            prev = old_bh.get(bh["id"])
            self.black_holes.append({
                "id": bh["id"],
                "x": self.width * bh["x"],
                "y": self.height * bh["y"],
                "mass": bh["mass"],
                "scaled_mass": bh["mass"] * (scale ** 1.35),
                "spin": bh["spin"],
                "horizon_radius": bh["horizon_radius"] * scale,
                "influence_radius": bh["influence_radius"] * scale,
                "color": bh["color"],
                "swirl_phase": prev["swirl_phase"] if prev else idx * 1.2,
            })

        old_gates = {i: g for i, g in enumerate(self.gates)}
        self.gates = []
        for idx, g in enumerate(st["gates"]):
            prev = old_gates.get(idx)
            self.gates.append({
                "id": idx,
                "x": self.width * g["x"],
                "y": self.height * g["y"],
                "radius": g["radius"] * scale,
                "angle": g["angle"],
                "collected": prev["collected"] if prev else False,
            })

    def load_stage(self, idx: int, reset_attempts: bool = False):
        self.stage_index = idx % len(STAGES)
        st = STAGES[self.stage_index]
        if reset_attempts:
            self.attempts = 1

        for i, b in enumerate(self.stage_btns):
            b.configure(bg="#38bdf8" if i == self.stage_index else "#7dd3fc")

        self.aim_angle_deg = st["launcher"]["angle"]
        self.launch_speed = st["launcher"]["speed"]
        self.angle_var.set(self.aim_angle_deg)
        self.speed_var.set(self.launch_speed)
        self._sync_labels()
        self._layout_stage()

        for g in self.gates:
            g["collected"] = False

        self.reset_probe(increment_attempt=False)

    def reset_probe(self, increment_attempt: bool = True):
        if increment_attempt and self.phase != "aiming":
            self.attempts += 1
        self.phase = "aiming"
        self.probe = None
        self.trail = []
        self.slingshot_count = 0
        self.peak_speed = 0.0
        for g in self.gates:
            g["collected"] = False
        self._update_muzzle()
        self._update_hud()

    def _on_slider_change(self, _val):
        if self.phase != "aiming":
            self.reset_probe(increment_attempt=False)
        self.aim_angle_deg = float(self.angle_var.get())
        self.launch_speed = float(self.speed_var.get())
        self._sync_labels()
        self._update_muzzle()

    def _on_canvas_pointer(self, event):
        if self.phase != "aiming":
            return
        dx = event.x - self.launcher_pos[0]
        dy = event.y - self.launcher_pos[1]
        dist = math.hypot(dx, dy)
        if dist < 12.0:
            return
        deg = max(-85.0, min(85.0, math.degrees(math.atan2(dy, dx))))
        spd = 260.0 + min(1.0, max(0.0, (dist - 40.0) / 360.0)) * (1050.0 - 260.0)
        self.aim_angle_deg = deg
        self.launch_speed = spd
        self.angle_var.set(deg)
        self.speed_var.set(spd)
        self._sync_labels()
        self._update_muzzle()

    def _sync_labels(self):
        sign = "+" if self.aim_angle_deg > 0 else ""
        self.lbl_angle.configure(text=f"{sign}{int(round(self.aim_angle_deg))}°")
        self.lbl_speed.configure(text=f"{int(round(self.launch_speed))}")

    def _update_muzzle(self):
        rad = math.radians(self.aim_angle_deg)
        self.muzzle_pos = (
            self.launcher_pos[0] + math.cos(rad) * 54.0,
            self.launcher_pos[1] + math.sin(rad) * 54.0,
        )

    def _update_hud(self):
        collected = sum(1 for g in self.gates if g["collected"])
        self.lbl_gates.configure(text=f"Gates: {collected}/{len(self.gates)}")
        self.lbl_streak.configure(text=f"Streak: {self.streak}")
        self.lbl_slingshots.configure(text=f"Slingshots: {self.slingshot_count}")
        self.lbl_attempts.configure(text=f"Attempts: {self.attempts}")

    def compute_acceleration(self, x: float, y: float, vx: float, vy: float):
        ax = 0.0
        ay = 0.0
        strongest_pull = 0.0
        dominant_bh = None

        for bh in self.black_holes:
            dx = bh["x"] - x
            dy = bh["y"] - y
            dist = math.hypot(dx, dy) or 0.001
            min_safe = max(bh["horizon_radius"] * 1.4, 34.0)
            eff_dist = max(dist, min_safe)
            grav_mag = bh["scaled_mass"] / (eff_dist * eff_dist)

            if dist < bh["influence_radius"]:
                falloff = 1.0
            else:
                falloff = max(0.0, 1.0 - (dist - bh["influence_radius"]) / (bh["influence_radius"] * 0.75))

            nx = dx / dist
            ny = dy / dist
            tx = -ny
            ty = nx

            spin_force = (bh["spin"] * bh["scaled_mass"] * 0.14) / (
                max(dist, bh["horizon_radius"] * 1.5) ** 1.65
            )
            radial_vel = vx * nx + vy * ny
            tangential_boost = (
                abs(bh["spin"]) * 32.0 * falloff
                if (dist < bh["influence_radius"] * 0.9 and radial_vel > -50.0)
                else 0.0
            )

            total_radial = grav_mag * falloff
            total_tangent = (spin_force + tangential_boost) * falloff

            ax += nx * total_radial + tx * total_tangent
            ay += ny * total_radial + ty * total_tangent

            if total_radial > strongest_pull:
                strongest_pull = total_radial
                dominant_bh = bh

        return ax, ay, strongest_pull, dominant_bh

    def launch_probe(self):
        if self.phase != "aiming":
            return
        for g in self.gates:
            g["collected"] = False
        rad = math.radians(self.aim_angle_deg)
        self.probe = {
            "x": self.muzzle_pos[0],
            "y": self.muzzle_pos[1],
            "vx": math.cos(rad) * self.launch_speed,
            "vy": math.sin(rad) * self.launch_speed,
            "radius": 8.5,
            "last_speed": self.launch_speed,
            "cooldowns": {},
        }
        self.trail = [(self.probe["x"], self.probe["y"])]
        self.slingshot_count = 0
        self.peak_speed = self.launch_speed
        self.phase = "flying"
        self._update_hud()

    def snap_to_solution(self):
        if self.phase != "aiming":
            self.reset_probe(increment_attempt=False)
        total_gates = len(self.gates)
        if total_gates == 0:
            return
        best = None
        dt = 0.014

        for deg in range(-75, 76, 2):
            for spd in range(300, 1021, 20):
                rad = math.radians(deg)
                x, y = self.muzzle_pos
                vx, vy = math.cos(rad) * spd, math.sin(rad) * spd
                hit_set = set()
                hit_horizon = False
                min_gap = 1e9

                for step in range(350):
                    ax, ay, _, _ = self.compute_acceleration(x, y, vx, vy)
                    vx += ax * dt
                    vy += ay * dt
                    x += vx * dt
                    y += vy * dt

                    for bh in self.black_holes:
                        if math.hypot(x - bh["x"], y - bh["y"]) <= bh["horizon_radius"] * 0.9:
                            hit_horizon = True
                            break
                    if hit_horizon:
                        break

                    for idx, gate in enumerate(self.gates):
                        d = math.hypot(x - gate["x"], y - gate["y"])
                        cap_r = gate["radius"] * 1.65
                        if d <= cap_r:
                            hit_set.add(idx)
                        elif idx not in hit_set:
                            min_gap = min(min_gap, max(0.0, d - cap_r))

                    if len(hit_set) == total_gates:
                        self.aim_angle_deg = float(deg)
                        self.launch_speed = float(spd)
                        self.angle_var.set(self.aim_angle_deg)
                        self.speed_var.set(self.launch_speed)
                        self._sync_labels()
                        self._update_muzzle()
                        return

                    if x < -100 or x > self.width + 100 or y < -100 or y > self.height + 100:
                        break

                if not hit_horizon:
                    score = len(hit_set) * 1500.0 - min_gap
                    if best is None or score > best[0]:
                        best = (score, float(deg), float(spd))

        if best is not None:
            _, deg, spd = best
            self.aim_angle_deg = deg
            self.launch_speed = spd
            self.angle_var.set(deg)
            self.speed_var.set(spd)
            self._sync_labels()
            self._update_muzzle()

    def _step_physics(self, dt: float):
        for bh in self.black_holes:
            bh["swirl_phase"] += bh["spin"] * dt * 2.6

        if self.phase != "flying" or self.probe is None:
            return

        sub_steps = 4
        sub_dt = dt / sub_steps

        for _ in range(sub_steps):
            p = self.probe
            ax, ay, strongest_pull, dom_bh = self.compute_acceleration(p["x"], p["y"], p["vx"], p["vy"])
            p["vx"] += ax * sub_dt
            p["vy"] += ay * sub_dt

            spd = math.hypot(p["vx"], p["vy"])
            if spd > 1650.0:
                ratio = 1650.0 / spd
                p["vx"] *= ratio
                p["vy"] *= ratio
                spd = 1650.0

            p["x"] += p["vx"] * sub_dt
            p["y"] += p["vy"] * sub_dt
            self.peak_speed = max(self.peak_speed, spd)

            if dom_bh and strongest_pull > 220.0 and spd > p["last_speed"] + 1.4:
                cd = p["cooldowns"].get(dom_bh["id"], 0.0)
                if cd <= 0.0:
                    p["cooldowns"][dom_bh["id"]] = 0.75
                    self.slingshot_count += 1
                    self._update_hud()

            for k in list(p["cooldowns"].keys()):
                p["cooldowns"][k] = max(0.0, p["cooldowns"][k] - sub_dt)
            p["last_speed"] = spd

            for bh in self.black_holes:
                if math.hypot(p["x"] - bh["x"], p["y"] - bh["y"]) <= bh["horizon_radius"] * 0.88:
                    self.phase = "lost"
                    return

            for gate in self.gates:
                if not gate["collected"]:
                    d = math.hypot(p["x"] - gate["x"], p["y"] - gate["y"])
                    if d <= gate["radius"] * 1.65 + p["radius"]:
                        gate["collected"] = True
                        self._update_hud()
                        if all(g["collected"] for g in self.gates):
                            self.phase = "won"
                            self.streak += 1
                            self._update_hud()
                            return

            margin = 55.0
            if p["x"] < -margin or p["x"] > self.width + margin or p["y"] < -margin or p["y"] > self.height + margin:
                self.phase = "lost"
                return

        if not self.trail or math.hypot(self.probe["x"] - self.trail[-1][0], self.probe["y"] - self.trail[-1][1]) >= 5.0:
            self.trail.append((self.probe["x"], self.probe["y"]))
            if len(self.trail) > 260:
                self.trail.pop(0)

    def _render(self):
        c = self.canvas
        c.delete("all")

        # Tethers between gates
        for i in range(len(self.gates) - 1):
            g_a = self.gates[i]
            g_b = self.gates[i + 1]
            color = "#34d399" if (g_a["collected"] and g_b["collected"]) else "#67e8f9"
            c.create_line(g_a["x"], g_a["y"], g_b["x"], g_b["y"], fill=color, dash=(6, 6), width=2)

        # Black holes
        for bh in self.black_holes:
            r_inf = bh["influence_radius"]
            r_hor = bh["horizon_radius"]
            c.create_oval(bh["x"] - r_inf, bh["y"] - r_inf, bh["x"] + r_inf, bh["y"] + r_inf, outline=bh["color"], dash=(5, 7))
            for arm in range(4):
                ang = bh["swirl_phase"] + arm * (math.pi / 2.0)
                ex = bh["x"] + math.cos(ang) * (r_inf * 0.65)
                ey = bh["y"] + math.sin(ang) * (r_inf * 0.65)
                c.create_line(bh["x"], bh["y"], ex, ey, fill=bh["color"], width=2)
            c.create_oval(
                bh["x"] - r_hor,
                bh["y"] - r_hor,
                bh["x"] + r_hor,
                bh["y"] + r_hor,
                fill="#010307",
                outline="#e0f2fe",
                width=2,
            )
            spin_txt = f"+{bh['spin']:.1f}" if bh["spin"] >= 0 else f"{bh['spin']:.1f}"
            c.create_text(bh["x"], bh["y"] + r_hor + 14, text=spin_txt, fill="#fde68a", font=("Courier New", 9, "bold"))

        # Checkpoint gates
        for gate in self.gates:
            r = gate["radius"]
            col = "#34d399" if gate["collected"] else "#fbbf24"
            c.create_oval(gate["x"] - r, gate["y"] - r, gate["x"] + r, gate["y"] + r, outline=col, width=4)
            label = "OK" if gate["collected"] else str(gate["id"] + 1)
            c.create_text(gate["x"], gate["y"], text=label, fill=col, font=("Arial", 10, "bold"))

        # Trajectory preview
        if self.phase == "aiming":
            rad = math.radians(self.aim_angle_deg)
            x, y = self.muzzle_pos
            vx, vy = math.cos(rad) * self.launch_speed, math.sin(rad) * self.launch_speed
            dt = 0.015
            for step in range(220):
                ax, ay, _, _ = self.compute_acceleration(x, y, vx, vy)
                vx += ax * dt
                vy += ay * dt
                x += vx * dt
                y += vy * dt
                if step % 3 == 0:
                    c.create_oval(x - 2.5, y - 2.5, x + 2.5, y + 2.5, fill="#67e8f9", outline="")
                if any(math.hypot(x - bh["x"], y - bh["y"]) <= bh["horizon_radius"] * 0.85 for bh in self.black_holes):
                    break

        # Neon pipe launcher
        c.create_line(self.launcher_pos[0], self.launcher_pos[1], self.muzzle_pos[0], self.muzzle_pos[1], fill="#22d3ee", width=8)
        c.create_oval(
            self.launcher_pos[0] - 12,
            self.launcher_pos[1] - 12,
            self.launcher_pos[0] + 12,
            self.launcher_pos[1] + 12,
            fill="#082f49",
            outline="#67e8f9",
            width=2,
        )

        # Trail and probe
        if len(self.trail) > 1:
            flat = [coord for pt in self.trail for coord in pt]
            c.create_line(*flat, fill="#22d3ee", width=3)

        if self.phase != "lost":
            px, py = (self.probe["x"], self.probe["y"]) if self.probe else self.muzzle_pos
            c.create_oval(px - 7, py - 7, px + 7, py + 7, fill="#f0fdfa", outline="#02131d", width=2)

        if self.phase == "won":
            c.create_text(self.width / 2, 46, text="STAGE CLEARED", fill="#34d399", font=("Arial", 18, "bold"))
        elif self.phase == "lost":
            c.create_text(self.width / 2, 46, text="PROBE LOST - PRESS R", fill="#fb7185", font=("Arial", 18, "bold"))

    def _tick(self):
        dt = 0.016
        self.time += dt
        self._step_physics(dt)
        self._render()
        self.root.after(16, self._tick)


def main():
    root = tk.Tk()
    AbyssalSlingshotPython(root)
    root.mainloop()


if __name__ == "__main__":
    main()

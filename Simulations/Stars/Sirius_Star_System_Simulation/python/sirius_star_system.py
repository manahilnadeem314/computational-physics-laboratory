"""
Sirius Star System — educational 2D observational companion.
Controls: drag to look around, mouse wheel to zoom, click either star for notes.
"""
import math
import random
import tkinter as tk
from tkinter import ttk

W, H = 1000, 700

NOTES = {
    "Sirius A": ("A1V · ~9,940 K · 50.1 yr orbit",
        "Bright blue-white main-sequence star about twice the Sun's mass, with a strong blue glow and four-point diffraction rays."),
    "Sirius B": ("DA2 white dwarf · ~25,200 K · 50.1 yr orbit",
        "Faint, dense white dwarf companion roughly the mass of the Sun packed into an Earth-sized core, circling Sirius A every 50.1 years.")
}

class SiriusApp:
    def __init__(self, root):
        self.root = root
        root.title("Sirius Star System Simulation")
        root.geometry("1100x760")
        root.configure(bg="#000000")
        self.canvas = tk.Canvas(root, bg="#000000", highlightthickness=0)
        self.canvas.pack(fill="both", expand=True)
        self.spikes = tk.DoubleVar(value=1.0)
        self.orbit_speed = tk.DoubleVar(value=1.0)
        self.companion = tk.BooleanVar(value=True)
        self.playing = True
        self.angle = 0.65
        self.camera_angle = 0.0
        self.zoom = 1.0
        self.selected = "Sirius A"
        self.drag = None
        self.stars = [(random.random(), random.random(), random.uniform(.3, 1.0)) for _ in range(240)]
        self.panel = tk.Frame(root, bg="#050505", highlightbackground="#333333", highlightthickness=1)
        self.panel.place(relx=1.0, x=-18, y=18, anchor="ne", width=290)
        tk.Label(self.panel, text="Sirius", fg="#f0f6ff", bg="#050505",
                 font=("Arial", 22, "normal")).pack(anchor="w", padx=15, pady=(12, 0))
        tk.Label(self.panel, text="Observed from Earth · ~8.6 ly", fg="#888888",
                 bg="#050505", font=("Arial", 9)).pack(anchor="w", padx=15)
        self.title = tk.Label(self.panel, text="Sirius A", fg="#f0f6ff", bg="#050505",
                              font=("Arial", 14))
        self.title.pack(anchor="w", padx=15, pady=(14, 0))
        self.meta = tk.Label(self.panel, text="", fg="#9ca3af", bg="#050505",
                             font=("Courier", 9))
        self.meta.pack(anchor="w", padx=15)
        self.desc = tk.Label(self.panel, text="", fg="#d1d5db", bg="#050505",
                             font=("Arial", 9), wraplength=255, justify="left")
        self.desc.pack(anchor="w", padx=15, pady=(8, 12))
        self._update_notes()
        self._slider("Glow & rays", self.spikes, .2, 2.0)
        self._slider("Orbit speed", self.orbit_speed, .1, 3.0)
        row = tk.Frame(self.panel, bg="#050505"); row.pack(fill="x", padx=12, pady=8)
        self._button(row, "Companion: on", self.toggle_companion).pack(side="left", expand=True, fill="x", padx=2)
        self.pause_btn = self._button(row, "Pause", self.toggle_pause)
        self.pause_btn.pack(side="left", expand=True, fill="x", padx=2)
        self._button(self.panel, "Reset view", self.reset).pack(fill="x", padx=14, pady=(0, 12))
        self.canvas.bind("<Configure>", lambda e: self.draw())
        self.canvas.bind("<ButtonPress-1>", self.start_drag)
        self.canvas.bind("<B1-Motion>", self.drag_view)
        self.canvas.bind("<ButtonRelease-1>", self.pick_star)
        self.canvas.bind("<MouseWheel>", self.wheel)
        self.canvas.bind("<Button-4>", lambda e: self.change_zoom(1.1))
        self.canvas.bind("<Button-5>", lambda e: self.change_zoom(.9))
        self.tick()

    def _button(self, parent, label, command):
        return tk.Button(parent, text=label, command=command, fg="#ddd", bg="#080808",
                         activebackground="#171717", activeforeground="white",
                         relief="flat", highlightbackground="#444", font=("Arial", 9))

    def _slider(self, label, var, lo, hi):
        tk.Label(self.panel, text=label, fg="#ddd", bg="#050505",
                 font=("Arial", 9)).pack(anchor="w", padx=14, pady=(5, 0))
        ttk.Scale(self.panel, from_=lo, to=hi, variable=var, command=lambda _: self.draw()).pack(fill="x", padx=14)

    def _update_notes(self):
        meta, desc = NOTES[self.selected]
        self.title.config(text=self.selected)
        self.meta.config(text=meta)
        self.desc.config(text=desc)

    def toggle_companion(self):
        self.companion.set(not self.companion.get())
        for child in self.panel.winfo_children():
            if isinstance(child, tk.Frame):
                for w in child.winfo_children():
                    if isinstance(w, tk.Button) and w.cget("text").startswith("Companion"):
                        w.config(text="Companion: " + ("on" if self.companion.get() else "off"))
        self.draw()

    def toggle_pause(self):
        self.playing = not self.playing
        self.pause_btn.config(text="Pause" if self.playing else "Resume")

    def reset(self):
        self.camera_angle, self.zoom = 0.0, 1.0
        self.draw()

    def start_drag(self, e):
        self.drag = (e.x, e.y)

    def drag_view(self, e):
        if self.drag:
            self.camera_angle += (e.x - self.drag[0]) * .008
            self.drag = (e.x, e.y)
            self.draw()

    def pick_star(self, e):
        if self.drag and abs(e.x-self.drag[0])+abs(e.y-self.drag[1]) > 4:
            self.drag = None
            return
        # Select based on nearest projected star.
        a, b = self.positions()
        if math.hypot(e.x-a[0], e.y-a[1]) < 55: self.selected = "Sirius A"
        elif self.companion.get() and math.hypot(e.x-b[0], e.y-b[1]) < 35: self.selected = "Sirius B"
        self._update_notes()
        self.drag = None

    def wheel(self, e):
        self.change_zoom(1.1 if e.delta > 0 else .9)

    def change_zoom(self, factor):
        self.zoom = max(.55, min(2.4, self.zoom*factor))
        self.draw()

    def positions(self):
        w, h = max(1, self.canvas.winfo_width()), max(1, self.canvas.winfo_height())
        cx, cy = w*.48, h*.54
        r = min(w, h)*.17*self.zoom
        x = self.angle
        return ((cx, cy), (cx+math.cos(x+self.camera_angle)*r, cy+math.sin(x+self.camera_angle)*r*.58))

    def glow(self, x, y, radius, color, layers=7):
        for i in range(layers, 0, -1):
            rr = radius*(1+i*.42)
            self.canvas.create_oval(x-rr, y-rr, x+rr, y+rr, fill=color if i==layers else "",
                                    outline=color, width=max(1, i//3), stipple="gray50" if i>3 else "")

    def draw(self):
        c = self.canvas; c.delete("all")
        w, h = max(1, c.winfo_width()), max(1, c.winfo_height())
        for x, y, s in self.stars:
            c.create_oval(x*w, y*h, x*w+s*1.5, y*h+s*1.5, fill="#9db9d5", outline="")
        a, b = self.positions()
        # Stylized orbit path and star rendering; not a scale-accurate model.
        c.create_oval(a[0]-abs(b[0]-a[0])*1.08, a[1]-abs(b[1]-a[1])*.65,
                      a[0]+abs(b[0]-a[0])*1.08, a[1]+abs(b[1]-a[1])*.65,
                      outline="#26394c", dash=(3, 7))
        self.glow(*a, 22*self.spikes.get(), "#164c83")
        c.create_oval(a[0]-15, a[1]-15, a[0]+15, a[1]+15, fill="#b9e7ff", outline="#e5f7ff", width=2)
        for ang in (0, math.pi/2):
            dx, dy = math.cos(ang)*43*self.spikes.get(), math.sin(ang)*43*self.spikes.get()
            c.create_line(a[0]-dx, a[1]-dy, a[0]+dx, a[1]+dy, fill="#8ccfff", width=2)
        if self.companion.get():
            self.glow(*b, 8, "#657caa")
            c.create_oval(b[0]-5, b[1]-5, b[0]+5, b[1]+5, fill="#f1f4ff", outline="#ffffff")
        c.create_text(a[0], a[1]+34, text="Sirius A", fill="#b8dfff", font=("Arial", 10))
        if self.companion.get(): c.create_text(b[0], b[1]+22, text="Sirius B", fill="#cbd5e1", font=("Arial", 9))
        c.create_text(18, h-20, anchor="sw", text="Drag to look · Scroll to zoom · Click a star for notes",
                      fill="#64748b", font=("Arial", 9))

    def tick(self):
        if self.playing:
            self.angle += .008*self.orbit_speed.get()
            if self.angle > math.tau: self.angle -= math.tau
            self.draw()
        self.root.after(33, self.tick)

if __name__ == "__main__":
    root = tk.Tk()
    app = SiriusApp(root)
    root.mainloop()

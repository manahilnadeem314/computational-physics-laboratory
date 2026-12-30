"""Rigel — Blue Supergiant Field Study (Python edition).

Interactive Tkinter visualization inspired by the supplied Three.js HTML study.
Run: python python/rigel_field_study.py
Requires Python 3 with Tkinter.
"""
import math
import random
import tkinter as tk
from tkinter import ttk

BG = "#050811"
INK = "#f3efe6"
NOTES = {
    "photosphere": ("Boiling Blue Photosphere",
        "Vast, shifting currents of royal blue and bright cyan plasma across a star nearly eighty times wider than our Sun."),
    "limb": ("Luminous Outer Rim",
        "A bright cyan-white edge representing the apparent outer atmosphere and stellar-wind region.")
}

class RigelStudy:
    def __init__(self, root):
        self.root = root
        root.title("Rigel — Blue Supergiant Field Study")
        root.geometry("1120x760")
        root.configure(bg=BG)
        self.canvas = tk.Canvas(root, bg=BG, highlightthickness=0)
        self.canvas.pack(fill="both", expand=True)
        self.playing = True
        self.speed = tk.DoubleVar(value=1.0)
        self.show_name = tk.BooleanVar(value=True)
        self.t = 0.0
        self.yaw = 0.0
        self.pitch = 0.0
        self.zoom = 1.0
        self.drag = None
        self.stars = self.make_stars(950)
        self.panel = tk.Frame(root, bg="#121622", padx=17, pady=15,
                              highlightbackground="#4b5563", highlightthickness=1)
        self.panel.place(relx=1, x=-18, y=18, anchor="ne", width=310)
        tk.Label(self.panel, text="RIGEL", bg="#121622", fg=INK,
                 font=("Montserrat", 21, "light")).pack(anchor="w")
        tk.Label(self.panel, text="BETA ORIONIS  ·  B8 Ia SUPERGIANT",
                 bg="#121622", fg="#b9c7d9", font=("Montserrat", 8)).pack(anchor="w", pady=(2,12))
        tk.Label(self.panel, text="~12,100 K", bg="#121622", fg="#e2f5fa",
                 font=("Montserrat", 12)).pack(anchor="w")
        self.heading = tk.Label(self.panel, text=NOTES["photosphere"][0],
                 bg="#121622", fg=INK, wraplength=270, justify="left",
                 font=("Montserrat", 10))
        self.heading.pack(anchor="w", pady=(18,5))
        self.description = tk.Label(self.panel, text=NOTES["photosphere"][1],
                 bg="#121622", fg="#d8d2c7", wraplength=270, justify="left",
                 font=("Montserrat", 9))
        self.description.pack(anchor="w")
        tk.Label(self.panel, text="SURFACE MOTION & BREEZE",
                 bg="#121622", fg="#c5d1df", font=("Montserrat", 8)).pack(anchor="w",pady=(18,3))
        self.speed_label = tk.Label(self.panel, text="1.0×", bg="#121622", fg=INK)
        self.speed_label.pack(anchor="e")
        scale = tk.Scale(self.panel, from_=0.2, to=2.5, resolution=.05,
                         orient="horizontal", variable=self.speed, command=self.speed_changed,
                         bg="#121622", fg=INK, troughcolor="#334155", highlightthickness=0,
                         length=265)
        scale.pack()
        row = tk.Frame(self.panel, bg="#121622"); row.pack(fill="x", pady=12)
        self.name_btn = tk.Button(row, text="Name: Shown", command=self.toggle_name,
                                  bg="#263244", fg=INK, relief="flat")
        self.name_btn.pack(side="left", expand=True, fill="x", padx=(0,4))
        self.pause_btn = tk.Button(row, text="Pause", command=self.toggle_pause,
                                   bg="#263244", fg=INK, relief="flat")
        self.pause_btn.pack(side="left", expand=True, fill="x", padx=(4,0))
        tk.Button(self.panel, text="Return to default view", command=self.reset,
                  bg="#1b2636", fg="#b9c7d9", relief="flat").pack(fill="x")
        self.canvas.bind("<Configure>", lambda e: self.draw())
        self.canvas.bind("<ButtonPress-1>", self.start_drag)
        self.canvas.bind("<B1-Motion>", self.drag_view)
        self.canvas.bind("<ButtonRelease-1>", self.inspect_click)
        self.canvas.bind("<MouseWheel>", self.wheel)
        self.canvas.bind("<Button-4>", lambda e:self.zoom_by(1.1))
        self.canvas.bind("<Button-5>", lambda e:self.zoom_by(.9))
        self.draw()
        self.tick()

    def make_stars(self, n):
        rng = random.Random(42)
        return [(rng.random(), rng.random(), rng.choice(["#c5e7ff","#e8f5ff","#b4d8ff"]))
                for _ in range(n)]

    def speed_changed(self, _):
        self.speed_label.config(text=f"{self.speed.get():.1f}×")

    def toggle_name(self):
        self.show_name.set(not self.show_name.get())
        self.name_btn.config(text="Name: " + ("Shown" if self.show_name.get() else "Hidden"))
        self.draw()

    def toggle_pause(self):
        self.playing = not self.playing
        self.pause_btn.config(text="Pause" if self.playing else "Resume")

    def reset(self):
        self.yaw = self.pitch = 0.0
        self.zoom = 1.0
        self.draw()

    def start_drag(self, e):
        self.drag = (e.x, e.y, self.yaw, self.pitch)

    def drag_view(self, e):
        if self.drag:
            x,y,yaw,pitch = self.drag
            self.yaw = yaw + (e.x-x)*.008
            self.pitch = max(-1.2,min(1.2,pitch+(e.y-y)*.008))
            self.draw()

    def inspect_click(self, e):
        self.drag = None
        w,h=self.canvas.winfo_width(),self.canvas.winfo_height()
        cx=(w-340)/2; cy=h*.53; r=min(w-360,h)*.235*self.zoom
        d=math.hypot(e.x-cx,e.y-cy)
        if d < r*1.08:
            key="limb" if d>r*.94 else "photosphere"
            self.heading.config(text=NOTES[key][0])
            self.description.config(text=NOTES[key][1])

    def wheel(self,e):
        self.zoom_by(1.1 if e.delta>0 else .9)

    def zoom_by(self,factor):
        self.zoom=max(.65,min(1.8,self.zoom*factor))
        self.draw()

    def draw(self):
        c=self.canvas
        if not c.winfo_exists(): return
        c.delete("all")
        w=max(400,c.winfo_width()); h=max(400,c.winfo_height())
        area=w-340; cx=area/2; cy=h*.53; radius=min(area,h)*.235*self.zoom
        for x,y,col in self.stars:
            c.create_oval(x*area,y*h,x*area+1.4,y*h+1.4,fill=col,outline="")
        # soft atmospheric halo
        for i in range(14,0,-1):
            rr=radius*(1.0+i*.055)
            c.create_oval(cx-rr,cy-rr,cx+rr,cy+rr,
                          outline="#075985",width=2)
        c.create_oval(cx-radius*1.045,cy-radius*1.045,cx+radius*1.045,cy+radius*1.045,
                      outline="#67e8f9",width=4)
        # Sphere shading and moving mottled photosphere patches.
        c.create_oval(cx-radius,cy-radius,cx+radius,cy+radius,fill="#075985",outline="#bae6fd",width=1)
        # Clip patches approximately to circular projected disk.
        for i in range(180):
            a=i*2.39996+self.t*.10*self.speed.get()+self.yaw
            rr=radius*math.sqrt(((i*37)%181)/181)
            px=cx+math.cos(a)*rr
            py=cy+math.sin(a)*rr*.91
            size=radius*(.025+(i%6)*.008)
            color=("#1d4ed8" if i%5 in (0,1) else "#22d3ee" if i%5 in (2,3) else "#a5f3fc")
            if math.hypot(px-cx,py-cy)<radius-size*.4:
                c.create_oval(px-size,py-size*.65,px+size,py+size*.65,
                              fill=color,outline="",stipple="gray50")
        # Bright cyan-white limb
        c.create_oval(cx-radius*.985,cy-radius*.985,cx+radius*.985,cy+radius*.985,
                      outline="#a5f3fc",width=2)
        if self.show_name.get():
            c.create_text(cx,cy+radius+65,text="R I G E L",fill="#f3efe6",
                          font=("Montserrat",18,"light"))
        c.create_text(18,h-22,text="Drag to look around  ·  Scroll to zoom  ·  Tap the star or rim",
                      fill="#9aa8bc",anchor="w",font=("Montserrat",9))

    def tick(self):
        if self.playing:
            self.t += .035*self.speed.get()
            self.draw()
        self.root.after(40,self.tick)

if __name__ == "__main__":
    root=tk.Tk()
    app=RigelStudy(root)
    root.mainloop()

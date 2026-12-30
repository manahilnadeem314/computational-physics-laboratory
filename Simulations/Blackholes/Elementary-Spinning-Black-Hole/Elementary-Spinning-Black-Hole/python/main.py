"""Elementary spinning black hole: standard-library Tkinter visualisation.

This is a stylised 2D animation. It does not solve Kerr geodesics.
"""
import math
import random
import tkinter as tk

WIDTH, HEIGHT = 1100, 720
BG = "#000000"
BLUE = (65, 155, 255)
PALE = (190, 232, 255)


def rgb(colour, alpha=1.0):
    return "#%02x%02x%02x" % tuple(max(0, min(255, int(c * alpha))) for c in colour)


class BlackHoleApp:
    def __init__(self, root):
        self.root = root
        root.title("Elementary Spinning Black Hole — Python")
        root.configure(bg=BG)
        self.canvas = tk.Canvas(root, width=WIDTH, height=HEIGHT, bg=BG,
                                highlightthickness=0)
        self.canvas.pack(fill="both", expand=True)
        self.t = 0.0
        rng = random.Random(8042)
        self.stars = [(rng.random(), rng.random(), rng.uniform(.6, 1.8),
                       rng.uniform(.15, .52), rng.uniform(0, 6.28),
                       rng.uniform(1.0, 4.5), rng.choice([
                           (145, 205, 255), (120, 230, 255), (255, 218, 145),
                           (205, 165, 255), (245, 245, 255)])) for _ in range(190)]
        self.draw()

    def draw(self):
        c = self.canvas
        c.delete("all")
        w, h = max(1, c.winfo_width()), max(1, c.winfo_height())
        cx, cy = w * .5, h * .5
        r = min(w, h) * .14
        self.t += .035

        for u, v, size, alpha, phase, speed, colour in self.stars:
            wave = .18 + .82 * ((1 + math.sin(self.t * speed + phase)) * .5) ** 1.8
            x, y = u * w, v * h
            dx, dy = x - cx, y - cy
            d = math.hypot(dx, dy)
            if .8 * r < d < 4.5 * r:
                push = 8.0 * (1.45 * r) / max(.9 * r, d)
                x += dx / max(1, d) * push
                y += dy / max(1, d) * push
            c.create_oval(x-size, y-size, x+size, y+size,
                          fill=rgb(colour, alpha * wave), outline="")

        # Soft halo, drawn as concentric low-contrast ellipses.
        for i in range(14, 0, -1):
            rr = r * (1.02 + i * .045)
            c.create_oval(cx-rr, cy-rr*.34, cx+rr, cy+rr*.34,
                          outline=rgb(BLUE, .018 + .006 * (14-i)), width=2)

        # Rear half of segmented, inclined disk.
        for layer in range(8):
            rr = r * (1.28 + layer * .175)
            for seg in range(18):
                a = self.t * (1.35 - layer*.085) + seg * math.tau/18 + layer*.22
                span = math.tau/18 * (.55 + .12 * math.sin(layer*1.7 + seg))
                mid = a + span/2
                if math.sin(mid) < 0:
                    bright = (.25 + .68 * (.5 + .5*math.cos(mid))) * (1-layer*.055)
                    c.create_arc(cx-rr, cy-rr*.34, cx+rr, cy+rr*.34,
                                 start=-math.degrees(a+span), extent=math.degrees(span),
                                 style="arc", outline=rgb(PALE if layer < 2 else BLUE, bright),
                                 width=max(2, int(r*(.068-layer*.0025))))

        # Upper/lower lensing arcs and photon rim.
        c.create_oval(cx-r*1.24, cy-r*1.24*.34, cx+r*1.24, cy+r*1.24*.34,
                      outline="#397ec0", width=max(3, int(r*.10)))
        c.create_oval(cx-r, cy-r, cx+r, cy+r, fill="#000000", outline="")
        c.create_oval(cx-r*1.02, cy-r*1.02, cx+r*1.02, cy+r*1.02,
                      outline="#c9efff", width=max(2, int(r*.035)))

        # Front disk segments.
        for layer in range(8):
            rr = r * (1.28 + layer * .175)
            for seg in range(18):
                a = self.t * (1.35 - layer*.085) + seg * math.tau/18 + layer*.22
                span = math.tau/18 * (.55 + .12 * math.sin(layer*1.7 + seg))
                mid = a + span/2
                if math.sin(mid) >= 0:
                    bright = (.32 + .65 * (.5 + .5*math.cos(mid))) * (1-layer*.05)
                    c.create_arc(cx-rr, cy-rr*.34, cx+rr, cy+rr*.34,
                                 start=-math.degrees(a+span), extent=math.degrees(span),
                                 style="arc", outline=rgb(PALE if layer < 2 else BLUE, bright),
                                 width=max(2, int(r*(.072-layer*.0025))))

        # Minimal component callouts.
        fs = max(10, min(13, int(r*.14)))
        labels = [
            ("event horizon", cx, cy+r*2.0, "center", cx, cy),
            ("photon ring", cx-r*2.0, cy-r*1.55, "right", cx-r*.72, cy-r*.7),
            ("gravitational lensing halo", cx+r*1.75, cy-r*1.8, "left", cx+r*.45, cy-r*.9),
            ("accretion disk", cx+r*2.5, cy+r*.9, "left", cx+r*1.7, cy+r*.1),
            ("frame-dragging region", cx+r*1.95, cy+r*1.65, "left", cx+r*.8, cy+r*.5),
        ]
        for label, tx, ty, align, ax, ay in labels:
            c.create_line(ax, ay, tx, ty, fill="#79b9e8", width=1)
            c.create_oval(ax-2, ay-2, ax+2, ay+2, fill="#d5f2ff", outline="")
            c.create_text(tx, ty, text=label, fill="#e4f4ff", anchor=align,
                          font=("Arial", fs, "bold"))
        self.root.after(33, self.draw)


if __name__ == "__main__":
    root = tk.Tk()
    BlackHoleApp(root)
    root.mainloop()

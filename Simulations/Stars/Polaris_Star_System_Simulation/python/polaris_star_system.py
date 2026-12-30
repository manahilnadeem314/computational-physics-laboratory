"""Polaris star system — interactive 2D educational adaptation (Tkinter)."""
import math, random, tkinter as tk
from tkinter import ttk

class PolarisApp:
    def __init__(self, root):
        self.root=root; root.title("Polaris Star System Simulation"); root.geometry("1100x760"); root.configure(bg="#161712")
        self.canvas=tk.Canvas(root,bg="#161712",highlightthickness=0); self.canvas.pack(fill="both",expand=True)
        self.speed=tk.DoubleVar(value=1.0); self.playing=True; self.labels=True; self.phase=0.0; self.zoom=1.0; self.yaw=0.0
        self.selected="Polaris A"; self.drag=None
        self.stars=[(random.random(),random.random(),random.uniform(.5,1.5)) for _ in range(300)]
        self.panel=tk.Frame(root,bg="#050505",highlightbackground="#333",highlightthickness=1)
        self.panel.place(relx=1,x=-18,y=18,anchor="ne",width=290)
        tk.Label(self.panel,text="Polaris System",fg="#f4f5ee",bg="#050505",font=("Arial",19)).pack(anchor="w",padx=14,pady=(12,2))
        tk.Label(self.panel,text="Alpha Ursae Minoris · About 447 light-years away",fg="#999",bg="#050505",font=("Arial",8),wraplength=255).pack(anchor="w",padx=14)
        tk.Label(self.panel,text="6,015 K  ·  F7Ib star  ·  3.97 days",fg="#ddd",bg="#050505",font=("Courier",9)).pack(anchor="w",padx=14,pady=12)
        self.heading=tk.Label(self.panel,text="",fg="#eee",bg="#050505",font=("Arial",10)); self.heading.pack(anchor="w",padx=14)
        self.desc=tk.Label(self.panel,text="",fg="#ccc",bg="#050505",font=("Arial",9),wraplength=255,justify="left"); self.desc.pack(anchor="w",padx=14,pady=(5,12))
        self.notes()
        tk.Label(self.panel,text="Pulse speed",fg="#ddd",bg="#050505").pack(anchor="w",padx=14)
        ttk.Scale(self.panel,from_=.2,to=2.5,variable=self.speed,command=lambda _:self.draw()).pack(fill="x",padx=14,pady=5)
        row=tk.Frame(self.panel,bg="#050505"); row.pack(fill="x",padx=12,pady=8)
        self.labelbtn=tk.Button(row,text="Star labels: On",command=self.toggle_labels,bg="#080808",fg="#ddd",relief="flat"); self.labelbtn.pack(side="left",expand=True,fill="x",padx=2)
        self.pausebtn=tk.Button(row,text="Pause",command=self.toggle_pause,bg="#080808",fg="#ddd",relief="flat"); self.pausebtn.pack(side="left",expand=True,fill="x",padx=2)
        tk.Button(self.panel,text="Reset view",command=self.reset,bg="#080808",fg="#ccc",relief="flat").pack(fill="x",padx=14,pady=(0,12))
        self.canvas.bind("<Configure>",lambda e:self.draw()); self.canvas.bind("<ButtonPress-1>",self.start_drag); self.canvas.bind("<B1-Motion>",self.move); self.canvas.bind("<ButtonRelease-1>",self.pick)
        self.canvas.bind("<MouseWheel>",lambda e:self.zoom_by(1.1 if e.delta>0 else .9))
        self.canvas.bind("<Button-4>",lambda e:self.zoom_by(1.1)); self.canvas.bind("<Button-5>",lambda e:self.zoom_by(.9))
        self.tick()
    def notes(self):
        self.heading.config(text="About this star · "+self.selected)
        self.desc.config(text=("A bright yellow-white supergiant that slowly swells and dims like a Cepheid variable." if self.selected=="Polaris A" else "A smaller companion star orbiting close to Polaris A, visible near the upper-left edge of the glare."))
    def toggle_labels(self):
        self.labels=not self.labels; self.labelbtn.config(text="Star labels: "+("On" if self.labels else "Off")); self.draw()
    def toggle_pause(self):
        self.playing=not self.playing; self.pausebtn.config(text="Pause" if self.playing else "Resume")
    def reset(self): self.zoom=1.0; self.yaw=0.0; self.draw()
    def start_drag(self,e): self.drag=(e.x,e.y)
    def move(self,e):
        if self.drag:
            self.yaw+=(e.x-self.drag[0])*.008; self.drag=(e.x,e.y); self.draw()
    def pick(self,e):
        if self.drag and math.hypot(e.x-self.drag[0],e.y-self.drag[1])<5:
            a,b=self.positions()
            if math.hypot(e.x-a[0],e.y-a[1])<55:self.selected="Polaris A"; self.notes()
            elif math.hypot(e.x-b[0],e.y-b[1])<35:self.selected="Polaris Ab"; self.notes()
        self.drag=None
    def zoom_by(self,f): self.zoom=max(.55,min(2.4,self.zoom*f)); self.draw()
    def positions(self):
        w=max(1,self.canvas.winfo_width()); h=max(1,self.canvas.winfo_height()); cx=w*.47; cy=h*.55
        pulse=1+.07*math.sin(self.phase)
        r=65*self.zoom
        return (cx,cy,24*pulse*self.zoom),(cx-math.cos(self.phase*.45+self.yaw)*r,cy-math.sin(self.phase*.45+self.yaw)*r*.65,7*self.zoom)
    def draw(self):
        c=self.canvas;c.delete("all");w=max(1,c.winfo_width());h=max(1,c.winfo_height())
        for x,y,s in self.stars:c.create_oval(x*w,y*h,x*w+s,y*h+s,fill="#a6a18a",outline="")
        a,b=self.positions()
        # Soft layered halo around the pulsating yellow-white supergiant.
        for k in range(8,0,-1):
            rr=a[2]*(1+k*.48); c.create_oval(a[0]-rr,a[1]-rr,a[0]+rr,a[1]+rr,outline="#766b3f",width=2)
        c.create_oval(a[0]-a[2],a[1]-a[2],a[0]+a[2],a[1]+a[2],fill="#fff1bd",outline="#fff8dc",width=2)
        c.create_oval(b[0]-b[2]*2,b[1]-b[2]*2,b[0]+b[2]*2,b[1]+b[2]*2,fill="#9a8e72",outline="")
        c.create_oval(b[0]-b[2],b[1]-b[2],b[0]+b[2],b[1]+b[2],fill="#e9dfc3",outline="#fff")
        if self.labels:
            c.create_text(a[0]+a[2]+18,a[1]+18,text="Polaris A",fill="#f4f0df",font=("Arial",12))
            c.create_text(b[0]-15,b[1]-20,text="Polaris Ab",fill="#e7dfc8",font=("Arial",10))
        c.create_text(18,h-20,anchor="sw",text="Drag to look · Scroll to zoom · Click a star for notes",fill="#9b9a8b",font=("Arial",9))
    def tick(self):
        if self.playing:self.phase+=.025*self.speed.get();self.draw()
        self.root.after(33,self.tick)

if __name__=="__main__":
    app=tk.Tk();PolarisApp(app);app.mainloop()

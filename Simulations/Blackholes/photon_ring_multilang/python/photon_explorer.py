"""Photon Ring & Shadow Explorer — Python edition.
Uses the same educational effective-potential approximation as the HTML demo.
Run: python photon_explorer.py
Requires only Python 3 (Tkinter is included with most desktop installations).
"""
import math
import tkinter as tk
from tkinter import ttk

BG = "#06090f"
COLORS = {"weak": "#34d399", "strong": "#38bdf8",
          "critical": "#fbbf24", "captured": "#ff5c7c"}

def physics(a):
    a = max(0.0, min(0.98, a))
    rp = 1 + math.sqrt(max(0.0001, 1-a*a))
    rph = 2*(1+math.cos((2/3)*math.acos(-a)))
    bc = rph + a*math.sqrt(max(0.1, 3-rph))
    return rp, rph, bc

def trace(y0, spin, start_x=14.0):
    rp, _, bc = physics(spin)
    x, y, vx, vy = start_x, y0, -1.0, 0.0
    pts = [(x,y)]
    total, prev = 0.0, math.atan2(y,x)
    min_r, captured, passed = math.hypot(x,y), False, False
    def accel(px,py,pvx,pvy):
        r2=px*px+py*py; r=math.sqrt(max(.04,r2)); r3=r2*r; r5=r3*r2
        lz=px*pvy-py*pvx
        rf=(-1.5*rp*lz*lz)/max(.02,r5)
        drag=(.55*spin*rp)/max(.08,r3)
        return rf*px-drag*py, rf*py+drag*px
    for i in range(1800):
        r=math.hypot(x,y); min_r=min(min_r,r)
        if r <= rp*1.015:
            captured=True; break
        if i>2 and x*vx+y*vy>0: passed=True
        if passed and r>=max(24,start_x+8): break
        dt=max(.015,min(.14,r*.032))
        k1=accel(x,y,vx,vy)
        k2=accel(x+.5*dt*vx,y+.5*dt*vy,vx+.5*dt*k1[0],vy+.5*dt*k1[1])
        k3=accel(x+.5*dt*(vx+.5*dt*k1[0]),y+.5*dt*(vy+.5*dt*k1[1]),vx+.5*dt*k2[0],vy+.5*dt*k2[1])
        k4=accel(x+dt*(vx+.5*dt*k2[0]),y+dt*(vy+.5*dt*k2[1]),vx+dt*k3[0],vy+dt*k3[1])
        x += dt/6*(vx+2*(vx+.5*dt*k1[0])+2*(vx+.5*dt*k2[0])+(vx+dt*k3[0]))
        y += dt/6*(vy+2*(vy+.5*dt*k1[1])+2*(vy+.5*dt*k2[1])+(vy+dt*k3[1]))
        vx += dt/6*(k1[0]+2*k2[0]+2*k3[0]+k4[0])
        vy += dt/6*(k1[1]+2*k2[1]+2*k3[1]+k4[1])
        norm=math.hypot(vx,vy) or 1
        vx/=norm; vy/=norm
        theta=math.atan2(y,x); d=theta-prev
        if d>math.pi: d-=2*math.pi
        if d< -math.pi: d+=2*math.pi
        total+=d; prev=theta; pts.append((x,y))
    turns=abs(total)/(2*math.pi); rel=abs(abs(y0)-bc)/max(.5,bc)
    cat="captured" if captured else "critical" if rel<.085 or turns>=.72 else "strong" if rel<.36 or turns>=.34 else "weak"
    return pts, cat

class Explorer:
    def __init__(self, root):
        self.root=root; root.title("Photon Ring & Shadow Explorer — Python")
        root.geometry("1100x720"); root.configure(bg=BG)
        self.canvas=tk.Canvas(root,bg=BG,highlightthickness=0); self.canvas.pack(fill="both",expand=True)
        panel=tk.Frame(root,bg="#101a2b",padx=12,pady=10)
        panel.place(relx=1,x=-14,y=14,anchor="ne")
        self.mode=tk.StringVar(value="Geodesic Fan")
        ttk.Label(panel,text="VISUALIZATION MODE").pack(anchor="w")
        ttk.Radiobutton(panel,text="Geodesic Fan",variable=self.mode,value="Geodesic Fan",command=self.draw).pack(anchor="w")
        ttk.Radiobutton(panel,text="Shadow & Einstein Ring",variable=self.mode,value="Shadow & Einstein Ring",command=self.draw).pack(anchor="w")
        self.vars=[]
        for label,lo,hi,val in [("Dimensionless Spin (a/M)",0,.98,.92),
                                 ("Photon Bundle Count",16,80,44),
                                 ("Impact Spread (bmax/M)",5.5,11.5,9.2),
                                 ("Critical Shell Focus",.05,1,.45)]:
            ttk.Label(panel,text=label).pack(anchor="w",pady=(9,0))
            v=tk.DoubleVar(value=val); self.vars.append(v)
            ttk.Scale(panel,from_=lo,to=hi,variable=v,command=lambda _v:self.draw()).pack(fill="x")
        self.canvas.bind("<Configure>",lambda e:self.draw())
        self.draw()

    def draw(self):
        c=self.canvas
        if not c.winfo_exists(): return
        c.delete("all"); w=max(300,c.winfo_width()); h=max(300,c.winfo_height())
        spin,count,spread,focus=[v.get() for v in self.vars]
        rp,rph,bc=physics(spin)
        panel_w=265; vw=w-panel_w-30; cx=vw/2; cy=h*.52; scale=min(vw,h)/29
        def p(x,y): return cx+x*scale,cy-y*scale
        for g in range(-14,15,2):
            if g:
                x,_=p(g,0); c.create_line(x,0,x,h,fill="#172437")
                _,y=p(0,g); c.create_line(0,y,vw,y,fill="#172437")
        c.create_line(0,cy,vw-10,cy,fill="#8aa4c5",arrow="last")
        c.create_line(cx,h,cx,8,fill="#8aa4c5",arrow="last")
        c.create_text(vw-22,cy-12,text="x / M",fill="#cddff8")
        c.create_text(cx+25,18,text="y / M",fill="#cddff8")
        def circle(r,color,dash=()):
            x1,y1=p(-r,-r); x2,y2=p(r,r)
            c.create_oval(x1,y1,x2,y2,outline=color,width=2,dash=dash)
        if self.mode.get()=="Geodesic Fan":
            n=int(count); uniform=int(n*.58); ys=[-spread+2*spread*i/max(1,uniform-1) for i in range(uniform)]
            win=.06+focus*.85; crit=n-uniform; sides=math.ceil(crit/2)
            for j in range(crit):
                side=1 if j%2==0 else -1; idx=j//2
                u=(idx/max(1,sides-1))*2-1
                ys.append(side*(bc+u*win))
            for y in ys:
                pts,cat=trace(y,spin)
                coords=[p(x,yy) for x,yy in pts]
                if len(coords)>1:
                    c.create_line(*[z for pair in coords for z in pair],fill=COLORS[cat],width=1.5,smooth=False)
            circle(bc,"#22d3ee",(6,4)); circle(rph,"#fbbf24",(6,4))
            c.create_text(cx+10,cy-bc*scale-10,text=f"b_c = {bc:.2f} M",fill="#22d3ee",anchor="w")
            c.create_text(cx+10,cy-rph*scale-10,text=f"r_ph = {rph:.2f} M",fill="#fbbf24",anchor="w")
            circle(rp,"#93c5fd")
        else:
            # Illustrative weak-field point-source lens mapping, matching HTML mode.
            for i in range(140):
                ra=math.sin(i*12.9898)*43758.5453; rb=math.sin(i*78.233)*19341.123
                x=((ra-math.floor(ra))*2-1)*10.5; y=((rb-math.floor(rb))*2-1)*10.5
                r=math.hypot(x,y)
                if r<.25: continue
                theta=bc*.92; ri=.5*(r+math.sqrt(r*r+4*theta*theta))
                sx,sy=p(x/r*ri,y/r*ri)
                c.create_oval(sx-2,sy-2,sx+2,sy+2,fill="#bae6fd",outline="")
            circle(bc,"#fbbf24"); circle(bc*1.03,"#38bdf8")
            c.create_oval(*p(-rp,-rp),*p(rp,rp),fill="#020306",outline="#93c5fd",width=2)
        c.create_text(18,h-18,text=f"Spin a/M = {spin:.2f}   |   r+ = {rp:.3f} M   |   critical impact = {bc:.3f} M",
                      fill="#9fb8d8",anchor="w")

if __name__=="__main__":
    app=tk.Tk(); Explorer(app); app.mainloop()

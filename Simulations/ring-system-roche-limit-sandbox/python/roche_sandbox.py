"""Ring System and Roche Limit sandbox simulation in Python."""

from __future__ import annotations

import math
from dataclasses import dataclass
from typing import List


FLUID_ROCHE_COEFF = 2.44
RIGID_ROCHE_COEFF = 1.26
GRAV_CONST = 145.0


@dataclass
class MoonBody:
    name: str
    x: float
    z: float
    vx: float
    vz: float
    mass: float = 15.0
    density: float = 1.12
    disrupted: bool = False

    def orbital_radius(self) -> float:
        return math.hypot(self.x, self.z)


class RingSystemSandbox:
    def __init__(
        self,
        giant_radius: float = 56.0,
        giant_mass: float = 1150.0,
        giant_density: float = 0.69,
    ) -> None:
        if giant_radius <= 0.0 or giant_mass <= 0.0 or giant_density <= 0.0:
            raise ValueError("Giant planet parameters must be positive.")
        self.giant_radius = giant_radius
        self.giant_mass = giant_mass
        self.giant_density = giant_density
        self.sim_time: float = 0.0
        self.debris_count: int = 340
        self.moons: List[MoonBody] = []

    def fluid_roche_limit(self, moon_density: float) -> float:
        safe_density = max(0.1, moon_density)
        return self.giant_radius * FLUID_ROCHE_COEFF * ((self.giant_density / safe_density) ** (1.0 / 3.0))

    def rigid_roche_limit(self, moon_density: float) -> float:
        safe_density = max(0.1, moon_density)
        return self.giant_radius * RIGID_ROCHE_COEFF * ((self.giant_density / safe_density) ** (1.0 / 3.0))

    def add_circular_moon(
        self,
        name: str,
        orbit_radius: float,
        angle_rad: float,
        mass: float = 15.0,
        density: float = 1.12,
    ) -> MoonBody:
        if orbit_radius <= self.giant_radius:
            raise ValueError("Orbit radius must be greater than giant_radius.")
        speed = math.sqrt((GRAV_CONST * self.giant_mass) / orbit_radius)
        moon = MoonBody(
            name=name,
            x=math.cos(angle_rad) * orbit_radius,
            z=math.sin(angle_rad) * orbit_radius,
            vx=-math.sin(angle_rad) * speed,
            vz=math.cos(angle_rad) * speed,
            mass=mass,
            density=density,
        )
        self.moons.append(moon)
        return moon

    def step(self, dt: float) -> None:
        if dt < 0.0:
            raise ValueError("dt must be non-negative.")
        self.sim_time += dt
        for moon in self.moons:
            if moon.disrupted:
                continue
            r = moon.orbital_radius()
            if r <= 1e-6:
                continue
            inv_r3 = 1.0 / (r * r * r)
            moon.vx += -GRAV_CONST * self.giant_mass * moon.x * inv_r3 * dt
            moon.vz += -GRAV_CONST * self.giant_mass * moon.z * inv_r3 * dt
            moon.x += moon.vx * dt
            moon.z += moon.vz * dt

            updated_r = moon.orbital_radius()
            limit = self.fluid_roche_limit(moon.density)
            if updated_r <= limit or updated_r <= self.giant_radius:
                moon.disrupted = True
                self.debris_count += 45


def run_demo() -> None:
    sim = RingSystemSandbox()
    sim.add_circular_moon("OuterMoon", 165.0, 0.4, mass=15.0, density=1.12)
    sim.add_circular_moon("InwardMoon", 125.0, 1.2, mass=13.0, density=0.92)

    for _ in range(12):
        sim.step(0.05)
        parts = [f"t={sim.sim_time:.2f}s", f"debris={sim.debris_count}"]
        for m in sim.moons:
            status = "DISRUPTED" if m.disrupted else "INTACT"
            parts.append(f"{m.name}: r={m.orbital_radius():.1f} [{status}]")
        print(" | ".join(parts))


if __name__ == "__main__":
    run_demo()

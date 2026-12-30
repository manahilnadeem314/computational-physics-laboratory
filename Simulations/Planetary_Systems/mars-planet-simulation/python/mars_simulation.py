from __future__ import annotations

import math
from dataclasses import dataclass
from typing import Dict, List, Tuple


PLANETARY_SPECS: Dict[str, str] = {
    "Planet": "MARS",
    "Orbit Period": "687 Earth days",
    "Avg. Temp": "-65°C (-85°F)",
    "Atmosphere": "95% CO₂ (thin)",
    "Moons": "Phobos & Deimos",
    "Radius": "3,389.5 km",
    "Gravity": "3.72 m/s²",
    "Sol Day": "24h 37m",
}


@dataclass
class SimulationState:
    rot_y: float = 0.45
    rot_x: float = 0.24
    axial_tilt: float = math.radians(25.19)
    sun_deg: float = 42.0
    rot_speed: float = 1.0
    zoom: float = 1.0
    auto_spin: bool = True
    show_markers: bool = False


@dataclass
class Crater:
    dx: float
    dy: float
    dz: float
    angular_radius: float
    depth: float


@dataclass
class Landmark:
    name: str
    lat: float
    lon: float
    bx: float = 0.0
    by: float = 0.0
    bz: float = 0.0

    def __post_init__(self) -> None:
        lat_r = math.radians(self.lat)
        lon_r = math.radians(self.lon)
        self.bx = math.cos(lat_r) * math.cos(lon_r)
        self.by = math.sin(lat_r)
        self.bz = math.cos(lat_r) * math.sin(lon_r)


def hash3(x: float, y: float, z: float) -> float:
    n = math.sin(x * 127.1 + y * 311.7 + z * 74.7) * 43758.5453123
    return n - math.floor(n)


def smoothstep(t: float) -> float:
    return t * t * (3.0 - 2.0 * t)


def value_noise_3d(x: float, y: float, z: float) -> float:
    ix = math.floor(x)
    iy = math.floor(y)
    iz = math.floor(z)
    fx = smoothstep(x - ix)
    fy = smoothstep(y - iy)
    fz = smoothstep(z - iz)

    c000 = hash3(ix, iy, iz)
    c100 = hash3(ix + 1.0, iy, iz)
    c010 = hash3(ix, iy + 1.0, iz)
    c110 = hash3(ix + 1.0, iy + 1.0, iz)
    c001 = hash3(ix, iy, iz + 1.0)
    c101 = hash3(ix + 1.0, iy, iz + 1.0)
    c011 = hash3(ix, iy + 1.0, iz + 1.0)
    c111 = hash3(ix + 1.0, iy + 1.0, iz + 1.0)

    x00 = c000 + (c100 - c000) * fx
    x10 = c010 + (c110 - c010) * fx
    x01 = c001 + (c101 - c001) * fx
    x11 = c011 + (c111 - c011) * fx

    y0 = x00 + (x10 - x00) * fy
    y1 = x01 + (x11 - x01) * fy

    return y0 + (y1 - y0) * fz


def fbm_3d(x: float, y: float, z: float, octaves: int) -> float:
    total = 0.0
    amp = 0.5
    freq = 1.0
    for _ in range(octaves):
        total += amp * value_noise_3d(x * freq, y * freq, z * freq)
        freq *= 2.05
        amp *= 0.5
    return total


def rotate_yx(x: float, y: float, z: float, yaw: float, pitch: float) -> Tuple[float, float, float]:
    cy = math.cos(yaw)
    sy = math.sin(yaw)
    x1 = x * cy + z * sy
    z1 = -x * sy + z * cy

    cx = math.cos(pitch)
    sx = math.sin(pitch)
    y2 = y * cx - z1 * sx
    z2 = y * sx + z1 * cx
    return x1, y2, z2


def view_to_body(nx: float, ny: float, nz: float, rot_y: float, rot_x: float) -> Tuple[float, float, float]:
    cx = math.cos(-rot_x)
    sx = math.sin(-rot_x)
    y1 = ny * cx - nz * sx
    z1 = ny * sx + nz * cx
    x1 = nx

    cy = math.cos(-rot_y)
    sy = math.sin(-rot_y)
    bx = x1 * cy + z1 * sy
    bz = -x1 * sy + z1 * cy
    by = y1
    return bx, by, bz


class MarsSimulation:
    def __init__(self, state: SimulationState | None = None) -> None:
        self.state = state or SimulationState()
        self.craters: List[Crater] = self._create_craters()
        self.landmarks: List[Landmark] = [
            Landmark("Olympus Mons", 18.65, -133.8),
            Landmark("Valles Marineris", -13.9, -59.2),
            Landmark("Syrtis Major", 8.4, 69.5),
            Landmark("Hellas Planitia", -42.4, 70.5),
            Landmark("Gale Crater", -5.4, 137.8),
        ]

    @staticmethod
    def _create_craters(count: int = 64) -> List[Crater]:
        out: List[Crater] = []
        for i in range(count):
            u = hash3(i * 3.1, 2.7, 1.1)
            v = hash3(i * 1.9, 6.4, 5.3)
            w = hash3(i * 4.7, 0.8, 7.9)
            theta = u * math.pi * 2.0
            phi = math.acos(max(-1.0, min(1.0, 2.0 * v - 1.0)))
            out.append(
                Crater(
                    dx=math.sin(phi) * math.cos(theta),
                    dy=math.cos(phi),
                    dz=math.sin(phi) * math.sin(theta),
                    angular_radius=0.05 + w * 0.14,
                    depth=0.45 + w * 0.55,
                )
            )
        return out

    def step(self, dt_sec: float, dragging: bool = False) -> None:
        if self.state.auto_spin and not dragging:
            self.state.rot_y += dt_sec * 0.24 * self.state.rot_speed

    def reset(self) -> None:
        self.state.rot_y = 0.45
        self.state.rot_x = 0.24
        self.state.sun_deg = 42.0
        self.state.rot_speed = 1.0
        self.state.zoom = 1.0
        self.state.auto_spin = True

    def sample_surface_rgb(self, nx: float, ny: float, nz: float) -> Tuple[int, int, int]:
        sun_rad = math.radians(self.state.sun_deg)
        lx = math.cos(sun_rad) * 0.92
        ly = 0.24
        lz = math.sin(sun_rad) * 0.92 + 0.35
        l_len = math.hypot(lx, ly, lz) or 1.0
        ldx, ldy, ldz = lx / l_len, ly / l_len, lz / l_len

        bx, by, bz = view_to_body(nx, ny, nz, self.state.rot_y, self.state.rot_x)
        macro = fbm_3d(bx * 2.3 + 1.4, by * 2.3 - 0.7, bz * 2.3 + 2.1, 4)
        detail = fbm_3d(bx * 8.5, by * 8.5, bz * 8.5, 3)
        basalt_mask = max(0.0, min(1.0, (0.54 - macro) * 3.1 + (0.45 - detail) * 0.55))

        crater_mod = 0.0
        for cr in self.craters:
            dot = bx * cr.dx + by * cr.dy + bz * cr.dz
            if dot > 0.85:
                ang_dist = math.acos(max(-1.0, min(1.0, dot)))
                ratio = ang_dist / cr.angular_radius
                if ratio < 1.25:
                    if ratio < 0.85:
                        crater_mod -= (1.0 - ratio / 0.85) * 0.16 * cr.depth
                    else:
                        rim_t = 1.0 - abs(ratio - 1.0) / 0.25
                        crater_mod += max(0.0, rim_t) * 0.14 * cr.depth

        ndotl = nx * ldx + ny * ldy + nz * ldz
        diffuse = max(0.0, ndotl)
        terminator_wrap = max(0.0, min(1.0, (ndotl + 0.22) / 0.44))
        illumination = 0.065 + diffuse * 0.96 + terminator_wrap * 0.05

        rust_r = 206.0 + detail * 28.0 + crater_mod * 90.0
        rust_g = 92.0 + macro * 26.0 + detail * 14.0 + crater_mod * 55.0
        rust_b = 46.0 + macro * 14.0 + crater_mod * 25.0

        dark_r = 82.0 + detail * 18.0
        dark_g = 46.0 + detail * 11.0
        dark_b = 34.0 + detail * 9.0

        r = rust_r * (1.0 - basalt_mask) + dark_r * basalt_mask
        g = rust_g * (1.0 - basalt_mask) + dark_g * basalt_mask
        b = rust_b * (1.0 - basalt_mask) + dark_b * basalt_mask

        polar_factor = max(0.0, (abs(by) - 0.84) / 0.16 + (detail - 0.55) * 0.25)
        if polar_factor > 0.0:
            frost_mix = min(0.85, polar_factor * 0.85)
            r = r * (1.0 - frost_mix) + 238.0 * frost_mix
            g = g * (1.0 - frost_mix) + 234.0 * frost_mix
            b = b * (1.0 - frost_mix) + 230.0 * frost_mix

        limb = max(0.0, 1.0 - nz) ** 3.2
        sun_limb_boost = 0.35 + 0.65 * max(0.0, ndotl + 0.3)
        r = max(0.0, min(255.0, r * illumination + limb * sun_limb_boost * 95.0))
        g = max(0.0, min(255.0, g * illumination + limb * sun_limb_boost * 42.0))
        b = max(0.0, min(255.0, b * illumination + limb * sun_limb_boost * 20.0))
        return int(r), int(g), int(b)

    def render_ascii(self, cols: int = 76, rows: int = 30) -> str:
        ramp = " .:-=+*#%@"
        grid = [[" " for _ in range(cols)] for _ in range(rows)]

        for r in range(rows):
            for c in range(cols):
                if hash3(c * 0.71, r * 1.13, 9.2) > 0.986:
                    grid[r][c] = "."

        aspect = 0.52
        base_rad = min(cols * aspect, float(rows)) * 0.38
        rad = max(4.0, min(min(cols * aspect, float(rows)) * 0.48, base_rad * self.state.zoom))
        cx = cols * 0.5
        cy = rows * 0.52

        for r in range(rows):
            for c in range(cols):
                nx = ((c + 0.5) - cx) / (rad / aspect)
                ny = -((r + 0.5) - cy) / rad
                r2 = nx * nx + ny * ny
                if r2 > 1.0:
                    continue
                nz = math.sqrt(max(0.0, 1.0 - r2))
                red, green, blue = self.sample_surface_rgb(nx, ny, nz)
                lum = (0.299 * red + 0.587 * green + 0.114 * blue) / 255.0
                idx = max(0, min(len(ramp) - 1, int(lum * (len(ramp) - 1))))
                grid[r][c] = ramp[idx]

        if self.state.show_markers:
            for lm in self.landmarks:
                rx, ry, rz = rotate_yx(lm.bx, lm.by, lm.bz, self.state.rot_y, self.state.rot_x)
                if rz > 0.08:
                    sc = int(round(cx + (rx * rad) / aspect))
                    sr = int(round(cy - ry * rad))
                    if 0 <= sr < rows and 0 <= sc < cols:
                        grid[sr][sc] = "+"
                        tag = f" {lm.name[:10]}"
                        for idx, ch in enumerate(tag):
                            if sc + idx < cols:
                                grid[sr][sc + idx] = ch

        header = (
            f"MARS | Orbit: {PLANETARY_SPECS['Orbit Period']} | Temp: {PLANETARY_SPECS['Avg. Temp']} | "
            f"Atm: {PLANETARY_SPECS['Atmosphere']} | Moons: {PLANETARY_SPECS['Moons']}\n"
            f"Sun: {self.state.sun_deg:.0f}° | Speed: {self.state.rot_speed:.1f}x | "
            f"Zoom: {self.state.zoom:.2f}x | Spin: {'ON' if self.state.auto_spin else 'OFF'}\n"
        )
        return header + "\n".join("".join(row) for row in grid)

    def render_image(self, width: int = 400, height: int = 400):
        from PIL import Image

        img = Image.new("RGB", (width, height), (2, 3, 7))
        px = img.load()
        base_rad = min(width, height) * 0.31
        rad = max(24.0, min(min(width, height) * 0.45, base_rad * self.state.zoom))
        cx = width * 0.5
        cy = height * 0.52

        for py in range(height):
            ny = ((py + 0.5) - cy) / rad
            ny2 = ny * ny
            for px_i in range(width):
                nx = ((px_i + 0.5) - cx) / rad
                r2 = nx * nx + ny2
                if r2 <= 1.0:
                    nz = math.sqrt(max(0.0, 1.0 - r2))
                    px[px_i, py] = self.sample_surface_rgb(nx, -ny, nz)
        return img


def run_pygame(width: int = 1024, height: int = 720) -> None:
    import pygame

    pygame.init()
    screen = pygame.display.set_mode((width, height), pygame.RESIZABLE)
    pygame.display.set_caption("Mars Planet Simulation (Pygame)")
    clock = pygame.time.Clock()
    font = pygame.font.SysFont("Arial", 15)

    sim = MarsSimulation()
    dragging = False
    last_x, last_y = 0, 0
    running = True

    while running:
        dt = min(0.1, clock.tick(60) / 1000.0)
        for event in pygame.event.get():
            if event.type == pygame.QUIT:
                running = False
            elif event.type == pygame.VIDEORESIZE:
                width, height = event.w, event.h
                screen = pygame.display.set_mode((width, height), pygame.RESIZABLE)
            elif event.type == pygame.MOUSEBUTTONDOWN and event.button == 1:
                dragging = True
                last_x, last_y = event.pos
            elif event.type == pygame.MOUSEBUTTONUP and event.button == 1:
                dragging = False
            elif event.type == pygame.MOUSEMOTION and dragging:
                dx = event.pos[0] - last_x
                dy = event.pos[1] - last_y
                last_x, last_y = event.pos
                sim.state.rot_y += dx * 0.0075
                sim.state.rot_x = max(-1.25, min(1.25, sim.state.rot_x + dy * 0.0065))
            elif event.type == pygame.MOUSEWHEEL:
                sim.state.zoom = max(0.55, min(1.9, sim.state.zoom + event.y * 0.08))
            elif event.type == pygame.KEYDOWN:
                if event.key == pygame.K_SPACE:
                    sim.state.auto_spin = not sim.state.auto_spin
                elif event.key == pygame.K_m:
                    sim.state.show_markers = not sim.state.show_markers
                elif event.key == pygame.K_r:
                    sim.reset()
                elif event.key == pygame.K_LEFT:
                    sim.state.sun_deg = max(-180.0, sim.state.sun_deg - 10.0)
                elif event.key == pygame.K_RIGHT:
                    sim.state.sun_deg = min(180.0, sim.state.sun_deg + 10.0)

        sim.step(dt, dragging=dragging)
        screen.fill((2, 3, 7))

        base_rad = min(width, height) * 0.31
        rad = max(48.0, min(min(width, height) * 0.45, base_rad * sim.state.zoom))
        cx, cy = width * 0.5, height * 0.52

        disk_size = max(64, min(540, int(rad * 2)))
        disk_surf = pygame.Surface((disk_size, disk_size), pygame.SRCALPHA)
        half = disk_size * 0.5
        for py in range(disk_size):
            ny = (py + 0.5 - half) / half
            ny2 = ny * ny
            for px_i in range(disk_size):
                nx = (px_i + 0.5 - half) / half
                r2 = nx * nx + ny2
                if r2 <= 1.0:
                    nz = math.sqrt(max(0.0, 1.0 - r2))
                    r, g, b = sim.sample_surface_rgb(nx, -ny, nz)
                    disk_surf.set_at((px_i, py), (r, g, b, 255))

        screen.blit(pygame.transform.smoothscale(disk_surf, (int(rad * 2), int(rad * 2))), (int(cx - rad), int(cy - rad)))

        if sim.state.show_markers:
            for lm in sim.landmarks:
                rx, ry, rz = rotate_yx(lm.bx, lm.by, lm.bz, sim.state.rot_y, sim.state.rot_x)
                if rz > 0.08:
                    sx = int(cx + rx * rad)
                    sy = int(cy - ry * rad)
                    pygame.draw.circle(screen, (255, 255, 255), (sx, sy), 4)
                    label = font.render(lm.name, True, (255, 255, 255))
                    screen.blit(label, (sx + 8, sy - 7))

        hud = font.render(
            f"MARS | Sun: {sim.state.sun_deg:.0f}° | Speed: {sim.state.rot_speed:.1f}x | Zoom: {sim.state.zoom:.2f}x | [SPACE] Spin [M] Markers [R] Reset",
            True,
            (255, 255, 255),
        )
        screen.blit(hud, (16, 16))
        pygame.display.flip()

    pygame.quit()


if __name__ == "__main__":
    print(MarsSimulation().render_ascii(76, 28))

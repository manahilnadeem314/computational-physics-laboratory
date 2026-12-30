import math
import sys
import numpy as np
import pygame

WIDTH, HEIGHT = 1000, 720
FPS = 60
SPHERE_RES = 360

def hash2d(ix, iy):
    n = ix * 374761393 + iy * 668265263
    n = (n ^ (n >> 13)) * 1274126177
    return ((n ^ (n >> 16)) & 0x7FFFFFFF) / 2147483647.0

def value_noise(x, y):
    ix = np.floor(x).astype(np.int32)
    iy = np.floor(y).astype(np.int32)
    fx = x - ix
    fy = y - iy
    ux = fx * fx * (3.0 - 2.0 * fx)
    uy = fy * fy * (3.0 - 2.0 * fy)

    a = hash2d(ix, iy)
    b = hash2d(ix + 1, iy)
    c = hash2d(ix, iy + 1)
    d = hash2d(ix + 1, iy + 1)

    return a + (b - a) * ux + (c - a) * uy + (a - b - c + d) * ux * uy

def fbm(x, y, octaves=4):
    val = np.zeros_like(x, dtype=np.float32)
    amp = 0.5
    freq = 1.0
    for _ in range(octaves):
        val += amp * value_noise(x * freq, y * freq)
        freq *= 2.05
        amp *= 0.5
    return val

def build_sphere_grid(res):
    lin = np.linspace(-1.0, 1.0, res, dtype=np.float32)
    gx, gy = np.meshgrid(lin, lin)
    r2 = gx * gx + gy * gy
    mask = r2 <= 1.0
    gz = np.zeros_like(gx)
    gz[mask] = np.sqrt(1.0 - r2[mask])
    return gx, gy, gz, mask

def render_brown_dwarf(gx, gy, gz, mask, rot_lon, tilt, storm_intensity, glow_intensity):
    res = gx.shape[0]
    img = np.zeros((res, res, 3), dtype=np.uint8)

    ct, st = math.cos(tilt), math.sin(tilt)
    x = gx[mask]
    y = gy[mask] * ct - gz[mask] * st
    z = gy[mask] * st + gz[mask] * ct

    lat = np.arcsin(np.clip(y, -1.0, 1.0))
    lon = np.arctan2(x, z) + rot_lon

    band_freq = lat * 7.5
    shear = 0.35 * np.sin(lat * 6.0) + 0.15 * np.cos(lat * 14.0)
    u = lon * 2.2 + shear
    v = lat * 4.5

    n1 = fbm(u * 1.4, v * 2.8, octaves=4)
    n2 = fbm(u * 3.8 + n1 * 2.2, v * 6.5 - n1 * 1.5, octaves=3)
    filament = np.abs(n2 - 0.5) * 2.0

    band_wave = 0.5 + 0.5 * np.sin(band_freq + n1 * 2.4)
    base_r = 0.22 + 0.26 * band_wave + 0.08 * n1
    base_g = 0.04 + 0.07 * band_wave + 0.02 * n1
    base_b = 0.02 + 0.03 * band_wave

    belt_mask = np.exp(-((lat - 0.22) ** 2) / 0.028) + np.exp(-((lat + 0.44) ** 2) / 0.032)
    rift_raw = np.clip((n1 * 0.65 + (1.0 - filament) * 0.55) * belt_mask * storm_intensity - 0.38, 0.0, 1.0)
    rift = np.power(rift_raw * 1.8, 1.6)

    storm_lat = 0.58
    storm_lon = 0.45 + rot_lon
    dlon = (lon - storm_lon + math.pi) % (2 * math.pi) - math.pi
    dlat = lat - storm_lat
    storm_dist = np.sqrt((dlon * 1.4) ** 2 + (dlat * 2.6) ** 2)
    vortex_ring = np.exp(-((storm_dist - 0.16) ** 2) / 0.004) * 0.55 + np.exp(-(storm_dist ** 2) / 0.018) * 0.35

    r = base_r + rift * 1.35 + vortex_ring * 0.42
    g = base_g + np.power(rift, 1.3) * 0.78 + vortex_ring * 0.14
    b = base_b + np.power(rift, 2.0) * 0.28 + vortex_ring * 0.04

    ndotl = np.clip(gx[mask] * -0.25 + gy[mask] * -0.2 + gz[mask] * 0.95, 0.0, 1.0)
    limb = np.power(np.clip(gz[mask], 0.0, 1.0), 0.58)
    lighting = (0.35 + 0.65 * ndotl) * limb

    emissive = np.clip(rift * glow_intensity, 0.0, 1.4)
    edge_scatter = np.power(1.0 - np.clip(gz[mask], 0.0, 1.0), 2.5) * emissive * 0.45

    r = np.clip(r * lighting + emissive * 0.45 + edge_scatter, 0.0, 1.0)
    g = np.clip(g * lighting + emissive * 0.18 + edge_scatter * 0.3, 0.0, 1.0)
    b = np.clip(b * lighting + emissive * 0.04, 0.0, 1.0)

    img[mask, 0] = (r * 255).astype(np.uint8)
    img[mask, 1] = (g * 255).astype(np.uint8)
    img[mask, 2] = (b * 255).astype(np.uint8)
    return img

def main():
    pygame.init()
    screen = pygame.display.set_mode((WIDTH, HEIGHT))
    pygame.display.set_caption("Brown Dwarf Simulation")
    clock = pygame.time.Clock()

    font_title = pygame.font.SysFont("montserrat,arial", 26)
    font_ui = pygame.font.SysFont("consolas,monospace", 14)

    gx, gy, gz, mask = build_sphere_grid(SPHERE_RES)
    rng = np.random.default_rng(42)
    stars = [(rng.integers(0, WIDTH), rng.integers(0, HEIGHT), rng.integers(90, 230)) for _ in range(180)]

    rot_lon = 0.0
    rot_speed = 0.35
    storm_intensity = 1.15
    glow_intensity = 1.0
    tilt = 0.18
    paused = False

    running = True
    while running:
        dt = clock.tick(FPS) / 1000.0
        for event in pygame.event.get():
            if event.type == pygame.QUIT:
                running = False
            elif event.type == pygame.KEYDOWN:
                if event.key == pygame.K_SPACE:
                    paused = not paused
                elif event.key == pygame.K_UP:
                    storm_intensity = min(2.0, storm_intensity + 0.1)
                elif event.key == pygame.K_DOWN:
                    storm_intensity = max(0.3, storm_intensity - 0.1)
                elif event.key == pygame.K_RIGHT:
                    rot_speed = min(1.5, rot_speed + 0.1)
                elif event.key == pygame.K_LEFT:
                    rot_speed = max(0.0, rot_speed - 0.1)
                elif event.key == pygame.K_w:
                    tilt = min(0.8, tilt + 0.05)
                elif event.key == pygame.K_s:
                    tilt = max(-0.8, tilt - 0.05)

        if not paused:
            rot_lon += rot_speed * dt

        screen.fill((4, 4, 7))
        for sx, sy, sb in stars:
            screen.set_at((sx, sy), (sb, sb, int(sb * 0.95)))

        frame = render_brown_dwarf(gx, gy, gz, mask, rot_lon, tilt, storm_intensity, glow_intensity)
        surf = pygame.surfarray.make_surface(np.transpose(frame, (1, 0, 2)))
        scaled = pygame.transform.smoothscale(surf, (460, 460))
        screen.blit(scaled, (WIDTH // 2 - 270, HEIGHT // 2 - 230))

        title_surf = font_title.render("BROWN DWARF", True, (240, 240, 240))
        screen.blit(title_surf, (32, 28))

        panel_rect = pygame.Rect(WIDTH - 275, 28, 245, 230)
        pygame.draw.rect(screen, (10, 10, 14), panel_rect)
        pygame.draw.rect(screen, (255, 107, 26), panel_rect, 1)

        controls = [
            f"ROTATION : {rot_speed:.2f} rad/s",
            f"STORMS   : {storm_intensity:.2f}",
            f"TILT     : {math.degrees(tilt):.1f} deg",
            f"STATE    : {'PAUSED' if paused else 'ACTIVE'}",
            "",
            "[SPACE] Pause / Resume",
            "[LEFT/RIGHT] Spin Speed",
            "[UP/DOWN] Storm Activity",
            "[W/S] Axial Tilt",
        ]
        for idx, line in enumerate(controls):
            if not line:
                continue
            y_pos = 46 + idx * 22
            if idx < 4:
                tri = [(WIDTH - 260, y_pos + 4), (WIDTH - 260, y_pos + 12), (WIDTH - 253, y_pos + 8)]
                pygame.draw.polygon(screen, (255, 255, 255), tri)
                text_x = WIDTH - 244
            else:
                text_x = WIDTH - 260
            txt = font_ui.render(line, True, (220, 220, 220) if idx < 4 else (145, 145, 155))
            screen.blit(txt, (text_x, y_pos))

        pygame.display.flip()

    pygame.quit()
    sys.exit()

if __name__ == "__main__":
    main()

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
        freq *= 2.08
        amp *= 0.5
    return val

def build_grid(res):
    lin = np.linspace(-1.32, 1.32, res, dtype=np.float32)
    gx, gy = np.meshgrid(lin, lin)
    dist = np.sqrt(gx * gx + gy * gy)
    star_mask = dist <= 1.0
    corona_mask = (dist > 1.0) & (dist <= 1.32)
    gz = np.zeros_like(gx)
    gz[star_mask] = np.sqrt(np.maximum(0.0, 1.0 - dist[star_mask] ** 2))
    ang = np.arctan2(gy, gx)
    return gx, gy, gz, dist, ang, star_mask, corona_mask

def render_quark_star(grid, rot_lon, time_sec, tilt, pulse_intensity, corona_intensity):
    gx, gy, gz, dist, ang, star_mask, corona_mask = grid
    res = gx.shape[0]
    img = np.zeros((res, res, 4), dtype=np.uint8)

    # Fuzzy radiating corona outside limb
    ca = ang[corona_mask]
    cd = dist[corona_mask]
    ray_noise = fbm(np.cos(ca) * 7.5 + time_sec * 0.4, np.sin(ca) * 7.5 - time_sec * 0.3, octaves=3)
    falloff = np.clip(1.0 - (cd - 1.0) / (0.24 + ray_noise * 0.14), 0.0, 1.0)
    alpha = np.power(falloff, 2.1) * (0.45 + 0.55 * ray_noise) * corona_intensity

    img[corona_mask, 0] = np.clip((55.0 + 65.0 * ray_noise) * alpha, 0, 255).astype(np.uint8)
    img[corona_mask, 1] = np.clip((115.0 + 95.0 * ray_noise) * alpha, 0, 255).astype(np.uint8)
    img[corona_mask, 2] = 255
    img[corona_mask, 3] = np.clip(alpha * 235.0, 0, 255).astype(np.uint8)

    # 3D Quark Star Surface
    ct, st = math.cos(tilt), math.sin(tilt)
    x = gx[star_mask]
    y = gy[star_mask] * ct - gz[star_mask] * st
    z = gy[star_mask] * st + gz[star_mask] * ct

    lat = np.arcsin(np.clip(y, -1.0, 1.0))
    lon = np.arctan2(x, z) + rot_lon

    u = lon * 3.0
    v = lat * 3.0

    gran1 = fbm(u * 6.5, v * 6.5, octaves=3)
    gran2 = fbm(u * 14.0 + time_sec * 0.35, v * 14.0 - time_sec * 0.25, octaves=2)
    vein_field = fbm(u * 2.4 + gran1 * 1.3, v * 2.4 - gran1 * 1.1, octaves=4)
    ridge = np.clip(1.0 - np.abs(vein_field - 0.5) * 2.0, 0.0, 1.0)
    filament = np.power(ridge, 5.5) * pulse_intensity

    grain_spark = np.power(gran1 * 0.6 + gran2 * 0.4, 2.2) * 0.65
    limb_glow = np.power(1.0 - gz[star_mask], 1.8) * 0.45 * corona_intensity

    intensity = 0.42 + grain_spark + filament * 1.15 + limb_glow
    r = np.clip(0.14 * intensity + filament * 0.52 + limb_glow * 0.25, 0.0, 1.0)
    g = np.clip(0.34 * intensity + filament * 0.68 + limb_glow * 0.45, 0.0, 1.0)
    b = np.clip(0.88 * intensity + filament * 0.45 + 0.12, 0.0, 1.0)

    img[star_mask, 0] = (r * 255).astype(np.uint8)
    img[star_mask, 1] = (g * 255).astype(np.uint8)
    img[star_mask, 2] = (b * 255).astype(np.uint8)
    img[star_mask, 3] = 255
    return img

def main():
    pygame.init()
    screen = pygame.display.set_mode((WIDTH, HEIGHT))
    pygame.display.set_caption("Quark Star Simulation")
    clock = pygame.time.Clock()

    font_title = pygame.font.SysFont("montserrat,arial", 26)
    font_ui = pygame.font.SysFont("consolas,monospace", 14)

    grid = build_grid(SPHERE_RES)
    rng = np.random.default_rng(7)
    stars = [(rng.integers(0, WIDTH), rng.integers(0, HEIGHT), rng.integers(90, 235)) for _ in range(190)]

    rot_lon = 0.0
    time_sec = 0.0
    rot_speed = 0.45
    pulse_intensity = 1.15
    corona_intensity = 1.10
    tilt = 0.21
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
                    pulse_intensity = min(2.0, pulse_intensity + 0.1)
                elif event.key == pygame.K_DOWN:
                    pulse_intensity = max(0.2, pulse_intensity - 0.1)
                elif event.key == pygame.K_RIGHT:
                    rot_speed = min(2.0, rot_speed + 0.1)
                elif event.key == pygame.K_LEFT:
                    rot_speed = max(0.0, rot_speed - 0.1)
                elif event.key == pygame.K_w:
                    tilt = min(0.8, tilt + 0.05)
                elif event.key == pygame.K_s:
                    tilt = max(-0.8, tilt - 0.05)

        if not paused:
            rot_lon += rot_speed * dt
            time_sec += dt

        screen.fill((2, 4, 10))
        for sx, sy, sb in stars:
            screen.set_at((sx, sy), (int(sb * 0.88), int(sb * 0.93), sb))

        frame = render_quark_star(grid, rot_lon, time_sec, tilt, pulse_intensity, corona_intensity)
        surf = pygame.image.frombuffer(frame.tobytes(), (SPHERE_RES, SPHERE_RES), "RGBA")
        scaled = pygame.transform.smoothscale(surf, (560, 560))
        screen.blit(scaled, (WIDTH // 2 - 310, HEIGHT // 2 - 280))

        title_surf = font_title.render("QUARK STAR", True, (232, 241, 255))
        screen.blit(title_surf, (32, 28))

        panel_rect = pygame.Rect(WIDTH - 275, 28, 245, 230)
        pygame.draw.rect(screen, (6, 10, 20), panel_rect)
        pygame.draw.rect(screen, (59, 124, 255), panel_rect, 1)

        controls = [
            f"SPIN     : {rot_speed:.2f} rad/s",
            f"PULSE    : {pulse_intensity:.2f}",
            f"TILT     : {math.degrees(tilt):.1f} deg",
            f"STATE    : {'PAUSED' if paused else 'ACTIVE'}",
            "",
            "[SPACE] Pause / Resume",
            "[LEFT/RIGHT] Spin Speed",
            "[UP/DOWN] Plasma Pulse",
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
            txt = font_ui.render(line, True, (215, 228, 250) if idx < 4 else (135, 155, 195))
            screen.blit(txt, (text_x, y_pos))

        pygame.display.flip()

    pygame.quit()
    sys.exit()

if __name__ == "__main__":
    main()

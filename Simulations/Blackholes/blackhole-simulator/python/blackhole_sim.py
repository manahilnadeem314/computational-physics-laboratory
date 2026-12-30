import math
import random
import pygame


def main() -> None:
    pygame.init()
    pygame.display.set_caption("Guaranteed Offline Black Hole Simulator (Python / Pygame)")

    width, height = 1280, 720
    screen = pygame.display.set_mode((width, height), pygame.RESIZABLE)
    clock = pygame.time.Clock()

    # Generate static background stars matching the HTML version
    stars = [
        {
            "x": random.random() * 2000.0 - 1000.0,
            "y": random.random() * 2000.0 - 1000.0,
            "size": random.random() * 1.5 + 0.5,
            "opacity": random.random() * 0.5 + 0.5,
        }
        for _ in range(300)
    ]

    font = pygame.font.SysFont("sans-serif", 16)
    label_surface = font.render(
        "Real-time Mathematical Accretion Disk Simulation", True, (255, 255, 255)
    )

    time_val = 0.0
    running = True

    while running:
        for event in pygame.event.get():
            if event.type == pygame.QUIT:
                running = False
            elif event.type == pygame.KEYDOWN and event.key == pygame.K_ESCAPE:
                running = False
            elif event.type == pygame.VIDEORESIZE:
                width, height = event.w, event.h
                screen = pygame.display.set_mode((width, height), pygame.RESIZABLE)

        time_val += 0.02

        # Clear screen
        screen.fill((2, 2, 6))

        center_x = width / 2.0
        center_y = height / 2.0
        max_radius = min(width, height) * 0.4

        # 1. Starfield background
        star_layer = pygame.Surface((width, height), pygame.SRCALPHA)
        for star in stars:
            sx = int(round(center_x + star["x"]))
            sy = int(round(center_y + star["y"]))
            s_size = max(1, int(round(star["size"])))
            alpha = int(max(0, min(255, star["opacity"] * 255)))
            pygame.draw.rect(star_layer, (255, 255, 255, alpha), (sx, sy, s_size, s_size))
        screen.blit(star_layer, (0, 0))

        # 2. Accretion disk with Doppler shear and dust clumps
        disk_layer = pygame.Surface((width, height), pygame.SRCALPHA)
        r = max_radius
        two_pi = math.pi * 2.0
        while r > 45.0:
            normalized_radius = (r - 45.0) / (max_radius - 45.0)
            angle = 0.0
            while angle < two_pi:
                speed = 2.5 / math.sqrt(r)
                dynamic_angle = angle + time_val * speed

                disk_x = center_x + r * math.cos(dynamic_angle)
                disk_y = center_y + (r * 0.35) * math.sin(dynamic_angle)

                cos_value = math.cos(dynamic_angle)
                doppler_boost = (1.0 - cos_value * 0.7) ** 2.5

                noise_pattern = math.sin(angle * 5.0 + r * 0.1) * math.cos(angle * 2.0 - time_val)
                if noise_pattern < -0.3 and r > 70.0:
                    angle += 0.04
                    continue

                if normalized_radius < 0.2:
                    red, green, blue = 255, 230, 200
                elif normalized_radius < 0.6:
                    red, green, blue = 240, 120, 20
                else:
                    red, green, blue = 160, 30, 5

                alpha_f = (1.0 - normalized_radius) * 0.3 * doppler_boost
                alpha_u8 = int(max(0, min(255, alpha_f * 255)))

                pygame.draw.rect(
                    disk_layer,
                    (red, green, blue, alpha_u8),
                    (int(round(disk_x)), int(round(disk_y)), 3, 3),
                )
                angle += 0.04

            r -= 1.5

        screen.blit(disk_layer, (0, 0))

        # Overlay layer for lensing halo and photon sphere
        overlay = pygame.Surface((width, height), pygame.SRCALPHA)
        cx_int, cy_int = int(round(center_x)), int(round(center_y))

        # 3. Gravitational lensing overhead halo ring
        pygame.draw.circle(overlay, (240, 130, 20, int(0.4 * 255)), (cx_int, cy_int), 56, 14)

        # 4. Photon sphere boundary
        pygame.draw.circle(overlay, (255, 200, 100, int(0.8 * 255)), (cx_int, cy_int), 48, 3)

        screen.blit(overlay, (0, 0))

        # 5. Core event horizon shadow
        pygame.draw.circle(screen, (0, 0, 0), (cx_int, cy_int), 45)

        # UI panel at bottom center
        panel_w = label_surface.get_width() + 40
        panel_h = label_surface.get_height() + 18
        panel_x = (width - panel_w) // 2
        panel_y = height - panel_h - 20
        panel_surf = pygame.Surface((panel_w, panel_h), pygame.SRCALPHA)
        pygame.draw.rect(panel_surf, (15, 15, 25, int(0.85 * 255)), (0, 0, panel_w, panel_h), border_radius=panel_h // 2)
        pygame.draw.rect(panel_surf, (255, 255, 255, 26), (0, 0, panel_w, panel_h), width=1, border_radius=panel_h // 2)
        panel_surf.blit(label_surface, (20, 9))
        screen.blit(panel_surf, (panel_x, panel_y))

        pygame.display.flip()
        clock.tick(60)

    pygame.quit()


if __name__ == "__main__":
    main()

#include <SDL2/SDL.h>
#include <algorithm>
#include <cmath>
#include <cstdlib>
#include <ctime>
#include <iostream>
#include <vector>

struct Star {
    float x;
    float y;
    float size;
    float opacity;
};

static void draw_filled_circle(SDL_Renderer* renderer, int cx, int cy, int radius,
                               Uint8 r, Uint8 g, Uint8 b, Uint8 a) {
    SDL_SetRenderDrawColor(renderer, r, g, b, a);
    for (int dy = -radius; dy <= radius; ++dy) {
        int dx_max = static_cast<int>(std::sqrt(static_cast<float>(radius * radius - dy * dy)));
        SDL_RenderDrawLine(renderer, cx - dx_max, cy + dy, cx + dx_max, cy + dy);
    }
}

static void draw_ring(SDL_Renderer* renderer, int cx, int cy, float radius, float thickness,
                      Uint8 r, Uint8 g, Uint8 b, Uint8 a, int segments = 180) {
    SDL_SetRenderDrawColor(renderer, r, g, b, a);
    float half_t = thickness * 0.5f;
    for (int i = 0; i < segments; ++i) {
        float a0 = (2.0f * static_cast<float>(M_PI) * i) / segments;
        float a1 = (2.0f * static_cast<float>(M_PI) * (i + 1)) / segments;
        for (float t = -half_t; t <= half_t; t += 1.0f) {
            float rad = radius + t;
            int x0 = static_cast<int>(std::round(cx + rad * std::cos(a0)));
            int y0 = static_cast<int>(std::round(cy + rad * std::sin(a0)));
            int x1 = static_cast<int>(std::round(cx + rad * std::cos(a1)));
            int y1 = static_cast<int>(std::round(cy + rad * std::sin(a1)));
            SDL_RenderDrawLine(renderer, x0, y0, x1, y1);
        }
    }
}

int main(int argc, char* argv[]) {
    (void)argc;
    (void)argv;

    std::srand(static_cast<unsigned int>(std::time(nullptr)));

    if (SDL_Init(SDL_INIT_VIDEO) != 0) {
        std::cerr << "SDL_Init Error: " << SDL_GetError() << "\n";
        return 1;
    }

    int width = 1280;
    int height = 720;

    SDL_Window* window = SDL_CreateWindow(
        "Guaranteed Offline Black Hole Simulator (C++ / SDL2)",
        SDL_WINDOWPOS_CENTERED,
        SDL_WINDOWPOS_CENTERED,
        width,
        height,
        SDL_WINDOW_SHOWN | SDL_WINDOW_RESIZABLE
    );

    if (!window) {
        std::cerr << "SDL_CreateWindow Error: " << SDL_GetError() << "\n";
        SDL_Quit();
        return 1;
    }

    SDL_Renderer* renderer = SDL_CreateRenderer(
        window, -1, SDL_RENDERER_ACCELERATED | SDL_RENDERER_PRESENTVSYNC
    );
    if (!renderer) {
        renderer = SDL_CreateRenderer(window, -1, SDL_RENDERER_SOFTWARE);
    }
    if (!renderer) {
        std::cerr << "SDL_CreateRenderer Error: " << SDL_GetError() << "\n";
        SDL_DestroyWindow(window);
        SDL_Quit();
        return 1;
    }

    SDL_SetRenderDrawBlendMode(renderer, SDL_BLENDMODE_BLEND);

    std::vector<Star> stars;
    stars.reserve(300);
    for (int i = 0; i < 300; ++i) {
        float rand_x = (static_cast<float>(std::rand()) / RAND_MAX) * 2000.0f - 1000.0f;
        float rand_y = (static_cast<float>(std::rand()) / RAND_MAX) * 2000.0f - 1000.0f;
        float size = (static_cast<float>(std::rand()) / RAND_MAX) * 1.5f + 0.5f;
        float opacity = (static_cast<float>(std::rand()) / RAND_MAX) * 0.5f + 0.5f;
        stars.push_back({rand_x, rand_y, size, opacity});
    }

    bool running = true;
    float time_val = 0.0f;
    SDL_Event event;

    while (running) {
        while (SDL_PollEvent(&event)) {
            if (event.type == SDL_QUIT) {
                running = false;
            } else if (event.type == SDL_KEYDOWN && event.key.keysym.sym == SDLK_ESCAPE) {
                running = false;
            } else if (event.type == SDL_WINDOWEVENT && event.window.event == SDL_WINDOWEVENT_SIZE_CHANGED) {
                width = event.window.data1;
                height = event.window.data2;
            }
        }

        time_val += 0.02f;

        // 0. Clear background
        SDL_SetRenderDrawColor(renderer, 2, 2, 6, 255);
        SDL_RenderClear(renderer);

        float center_x = width * 0.5f;
        float center_y = height * 0.5f;
        float max_radius = std::min(width, height) * 0.4f;

        // 1. Starfield background
        for (const auto& star : stars) {
            int sx = static_cast<int>(std::round(center_x + star.x));
            int sy = static_cast<int>(std::round(center_y + star.y));
            int s_size = std::max(1, static_cast<int>(std::round(star.size)));
            Uint8 alpha = static_cast<Uint8>(std::clamp(star.opacity * 255.0f, 0.0f, 255.0f));
            SDL_SetRenderDrawColor(renderer, 255, 255, 255, alpha);
            SDL_Rect rect{sx, sy, s_size, s_size};
            SDL_RenderFillRect(renderer, &rect);
        }

        // 2. Accretion disk with Doppler shear and dust clumps
        for (float r = max_radius; r > 45.0f; r -= 1.5f) {
            float normalized_radius = (r - 45.0f) / (max_radius - 45.0f);

            for (float angle = 0.0f; angle < 2.0f * static_cast<float>(M_PI); angle += 0.04f) {
                float speed = 2.5f / std::sqrt(r);
                float dynamic_angle = angle + time_val * speed;

                float disk_x = center_x + r * std::cos(dynamic_angle);
                float disk_y = center_y + (r * 0.35f) * std::sin(dynamic_angle);

                float cos_value = std::cos(dynamic_angle);
                float doppler_boost = std::pow(1.0f - cos_value * 0.7f, 2.5f);

                float noise_pattern = std::sin(angle * 5.0f + r * 0.1f) * std::cos(angle * 2.0f - time_val);
                if (noise_pattern < -0.3f && r > 70.0f) {
                    continue;
                }

                int red = 0, green = 0, blue = 0;
                if (normalized_radius < 0.2f) {
                    red = 255; green = 230; blue = 200;
                } else if (normalized_radius < 0.6f) {
                    red = 240; green = 120; blue = 20;
                } else {
                    red = 160; green = 30; blue = 5;
                }

                float alpha_f = (1.0f - normalized_radius) * 0.3f * doppler_boost;
                Uint8 alpha_u8 = static_cast<Uint8>(std::clamp(alpha_f * 255.0f, 0.0f, 255.0f));

                SDL_SetRenderDrawColor(
                    renderer,
                    static_cast<Uint8>(red),
                    static_cast<Uint8>(green),
                    static_cast<Uint8>(blue),
                    alpha_u8
                );
                SDL_Rect dot{
                    static_cast<int>(std::round(disk_x)),
                    static_cast<int>(std::round(disk_y)),
                    3,
                    3
                };
                SDL_RenderFillRect(renderer, &dot);
            }
        }

        // 3. Gravitational lensing overhead halo ring
        draw_ring(renderer, static_cast<int>(center_x), static_cast<int>(center_y),
                  56.0f, 14.0f, 240, 130, 20, static_cast<Uint8>(0.4f * 255));

        // 4. Photon sphere boundary
        draw_ring(renderer, static_cast<int>(center_x), static_cast<int>(center_y),
                  48.0f, 3.0f, 255, 200, 100, static_cast<Uint8>(0.8f * 255));

        // 5. Core event horizon shadow
        draw_filled_circle(renderer, static_cast<int>(center_x), static_cast<int>(center_y),
                           45, 0, 0, 0, 255);

        SDL_RenderPresent(renderer);
    }

    SDL_DestroyRenderer(renderer);
    SDL_DestroyWindow(window);
    SDL_Quit();
    return 0;
}

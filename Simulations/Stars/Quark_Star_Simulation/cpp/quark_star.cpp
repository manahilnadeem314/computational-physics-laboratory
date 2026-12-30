#include <SDL.h>
#include <algorithm>
#include <cmath>
#include <cstdint>
#include <random>
#include <vector>

constexpr int WIDTH = 1000;
constexpr int HEIGHT = 720;
constexpr int TEX_SIZE = 520;
constexpr float PI = 3.14159265359f;

inline float clampf(float v, float lo, float hi) {
    return std::max(lo, std::min(hi, v));
}

inline float hash2d(int ix, int iy) {
    uint32_t n = static_cast<uint32_t>(ix * 374761393 + iy * 668265263);
    n = (n ^ (n >> 13)) * 1274126177u;
    return static_cast<float>((n ^ (n >> 16)) & 0x7FFFFFFFu) / 2147483647.0f;
}

float valueNoise(float x, float y) {
    int ix = static_cast<int>(std::floor(x));
    int iy = static_cast<int>(std::floor(y));
    float fx = x - ix;
    float fy = y - iy;
    float ux = fx * fx * (3.0f - 2.0f * fx);
    float uy = fy * fy * (3.0f - 2.0f * fy);

    float a = hash2d(ix, iy);
    float b = hash2d(ix + 1, iy);
    float c = hash2d(ix, iy + 1);
    float d = hash2d(ix + 1, iy + 1);

    return a + (b - a) * ux + (c - a) * uy + (a - b - c + d) * ux * uy;
}

float fbm(float x, float y, int octaves = 4) {
    float val = 0.0f;
    float amp = 0.5f;
    float freq = 1.0f;
    for (int i = 0; i < octaves; ++i) {
        val += amp * valueNoise(x * freq, y * freq);
        freq *= 2.08f;
        amp *= 0.5f;
    }
    return val;
}

void drawTriangle(SDL_Renderer* renderer, int x, int y) {
    SDL_Vertex verts[3] = {
        {{static_cast<float>(x), static_cast<float>(y)}, {255, 255, 255, 255}, {0, 0}},
        {{static_cast<float>(x), static_cast<float>(y + 8)}, {255, 255, 255, 255}, {0, 0}},
        {{static_cast<float>(x + 7), static_cast<float>(y + 4)}, {255, 255, 255, 255}, {0, 0}}
    };
    SDL_RenderGeometry(renderer, nullptr, verts, 3, nullptr, 0);
}

int main(int argc, char* argv[]) {
    if (SDL_Init(SDL_INIT_VIDEO) != 0) return 1;

    SDL_Window* window = SDL_CreateWindow(
        "Quark Star Simulation (C++ / SDL2)",
        SDL_WINDOWPOS_CENTERED, SDL_WINDOWPOS_CENTERED,
        WIDTH, HEIGHT, SDL_WINDOW_SHOWN
    );
    SDL_Renderer* renderer = SDL_CreateRenderer(window, -1, SDL_RENDERER_ACCELERATED | SDL_RENDERER_PRESENTVSYNC);
    SDL_Texture* starTex = SDL_CreateTexture(
        renderer, SDL_PIXELFORMAT_ARGB8888, SDL_TEXTUREACCESS_STREAMING, TEX_SIZE, TEX_SIZE
    );
    SDL_SetTextureBlendMode(starTex, SDL_BLENDMODE_BLEND);

    std::vector<uint32_t> pixels(TEX_SIZE * TEX_SIZE, 0);

    struct Star { int x, y; uint8_t b; };
    std::vector<Star> stars(190);
    std::mt19937 rng(7);
    for (auto& s : stars) {
        s.x = rng() % WIDTH;
        s.y = rng() % HEIGHT;
        s.b = 90 + (rng() % 145);
    }

    float rotLon = 0.0f;
    float timeSec = 0.0f;
    float rotSpeed = 0.45f;
    float pulseIntensity = 1.15f;
    float coronaIntensity = 1.10f;
    float tilt = 0.21f;
    bool paused = false;
    bool running = true;

    uint32_t lastTicks = SDL_GetTicks();

    while (running) {
        uint32_t now = SDL_GetTicks();
        float dt = (now - lastTicks) / 1000.0f;
        lastTicks = now;

        SDL_Event e;
        while (SDL_PollEvent(&e)) {
            if (e.type == SDL_QUIT) running = false;
            if (e.type == SDL_KEYDOWN) {
                switch (e.key.keysym.sym) {
                    case SDLK_SPACE: paused = !paused; break;
                    case SDLK_UP:    pulseIntensity = clampf(pulseIntensity + 0.1f, 0.2f, 2.0f); break;
                    case SDLK_DOWN:  pulseIntensity = clampf(pulseIntensity - 0.1f, 0.2f, 2.0f); break;
                    case SDLK_RIGHT: rotSpeed = clampf(rotSpeed + 0.1f, 0.0f, 2.0f); break;
                    case SDLK_LEFT:  rotSpeed = clampf(rotSpeed - 0.1f, 0.0f, 2.0f); break;
                    case SDLK_w:     tilt = clampf(tilt + 0.05f, -0.8f, 0.8f); break;
                    case SDLK_s:     tilt = clampf(tilt - 0.05f, -0.8f, 0.8f); break;
                    case SDLK_ESCAPE: running = false; break;
                }
            }
        }

        if (!paused) {
            rotLon += rotSpeed * dt;
            timeSec += dt;
        }

        float ct = std::cos(tilt);
        float st = std::sin(tilt);
        float invHalf = 2.64f / static_cast<float>(TEX_SIZE);

        for (int py = 0; py < TEX_SIZE; ++py) {
            float gy = py * invHalf - 1.32f;
            for (int px = 0; px < TEX_SIZE; ++px) {
                float gx = px * invHalf - 1.32f;
                float r2 = gx * gx + gy * gy;
                float dist = std::sqrt(r2);

                if (dist > 1.32f) {
                    pixels[py * TEX_SIZE + px] = 0x00000000;
                    continue;
                }

                if (dist > 1.0f) {
                    float ang = std::atan2(gy, gx);
                    float rayNoise = fbm(std::cos(ang) * 7.5f + timeSec * 0.4f, std::sin(ang) * 7.5f - timeSec * 0.3f, 3);
                    float falloff = clampf(1.0f - (dist - 1.0f) / (0.24f + rayNoise * 0.14f), 0.0f, 1.0f);
                    float alpha = std::pow(falloff, 2.1f) * (0.45f + 0.55f * rayNoise) * coronaIntensity;

                    uint8_t R = static_cast<uint8_t>(clampf((55.0f + 65.0f * rayNoise) * alpha, 0.0f, 255.0f));
                    uint8_t G = static_cast<uint8_t>(clampf((115.0f + 95.0f * rayNoise) * alpha, 0.0f, 255.0f));
                    uint8_t B = 255;
                    uint8_t A = static_cast<uint8_t>(clampf(alpha * 235.0f, 0.0f, 255.0f));
                    pixels[py * TEX_SIZE + px] = (A << 24) | (R << 16) | (G << 8) | B;
                    continue;
                }

                float gz = std::sqrt(std::max(0.0f, 1.0f - r2));
                float x = gx;
                float y = gy * ct - gz * st;
                float z = gy * st + gz * ct;

                float lat = std::asin(clampf(y, -1.0f, 1.0f));
                float lon = std::atan2(x, z) + rotLon;

                float u = lon * 3.0f;
                float v = lat * 3.0f;

                float gran1 = fbm(u * 6.5f, v * 6.5f, 3);
                float gran2 = fbm(u * 14.0f + timeSec * 0.35f, v * 14.0f - timeSec * 0.25f, 2);
                float veinField = fbm(u * 2.4f + gran1 * 1.3f, v * 2.4f - gran1 * 1.1f, 4);
                float ridge = clampf(1.0f - std::fabs(veinField - 0.5f) * 2.0f, 0.0f, 1.0f);
                float filament = std::pow(ridge, 5.5f) * pulseIntensity;

                float grainSpark = std::pow(gran1 * 0.6f + gran2 * 0.4f, 2.2f) * 0.65f;
                float limbGlow = std::pow(1.0f - gz, 1.8f) * 0.45f * coronaIntensity;

                float intensity = 0.42f + grainSpark + filament * 1.15f + limbGlow;
                uint8_t R = static_cast<uint8_t>(clampf(0.14f * intensity + filament * 0.52f + limbGlow * 0.25f, 0.0f, 1.0f) * 255.0f);
                uint8_t G = static_cast<uint8_t>(clampf(0.34f * intensity + filament * 0.68f + limbGlow * 0.45f, 0.0f, 1.0f) * 255.0f);
                uint8_t B = static_cast<uint8_t>(clampf(0.88f * intensity + filament * 0.45f + 0.12f, 0.0f, 1.0f) * 255.0f);

                pixels[py * TEX_SIZE + px] = (0xFFu << 24) | (R << 16) | (G << 8) | B;
            }
        }

        SDL_UpdateTexture(starTex, nullptr, pixels.data(), TEX_SIZE * sizeof(uint32_t));

        SDL_SetRenderDrawColor(renderer, 2, 4, 10, 255);
        SDL_RenderClear(renderer);

        for (const auto& s : stars) {
            SDL_SetRenderDrawColor(renderer, static_cast<uint8_t>(s.b * 0.88f), static_cast<uint8_t>(s.b * 0.93f), s.b, 255);
            SDL_RenderDrawPoint(renderer, s.x, s.y);
        }

        SDL_Rect dst = {WIDTH / 2 - 290, HEIGHT / 2 - 260, TEX_SIZE, TEX_SIZE};
        SDL_RenderCopy(renderer, starTex, nullptr, &dst);

        SDL_Rect panel = {WIDTH - 270, 28, 240, 140};
        SDL_SetRenderDrawColor(renderer, 6, 10, 20, 230);
        SDL_RenderFillRect(renderer, &panel);
        SDL_SetRenderDrawColor(renderer, 59, 124, 255, 255);
        SDL_RenderDrawRect(renderer, &panel);

        for (int i = 0; i < 4; ++i) {
            drawTriangle(renderer, WIDTH - 254, 46 + i * 26);
        }

        SDL_RenderPresent(renderer);
    }

    SDL_DestroyTexture(starTex);
    SDL_DestroyRenderer(renderer);
    SDL_DestroyWindow(window);
    SDL_Quit();
    return 0;
}

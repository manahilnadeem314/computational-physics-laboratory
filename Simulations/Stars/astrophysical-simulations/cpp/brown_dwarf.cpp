#include <SDL.h>
#include <algorithm>
#include <cmath>
#include <cstdint>
#include <random>
#include <vector>

constexpr int WIDTH = 1000;
constexpr int HEIGHT = 720;
constexpr int SPHERE_SIZE = 440;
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
        freq *= 2.05f;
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
        "Brown Dwarf Simulation (C++ / SDL2)",
        SDL_WINDOWPOS_CENTERED, SDL_WINDOWPOS_CENTERED,
        WIDTH, HEIGHT, SDL_WINDOW_SHOWN
    );
    SDL_Renderer* renderer = SDL_CreateRenderer(window, -1, SDL_RENDERER_ACCELERATED | SDL_RENDERER_PRESENTVSYNC);
    SDL_Texture* sphereTex = SDL_CreateTexture(
        renderer, SDL_PIXELFORMAT_ARGB8888, SDL_TEXTUREACCESS_STREAMING, SPHERE_SIZE, SPHERE_SIZE
    );
    SDL_SetTextureBlendMode(sphereTex, SDL_BLENDMODE_BLEND);

    std::vector<uint32_t> pixels(SPHERE_SIZE * SPHERE_SIZE, 0);

    struct Star { int x, y; uint8_t b; };
    std::vector<Star> stars(180);
    std::mt19937 rng(42);
    for (auto& s : stars) {
        s.x = rng() % WIDTH;
        s.y = rng() % HEIGHT;
        s.b = 90 + (rng() % 140);
    }

    float rotLon = 0.0f;
    float rotSpeed = 0.35f;
    float stormIntensity = 1.15f;
    float tilt = 0.18f;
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
                    case SDLK_UP:    stormIntensity = clampf(stormIntensity + 0.1f, 0.3f, 2.0f); break;
                    case SDLK_DOWN:  stormIntensity = clampf(stormIntensity - 0.1f, 0.3f, 2.0f); break;
                    case SDLK_RIGHT: rotSpeed = clampf(rotSpeed + 0.1f, 0.0f, 1.5f); break;
                    case SDLK_LEFT:  rotSpeed = clampf(rotSpeed - 0.1f, 0.0f, 1.5f); break;
                    case SDLK_w:     tilt = clampf(tilt + 0.05f, -0.8f, 0.8f); break;
                    case SDLK_s:     tilt = clampf(tilt - 0.05f, -0.8f, 0.8f); break;
                    case SDLK_ESCAPE: running = false; break;
                }
            }
        }

        if (!paused) rotLon += rotSpeed * dt;

        float ct = std::cos(tilt);
        float st = std::sin(tilt);
        float invHalf = 2.0f / static_cast<float>(SPHERE_SIZE);

        for (int py = 0; py < SPHERE_SIZE; ++py) {
            float gy = py * invHalf - 1.0f;
            for (int px = 0; px < SPHERE_SIZE; ++px) {
                float gx = px * invHalf - 1.0f;
                float r2 = gx * gx + gy * gy;

                if (r2 > 1.0f) {
                    pixels[py * SPHERE_SIZE + px] = 0x00000000;
                    continue;
                }

                float gz = std::sqrt(1.0f - r2);
                float x = gx;
                float y = gy * ct - gz * st;
                float z = gy * st + gz * ct;

                float lat = std::asin(clampf(y, -1.0f, 1.0f));
                float lon = std::atan2(x, z) + rotLon;

                float shear = 0.35f * std::sin(lat * 6.0f) + 0.15f * std::cos(lat * 14.0f);
                float u = lon * 2.2f + shear;
                float v = lat * 4.5f;

                float n1 = fbm(u * 1.4f, v * 2.8f, 4);
                float n2 = fbm(u * 3.8f + n1 * 2.2f, v * 6.5f - n1 * 1.5f, 3);
                float filament = std::fabs(n2 - 0.5f) * 2.0f;

                float bandWave = 0.5f + 0.5f * std::sin(lat * 7.5f + n1 * 2.4f);
                float baseR = 0.22f + 0.26f * bandWave + 0.08f * n1;
                float baseG = 0.04f + 0.07f * bandWave + 0.02f * n1;
                float baseB = 0.02f + 0.03f * bandWave;

                float b1 = std::exp(-((lat - 0.22f) * (lat - 0.22f)) / 0.028f);
                float b2 = std::exp(-((lat + 0.44f) * (lat + 0.44f)) / 0.032f);
                float riftRaw = clampf((n1 * 0.65f + (1.0f - filament) * 0.55f) * (b1 + b2) * stormIntensity - 0.38f, 0.0f, 1.0f);
                float rift = std::pow(riftRaw * 1.8f, 1.6f);

                float dlon = std::fmod(lon - (0.45f + rotLon) + 3.0f * PI, 2.0f * PI) - PI;
                float dlat = lat - 0.58f;
                float stormDist = std::sqrt((dlon * 1.4f) * (dlon * 1.4f) + (dlat * 2.6f) * (dlat * 2.6f));
                float vortex = std::exp(-((stormDist - 0.16f) * (stormDist - 0.16f)) / 0.004f) * 0.55f
                             + std::exp(-(stormDist * stormDist) / 0.018f) * 0.35f;

                float r = baseR + rift * 1.35f + vortex * 0.42f;
                float g = baseG + std::pow(rift, 1.3f) * 0.78f + vortex * 0.14f;
                float b = baseB + std::pow(rift, 2.0f) * 0.28f + vortex * 0.04f;

                float ndotl = clampf(gx * -0.25f + gy * -0.2f + gz * 0.95f, 0.0f, 1.0f);
                float limb = std::pow(clampf(gz, 0.0f, 1.0f), 0.58f);
                float lighting = (0.35f + 0.65f * ndotl) * limb;

                float emissive = clampf(rift, 0.0f, 1.4f);
                float edgeScatter = std::pow(1.0f - clampf(gz, 0.0f, 1.0f), 2.5f) * emissive * 0.45f;

                uint8_t R = static_cast<uint8_t>(clampf(r * lighting + emissive * 0.45f + edgeScatter, 0.0f, 1.0f) * 255.0f);
                uint8_t G = static_cast<uint8_t>(clampf(g * lighting + emissive * 0.18f + edgeScatter * 0.3f, 0.0f, 1.0f) * 255.0f);
                uint8_t B = static_cast<uint8_t>(clampf(b * lighting + emissive * 0.04f, 0.0f, 1.0f) * 255.0f);

                pixels[py * SPHERE_SIZE + px] = (0xFFu << 24) | (R << 16) | (G << 8) | B;
            }
        }

        SDL_UpdateTexture(sphereTex, nullptr, pixels.data(), SPHERE_SIZE * sizeof(uint32_t));

        SDL_SetRenderDrawColor(renderer, 4, 4, 7, 255);
        SDL_RenderClear(renderer);

        for (const auto& s : stars) {
            SDL_SetRenderDrawColor(renderer, s.b, s.b, static_cast<uint8_t>(s.b * 0.95f), 255);
            SDL_RenderDrawPoint(renderer, s.x, s.y);
        }

        SDL_Rect dst = {WIDTH / 2 - 260, HEIGHT / 2 - 220, SPHERE_SIZE, SPHERE_SIZE};
        SDL_RenderCopy(renderer, sphereTex, nullptr, &dst);

        SDL_Rect panel = {WIDTH - 270, 28, 240, 140};
        SDL_SetRenderDrawColor(renderer, 10, 10, 14, 230);
        SDL_RenderFillRect(renderer, &panel);
        SDL_SetRenderDrawColor(renderer, 255, 107, 26, 255);
        SDL_RenderDrawRect(renderer, &panel);

        for (int i = 0; i < 4; ++i) {
            drawTriangle(renderer, WIDTH - 254, 46 + i * 26);
        }

        SDL_RenderPresent(renderer);
    }

    SDL_DestroyTexture(sphereTex);
    SDL_DestroyRenderer(renderer);
    SDL_DestroyWindow(window);
    SDL_Quit();
    return 0;
}

#include <SDL2/SDL.h>
#include <algorithm>
#include <cmath>
#include <cstdint>
#include <iostream>
#include <string>
#include <vector>

namespace mars_sdl {

struct Vec3 {
    double x;
    double y;
    double z;
};

struct Star {
    double nx;
    double ny;
    double radius;
    double base_alpha;
    double twinkle_speed;
    double phase;
    double layer;
};

struct Crater {
    Vec3 dir;
    double angular_radius;
    double depth;
};

struct Landmark {
    std::string name;
    double lat_deg;
    double lon_deg;
    Vec3 body_dir;
};

struct State {
    double rot_y = 0.45;
    double rot_x = 0.24;
    double axial_tilt = 25.19 * (3.14159265358979323846 / 180.0);
    double sun_deg = 42.0;
    double rot_speed = 1.0;
    double zoom = 1.0;
    bool auto_spin = true;
    bool show_markers = false;
    bool dragging = false;
    int last_x = 0;
    int last_y = 0;
};

inline double fract(double v) {
    return v - std::floor(v);
}

inline double hash3(double x, double y, double z) {
    double n = std::sin(x * 127.1 + y * 311.7 + z * 74.7) * 43758.5453123;
    return fract(n);
}

inline double smoothstep(double t) {
    return t * t * (3.0 - 2.0 * t);
}

inline double value_noise_3d(double x, double y, double z) {
    double ix = std::floor(x);
    double iy = std::floor(y);
    double iz = std::floor(z);
    double fx = smoothstep(x - ix);
    double fy = smoothstep(y - iy);
    double fz = smoothstep(z - iz);

    double c000 = hash3(ix, iy, iz);
    double c100 = hash3(ix + 1.0, iy, iz);
    double c010 = hash3(ix, iy + 1.0, iz);
    double c110 = hash3(ix + 1.0, iy + 1.0, iz);
    double c001 = hash3(ix, iy, iz + 1.0);
    double c101 = hash3(ix + 1.0, iy, iz + 1.0);
    double c011 = hash3(ix, iy + 1.0, iz + 1.0);
    double c111 = hash3(ix + 1.0, iy + 1.0, iz + 1.0);

    double x00 = c000 + (c100 - c000) * fx;
    double x10 = c010 + (c110 - c010) * fx;
    double x01 = c001 + (c101 - c001) * fx;
    double x11 = c011 + (c111 - c011) * fx;

    double y0 = x00 + (x10 - x00) * fy;
    double y1 = x01 + (x11 - x01) * fy;

    return y0 + (y1 - y0) * fz;
}

inline double fbm_3d(double x, double y, double z, int octaves) {
    double sum = 0.0;
    double amp = 0.5;
    double freq = 1.0;
    for (int i = 0; i < octaves; ++i) {
        sum += amp * value_noise_3d(x * freq, y * freq, z * freq);
        freq *= 2.05;
        amp *= 0.5;
    }
    return sum;
}

inline Vec3 rotate_yx(const Vec3& v, double yaw, double pitch) {
    double cy = std::cos(yaw);
    double sy = std::sin(yaw);
    double x1 = v.x * cy + v.z * sy;
    double z1 = -v.x * sy + v.z * cy;

    double cx = std::cos(pitch);
    double sx = std::sin(pitch);
    double y2 = v.y * cx - z1 * sx;
    double z2 = v.y * sx + z1 * cx;

    return {x1, y2, z2};
}

inline Vec3 view_to_body(double nx, double ny, double nz, double rot_y, double rot_x) {
    double cx = std::cos(-rot_x);
    double sx = std::sin(-rot_x);
    double y1 = ny * cx - nz * sx;
    double z1 = ny * sx + nz * cx;
    double x1 = nx;

    double cy = std::cos(-rot_y);
    double sy = std::sin(-rot_y);
    double bx = x1 * cy + z1 * sy;
    double bz = -x1 * sy + z1 * cy;
    double by = y1;

    return {bx, by, bz};
}

class MarsSDLApp {
public:
    MarsSDLApp(int width, int height) : width_(width), height_(height) {
        init_stars();
        init_craters();
        init_landmarks();
    }

    int run() {
        if (SDL_Init(SDL_INIT_VIDEO) != 0) {
            std::cerr << "SDL_Init Error: " << SDL_GetError() << "\n";
            return 1;
        }

        SDL_Window* window = SDL_CreateWindow(
            "Mars Planet Simulation (SDL2)",
            SDL_WINDOWPOS_CENTERED,
            SDL_WINDOWPOS_CENTERED,
            width_,
            height_,
            SDL_WINDOW_RESIZABLE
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

        SDL_Texture* framebuffer = SDL_CreateTexture(
            renderer, SDL_PIXELFORMAT_ARGB8888, SDL_TEXTUREACCESS_STREAMING, width_, height_
        );
        std::vector<uint32_t> pixels(static_cast<size_t>(width_) * height_, 0xFF020307u);

        bool running = true;
        uint64_t start_ticks = SDL_GetTicks64();
        uint64_t last_ticks = start_ticks;

        while (running) {
            uint64_t now_ticks = SDL_GetTicks64();
            double dt = std::min(0.1, (now_ticks - last_ticks) / 1000.0);
            last_ticks = now_ticks;
            double elapsed = (now_ticks - start_ticks) / 1000.0;

            SDL_Event ev;
            while (SDL_PollEvent(&ev)) {
                if (ev.type == SDL_QUIT) {
                    running = false;
                } else if (ev.type == SDL_WINDOWEVENT && ev.window.event == SDL_WINDOWEVENT_SIZE_CHANGED) {
                    width_ = std::max(320, ev.window.data1);
                    height_ = std::max(240, ev.window.data2);
                    pixels.assign(static_cast<size_t>(width_) * height_, 0xFF020307u);
                    SDL_DestroyTexture(framebuffer);
                    framebuffer = SDL_CreateTexture(
                        renderer, SDL_PIXELFORMAT_ARGB8888, SDL_TEXTUREACCESS_STREAMING, width_, height_
                    );
                } else if (ev.type == SDL_MOUSEBUTTONDOWN && ev.button.button == SDL_BUTTON_LEFT) {
                    state_.dragging = true;
                    state_.last_x = ev.button.x;
                    state_.last_y = ev.button.y;
                } else if (ev.type == SDL_MOUSEBUTTONUP && ev.button.button == SDL_BUTTON_LEFT) {
                    state_.dragging = false;
                } else if (ev.type == SDL_MOUSEMOTION && state_.dragging) {
                    int dx = ev.motion.x - state_.last_x;
                    int dy = ev.motion.y - state_.last_y;
                    state_.last_x = ev.motion.x;
                    state_.last_y = ev.motion.y;
                    state_.rot_y += dx * 0.0075;
                    state_.rot_x = std::clamp(state_.rot_x + dy * 0.0065, -1.25, 1.25);
                } else if (ev.type == SDL_MOUSEWHEEL) {
                    double factor = ev.wheel.y > 0 ? 0.08 : -0.08;
                    state_.zoom = std::clamp(state_.zoom + factor, 0.55, 1.9);
                } else if (ev.type == SDL_KEYDOWN) {
                    switch (ev.key.keysym.sym) {
                        case SDLK_SPACE:
                            state_.auto_spin = !state_.auto_spin;
                            break;
                        case SDLK_m:
                            state_.show_markers = !state_.show_markers;
                            break;
                        case SDLK_r:
                            reset_state();
                            break;
                        case SDLK_LEFT:
                            state_.sun_deg = std::clamp(state_.sun_deg - 10.0, -180.0, 180.0);
                            break;
                        case SDLK_RIGHT:
                            state_.sun_deg = std::clamp(state_.sun_deg + 10.0, -180.0, 180.0);
                            break;
                        case SDLK_ESCAPE:
                            running = false;
                            break;
                        default:
                            break;
                    }
                }
            }

            if (state_.auto_spin && !state_.dragging) {
                state_.rot_y += dt * 0.24 * state_.rot_speed;
            }

            render_frame(pixels, elapsed);
            SDL_UpdateTexture(framebuffer, nullptr, pixels.data(), width_ * static_cast<int>(sizeof(uint32_t)));

            SDL_RenderClear(renderer);
            SDL_RenderCopy(renderer, framebuffer, nullptr, nullptr);

            if (state_.show_markers) {
                render_landmark_pins(renderer);
            }

            SDL_RenderPresent(renderer);
        }

        SDL_DestroyTexture(framebuffer);
        SDL_DestroyRenderer(renderer);
        SDL_DestroyWindow(window);
        SDL_Quit();
        return 0;
    }

private:
    int width_;
    int height_;
    State state_;
    std::vector<Star> stars_;
    std::vector<Crater> craters_;
    std::vector<Landmark> landmarks_;

    void reset_state() {
        state_.rot_y = 0.45;
        state_.rot_x = 0.24;
        state_.sun_deg = 42.0;
        state_.rot_speed = 1.0;
        state_.zoom = 1.0;
        state_.auto_spin = true;
    }

    void init_stars() {
        constexpr double pi = 3.14159265358979323846;
        stars_.clear();
        for (int i = 0; i < 320; ++i) {
            double a = hash3(i, 1.3, 4.7);
            double b = hash3(i, 8.1, 2.2);
            double c = hash3(i, 5.4, 9.6);
            stars_.push_back({
                a, b, 0.8 + c * 1.4, 0.25 + b * 0.75, 0.8 + a * 2.4, c * pi * 2.0, (i % 3 == 0) ? 0.6 : 0.2
            });
        }
    }

    void init_craters() {
        constexpr double pi = 3.14159265358979323846;
        craters_.clear();
        for (int i = 0; i < 64; ++i) {
            double u = hash3(i * 3.1, 2.7, 1.1);
            double v = hash3(i * 1.9, 6.4, 5.3);
            double w = hash3(i * 4.7, 0.8, 7.9);
            double theta = u * pi * 2.0;
            double phi = std::acos(std::clamp(2.0 * v - 1.0, -1.0, 1.0));
            craters_.push_back({
                {std::sin(phi) * std::cos(theta), std::cos(phi), std::sin(phi) * std::sin(theta)},
                0.05 + w * 0.14,
                0.45 + w * 0.55
            });
        }
    }

    void init_landmarks() {
        constexpr double deg2rad = 3.14159265358979323846 / 180.0;
        landmarks_ = {
            {"Olympus Mons", 18.65, -133.8, {}},
            {"Valles Marineris", -13.9, -59.2, {}},
            {"Syrtis Major", 8.4, 69.5, {}},
            {"Hellas Planitia", -42.4, 70.5, {}},
            {"Gale Crater", -5.4, 137.8, {}}
        };
        for (auto& lm : landmarks_) {
            double lat_r = lm.lat_deg * deg2rad;
            double lon_r = lm.lon_deg * deg2rad;
            lm.body_dir = {
                std::cos(lat_r) * std::cos(lon_r),
                std::sin(lat_r),
                std::cos(lat_r) * std::sin(lon_r)
            };
        }
    }

    static inline uint32_t pack_argb(double r, double g, double b) {
        uint32_t ri = static_cast<uint32_t>(std::clamp(r, 0.0, 255.0));
        uint32_t gi = static_cast<uint32_t>(std::clamp(g, 0.0, 255.0));
        uint32_t bi = static_cast<uint32_t>(std::clamp(b, 0.0, 255.0));
        return (0xFFu << 24) | (ri << 16) | (gi << 8) | bi;
    }

    void render_frame(std::vector<uint32_t>& pixels, double time_sec) const {
        for (int py = 0; py < height_; ++py) {
            double ny = (py + 0.5) / height_;
            double radial = std::hypot(0.5 - 0.5, ny - 0.45);
            double bg_v = std::clamp(10.0 - radial * 14.0, 1.0, 12.0);
            uint32_t bg_col = pack_argb(bg_v * 0.8, bg_v * 1.0, bg_v * 1.8);
            for (int px = 0; px < width_; ++px) {
                pixels[static_cast<size_t>(py) * width_ + px] = bg_col;
            }
        }

        for (const auto& s : stars_) {
            double dx = (state_.rot_y * 0.04 + time_sec * 0.004) * s.layer;
            double dy = (state_.rot_x * 0.04) * s.layer;
            int sx = static_cast<int>(fract(s.nx + dx) * width_);
            int sy = static_cast<int>(fract(s.ny + dy) * height_);
            double twinkle = 0.65 + 0.35 * std::sin(time_sec * s.twinkle_speed + s.phase);
            double v = 255.0 * std::clamp(s.base_alpha * twinkle, 0.08, 1.0);
            uint32_t scol = pack_argb(v, v, v);
            if (sx >= 0 && sx < width_ && sy >= 0 && sy < height_) {
                pixels[static_cast<size_t>(sy) * width_ + sx] = scol;
            }
        }

        constexpr double pi = 3.14159265358979323846;
        double sun_rad = state_.sun_deg * (pi / 180.0);
        double lx = std::cos(sun_rad) * 0.92;
        double ly = 0.24;
        double lz = std::sin(sun_rad) * 0.92 + 0.35;
        double l_len = std::hypot(std::hypot(lx, ly), lz);
        if (l_len < 1e-9) l_len = 1.0;
        Vec3 light_dir{lx / l_len, ly / l_len, lz / l_len};

        double min_dim = static_cast<double>(std::min(width_, height_));
        double radius = std::clamp(min_dim * 0.31 * state_.zoom, 48.0, min_dim * 0.45);
        double cx = width_ * 0.5;
        double cy = height_ * 0.52;

        int min_y = std::max(0, static_cast<int>(std::floor(cy - radius * 1.12)));
        int max_y = std::min(height_ - 1, static_cast<int>(std::ceil(cy + radius * 1.12)));
        int min_x = std::max(0, static_cast<int>(std::floor(cx - radius * 1.12)));
        int max_x = std::min(width_ - 1, static_cast<int>(std::ceil(cx + radius * 1.12)));

        for (int py = min_y; py <= max_y; ++py) {
            double ny = ((py + 0.5) - cy) / radius;
            double ny2 = ny * ny;
            for (int px = min_x; px <= max_x; ++px) {
                double nx = ((px + 0.5) - cx) / radius;
                double r2 = nx * nx + ny2;
                if (r2 > 1.25) continue;

                size_t p_idx = static_cast<size_t>(py) * width_ + px;
                uint32_t base_px = pixels[p_idx];
                double br = static_cast<double>((base_px >> 16) & 0xFFu);
                double bg = static_cast<double>((base_px >> 8) & 0xFFu);
                double bb = static_cast<double>(base_px & 0xFFu);

                if (r2 > 1.0) {
                    double dist = std::sqrt(r2);
                    double halo = std::max(0.0, 1.0 - (dist - 1.0) / 0.12) * 0.16;
                    pixels[p_idx] = pack_argb(br + 235.0 * halo, bg + 118.0 * halo, bb + 62.0 * halo);
                    continue;
                }

                double nz = std::sqrt(std::max(0.0, 1.0 - r2));
                Vec3 body = view_to_body(nx, -ny, nz, state_.rot_y, state_.rot_x);

                double macro = fbm_3d(body.x * 2.3 + 1.4, body.y * 2.3 - 0.7, body.z * 2.3 + 2.1, 4);
                double detail = fbm_3d(body.x * 8.5, body.y * 8.5, body.z * 8.5, 3);
                double basalt_mask = std::clamp((0.54 - macro) * 3.1 + (0.45 - detail) * 0.55, 0.0, 1.0);

                double crater_mod = 0.0;
                for (const auto& cr : craters_) {
                    double dot = body.x * cr.dir.x + body.y * cr.dir.y + body.z * cr.dir.z;
                    if (dot > 0.85) {
                        double ang = std::acos(std::clamp(dot, -1.0, 1.0));
                        double ratio = ang / cr.angular_radius;
                        if (ratio < 1.25) {
                            if (ratio < 0.85) {
                                crater_mod -= (1.0 - ratio / 0.85) * 0.16 * cr.depth;
                            } else {
                                double rim_t = 1.0 - std::abs(ratio - 1.0) / 0.25;
                                crater_mod += std::max(0.0, rim_t) * 0.14 * cr.depth;
                            }
                        }
                    }
                }

                double ndotl = nx * light_dir.x + (-ny) * light_dir.y + nz * light_dir.z;
                double diffuse = std::max(0.0, ndotl);
                double wrap = std::clamp((ndotl + 0.22) / 0.44, 0.0, 1.0);
                double illum = 0.065 + diffuse * 0.96 + wrap * 0.05;

                double rust_r = 206.0 + detail * 28.0 + crater_mod * 90.0;
                double rust_g = 92.0 + macro * 26.0 + detail * 14.0 + crater_mod * 55.0;
                double rust_b = 46.0 + macro * 14.0 + crater_mod * 25.0;

                double dark_r = 82.0 + detail * 18.0;
                double dark_g = 46.0 + detail * 11.0;
                double dark_b = 34.0 + detail * 9.0;

                double r = rust_r * (1.0 - basalt_mask) + dark_r * basalt_mask;
                double g = rust_g * (1.0 - basalt_mask) + dark_g * basalt_mask;
                double b = rust_b * (1.0 - basalt_mask) + dark_b * basalt_mask;

                double polar = std::max(0.0, (std::abs(body.y) - 0.84) / 0.16 + (detail - 0.55) * 0.25);
                if (polar > 0.0) {
                    double frost = std::min(0.85, polar * 0.85);
                    r = r * (1.0 - frost) + 238.0 * frost;
                    g = g * (1.0 - frost) + 234.0 * frost;
                    b = b * (1.0 - frost) + 230.0 * frost;
                }

                double limb = std::pow(std::max(0.0, 1.0 - nz), 3.2);
                double sun_limb = 0.35 + 0.65 * std::max(0.0, ndotl + 0.3);
                r = r * illum + limb * sun_limb * 95.0;
                g = g * illum + limb * sun_limb * 42.0;
                b = b * illum + limb * sun_limb * 20.0;

                pixels[p_idx] = pack_argb(r, g, b);
            }
        }
    }

    void render_landmark_pins(SDL_Renderer* renderer) const {
        double min_dim = static_cast<double>(std::min(width_, height_));
        double radius = std::clamp(min_dim * 0.31 * state_.zoom, 48.0, min_dim * 0.45);
        double cx = width_ * 0.5;
        double cy = height_ * 0.52;

        SDL_SetRenderDrawColor(renderer, 255, 255, 255, 255);
        for (const auto& lm : landmarks_) {
            Vec3 rot = rotate_yx(lm.body_dir, state_.rot_y, state_.rot_x);
            if (rot.z > 0.08) {
                int sx = static_cast<int>(std::round(cx + rot.x * radius));
                int sy = static_cast<int>(std::round(cy - rot.y * radius));
                SDL_Rect pin{sx - 3, sy - 3, 7, 7};
                SDL_RenderFillRect(renderer, &pin);
            }
        }
    }
};

} // namespace mars_sdl

int main(int argc, char** argv) {
    (void)argc;
    (void)argv;
    mars_sdl::MarsSDLApp app(1024, 720);
    return app.run();
}

#include <algorithm>
#include <cmath>
#include <cstdint>
#include <iomanip>
#include <iostream>
#include <sstream>
#include <string>
#include <vector>

namespace mars_sim {

struct Vec3 {
    double x{0.0};
    double y{0.0};
    double z{0.0};
};

struct Landmark {
    std::string name;
    double lat_deg;
    double lon_deg;
    Vec3 body_dir;
};

struct Crater {
    Vec3 dir;
    double angular_radius;
    double depth;
};

struct SimulationState {
    double rot_y{0.45};
    double rot_x{0.24};
    double axial_tilt_rad{25.19 * (3.14159265358979323846 / 180.0)};
    double sun_deg{42.0};
    double rot_speed{1.0};
    double zoom{1.0};
    bool auto_spin{true};
    bool show_markers{false};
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

class MarsConsoleSimulation {
public:
    MarsConsoleSimulation() {
        init_craters();
        init_landmarks();
    }

    SimulationState& state() { return state_; }
    const SimulationState& state() const { return state_; }

    void step(double dt_sec) {
        if (state_.auto_spin) {
            state_.rot_y += dt_sec * 0.24 * state_.rot_speed;
        }
    }

    void reset() {
        state_.rot_y = 0.45;
        state_.rot_x = 0.24;
        state_.sun_deg = 42.0;
        state_.rot_speed = 1.0;
        state_.zoom = 1.0;
        state_.auto_spin = true;
    }

    std::string render_ascii(int cols = 76, int rows = 34) const {
        constexpr double pi = 3.14159265358979323846;
        double sun_rad = state_.sun_deg * (pi / 180.0);
        double lx = std::cos(sun_rad) * 0.92;
        double ly = 0.24;
        double lz = std::sin(sun_rad) * 0.92 + 0.35;
        double l_len = std::hypot(std::hypot(lx, ly), lz);
        if (l_len < 1e-9) l_len = 1.0;
        Vec3 light_dir{lx / l_len, ly / l_len, lz / l_len};

        const char* ramp = " .:-=+*#%@";
        const int ramp_len = 10;

        std::vector<std::string> grid(rows, std::string(cols, ' '));

        for (int r = 0; r < rows; ++r) {
            for (int c = 0; c < cols; ++c) {
                double h = hash3(c * 0.71, r * 1.13, 9.2);
                if (h > 0.986) {
                    grid[r][c] = '.';
                }
            }
        }

        double aspect = 0.52;
        double base_rad = std::min(cols * aspect, static_cast<double>(rows)) * 0.38;
        double rad = std::clamp(base_rad * state_.zoom, 4.0, std::min(cols * aspect, static_cast<double>(rows)) * 0.48);
        double cx = cols * 0.5;
        double cy = rows * 0.52;

        for (int r = 0; r < rows; ++r) {
            for (int c = 0; c < cols; ++c) {
                double nx = ((c + 0.5) - cx) / (rad / aspect);
                double ny = -((r + 0.5) - cy) / rad;
                double r2 = nx * nx + ny * ny;
                if (r2 > 1.0) continue;

                double nz = std::sqrt(std::max(0.0, 1.0 - r2));
                Vec3 body = view_to_body(nx, ny, nz, state_.rot_y, state_.rot_x);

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

                double ndotl = nx * light_dir.x + ny * light_dir.y + nz * light_dir.z;
                double diffuse = std::max(0.0, ndotl);
                double wrap = std::clamp((ndotl + 0.22) / 0.44, 0.0, 1.0);
                double lum = 0.065 + diffuse * 0.96 + wrap * 0.05 - basalt_mask * 0.22 + crater_mod * 0.6;

                double polar = std::max(0.0, (std::abs(body.y) - 0.84) / 0.16 + (detail - 0.55) * 0.25);
                if (polar > 0.0) {
                    lum += std::min(0.45, polar * 0.45);
                }

                int idx = static_cast<int>(std::clamp(lum, 0.0, 1.0) * (ramp_len - 1));
                grid[r][c] = ramp[idx];
            }
        }

        if (state_.show_markers) {
            for (const auto& lm : landmarks_) {
                Vec3 rot = rotate_yx(lm.body_dir, state_.rot_y, state_.rot_x);
                if (rot.z > 0.08) {
                    int sc = static_cast<int>(std::round(cx + (rot.x * rad) / aspect));
                    int sr = static_cast<int>(std::round(cy - rot.y * rad));
                    if (sr >= 0 && sr < rows && sc >= 0 && sc < cols) {
                        grid[sr][sc] = '+';
                        std::string tag = " " + lm.name.substr(0, 10);
                        for (size_t k = 0; k < tag.size() && static_cast<int>(sc + k) < cols; ++k) {
                            grid[sr][sc + k] = tag[k];
                        }
                    }
                }
            }
        }

        std::ostringstream out;
        out << "=== MARS PLANETARY SIMULATION (C++ Console) ===\n"
            << "Orbit: 687d | Avg Temp: -65C (-85F) | Atm: 95% CO2 | Moons: Phobos & Deimos\n"
            << "Radius: 3,389.5 km | Gravity: 3.72 m/s^2 | Sol: 24h 37m\n"
            << std::fixed << std::setprecision(1)
            << "Sun Azimuth: " << state_.sun_deg << " deg | Speed: " << state_.rot_speed
            << "x | Zoom: " << std::setprecision(2) << state_.zoom
            << "x | Spin: " << (state_.auto_spin ? "ON" : "OFF")
            << " | Landmarks: " << (state_.show_markers ? "ON" : "OFF") << "\n";
        for (const auto& line : grid) {
            out << line << "\n";
        }
        return out.str();
    }

private:
    SimulationState state_;
    std::vector<Crater> craters_;
    std::vector<Landmark> landmarks_;

    void init_craters() {
        constexpr double pi = 3.14159265358979323846;
        craters_.clear();
        craters_.reserve(64);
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
};

} // namespace mars_sim

int main() {
    mars_sim::MarsConsoleSimulation sim;
    sim.state().show_markers = true;

    std::cout << sim.render_ascii(76, 28) << "\n";
    sim.step(1.2);
    std::cout << "After 1.2s rotation step:\n" << sim.render_ascii(76, 28) << "\n";
    return 0;
}

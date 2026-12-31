#include <algorithm>
#include <cmath>
#include <cstdint>
#include <fstream>
#include <iomanip>
#include <iostream>
#include <random>
#include <string>
#include <vector>

namespace ganymede {

constexpr double kPi = 3.14159265358979323846;
constexpr double kTwoPi = 6.28318530717958647692;

struct Vec3 {
    double x = 0.0;
    double y = 0.0;
    double z = 0.0;

    Vec3 operator+(const Vec3& o) const { return {x + o.x, y + o.y, z + o.z}; }
    Vec3 operator-(const Vec3& o) const { return {x - o.x, y - o.y, z - o.z}; }
    Vec3 operator*(double s) const { return {x * s, y * s, z * s}; }

    double dot(const Vec3& o) const { return x * o.x + y * o.y + z * o.z; }

    Vec3 cross(const Vec3& o) const {
        return {
            y * o.z - z * o.y,
            z * o.x - x * o.z,
            x * o.y - y * o.x
        };
    }

    Vec3 normalized() const {
        double len = std::sqrt(x * x + y * y + z * z);
        if (len <= 1e-12) return {0.0, 0.0, 0.0};
        return {x / len, y / len, z / len};
    }
};

class Mulberry32 {
public:
    explicit Mulberry32(uint32_t seed) : state_(seed) {}

    double next() {
        state_ = (state_ + 0x6d2b79f5u) & 0xffffffffu;
        uint32_t t = state_ ^ (state_ >> 15);
        t = (t * (1u | state_)) & 0xffffffffu;
        t = (t + ((((t ^ (t >> 7)) * (61u | t)) & 0xffffffffu))) & 0xffffffffu;
        return static_cast<double>(((t ^ (t >> 14)) & 0xffffffffu)) / 4294967296.0;
    }

private:
    uint32_t state_;
};

inline double clamp_d(double v, double lo, double hi) {
    return v < lo ? lo : (v > hi ? hi : v);
}

inline double lerp_d(double a, double b, double t) {
    return a + (b - a) * t;
}

inline double smoothstep_d(double t) {
    return t * t * (3.0 - 2.0 * t);
}

inline double deg_to_rad(double deg) {
    return deg * (kPi / 180.0);
}

inline double hash3(int ix, int iy, int iz, int seed) {
    uint32_t n = static_cast<uint32_t>(
        static_cast<int64_t>(ix) * 374761393LL +
        static_cast<int64_t>(iy) * 668265263LL +
        static_cast<int64_t>(iz) * 2147483647LL +
        static_cast<int64_t>(seed) * 1274126177LL
    );
    n = ((n ^ (n >> 13)) * 1274126177u) & 0xffffffffu;
    return static_cast<double>((n ^ (n >> 16)) & 0xffffffffu) / 4294967296.0;
}

inline double noise3d(double x, double y, double z, double freq, int seed) {
    double px = x * freq;
    double py = y * freq;
    double pz = z * freq;

    int ix = static_cast<int>(std::floor(px));
    int iy = static_cast<int>(std::floor(py));
    int iz = static_cast<int>(std::floor(pz));

    double fx = smoothstep_d(px - static_cast<double>(ix));
    double fy = smoothstep_d(py - static_cast<double>(iy));
    double fz = smoothstep_d(pz - static_cast<double>(iz));

    double c000 = hash3(ix, iy, iz, seed);
    double c100 = hash3(ix + 1, iy, iz, seed);
    double c010 = hash3(ix, iy + 1, iz, seed);
    double c110 = hash3(ix + 1, iy + 1, iz, seed);
    double c001 = hash3(ix, iy, iz + 1, seed);
    double c101 = hash3(ix + 1, iy, iz + 1, seed);
    double c011 = hash3(ix, iy + 1, iz + 1, seed);
    double c111 = hash3(ix + 1, iy + 1, iz + 1, seed);

    double x00 = lerp_d(c000, c100, fx);
    double x10 = lerp_d(c010, c110, fx);
    double x01 = lerp_d(c001, c101, fx);
    double x11 = lerp_d(c011, c111, fx);

    double y0 = lerp_d(x00, x10, fy);
    double y1 = lerp_d(x01, x11, fy);
    return lerp_d(y0, y1, fz);
}

inline double fbm3d(double x, double y, double z, double base_freq, int octaves, int seed,
                    double lacunarity = 2.05, double gain = 0.5) {
    double sum = 0.0;
    double amp = 0.5;
    double norm = 0.0;
    double freq = base_freq;
    for (int i = 0; i < octaves; ++i) {
        sum += amp * noise3d(x, y, z, freq, seed + i * 97);
        norm += amp;
        freq *= lacunarity;
        amp *= gain;
    }
    return sum / norm;
}

inline double ridged3d(double x, double y, double z, double base_freq, int octaves, int seed) {
    double sum = 0.0;
    double amp = 0.5;
    double norm = 0.0;
    double freq = base_freq;
    for (int i = 0; i < octaves; ++i) {
        double n = noise3d(x, y, z, freq, seed + i * 131);
        double ridge = 1.0 - std::abs(n * 2.0 - 1.0);
        sum += amp * ridge * ridge;
        norm += amp;
        freq *= 2.12;
        amp *= 0.5;
    }
    return sum / norm;
}

inline double angular_dist(const Vec3& a, const Vec3& b) {
    return std::acos(clamp_d(a.dot(b), -1.0, 1.0));
}

inline Vec3 lat_lon_to_vec3(double lat_deg, double lon_deg) {
    double phi = deg_to_rad(90.0 - lat_deg);
    double theta = deg_to_rad(lon_deg + 180.0);
    return Vec3{
        -std::cos(theta) * std::sin(phi),
        std::cos(phi),
        std::sin(theta) * std::sin(phi)
    }.normalized();
}

struct SurfaceFeature {
    std::string id;
    std::string label;
    std::string tag;
    Vec3 direction;
};

struct RaySpec {
    double angle;
    double width;
    double length_mult;
    double strength;
    double wiggle;
};

struct RayedCrater {
    Vec3 direction;
    double radius;
    int ray_count;
    double ray_length;
    double ray_strength;
    double brightness;
    int seed;
    Vec3 tangent;
    Vec3 bitangent;
    std::vector<RaySpec> rays;

    void init() {
        Vec3 up_ref = std::abs(direction.y) < 0.9 ? Vec3{0.0, 1.0, 0.0} : Vec3{1.0, 0.0, 0.0};
        tangent = up_ref.cross(direction).normalized();
        bitangent = direction.cross(tangent).normalized();
        Mulberry32 rng(static_cast<uint32_t>(seed));
        rays.clear();
        rays.reserve(static_cast<size_t>(ray_count));
        for (int k = 0; k < ray_count; ++k) {
            double base_angle = (static_cast<double>(k) / static_cast<double>(ray_count)) * kTwoPi +
                                (rng.next() - 0.5) * 0.25;
            rays.push_back(RaySpec{
                base_angle,
                0.025 + rng.next() * 0.045,
                0.55 + rng.next() * 0.65,
                0.45 + rng.next() * 0.55,
                (rng.next() - 0.5) * 0.35
            });
        }
    }
};

struct SmallCrater {
    Vec3 direction;
    double radius;
    bool is_bright_ice;
    bool is_dark_floor;
    double intensity;
};

struct SimulationState {
    double moon_radius = 2.2;
    bool is_rotating = true;
    double rotation_speed = 0.35;
    double sun_azimuth_deg = -38.0;
    double relief_multiplier = 1.0;
    std::string view_mode = "reference";
    bool show_markers = true;
    bool show_wireframe = false;
    bool show_jupiter = true;
    double moon_rotation_y = 0.0;
    double cam_distance = 7.608055;
    double cam_theta = 0.0;
    double cam_phi = std::acos(0.35 / 7.608055);

    void step(double dt) {
        double clamped_dt = clamp_d(dt, 0.0, 0.05);
        if (is_rotating && rotation_speed > 0.0) {
            moon_rotation_y += clamped_dt * 0.14 * rotation_speed;
        }
    }

    Vec3 sun_direction() const {
        double rad = deg_to_rad(sun_azimuth_deg);
        return Vec3{std::sin(rad) * 18.0, 7.5, std::cos(rad) * 18.0}.normalized();
    }

    Vec3 camera_position() const {
        return Vec3{
            cam_distance * std::sin(cam_phi) * std::sin(cam_theta),
            cam_distance * std::cos(cam_phi),
            cam_distance * std::sin(cam_phi) * std::cos(cam_theta)
        };
    }

    Vec3 rotate_y(const Vec3& v) const {
        double c = std::cos(moon_rotation_y);
        double s = std::sin(moon_rotation_y);
        return Vec3{c * v.x + s * v.z, v.y, -s * v.x + c * v.z};
    }
};

inline std::vector<SurfaceFeature> default_features() {
    return {
        {"upper-ray-crater", "North Ray Crater", "Craters & Rays", lat_lon_to_vec3(26.0, -12.0)},
        {"lower-ray-crater", "South-East Ray Crater", "Craters & Rays", lat_lon_to_vec3(-34.0, 24.0)},
        {"grooved-sulci", "Grooved Sulci", "Grooved Ice", lat_lon_to_vec3(8.0, 8.0)},
        {"dark-regio", "Dark Regio", "Dark Terrain", lat_lon_to_vec3(-16.0, -34.0)}
    };
}

inline void build_craters(std::vector<RayedCrater>& rayed, std::vector<SmallCrater>& small) {
    rayed = {
        {lat_lon_to_vec3(26.0, -12.0), 0.085, 22, 0.44, 0.95, 1.0, 101, {}, {}, {}},
        {lat_lon_to_vec3(-34.0, 24.0), 0.095, 26, 0.48, 1.0, 1.0, 202, {}, {}, {}},
        {lat_lon_to_vec3(42.0, 36.0), 0.075, 14, 0.25, 0.65, 0.85, 303, {}, {}, {}},
        {lat_lon_to_vec3(4.0, -58.0), 0.068, 12, 0.22, 0.55, 0.78, 404, {}, {}, {}},
        {lat_lon_to_vec3(-46.0, -42.0), 0.065, 16, 0.28, 0.70, 0.85, 505, {}, {}, {}}
    };
    for (auto& rc : rayed) {
        rc.init();
    }

    Mulberry32 rng(20261231u);
    small.clear();
    small.reserve(140);
    for (int i = 0; i < 140; ++i) {
        double u = rng.next();
        double v = rng.next();
        double theta = u * kTwoPi;
        double phi = std::acos(2.0 * v - 1.0);
        Vec3 d = Vec3{
            -std::cos(theta) * std::sin(phi),
            std::cos(phi),
            std::sin(theta) * std::sin(phi)
        }.normalized();
        double r = 0.012 + std::pow(rng.next(), 2.6) * 0.055;
        bool is_bright = rng.next() > 0.68;
        bool is_dark = (!is_bright) && (rng.next() > 0.45);
        small.push_back(SmallCrater{d, r, is_bright, is_dark, 0.35 + rng.next() * 0.65});
    }
}

void export_albedo_ppm(const std::string& filename, int width, int height,
                       const std::vector<RayedCrater>& rayed_craters,
                       const std::vector<SmallCrater>& small_craters) {
    std::ofstream out(filename, std::ios::binary);
    out << "P6\n" << width << " " << height << "\n255\n";

    std::vector<uint8_t> row(static_cast<size_t>(width) * 3u);
    for (int py = 0; py < height; ++py) {
        double v = static_cast<double>(py) / static_cast<double>(std::max(height - 1, 1));
        double phi = v * kPi;
        double sin_phi = std::sin(phi);
        double cos_phi = std::cos(phi);

        for (int px = 0; px < width; ++px) {
            double u = static_cast<double>(px) / static_cast<double>(std::max(width - 1, 1));
            double theta = u * kTwoPi;

            Vec3 s = Vec3{
                -std::cos(theta) * sin_phi,
                cos_phi,
                std::sin(theta) * sin_phi
            }.normalized();

            double warp_x = fbm3d(s.x, s.y, s.z, 3.8, 3, 77) - 0.5;
            double warp_y = fbm3d(s.x, s.y, s.z, 3.8, 3, 88) - 0.5;
            double warp_z = fbm3d(s.x, s.y, s.z, 3.8, 3, 99) - 0.5;

            Vec3 w{s.x + warp_x * 0.22, s.y + warp_y * 0.22, s.z + warp_z * 0.22};
            double sulci_mask = smoothstep_d(clamp_d((fbm3d(w.x, w.y, w.z, 3.1, 4, 311) - 0.36) * 2.8, 0.0, 1.0));
            double groove_waves = ridged3d(w.x * 1.4, w.y * 1.4, w.z * 1.4, 15.0, 3, 512);
            double fine_sulci = ridged3d(s.x, s.y, s.z, 28.0, 2, 619);
            double detail_noise = fbm3d(s.x, s.y, s.z, 14.0, 4, 733);
            double sparkle_noise = noise3d(s.x, s.y, s.z, 54.0, 911);

            double dark_r = lerp_d(30.0, 74.0, detail_noise);
            double dark_g = lerp_d(28.0, 64.0, detail_noise);
            double dark_b = lerp_d(33.0, 62.0, detail_noise);

            double sulci_tone = lerp_d(0.65, 1.0, groove_waves * 0.75 + fine_sulci * 0.25);
            double sulci_r = lerp_d(115.0, 184.0, sulci_tone);
            double sulci_g = lerp_d(108.0, 174.0, sulci_tone);
            double sulci_b = lerp_d(102.0, 160.0, sulci_tone);

            double r = lerp_d(dark_r, sulci_r, sulci_mask);
            double g = lerp_d(dark_g, sulci_g, sulci_mask);
            double b = lerp_d(dark_b, sulci_b, sulci_mask);

            for (const auto& sc : small_craters) {
                double max_span = sc.radius * 1.45;
                double dist = angular_dist(s, sc.direction);
                if (dist < max_span) {
                    double norm_r = dist / sc.radius;
                    if (norm_r < 0.82 && sc.is_bright_ice) {
                        double bowl = 1.0 - (norm_r / 0.82) * (norm_r / 0.82);
                        double mix = bowl * 0.75 * sc.intensity;
                        r = lerp_d(r, 212.0, mix);
                        g = lerp_d(g, 218.0, mix);
                        b = lerp_d(b, 228.0, mix);
                    } else if (norm_r < 0.82 && sc.is_dark_floor) {
                        double bowl = 1.0 - (norm_r / 0.82) * (norm_r / 0.82);
                        double mix = bowl * 0.55 * sc.intensity;
                        r = lerp_d(r, 24.0, mix);
                        g = lerp_d(g, 22.0, mix);
                        b = lerp_d(b, 26.0, mix);
                    }
                }
            }

            for (const auto& rc : rayed_craters) {
                double dist = angular_dist(s, rc.direction);
                double total_reach = rc.radius + rc.ray_length;
                if (dist < total_reach) {
                    if (dist < rc.radius * 1.35) {
                        double core_factor = 1.0 - dist / (rc.radius * 1.35);
                        double bright_mix = clamp_d(core_factor * 1.15 * rc.ray_strength, 0.0, 1.0);
                        r = lerp_d(r, 234.0, bright_mix);
                        g = lerp_d(g, 232.0, bright_mix);
                        b = lerp_d(b, 236.0, bright_mix);
                    }
                    if (dist > rc.radius * 0.55) {
                        double radial_pos = (dist - rc.radius * 0.55) / (total_reach - rc.radius * 0.55);
                        double radial_falloff = std::pow(clamp_d(1.0 - radial_pos, 0.0, 1.0), 1.35);
                        Vec3 rel = s - rc.direction;
                        double tx = rel.dot(rc.tangent);
                        double ty = rel.dot(rc.bitangent);
                        double az = std::atan2(ty, tx);

                        double max_ray = 0.0;
                        for (const auto& ray : rc.rays) {
                            if (radial_pos > ray.length_mult) continue;
                            double ang = ray.angle + radial_pos * ray.wiggle;
                            double d_ang = std::atan2(std::sin(az - ang), std::cos(az - ang));
                            double ang_w = ray.width * (0.45 + 0.65 * (1.0 - radial_pos));
                            double ang_prof = std::exp(-(d_ang * d_ang) / (2.0 * ang_w * ang_w));
                            double len_prof = 1.0 - radial_pos / ray.length_mult;
                            max_ray = std::max(max_ray, ang_prof * len_prof * ray.strength);
                        }
                        double ray_contrib = clamp_d(max_ray * radial_falloff * rc.ray_strength * 1.25, 0.0, 1.0);
                        if (ray_contrib > 0.01) {
                            r = lerp_d(r, 224.0, ray_contrib);
                            g = lerp_d(g, 222.0, ray_contrib);
                            b = lerp_d(b, 228.0, ray_contrib);
                        }
                    }
                }
            }

            if (sparkle_noise > 0.86) {
                double sp = clamp_d((sparkle_noise - 0.86) / 0.14, 0.0, 1.0);
                r = lerp_d(r, 240.0, sp * 0.85);
                g = lerp_d(g, 244.0, sp * 0.85);
                b = lerp_d(b, 252.0, sp * 0.9);
            }

            size_t idx = static_cast<size_t>(px) * 3u;
            row[idx + 0] = static_cast<uint8_t>(clamp_d(std::round(r), 0.0, 255.0));
            row[idx + 1] = static_cast<uint8_t>(clamp_d(std::round(g), 0.0, 255.0));
            row[idx + 2] = static_cast<uint8_t>(clamp_d(std::round(b), 0.0, 255.0));
        }
        out.write(reinterpret_cast<const char*>(row.data()), static_cast<std::streamsize>(row.size()));
    }
}

} // namespace ganymede

int main(int argc, char* argv[]) {
    int steps = 60;
    double dt = 0.016;
    bool export_map = false;
    std::string out_file = "ganymede_albedo.ppm";
    int tex_w = 256;
    int tex_h = 128;

    for (int i = 1; i < argc; ++i) {
        std::string arg = argv[i];
        if (arg == "--steps" && i + 1 < argc) {
            steps = std::stoi(argv[++i]);
        } else if (arg == "--dt" && i + 1 < argc) {
            dt = std::stod(argv[++i]);
        } else if (arg == "--export-albedo") {
            export_map = true;
        } else if (arg == "--out" && i + 1 < argc) {
            out_file = argv[++i];
        } else if (arg == "--width" && i + 1 < argc) {
            tex_w = std::stoi(argv[++i]);
        } else if (arg == "--height" && i + 1 < argc) {
            tex_h = std::stoi(argv[++i]);
        }
    }

    ganymede::SimulationState sim;
    for (int s = 0; s < steps; ++s) {
        sim.step(dt);
    }

    ganymede::Vec3 cam_pos = sim.camera_position();
    std::cout << std::fixed << std::setprecision(4)
              << "{\n"
              << "  \"moon_radius_scene_units\": " << sim.moon_radius << ",\n"
              << "  \"moon_rotation_y_rad\": " << sim.moon_rotation_y << ",\n"
              << "  \"sun_azimuth_deg\": " << sim.sun_azimuth_deg << ",\n"
              << "  \"camera_position\": {\"x\": " << cam_pos.x
              << ", \"y\": " << cam_pos.y << ", \"z\": " << cam_pos.z << "}\n"
              << "}\n";

    if (export_map) {
        std::vector<ganymede::RayedCrater> rayed;
        std::vector<ganymede::SmallCrater> small;
        ganymede::build_craters(rayed, small);
        ganymede::export_albedo_ppm(out_file, tex_w, tex_h, rayed, small);
        std::cout << "Exported " << out_file << " (" << tex_w << "x" << tex_h << ")\n";
    }

    return 0;
}

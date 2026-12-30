#include <algorithm>
#include <cmath>
#include <cstdint>
#include <fstream>
#include <iomanip>
#include <iostream>
#include <random>
#include <sstream>
#include <string>
#include <vector>

struct Vec3 {
    double x = 0.0;
    double y = 0.0;
    double z = 0.0;
};

static inline double clamp_d(double v, double lo, double hi) {
    return std::max(lo, std::min(hi, v));
}

static inline double smoothstep_d(double t) {
    t = clamp_d(t, 0.0, 1.0);
    return t * t * (3.0 - 2.0 * t);
}

static inline double hash3(int ix, int iy, int iz, uint32_t seed) {
    uint32_t n = static_cast<uint32_t>(ix) * 374761393u +
                 static_cast<uint32_t>(iy) * 668265263u +
                 static_cast<uint32_t>(iz) * 2147483647u +
                 seed * 1597334677u;
    n = (n ^ (n >> 13)) * 1274126177u;
    return static_cast<double>((n ^ (n >> 16))) / 4294967296.0;
}

static inline double noise3D(double x, double y, double z, uint32_t seed) {
    int ix = static_cast<int>(std::floor(x));
    int iy = static_cast<int>(std::floor(y));
    int iz = static_cast<int>(std::floor(z));

    double fx = smoothstep_d(x - static_cast<double>(ix));
    double fy = smoothstep_d(y - static_cast<double>(iy));
    double fz = smoothstep_d(z - static_cast<double>(iz));

    double c000 = hash3(ix, iy, iz, seed);
    double c100 = hash3(ix + 1, iy, iz, seed);
    double c010 = hash3(ix, iy + 1, iz, seed);
    double c110 = hash3(ix + 1, iy + 1, iz, seed);
    double c001 = hash3(ix, iy, iz + 1, seed);
    double c101 = hash3(ix + 1, iy, iz + 1, seed);
    double c011 = hash3(ix, iy + 1, iz + 1, seed);
    double c111 = hash3(ix + 1, iy + 1, iz + 1, seed);

    double x00 = c000 + (c100 - c000) * fx;
    double x10 = c010 + (c110 - c010) * fx;
    double x01 = c001 + (c101 - c001) * fx;
    double x11 = c011 + (c111 - c011) * fx;

    double y0 = x00 + (x10 - x00) * fy;
    double y1 = x01 + (x11 - x01) * fy;

    return y0 + (y1 - y0) * fz;
}

static double fbm3D(double x, double y, double z, int octaves, uint32_t seed,
                    double lacunarity = 2.05, double gain = 0.5) {
    double sum = 0.0;
    double amp = 0.5;
    double freq = 1.0;
    double norm = 0.0;
    for (int i = 0; i < octaves; ++i) {
        sum += amp * noise3D(x * freq, y * freq, z * freq, seed + static_cast<uint32_t>(i) * 31u);
        norm += amp;
        freq *= lacunarity;
        amp *= gain;
    }
    return sum / norm;
}

static double ridged3D(double x, double y, double z, int octaves, uint32_t seed) {
    double sum = 0.0;
    double amp = 0.5;
    double freq = 1.0;
    double norm = 0.0;
    for (int i = 0; i < octaves; ++i) {
        double n = noise3D(x * freq, y * freq, z * freq, seed + static_cast<uint32_t>(i) * 57u);
        double ridge = 1.0 - std::abs(n * 2.0 - 1.0);
        sum += amp * ridge * ridge;
        norm += amp;
        freq *= 2.12;
        amp *= 0.5;
    }
    return sum / norm;
}

struct Crater {
    double dx = 0.0, dy = 0.0, dz = 0.0;
    double radius = 0.05;
    double depth = 0.3;
    double rim_height = 0.2;
    int ray_count = 0;
    double ray_strength = 0.0;
    double ray_seed = 0.0;
    bool is_smooth_floor = false;
    bool is_fresh_bright = false;
    double tx = 1.0, ty = 0.0, tz = 0.0;
    double bx = 0.0, by = 0.0, bz = 1.0;
};

struct SimParams {
    double sun_angle_deg = 90.0;
    double bump_intensity = 1.35;
    double rotation_speed = 0.25;
    double tilt_deg = 0.034;
    bool high_contrast = false;
    int width = 512;
    int height = 256;
    std::string out_ppm = "mercury_surface.ppm";
};

static std::vector<Crater> build_craters() {
    std::mt19937 rng(20260409u);
    std::uniform_real_distribution<double> uni(0.0, 1.0);

    std::vector<Crater> craters;
    craters.reserve(660);

    auto rand_dir = [&]() {
        double u = uni(rng) * 2.0 - 1.0;
        double theta = uni(rng) * 2.0 * 3.14159265358979323846;
        double s = std::sqrt(std::max(0.0, 1.0 - u * u));
        return Vec3{s * std::cos(theta), u, s * std::sin(theta)};
    };

    for (int i = 0; i < 14; ++i) {
        Vec3 d = rand_dir();
        Crater c;
        c.dx = d.x; c.dy = d.y; c.dz = d.z;
        c.radius = 0.16 + uni(rng) * 0.22;
        c.depth = 0.22 + uni(rng) * 0.14;
        c.rim_height = 0.14 + uni(rng) * 0.10;
        c.ray_count = (uni(rng) > 0.65) ? static_cast<int>(6 + uni(rng) * 8) : 0;
        c.ray_strength = (c.ray_count > 0) ? (0.12 + uni(rng) * 0.14) : 0.0;
        c.ray_seed = uni(rng) * 2.0 * 3.14159265358979323846;
        c.is_smooth_floor = uni(rng) > 0.45;
        craters.push_back(c);
    }

    for (int i = 0; i < 120; ++i) {
        Vec3 d = rand_dir();
        bool has_rays = uni(rng) > 0.84;
        Crater c;
        c.dx = d.x; c.dy = d.y; c.dz = d.z;
        c.radius = 0.032 + std::pow(uni(rng), 2.1) * 0.11;
        c.depth = 0.28 + uni(rng) * 0.22;
        c.rim_height = 0.18 + uni(rng) * 0.16;
        c.ray_count = has_rays ? static_cast<int>(5 + uni(rng) * 10) : 0;
        c.ray_strength = has_rays ? (0.22 + uni(rng) * 0.28) : 0.0;
        c.ray_seed = uni(rng) * 2.0 * 3.14159265358979323846;
        craters.push_back(c);
    }

    for (int i = 0; i < 520; ++i) {
        Vec3 d = rand_dir();
        bool fresh = uni(rng) > 0.88;
        Crater c;
        c.dx = d.x; c.dy = d.y; c.dz = d.z;
        c.radius = 0.008 + std::pow(uni(rng), 2.6) * 0.032;
        c.depth = 0.25 + uni(rng) * 0.25;
        c.rim_height = 0.20 + uni(rng) * 0.18;
        c.ray_count = fresh ? static_cast<int>(6 + uni(rng) * 8) : 0;
        c.ray_strength = fresh ? (0.35 + uni(rng) * 0.35) : 0.0;
        c.ray_seed = uni(rng) * 2.0 * 3.14159265358979323846;
        c.is_fresh_bright = fresh;
        craters.push_back(c);
    }

    for (auto &cr : craters) {
        if (cr.ray_count > 0) {
            double rx = (std::abs(cr.dy) < 0.9) ? 0.0 : 1.0;
            double ry = (std::abs(cr.dy) < 0.9) ? 1.0 : 0.0;
            double rz = 0.0;
            double tx = ry * cr.dz - rz * cr.dy;
            double ty = rz * cr.dx - rx * cr.dz;
            double tz = rx * cr.dy - ry * cr.dx;
            double tlen = std::hypot(tx, ty, tz);
            if (tlen < 1e-9) tlen = 1.0;
            tx /= tlen; ty /= tlen; tz /= tlen;
            double bx = cr.dy * tz - cr.dz * ty;
            double by = cr.dz * tx - cr.dx * tz;
            double bz = cr.dx * ty - cr.dy * tx;
            cr.tx = tx; cr.ty = ty; cr.tz = tz;
            cr.bx = bx; cr.by = by; cr.bz = bz;
        }
    }

    return craters;
}

static void sample_surface(double px, double py, double pz,
                           const std::vector<Crater> &craters,
                           double &out_albedo, double &out_height) {
    const double pi = 3.14159265358979323846;
    double province = fbm3D(px * 2.1 + 4.2, py * 2.1 - 1.7, pz * 2.1 + 8.3, 4, 101u);
    double smooth_plain = smoothstep_d((province - 0.46) / 0.26);

    double lrm = fbm3D(px * 4.5 - 3.1, py * 4.5 + 2.4, pz * 4.5 - 5.6, 4, 202u);
    double dark_patch = std::max(0.0, 0.56 - lrm) * 1.4;

    double warp = fbm3D(px * 3.2, py * 3.2, pz * 3.2, 3, 303u) * 0.35;
    double scarp_ridge = ridged3D(px * 3.8 + warp, py * 3.8 - warp, pz * 3.8 + warp, 4, 404u);
    double scarp_relief = std::pow(std::max(0.0, scarp_ridge - 0.58) / 0.42, 1.8) * 0.24 *
                          (1.0 - smooth_plain * 0.65);

    double grain = fbm3D(px * 28.0, py * 28.0, pz * 28.0, 3, 505u);

    double h = 0.52 + (province - 0.5) * 0.14 + scarp_relief +
               (grain - 0.5) * (0.09 - smooth_plain * 0.045);
    double alb = 0.46 + (province - 0.5) * 0.12 + smooth_plain * 0.05 -
                 dark_patch * 0.22 + (grain - 0.5) * 0.08;
    double ray_boost = 0.0;

    for (const auto &cr : craters) {
        double dot = clamp_d(px * cr.dx + py * cr.dy + pz * cr.dz, -1.0, 1.0);
        double ang = std::acos(dot);

        if (cr.ray_count > 0 && ang > cr.radius * 0.7 && ang < cr.radius * 6.5) {
            double rx = px - cr.dx * dot;
            double ry = py - cr.dy * dot;
            double rz = pz - cr.dz * dot;
            double u_c = rx * cr.tx + ry * cr.ty + rz * cr.tz;
            double v_c = rx * cr.bx + ry * cr.by + rz * cr.bz;
            double angle = std::atan2(v_c, u_c);
            double wave = std::cos(angle * cr.ray_count + cr.ray_seed +
                                   std::sin(angle * 3.0 + cr.ray_seed) * 0.6);
            double mask = std::pow(std::max(0.0, wave), 5.0);
            double r_fade = std::max(0.0, 1.0 - (ang - cr.radius * 0.7) / (cr.radius * 5.8));
            double in_fade = std::min(1.0, (ang - cr.radius * 0.7) / (cr.radius * 0.4));
            ray_boost += mask * r_fade * in_fade * cr.ray_strength;
        }

        if (ang < cr.radius * 1.45) {
            double r_norm = ang / cr.radius;
            double damp = (smooth_plain > 0.0 && !cr.is_fresh_bright) ? 0.55 : 1.0;
            if (r_norm < 1.0) {
                double bowl = 1.0 - r_norm * r_norm;
                double floor_f = cr.is_smooth_floor ? std::min(1.0, bowl * 1.5) : bowl;
                h -= floor_f * cr.depth * damp;
                if (cr.radius > 0.06) {
                    h += std::exp(-r_norm * r_norm * 28.0) * cr.depth * 0.35 * damp;
                }
                alb -= floor_f * 0.045 * damp;
            } else {
                double rim_t = (r_norm - 1.0) / 0.45;
                double rim_p = std::sin(rim_t * pi);
                h += rim_p * cr.rim_height * damp;
                alb += rim_p * 0.065 * damp;
            }
        }
    }

    alb += std::min(0.42, ray_boost);
    h += std::min(0.08, ray_boost * 0.14);

    out_albedo = clamp_d(alb, 0.08, 0.96);
    out_height = clamp_d(h, 0.0, 1.0);
}

static SimParams parse_args(int argc, char **argv) {
    SimParams p;
    for (int i = 1; i < argc; ++i) {
        std::string arg = argv[i];
        auto next_val = [&](const std::string &flag) -> std::string {
            if (i + 1 >= argc) {
                std::cerr << "Missing value after " << flag << "\n";
                std::exit(1);
            }
            return argv[++i];
        };
        if (arg == "--sun-angle") {
            p.sun_angle_deg = std::stod(next_val(arg));
        } else if (arg == "--bump-intensity") {
            p.bump_intensity = std::stod(next_val(arg));
        } else if (arg == "--rotation-speed") {
            p.rotation_speed = std::stod(next_val(arg));
        } else if (arg == "--tilt") {
            p.tilt_deg = std::stod(next_val(arg));
        } else if (arg == "--mode") {
            std::string m = next_val(arg);
            p.high_contrast = (m == "high-contrast" || m == "strong-shadows");
        } else if (arg == "--width") {
            p.width = std::max(64, std::stoi(next_val(arg)));
        } else if (arg == "--height") {
            p.height = std::max(32, std::stoi(next_val(arg)));
        } else if (arg == "--out") {
            p.out_ppm = next_val(arg);
        } else if (arg == "--help" || arg == "-h") {
            std::cout << "Usage: mercury_sim [options]\n"
                      << "  --sun-angle <deg>        Default: 90\n"
                      << "  --bump-intensity <val>   Default: 1.35\n"
                      << "  --rotation-speed <val>   Default: 0.25\n"
                      << "  --tilt <deg>             Default: 0.034\n"
                      << "  --mode <reference|high-contrast>\n"
                      << "  --width <px>             Default: 512\n"
                      << "  --height <px>            Default: 256\n"
                      << "  --out <path.ppm>         Default: mercury_surface.ppm\n";
            std::exit(0);
        }
    }
    return p;
}

int main(int argc, char **argv) {
    const double pi = 3.14159265358979323846;
    SimParams p = parse_args(argc, argv);
    std::vector<Crater> craters = build_craters();

    // Sun direction vector matching Three.js light placement
    double sun_rad = p.sun_angle_deg * pi / 180.0;
    double lx = std::sin(sun_rad) * 18.0;
    double ly = 2.2;
    double lz = std::cos(sun_rad) * 18.0;
    double llen = std::hypot(lx, ly, lz);
    lx /= llen; ly /= llen; lz /= llen;

    double ambient = p.high_contrast ? 0.11 : 0.24;
    double sun_int = p.high_contrast ? 3.15 : 2.35;
    double base_tint = p.high_contrast ? 0.898 : 0.847;

    std::vector<uint8_t> pixels(static_cast<size_t>(p.width) * p.height * 3, 0);

    for (int y = 0; y < p.height; ++y) {
        double v = (static_cast<double>(y) + 0.5) / static_cast<double>(p.height);
        double phi = v * pi;
        double sin_phi = std::sin(phi);
        double cos_phi = std::cos(phi);

        for (int x = 0; x < p.width; ++x) {
            double u = (static_cast<double>(x) + 0.5) / static_cast<double>(p.width);
            double theta = u * 2.0 * pi;

            double px = -sin_phi * std::cos(theta);
            double py = cos_phi;
            double pz = sin_phi * std::sin(theta);

            double alb = 0.5, h = 0.5;
            sample_surface(px, py, pz, craters, alb, h);

            // Finite-difference relief perturbation for terminator & crater rim shading
            double eps = 0.008;
            double h_u = h, h_v = h;
            double dummy;
            sample_surface(px + eps, py, pz, craters, dummy, h_u);
            sample_surface(px, py + eps, pz, craters, dummy, h_v);
            double nx = px - (h_u - h) * 0.45 * p.bump_intensity;
            double ny = py - (h_v - h) * 0.45 * p.bump_intensity;
            double nz = pz;
            double nlen = std::hypot(nx, ny, nz);
            if (nlen < 1e-9) nlen = 1.0;
            nx /= nlen; ny /= nlen; nz /= nlen;

            double ndotl = std::max(0.0, nx * lx + ny * ly + nz * lz);
            double shade = ambient + sun_int * ndotl;

            double r = clamp_d(alb * base_tint * shade * 0.985, 0.0, 1.0);
            double g = clamp_d(alb * base_tint * shade * 1.000, 0.0, 1.0);
            double b = clamp_d(alb * base_tint * shade * 1.025, 0.0, 1.0);

            size_t idx = (static_cast<size_t>(y) * p.width + x) * 3;
            pixels[idx + 0] = static_cast<uint8_t>(std::round(r * 255.0));
            pixels[idx + 1] = static_cast<uint8_t>(std::round(g * 255.0));
            pixels[idx + 2] = static_cast<uint8_t>(std::round(b * 255.0));
        }
    }

    std::ofstream out(p.out_ppm, std::ios::binary);
    if (!out) {
        std::cerr << "Failed to open output file: " << p.out_ppm << "\n";
        return 1;
    }
    out << "P6\n" << p.width << " " << p.height << "\n255\n";
    out.write(reinterpret_cast<const char *>(pixels.data()),
              static_cast<std::streamsize>(pixels.size()));

    std::cout << "Wrote " << p.out_ppm << " (" << p.width << "x" << p.height
              << ", sun_angle=" << p.sun_angle_deg
              << ", bump_intensity=" << p.bump_intensity << ")\n";
    return 0;
}

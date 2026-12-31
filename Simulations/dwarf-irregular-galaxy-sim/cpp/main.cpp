#include <algorithm>
#include <cmath>
#include <cstdint>
#include <fstream>
#include <iomanip>
#include <iostream>
#include <random>
#include <string>
#include <vector>

struct H2Knot {
    double bx;
    double by;
    double radius;
    double base_intensity;
    double pulse_speed;
    double pulse_phase;
    double drift_radius;
    double burst_boost = 0.0;
    double current_activity = 1.0;
};

struct GalaxyStar {
    double x;
    double y;
    double r_dist;
    double theta;
    double angular_vel;
    int population; // 0 = core, 1 = youngBlue, 2 = halo
    uint8_t r, g, b;
    double radius;
    double base_alpha;
    double twinkle_speed;
    double twinkle_phase;
    double irreg_phase;
    double irreg_amp;
};

struct ForegroundStar {
    double nx;
    double ny;
    double radius;
    double base_alpha;
    uint8_t r, g, b;
};

class DwarfGalaxySim {
public:
    double star_formation_rate = 0.65; // [0.0, 1.0]
    double drift_speed = 1.0;          // [0.0, 3.0]
    double nebula_glow = 0.85;         // [0.0, 1.5]
    bool show_foreground = true;
    double sim_time = 0.0;

    explicit DwarfGalaxySim(unsigned int seed = 42) : rng_(seed) {
        build_galaxy();
    }

    void trigger_starburst_knot() {
        std::uniform_real_distribution<double> boost_dist(0.45, 0.95);
        for (auto& knot : knots_) {
            knot.burst_boost += boost_dist(rng_);
        }
    }

    void step(double dt) {
        dt = std::clamp(dt, 0.0, 0.05);
        sim_time += dt * drift_speed;

        const double sfr_factor = 0.35 + star_formation_rate * 1.15;
        for (auto& knot : knots_) {
            knot.burst_boost = std::max(0.0, knot.burst_boost - dt * 0.45);
            const double wave = 0.72 + 0.28 * std::sin(sim_time * knot.pulse_speed + knot.pulse_phase);
            knot.current_activity = (knot.base_intensity * sfr_factor + knot.burst_boost) * wave;
        }

        for (auto& star : stars_) {
            star.theta += star.angular_vel * dt * drift_speed;
            const double irreg = std::sin(sim_time * 0.65 + star.irreg_phase) * star.irreg_amp;
            const double radial_pulse =
                1.0 + 0.035 * std::sin(sim_time * 0.4 + star.theta * 2.0 + star.irreg_phase);
            const double eff_r = star.r_dist * radial_pulse + irreg;
            star.x = std::cos(star.theta) * eff_r;
            star.y = std::sin(star.theta) * eff_r * 0.82;
        }
    }

    void render_ppm(const std::string& filename, int width = 1024, int height = 768) const {
        std::vector<double> buf_r(static_cast<size_t>(width) * height, 5.0);
        std::vector<double> buf_g(static_cast<size_t>(width) * height, 7.0);
        std::vector<double> buf_b(static_cast<size_t>(width) * height, 12.0);

        const double scale = std::min(width, height) * 0.42;
        const double cx = width * 0.5;
        const double cy = height * 0.5;

        auto add_glow = [&](double px, double py, double rad, double strength, double cr, double cg, double cb) {
            int min_x = std::max(0, static_cast<int>(std::floor(px - rad)));
            int max_x = std::min(width - 1, static_cast<int>(std::ceil(px + rad)));
            int min_y = std::max(0, static_cast<int>(std::floor(py - rad)));
            int max_y = std::min(height - 1, static_cast<int>(std::ceil(py + rad)));
            const double inv_r2 = 1.0 / std::max(1e-6, rad * rad);

            for (int y = min_y; y <= max_y; ++y) {
                for (int x = min_x; x <= max_x; ++x) {
                    const double dx = x - px;
                    const double dy = y - py;
                    const double d2 = dx * dx + dy * dy;
                    if (d2 < rad * rad) {
                        const double falloff = std::pow(1.0 - d2 * inv_r2, 2.0) * strength;
                        const size_t idx = static_cast<size_t>(y) * width + x;
                        buf_r[idx] += cr * falloff;
                        buf_g[idx] += cg * falloff;
                        buf_b[idx] += cb * falloff;
                    }
                }
            }
        };

        // 1. H-II salmon/pink nebular knots
        const double neb_strength = nebula_glow * (0.4 + star_formation_rate * 0.85);
        for (const auto& knot : knots_) {
            const double kx = cx + (knot.bx + std::cos(sim_time * 0.35 + knot.pulse_phase) * knot.drift_radius) * scale;
            const double ky = cy + (knot.by + std::sin(sim_time * 0.35 + knot.pulse_phase) * knot.drift_radius) * scale;
            const double rad = knot.radius * scale * 2.2;
            const double alpha = std::clamp(knot.current_activity * neb_strength * 0.32, 0.0, 0.85);
            if (alpha > 0.01) {
                add_glow(kx, ky, rad, alpha, 245.0, 125.0, 130.0);
            }
        }

        // 2. Galaxy stars
        for (const auto& star : stars_) {
            const double twinkle = 0.72 + 0.28 * std::sin(sim_time * star.twinkle_speed + star.twinkle_phase);
            double pop_boost = 1.0;
            if (star.population == 1) pop_boost = 0.35 + star_formation_rate * 1.15;
            else if (star.population == 0) pop_boost = 0.85 + star_formation_rate * 0.25;

            const double alpha = std::clamp(star.base_alpha * twinkle * pop_boost, 0.0, 1.0);
            const double px = cx + star.x * scale;
            const double py = cy + star.y * scale;
            add_glow(px, py, std::max(1.1, star.radius), alpha * 0.85, star.r, star.g, star.b);
        }

        // 3. Foreground stars
        if (show_foreground) {
            for (const auto& fg : fg_stars_) {
                const double px = cx + fg.nx * width * 0.5;
                const double py = cy + fg.ny * height * 0.5;
                add_glow(px, py, std::max(1.2, fg.radius), fg.base_alpha * 0.8, fg.r, fg.g, fg.b);
            }
        }

        std::ofstream out(filename, std::ios::binary);
        out << "P6\n" << width << " " << height << "\n255\n";
        for (size_t i = 0; i < static_cast<size_t>(width) * height; ++i) {
            uint8_t pr = static_cast<uint8_t>(std::clamp(buf_r[i], 0.0, 255.0));
            uint8_t pg = static_cast<uint8_t>(std::clamp(buf_g[i], 0.0, 255.0));
            uint8_t pb = static_cast<uint8_t>(std::clamp(buf_b[i], 0.0, 255.0));
            out.put(static_cast<char>(pr));
            out.put(static_cast<char>(pg));
            out.put(static_cast<char>(pb));
        }
    }

    void write_telemetry_csv(const std::string& filename) const {
        std::ofstream out(filename);
        out << "time,sfr,drift_speed,nebula_glow,num_stars,num_h2_knots,mean_knot_activity\n";
        double sum_act = 0.0;
        for (const auto& k : knots_) sum_act += k.current_activity;
        const double mean_act = knots_.empty() ? 0.0 : sum_act / knots_.size();
        out << std::fixed << std::setprecision(4)
            << sim_time << ","
            << star_formation_rate << ","
            << drift_speed << ","
            << nebula_glow << ","
            << stars_.size() << ","
            << knots_.size() << ","
            << mean_act << "\n";
    }

private:
    std::mt19937 rng_;
    std::vector<H2Knot> knots_;
    std::vector<GalaxyStar> stars_;
    std::vector<ForegroundStar> fg_stars_;

    void build_galaxy() {
        knots_.clear();
        stars_.clear();
        fg_stars_.clear();

        std::uniform_real_distribution<double> u01(0.0, 1.0);
        std::normal_distribution<double> norm01(0.0, 1.0);

        const double tilt = -0.24;
        const double cos_t = std::cos(tilt);
        const double sin_t = std::sin(tilt);
        const double pi = 3.14159265358979323846;

        struct KnotSpec {
            double ox, oy, r, inten, phase;
        };
        const std::vector<KnotSpec> specs = {
            {-0.28, 0.04, 0.095, 1.25, 0.3},
            {-0.21, -0.02, 0.062, 0.92, 1.7},
            {-0.32, 0.11, 0.055, 0.80, 2.9},
            {-0.14, -0.17, 0.052, 0.72, 4.1},
            {0.12, -0.06, 0.048, 0.68, 0.9},
            {0.24, 0.08, 0.045, 0.58, 5.2},
            {-0.04, 0.18, 0.046, 0.62, 2.2},
            {0.35, -0.24, 0.042, 0.55, 3.6}
        };

        for (const auto& s : specs) {
            H2Knot k;
            k.bx = s.ox * 1.45;
            k.by = s.oy * 1.15;
            k.radius = s.r;
            k.base_intensity = s.inten;
            k.current_activity = s.inten;
            k.pulse_speed = 0.9 + u01(rng_) * 0.9;
            k.pulse_phase = s.phase;
            k.drift_radius = 0.004 + u01(rng_) * 0.012;
            knots_.push_back(k);
        }

        const int n_stars = 1550;
        stars_.reserve(n_stars);
        for (int i = 0; i < n_stars; ++i) {
            const double roll = u01(rng_);
            GalaxyStar st{};
            if (roll < 0.48) {
                st.population = 0;
                const double u = norm01(rng_) * 0.21;
                const double v = norm01(rng_) * 0.068;
                const double lx = (u + std::sin(u * 14.0) * 0.015) * 1.65;
                const double ly = (v + std::cos(v * 18.0) * 0.012) * 1.10;
                st.x = lx * cos_t - ly * sin_t;
                st.y = lx * sin_t + ly * cos_t;
                st.r = 255; st.g = 242; st.b = 220;
                st.radius = 0.7 + u01(rng_) * 1.2;
                st.base_alpha = 0.4 + u01(rng_) * 0.55;
            } else if (roll < 0.77) {
                st.population = 1;
                const auto& knot = knots_[static_cast<size_t>(u01(rng_) * knots_.size()) % knots_.size()];
                const double scatter = (u01(rng_) < 0.65) ? 0.55 : 1.55;
                st.x = knot.bx + norm01(rng_) * knot.radius * scatter;
                st.y = knot.by + norm01(rng_) * knot.radius * scatter;
                st.r = 147; st.g = 197; st.b = 253;
                st.radius = 0.9 + u01(rng_) * 1.4;
                st.base_alpha = 0.45 + u01(rng_) * 0.55;
            } else {
                st.population = 2;
                const double angle = u01(rng_) * 2.0 * pi;
                const double radial = std::pow(u01(rng_), 0.72) * 1.15;
                st.x = std::cos(angle) * radial * 1.35 + norm01(rng_) * 0.06;
                st.y = std::sin(angle) * radial * 0.88 + norm01(rng_) * 0.06;
                st.r = 253; st.g = 186; st.b = 116;
                st.radius = 0.6 + u01(rng_) * 1.0;
                st.base_alpha = 0.18 + u01(rng_) * 0.45;
            }

            st.r_dist = std::hypot(st.x, st.y);
            st.theta = std::atan2(st.y, st.x);
            const double dir = (u01(rng_) < 0.88) ? 1.0 : -0.35;
            st.angular_vel = (0.032 / (0.28 + st.r_dist / 0.85)) * dir;
            st.twinkle_speed = 1.2 + u01(rng_) * 3.3;
            st.twinkle_phase = u01(rng_) * 2.0 * pi;
            st.irreg_phase = u01(rng_) * 2.0 * pi;
            st.irreg_amp = 0.001 + u01(rng_) * 0.005;
            stars_.push_back(st);
        }

        const int n_fg = 220;
        fg_stars_.reserve(n_fg);
        for (int i = 0; i < n_fg; ++i) {
            ForegroundStar fg{};
            fg.nx = (u01(rng_) * 2.0 - 1.0) * 1.25;
            fg.ny = (u01(rng_) * 2.0 - 1.0) * 0.95;
            fg.radius = 0.8 + u01(rng_) * 1.6;
            fg.base_alpha = 0.25 + u01(rng_) * 0.65;
            fg.r = 248; fg.g = 250; fg.b = 252;
            fg_stars_.push_back(fg);
        }
    }
};

int main(int argc, char** argv) {
    int steps = 60;
    std::string ppm_out = "galaxy_output.ppm";
    std::string csv_out = "galaxy_telemetry.csv";

    for (int i = 1; i < argc; ++i) {
        std::string arg = argv[i];
        if (arg == "--steps" && i + 1 < argc) {
            steps = std::max(0, std::stoi(argv[++i]));
        } else if (arg == "--ppm" && i + 1 < argc) {
            ppm_out = argv[++i];
        } else if (arg == "--csv" && i + 1 < argc) {
            csv_out = argv[++i];
        }
    }

    DwarfGalaxySim sim;
    for (int s = 0; s < steps; ++s) {
        sim.step(0.033);
    }
    sim.render_ppm(ppm_out, 1024, 768);
    sim.write_telemetry_csv(csv_out);

    std::cout << "Simulated " << steps << " steps (t=" << sim.sim_time << "s). "
              << "Wrote " << ppm_out << " and " << csv_out << "\n";
    return 0;
}

#include <algorithm>
#include <cmath>
#include <cstdint>
#include <fstream>
#include <iomanip>
#include <iostream>
#include <random>
#include <string>
#include <vector>

struct Vec3 {
    double x = 0.0;
    double y = 0.0;
    double z = 0.0;
};

struct StarParticle {
    Vec3 pos;
    double size = 1.0;
    double alpha = 0.8;
    std::string region; // "core_bar", "young_star", "hii_nebula", "halo_star"
};

struct ProjectedPoint {
    double sx = 0.0;
    double sy = 0.0;
    double scale = 1.0;
    double depth = 0.0;
};

class MilkyWaySimulation {
public:
    struct Config {
        double radius = 360.0;
        int arms = 4;
        double arm_twist = 4.1;
        double bar_length = 105.0;
        double bar_width = 34.0;
        int star_count = 3800;
        double solar_radius = 238.0;
        int solar_arm_index = 1;
        double solar_angle_offset = 1.12;
        double solar_height_offset = 2.2;
        double solar_angular_factor = 0.42;
    };

    explicit MilkyWaySimulation(const Config& cfg = Config(), unsigned int seed = 42)
        : cfg_(cfg), rng_(seed) {
        generateStars();
    }

    double getSpiralAngle(double radius_norm, int arm_index, double spur_offset = 0.0) const {
        const double pi = std::acos(-1.0);
        const double base_arm_angle = (static_cast<double>(arm_index) / cfg_.arms) * pi * 2.0;
        const double twist = std::pow(std::max(0.0, radius_norm), 0.72) * cfg_.arm_twist;
        return base_arm_angle + twist + spur_offset;
    }

    void step(double dt, double rotation_speed = 0.65) {
        sim_time_ += dt * rotation_speed;
        galactic_phase_ += dt * 0.14 * rotation_speed;
    }

    Vec3 getSolarSystemPosition() const {
        const double r_norm = cfg_.solar_radius / cfg_.radius;
        const double base_theta = getSpiralAngle(r_norm, cfg_.solar_arm_index, cfg_.solar_angle_offset);
        const double theta = base_theta + galactic_phase_ * cfg_.solar_angular_factor;
        return {
            std::cos(theta) * cfg_.solar_radius,
            cfg_.solar_height_offset,
            std::sin(theta) * cfg_.solar_radius
        };
    }

    ProjectedPoint project(const Vec3& p, double galaxy_angle, double yaw, double pitch,
                           double zoom, int width, int height) const {
        const double cos_g = std::cos(galaxy_angle);
        const double sin_g = std::sin(galaxy_angle);
        const double gx = p.x * cos_g - p.z * sin_g;
        const double gz = p.x * sin_g + p.z * cos_g;
        const double gy = p.y;

        const double cos_y = std::cos(yaw);
        const double sin_y = std::sin(yaw);
        const double yx = gx * cos_y - gz * sin_y;
        const double yz = gx * sin_y + gz * cos_y;

        const double cos_p = std::cos(pitch);
        const double sin_p = std::sin(pitch);
        const double py = gy * cos_p - yz * sin_p;
        const double pz = gy * sin_p + yz * cos_p;

        const double camera_distance = 760.0;
        const double clamped_depth = std::max(140.0, camera_distance + pz);
        const double perspective_scale = (camera_distance / clamped_depth) * zoom;

        const double min_dim = static_cast<double>(std::min(width, height));
        const double responsive_factor = std::max(0.55, min_dim / 780.0);
        const double final_scale = perspective_scale * responsive_factor;

        return {
            (width * 0.5) + yx * final_scale,
            (height * 0.52) + py * final_scale,
            final_scale,
            pz
        };
    }

    void renderPPM(const std::string& filename, int width = 960, int height = 600,
                   double yaw = 0.25, double pitch = 0.96, double zoom = 1.0) const {
        std::vector<uint8_t> pixels(static_cast<size_t>(width) * height * 3, 0);

        auto addPixel = [&](int px, int py, double r, double g, double b) {
            if (px < 0 || px >= width || py < 0 || py >= height) return;
            const size_t idx = (static_cast<size_t>(py) * width + static_cast<size_t>(px)) * 3;
            pixels[idx + 0] = static_cast<uint8_t>(std::min(255.0, pixels[idx + 0] + r));
            pixels[idx + 1] = static_cast<uint8_t>(std::min(255.0, pixels[idx + 1] + g));
            pixels[idx + 2] = static_cast<uint8_t>(std::min(255.0, pixels[idx + 2] + b));
        };

        // Render depth-sorted stars
        struct DrawItem {
            double depth;
            ProjectedPoint proj;
            double size;
            double alpha;
            std::string region;
        };

        std::vector<DrawItem> queue;
        queue.reserve(stars_.size());

        for (const auto& s : stars_) {
            const double r_norm = std::hypot(s.pos.x, s.pos.z) / cfg_.radius;
            const double local_angle = galactic_phase_ * (1.35 - r_norm * 0.72);
            const ProjectedPoint proj = project(s.pos, local_angle, yaw, pitch, zoom, width, height);
            queue.push_back({proj.depth, proj, std::max(1.0, s.size * proj.scale), s.alpha, s.region});
        }

        std::sort(queue.begin(), queue.end(), [](const DrawItem& a, const DrawItem& b) {
            return a.depth > b.depth;
        });

        for (const auto& item : queue) {
            double cr = 220.0, cg = 235.0, cb = 255.0;
            if (item.region == "core_bar") {
                cr = 255.0; cg = 214.0; cb = 110.0;
            } else if (item.region == "young_star") {
                cr = 90.0; cg = 215.0; cb = 255.0;
            } else if (item.region == "hii_nebula") {
                cr = 244.0; cg = 95.0; cb = 165.0;
            }

            const int rad = static_cast<int>(std::ceil(item.size));
            const int cx = static_cast<int>(std::round(item.proj.sx));
            const int cy = static_cast<int>(std::round(item.proj.sy));

            for (int dy = -rad; dy <= rad; ++dy) {
                for (int dx = -rad; dx <= rad; ++dx) {
                    const double dist = std::hypot(static_cast<double>(dx), static_cast<double>(dy));
                    if (dist <= item.size) {
                        const double falloff = 1.0 - (dist / (item.size + 0.25));
                        const double weight = item.alpha * falloff * 180.0;
                        addPixel(cx + dx, cy + dy, cr * weight / 255.0, cg * weight / 255.0, cb * weight / 255.0);
                    }
                }
            }
        }

        // Highlight Solar System marker
        const ProjectedPoint solar_proj = project(getSolarSystemPosition(), 0.0, yaw, pitch, zoom, width, height);
        const int scx = static_cast<int>(std::round(solar_proj.sx));
        const int scy = static_cast<int>(std::round(solar_proj.sy));
        for (int dy = -5; dy <= 5; ++dy) {
            for (int dx = -5; dx <= 5; ++dx) {
                if (std::hypot(static_cast<double>(dx), static_cast<double>(dy)) <= 5.0) {
                    addPixel(scx + dx, scy + dy, 255.0, 235.0, 90.0);
                }
            }
        }

        std::ofstream out(filename, std::ios::binary);
        out << "P6\n" << width << " " << height << "\n255\n";
        out.write(reinterpret_cast<const char*>(pixels.data()), static_cast<std::streamsize>(pixels.size()));
    }

    double galacticAgeGyr() const {
        return 13.61 + sim_time_ * 0.002;
    }

    double galacticPhase() const {
        return galactic_phase_;
    }

private:
    void generateStars() {
        std::uniform_real_distribution<double> uni(0.0, 1.0);
        std::normal_distribution<double> norm(0.0, 1.0);

        stars_.clear();
        stars_.reserve(static_cast<size_t>(cfg_.star_count));

        for (int i = 0; i < cfg_.star_count; ++i) {
            const double roll = uni(rng_);
            StarParticle s;

            if (roll < 0.22) {
                const double t = norm(rng_) * 0.45;
                const double w = norm(rng_) * 0.35;
                const double bar_angle = 0.52;
                const double bx = t * cfg_.bar_length;
                const double bz = w * cfg_.bar_width;
                s.pos.x = bx * std::cos(bar_angle) - bz * std::sin(bar_angle);
                s.pos.z = bx * std::sin(bar_angle) + bz * std::cos(bar_angle);
                s.pos.y = norm(rng_) * 11.0 * std::exp(-std::abs(t) * 0.8);
                s.size = 1.0 + uni(rng_) * 1.5;
                s.alpha = 0.55 + uni(rng_) * 0.42;
                s.region = "core_bar";
            } else {
                const double r_norm = std::pow(uni(rng_), 0.78);
                const double r = 24.0 + r_norm * (cfg_.radius - 24.0);
                const int arm_idx = i % cfg_.arms;
                const double spread = 0.14 + r_norm * 0.22;
                const double angle_offset = norm(rng_) * spread;
                const double theta = getSpiralAngle(r_norm, arm_idx, angle_offset);

                s.pos.x = std::cos(theta) * r;
                s.pos.z = std::sin(theta) * r;
                s.pos.y = norm(rng_) * (4.5 + r_norm * 9.5);
                s.size = 0.8 + uni(rng_) * 1.6;
                s.alpha = 0.38 + uni(rng_) * 0.58;

                if (r_norm < 0.34) {
                    s.region = "core_bar";
                } else if (std::abs(angle_offset) < 0.16 && uni(rng_) < 0.65) {
                    s.region = "young_star";
                } else if (uni(rng_) < 0.18) {
                    s.region = "hii_nebula";
                } else {
                    s.region = "halo_star";
                }
            }

            stars_.push_back(s);
        }
    }

    Config cfg_;
    mutable std::mt19937 rng_;
    double sim_time_ = 0.0;
    double galactic_phase_ = 0.0;
    std::vector<StarParticle> stars_;
};

int main() {
    MilkyWaySimulation sim;
    for (int step = 0; step < 120; ++step) {
        sim.step(0.016, 0.65);
    }

    const Vec3 solar = sim.getSolarSystemPosition();
    std::cout << std::fixed << std::setprecision(3)
              << "Milky Way C++ Simulation\n"
              << "Galactic Age: " << sim.galacticAgeGyr() << " Gyr\n"
              << "Galactic Phase: " << sim.galacticPhase() << " rad\n"
              << "Solar System Coordinates: (" << solar.x << ", " << solar.y << ", " << solar.z << ")\n";

    sim.renderPPM("milky_way_frame.ppm");
    std::cout << "Rendered milky_way_frame.ppm\n";
    return 0;
}

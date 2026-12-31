#include <cmath>
#include <cstdint>
#include <iomanip>
#include <iostream>
#include <string>
#include <vector>

namespace m31 {

struct LcgRng {
    uint32_t state;
    explicit LcgRng(uint32_t seed) : state(seed) {}

    double next01() {
        state = (1664525u * state + 1013904223u) & 0xFFFFFFFFu;
        return static_cast<double>(state) / 4294967296.0;
    }

    double gaussian(double mean = 0.0, double std_dev = 1.0) {
        const double u1 = std::max(1e-7, next01());
        const double u2 = next01();
        const double z0 = std::sqrt(-2.0 * std::log(u1)) * std::cos(2.0 * 3.14159265358979323846 * u2);
        return mean + z0 * std_dev;
    }
};

struct StarParticle {
    double r;
    double theta;
    double z;
    double angular_speed;
    std::string population;
};

struct ProjectedPoint {
    double sx;
    double sy;
    double depth_z;
    double persp;
};

struct SimConfig {
    double width = 1280.0;
    double height = 720.0;
    double sim_time = 0.0;
    double tilt_deg = 74.0;
    double diag_angle_deg = -34.0;
    double yaw_offset = 0.0;
    double pan_x = 0.0;
    double pan_y = 0.0;
    double zoom = 1.0;
};

constexpr double kPi = 3.14159265358979323846;

double spiralArmAngle(double r, int arm_index, int num_arms = 4, double tightness = 5.2) {
    const double base_angle = (static_cast<double>(arm_index) * 2.0 * kPi) / static_cast<double>(num_arms);
    return base_angle + tightness * std::pow(std::max(0.02, r), 0.72);
}

double getBaseGalaxyRadius(const SimConfig& cfg) {
    const double min_dim = std::min(cfg.width, cfg.height);
    const double max_dim = std::max(cfg.width, cfg.height);
    return std::max(min_dim * 0.46, max_dim * 0.34) * cfg.zoom;
}

ProjectedPoint projectGalaxyPoint(double gx, double gy, double gz, const SimConfig& cfg) {
    const double center_x = cfg.width * 0.5;
    const double center_y = cfg.height * 0.5;
    const double base_radius = getBaseGalaxyRadius(cfg);

    const double cos_yaw = std::cos(cfg.yaw_offset);
    const double sin_yaw = std::sin(cfg.yaw_offset);
    const double rx = gx * cos_yaw - gy * sin_yaw;
    const double ry = gx * sin_yaw + gy * cos_yaw;

    const double tilt_rad = (cfg.tilt_deg * kPi) / 180.0;
    const double cos_tilt = std::cos(tilt_rad);
    const double sin_tilt = std::sin(tilt_rad);

    const double tilted_y = ry * cos_tilt - gz * sin_tilt;
    const double depth_z = ry * sin_tilt + gz * cos_tilt;

    const double persp = 1.0 / (1.0 - depth_z * 0.16);
    const double px = rx * base_radius * persp;
    const double py = tilted_y * base_radius * persp;

    const double diag_rad = (cfg.diag_angle_deg * kPi) / 180.0;
    const double cos_diag = std::cos(diag_rad);
    const double sin_diag = std::sin(diag_rad);

    const double sx = center_x + cfg.pan_x + (px * cos_diag - py * sin_diag);
    const double sy = center_y + cfg.pan_y + (px * sin_diag + py * cos_diag);

    return {sx, sy, depth_z, persp};
}

std::vector<StarParticle> generateParticles(uint32_t seed = 3101931u) {
    LcgRng rng(seed);
    std::vector<StarParticle> particles;
    particles.reserve(6100);

    // 1. Central bulge population
    for (int i = 0; i < 1500; ++i) {
        const double r_raw = std::min(0.68, std::abs(rng.gaussian(0.0, 0.21)));
        const double theta_raw = rng.next01() * 2.0 * kPi;
        const double x = std::cos(theta_raw) * r_raw * 1.18;
        const double y = std::sin(theta_raw) * r_raw * 0.88;
        const double z = rng.gaussian(0.0, 0.085 * (1.0 - r_raw * 0.7));
        const double r = std::hypot(x, y);
        const double theta = std::atan2(y, x);
        const double angular_speed = 0.42 / (0.22 + r * 1.15);
        particles.push_back({r, theta, z, angular_speed, "bulge"});
    }

    // 2. Spiral disc population
    for (int i = 0; i < 4600; ++i) {
        const double r = 0.12 + std::pow(rng.next01(), 0.78) * 0.88;
        const int arm_index = i % 4;
        const double spread = (0.22 + r * 0.24) * rng.gaussian(0.0, 0.65);
        const double theta = spiralArmAngle(r, arm_index, 4, 5.2) + spread;
        const double z = rng.gaussian(0.0, 0.022 * (1.0 - r * 0.35));
        const double angular_speed = 0.34 / (0.24 + r * 0.95);
        particles.push_back({r, theta, z, angular_speed, "disc"});
    }

    return particles;
}

void renderAsciiSnapshot(const std::vector<StarParticle>& particles, const SimConfig& cfg, int cols = 80, int rows = 28) {
    std::vector<std::vector<int>> grid(rows, std::vector<int>(cols, 0));

    for (const auto& p : particles) {
        const double angle = p.theta + cfg.sim_time * p.angular_speed;
        const double gx = std::cos(angle) * p.r;
        const double gy = std::sin(angle) * p.r;
        const ProjectedPoint pt = projectGalaxyPoint(gx, gy, p.z, cfg);

        const int col = static_cast<int>((pt.sx / cfg.width) * cols);
        const int row = static_cast<int>((pt.sy / cfg.height) * rows);
        if (col >= 0 && col < cols && row >= 0 && row < rows) {
            grid[row][col] += (p.population == "bulge") ? 2 : 1;
        }
    }

    const char ramp[] = " .:-=+*#%@";
    std::cout << "\n--- Andromeda (M31) ASCII Projection | t = " << std::fixed << std::setprecision(2)
              << cfg.sim_time << "s | tilt = " << cfg.tilt_deg << " deg ---\n";
    for (int r = 0; r < rows; ++r) {
        for (int c = 0; c < cols; ++c) {
            const int idx = std::min(9, grid[r][c]);
            std::cout << ramp[idx];
        }
        std::cout << '\n';
    }
}

} // namespace m31

int main(int argc, char* argv[]) {
    m31::SimConfig cfg;
    if (argc > 1) {
        cfg.sim_time = std::stod(argv[1]);
    }
    if (argc > 2) {
        cfg.tilt_deg = std::stod(argv[2]);
    }

    const auto particles = m31::generateParticles(3101931u);
    std::cout << "Generated " << particles.size() << " M31 stellar particles (seed 3101931).\n";

    for (double t : {0.0, 1.5, 3.0}) {
        m31::SimConfig step_cfg = cfg;
        step_cfg.sim_time = cfg.sim_time + t;
        m31::renderAsciiSnapshot(particles, step_cfg);
    }

    return 0;
}

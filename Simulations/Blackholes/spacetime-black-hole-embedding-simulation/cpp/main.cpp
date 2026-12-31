#include <algorithm>
#include <cmath>
#include <fstream>
#include <iomanip>
#include <iostream>
#include <string>
#include <vector>

namespace spacetime_sim {

struct SimConfig {
    double mass = 1.25;           // Solar masses (M_sun)
    double launch_speed = 1.0;    // Speed multiplier
    double aim_offset = 0.35;     // Normalized impact parameter [-1.0, 1.0]
    double sheet_half_size = 14.5;
    double throat_radius = 1.65;
    double funnel_bottom_y = -14.5;
    double dt = 0.016;
    double max_age = 14.0;
};

struct HorizonInfo {
    double radius;
    double y;
};

struct TrailPoint {
    double x;
    double y;
    double z;
};

struct Particle {
    int id;
    double x;
    double y;
    double z;
    double vx;
    double vz;
    bool captured = false;
    bool active = true;
    double age = 0.0;
    std::vector<TrailPoint> trail;
};

class EmbeddingSimulation {
public:
    explicit EmbeddingSimulation(const SimConfig& cfg) : cfg_(cfg) {}

    double get_embedding_y(double r) const {
        const double safe_r = std::max(0.001, r);
        const double mass_scale = std::pow(cfg_.mass, 0.72);

        const double rim_r = cfg_.throat_radius * (0.95 + 0.12 * (cfg_.mass - 1.0));
        const double normalized_dist = std::max(0.0, (safe_r - rim_r * 0.45) / (2.4 + 0.8 * mass_scale));

        const double funnel_well = -6.2 * mass_scale / (1.0 + std::pow(normalized_dist, 1.45));

        double throat_drop = 0.0;
        if (safe_r < rim_r * 1.45) {
            const double t = 1.0 - std::min(1.0, safe_r / (rim_r * 1.45));
            throat_drop = -7.8 * std::pow(t, 1.35) * std::min(1.35, 0.75 + 0.35 * cfg_.mass);
        }

        const double outer_curve = -0.35 * mass_scale / (1.0 + (safe_r * safe_r) / 55.0);
        const double raw_y = funnel_well + throat_drop + outer_curve;
        return std::max(cfg_.funnel_bottom_y, raw_y);
    }

    double get_embedding_slope(double r) const {
        const double eps = 0.04;
        const double y_plus = get_embedding_y(r + eps);
        const double y_minus = get_embedding_y(std::max(0.02, r - eps));
        return (y_plus - y_minus) / (2.0 * eps);
    }

    HorizonInfo get_event_horizon_info() const {
        const double horizon_radius = cfg_.throat_radius * 0.82;
        const double horizon_y = get_embedding_y(horizon_radius) * 0.68;
        return {horizon_radius, horizon_y};
    }

    void reset_particles() {
        particles_.clear();
        next_id_ = 1;
        spawn_particle(0.18, 0.95);
        spawn_particle(-0.22, 1.05);
        spawn_particle(0.72, 1.15);
    }

    int spawn_particle(double aim_offset, double speed_mult) {
        const double start_x = -cfg_.sheet_half_size * 0.88;
        const double start_z = aim_offset * 6.2;
        const double base_speed = 4.6 * speed_mult;
        const double vx = base_speed;
        const double vz = -aim_offset * 1.15 * speed_mult;

        const double r = std::hypot(start_x, start_z);
        const double y = get_embedding_y(r) + 0.09;

        Particle p;
        p.id = next_id_++;
        p.x = start_x;
        p.y = y;
        p.z = start_z;
        p.vx = vx;
        p.vz = vz;
        p.trail.push_back({p.x, p.y, p.z});

        particles_.push_back(p);
        return p.id;
    }

    void step(double dt) {
        const double clamped_dt = std::min(dt, 0.04);
        const double gravity_strength = 14.5 * cfg_.mass;

        for (auto& p : particles_) {
            if (!p.active) continue;

            p.age += clamped_dt;
            const double r = std::hypot(p.x, p.z);
            const double safe_r = std::max(0.18, r);
            const double slope = get_embedding_slope(safe_r);

            const double radial_x = -p.x / safe_r;
            const double radial_z = -p.z / safe_r;
            const double tangent_x = -radial_z;
            const double tangent_z = radial_x;

            const double steepness_boost = 1.0 + std::min(3.5, std::abs(slope) * 0.45);
            const double pull_accel = (gravity_strength / (safe_r * safe_r + 1.8)) * steepness_boost;

            double swirl_accel = 0.0;
            if (r < cfg_.throat_radius * 2.2) {
                const double funnel_factor = 1.0 - std::min(1.0, r / (cfg_.throat_radius * 2.2));
                swirl_accel = (4.2 + 3.5 * cfg_.mass) * funnel_factor;
                p.captured = true;
            }

            p.vx += (radial_x * pull_accel + tangent_x * swirl_accel) * clamped_dt;
            p.vz += (radial_z * pull_accel + tangent_z * swirl_accel) * clamped_dt;

            if (r < cfg_.throat_radius * 0.9) {
                const double drag = std::pow(0.68, clamped_dt * 5.0);
                p.vx *= drag;
                p.vz *= drag;
                p.vx += tangent_x * 2.2 * clamped_dt;
                p.vz += tangent_z * 2.2 * clamped_dt;
            }

            const double speed = std::hypot(p.vx, p.vz);
            const double max_speed = 16.0;
            if (speed > max_speed) {
                p.vx = (p.vx / speed) * max_speed;
                p.vz = (p.vz / speed) * max_speed;
            }

            p.x += p.vx * clamped_dt;
            p.z += p.vz * clamped_dt;

            const double new_r = std::hypot(p.x, p.z);
            const double surface_y = get_embedding_y(new_r);
            p.y = surface_y + 0.08;
            p.trail.push_back({p.x, p.y, p.z});

            const bool out_of_bounds =
                std::abs(p.x) > cfg_.sheet_half_size * 1.15 ||
                std::abs(p.z) > cfg_.sheet_half_size * 1.15;
            const bool reached_bottom = p.y <= cfg_.funnel_bottom_y + 0.45;

            if (out_of_bounds || reached_bottom || p.age > cfg_.max_age) {
                p.active = false;
            }
        }
    }

    void run_for(double duration) {
        int steps = static_cast<int>(std::ceil(duration / cfg_.dt));
        for (int i = 0; i < steps; ++i) {
            step(cfg_.dt);
        }
    }

    bool export_trajectories_csv(const std::string& filename) const {
        std::ofstream out(filename);
        if (!out.is_open()) return false;

        out << "particle_id,step_index,x,y,z,radius\n";
        for (const auto& p : particles_) {
            for (size_t idx = 0; idx < p.trail.size(); ++idx) {
                const auto& pt = p.trail[idx];
                const double rad = std::hypot(pt.x, pt.z);
                out << p.id << "," << idx << ","
                    << std::fixed << std::setprecision(5)
                    << pt.x << "," << pt.y << "," << pt.z << "," << rad << "\n";
            }
        }
        return true;
    }

    const std::vector<Particle>& particles() const { return particles_; }
    const SimConfig& config() const { return cfg_; }

private:
    SimConfig cfg_;
    std::vector<Particle> particles_;
    int next_id_ = 1;
};

} // namespace spacetime_sim

int main() {
    spacetime_sim::SimConfig cfg;
    cfg.mass = 1.25;
    cfg.launch_speed = 1.0;
    cfg.aim_offset = 0.35;

    spacetime_sim::EmbeddingSimulation sim(cfg);
    sim.reset_particles();

    auto horizon = sim.get_event_horizon_info();
    std::cout << "Spacetime Black Hole Embedding Simulation (C++17)\n";
    std::cout << "Mass: " << cfg.mass << " M_sun\n";
    std::cout << "Event Horizon approx radius: " << horizon.radius
              << ", y: " << horizon.y << "\n\n";

    std::cout << "Radial Embedding Profile y(r):\n";
    double sample_radii[] = {0.2, 0.8, 1.5, 2.5, 4.0, 7.0, 12.0};
    for (double r : sample_radii) {
        std::cout << "  r = " << std::setw(5) << r
                  << " -> y(r) = " << std::setw(8) << std::fixed << std::setprecision(3)
                  << sim.get_embedding_y(r) << "\n";
    }

    sim.run_for(8.0);
    std::cout << "\nParticle Summary after 8.0s:\n";
    for (const auto& p : sim.particles()) {
        std::cout << "  Particle #" << p.id
                  << " | pos=(" << std::setprecision(2) << p.x << ", " << p.y << ", " << p.z << ")"
                  << " | captured=" << (p.captured ? "yes" : "no")
                  << " | active=" << (p.active ? "yes" : "no")
                  << " | trail_pts=" << p.trail.size() << "\n";
    }

    const std::string csv_path = "trajectories_cpp.csv";
    if (sim.export_trajectories_csv(csv_path)) {
        std::cout << "\nExported particle trajectories to " << csv_path << "\n";
    }

    return 0;
}

#include "io_sim.hpp"

#include <algorithm>
#include <cmath>
#include <stdexcept>

namespace io_sim {

namespace {

constexpr double PI = 3.14159265358979323846;

double deg_to_rad(double deg) {
    return deg * PI / 180.0;
}

double lerp_val(double a, double b, double t) {
    return a + (b - a) * t;
}

Vec3 normalize_vec(const Vec3& v) {
    double len_sq = v.x * v.x + v.y * v.y + v.z * v.z;
    if (len_sq <= 1e-12) {
        return {0.0, 1.0, 0.0};
    }
    double inv_len = 1.0 / std::sqrt(len_sq);
    return {v.x * inv_len, v.y * inv_len, v.z * inv_len};
}

Vec3 cross_vec(const Vec3& a, const Vec3& b) {
    return {
        a.y * b.z - a.z * b.y,
        a.z * b.x - a.x * b.z,
        a.x * b.y - a.y * b.x
    };
}

double dot_vec(const Vec3& a, const Vec3& b) {
    return a.x * b.x + a.y * b.y + a.z * b.z;
}

} // namespace

const std::vector<Volcano>& get_volcanoes() {
    static const std::vector<Volcano> volcanoes = {
        {
            "loki", "Loki Patera", "Magma lake", 13.0, -51.0, 0.24,
            "~220 km", "Sulfur and SO2", 0xff9d2e,
            "Wide volcanic pit about 202 km across with a slow magma cycle and sulfur and SO2 vents."
        },
        {
            "pele", "Pele", "Plume", -18.7, -102.5, 0.34,
            "~300 - 400 km", "Red sulfur ring", 0xff5a1f,
            "High arching plume that leaves a reddish-orange ring of sulfur around the vent."
        },
        {
            "tvashtar", "Tvashtar Paterae", "Fissure", 62.8, 28.0, 0.31,
            "~330 km", "Ash and sulfur", 0xffb732,
            "North polar calderas known for lava curtains and tall eruptive plumes."
        },
        {
            "prometheus", "Prometheus", "Plume", -1.5, -26.0, 0.17,
            "~75 - 100 km", "SO2 frost ring", 0xffc847,
            "Long-lived plume formed where moving lava heats SO2 frost."
        },
        {
            "pillan", "Pillan Patera", "Caldera", -12.3, -88.0, 0.21,
            "~140 km", "Dark ash", 0xff7024,
            "Caldera near Pele that coats bright sulfurous ground with dark fallout."
        },
        {
            "amirani", "Amirani", "Lava flow", 24.5, -115.0, 0.16,
            "~80 km", "Sulfur mist", 0xffaa2b,
            "Source of long active lava flows stretching over 300 km."
        },
        {
            "zamama", "Zamama", "Caldera", 18.4, -12.0, 0.18,
            "~110 km", "SO2 and sulfur", 0xffb838,
            "Active vent set among bright yellow plains and dark volcanic spots."
        }
    };
    return volcanoes;
}

double hash_2d(double x, double y, double seed) {
    double h = std::sin(x * 127.1 + y * 311.7 + seed * 74.7) * 43758.5453123;
    return h - std::floor(h);
}

double smooth_noise(double x, double y, double seed) {
    double ix = std::floor(x);
    double iy = std::floor(y);
    double fx = x - ix;
    double fy = y - iy;
    double ux = fx * fx * (3.0 - 2.0 * fx);
    double uy = fy * fy * (3.0 - 2.0 * fy);

    double a = hash_2d(ix, iy, seed);
    double b = hash_2d(ix + 1.0, iy, seed);
    double c = hash_2d(ix, iy + 1.0, seed);
    double d = hash_2d(ix + 1.0, iy + 1.0, seed);

    return a + (b - a) * ux + (c - a) * uy + (a - b - c + d) * ux * uy;
}

double fbm(double x, double y, int octaves, double seed) {
    double value = 0.0;
    double amp = 0.5;
    double freq = 1.0;
    for (int i = 0; i < octaves; ++i) {
        value += amp * smooth_noise(x * freq, y * freq, seed + static_cast<double>(i) * 31.0);
        freq *= 2.02;
        amp *= 0.5;
    }
    return value;
}

Vec3 lat_lon_to_vec3(double lat_deg, double lon_deg, double radius) {
    double lat = deg_to_rad(lat_deg);
    double lon = deg_to_rad(lon_deg);
    double x = -radius * std::cos(lat) * std::cos(lon);
    double y = radius * std::sin(lat);
    double z = radius * std::cos(lat) * std::sin(lon);
    return {x, y, z};
}

IoSimulation::IoSimulation(int particles_per_volcano)
    : particles_per_volcano_(std::max(1, particles_per_volcano)) {
    init_particles();
    update_plumes(0.0);
}

void IoSimulation::init_particles() {
    const auto& volcanoes = get_volcanoes();
    particles_.clear();
    particles_.reserve(volcanoes.size() * static_cast<size_t>(particles_per_volcano_));

    for (size_t v_idx = 0; v_idx < volcanoes.size(); ++v_idx) {
        const Volcano& v = volcanoes[v_idx];
        Vec3 surface_pos = lat_lon_to_vec3(v.lat_deg, v.lon_deg, IO_UNIT_RADIUS * 1.003);
        Vec3 normal = normalize_vec(surface_pos);

        Vec3 ref_vec = (std::abs(normal.y) < 0.9) ? Vec3{0.0, 1.0, 0.0} : Vec3{1.0, 0.0, 0.0};
        Vec3 tangent1 = normalize_vec(cross_vec(ref_vec, normal));
        Vec3 tangent2 = normalize_vec(cross_vec(normal, tangent1));

        for (int p = 0; p < particles_per_volcano_; ++p) {
            double pd = static_cast<double>(p);
            double vd = static_cast<double>(v_idx);

            double phase = hash_2d(pd, vd * 13.0 + 1.7, 777.0);
            double azimuth = hash_2d(pd, vd * 17.0 + 2.9, 777.0) * 2.0 * PI;
            double spread_angle = 0.08 + hash_2d(pd, vd * 19.0 + 4.1, 777.0) * 0.34;
            double speed_scale = 0.72 + hash_2d(pd, vd * 23.0 + 6.3, 777.0) * 0.45;

            double dir_x = std::cos(azimuth) * std::sin(spread_angle);
            double dir_z = std::sin(azimuth) * std::sin(spread_angle);
            double dir_y = std::cos(spread_angle);

            Vec3 radial_dir = normalize_vec({
                tangent1.x * dir_x + tangent2.x * dir_z + normal.x * dir_y,
                tangent1.y * dir_x + tangent2.y * dir_z + normal.y * dir_y,
                tangent1.z * dir_x + tangent2.z * dir_z + normal.z * dir_y
            });

            double cycle_speed = (0.28 + hash_2d(pd, vd * 29.0 + 8.5, 777.0) * 0.24) * speed_scale;
            double arc_reach = (0.14 + hash_2d(pd, vd * 31.0 + 9.7, 777.0) * 0.16) * (v.plume_height / 0.22);

            PlumeParticle pt;
            pt.volcano_index = static_cast<int>(v_idx);
            pt.particle_index = p;
            pt.phase = phase;
            pt.cycle_speed = cycle_speed;
            pt.arc_reach = arc_reach;
            pt.radial_dir = radial_dir;
            pt.position = surface_pos;
            particles_.push_back(pt);
        }
    }
}

void IoSimulation::focus_on_volcano(const std::string& volcano_id) {
    const auto& volcanoes = get_volcanoes();
    for (const auto& v : volcanoes) {
        if (v.id == volcano_id) {
            state_.selected_volcano_id = v.id;
            Vec3 surface_dir = normalize_vec(lat_lon_to_vec3(v.lat_deg, v.lon_deg, 1.0));
            state_.target_rot_y = std::atan2(-surface_dir.x, surface_dir.z);
            double clamped_y = std::max(-0.95, std::min(0.95, surface_dir.y));
            state_.target_rot_x = std::asin(clamped_y);
            state_.target_camera_distance = std::min(state_.target_camera_distance, 2.75);
            return;
        }
    }
}

void IoSimulation::trigger_burst() {
    state_.surge_boost = 1.0;
}

void IoSimulation::toggle_pause() {
    if (!state_.paused) {
        state_.saved_speed = (state_.sim_speed > 0.0) ? state_.sim_speed : 1.0;
        state_.paused = true;
    } else {
        double restore = (state_.saved_speed > 0.0) ? state_.saved_speed : 1.0;
        state_.sim_speed = restore;
        state_.paused = false;
    }
}

void IoSimulation::reset_view() {
    state_.target_rot_x = 0.14;
    state_.target_rot_y = 0.55;
    state_.target_camera_distance = 3.35;
}

void IoSimulation::update_plumes(double dt) {
    const auto& volcanoes = get_volcanoes();
    double effective_intensity = std::min(3.0, state_.plume_intensity + state_.surge_boost * 1.15);
    double height_multiplier = std::min(1.85, 0.65 + effective_intensity * 0.55 + state_.surge_boost * 0.45);

    for (auto& pt : particles_) {
        const Volcano& v = volcanoes[static_cast<size_t>(pt.volcano_index)];
        Vec3 surface_pos = lat_lon_to_vec3(v.lat_deg, v.lon_deg, IO_UNIT_RADIUS * 1.003);
        Vec3 normal = normalize_vec(surface_pos);

        pt.phase += dt * pt.cycle_speed * (0.65 + 0.45 * effective_intensity);
        while (pt.phase >= 1.0) {
            pt.phase -= 1.0;
        }
        while (pt.phase < 0.0) {
            pt.phase += 1.0;
        }

        double t = pt.phase;
        double altitude = 4.0 * t * (1.0 - t) * v.plume_height * height_multiplier;
        double lateral_spread = std::pow(t, 1.15) * pt.arc_reach * height_multiplier;

        double n_dot_r = dot_vec(pt.radial_dir, normal);
        Vec3 lateral_vec{
            pt.radial_dir.x - normal.x * n_dot_r,
            pt.radial_dir.y - normal.y * n_dot_r,
            pt.radial_dir.z - normal.z * n_dot_r
        };
        double lat_len_sq = dot_vec(lateral_vec, lateral_vec);
        if (lat_len_sq > 1e-10) {
            double inv_lat = 1.0 / std::sqrt(lat_len_sq);
            lateral_vec.x *= inv_lat;
            lateral_vec.y *= inv_lat;
            lateral_vec.z *= inv_lat;
        }

        Vec3 pos{
            surface_pos.x + lateral_vec.x * lateral_spread + normal.x * altitude,
            surface_pos.y + lateral_vec.y * lateral_spread + normal.y * altitude,
            surface_pos.z + lateral_vec.z * lateral_spread + normal.z * altitude
        };

        double radius_len = std::sqrt(dot_vec(pos, pos));
        double min_r = IO_UNIT_RADIUS * 1.002;
        if (radius_len < min_r && radius_len > 1e-12) {
            double scale = min_r / radius_len;
            pos.x *= scale;
            pos.y *= scale;
            pos.z *= scale;
        }

        pt.position = pos;
    }
}

void IoSimulation::step(double raw_dt) {
    double clamped_dt = std::max(0.0, std::min(0.05, raw_dt));
    double active_speed = state_.paused ? 0.0 : state_.sim_speed;
    double dt = clamped_dt * active_speed;

    state_.elapsed_sim_time += dt;

    if (state_.surge_boost > 0.0) {
        state_.surge_boost = std::max(0.0, state_.surge_boost - clamped_dt * 0.35);
    }

    if (state_.auto_rotate && !state_.paused && dt > 0.0) {
        state_.target_rot_y += dt * 0.14;
    }

    double rot_lerp = std::min(1.0, clamped_dt * 8.5);
    state_.current_rot_x = lerp_val(state_.current_rot_x, state_.target_rot_x, rot_lerp);
    state_.current_rot_y = lerp_val(state_.current_rot_y, state_.target_rot_y, rot_lerp);

    double cam_lerp = std::min(1.0, clamped_dt * 9.0);
    state_.camera_distance = lerp_val(state_.camera_distance, state_.target_camera_distance, cam_lerp);

    update_plumes(dt);
}

} // namespace io_sim

#pragma once

#include <array>
#include <cmath>
#include <string>
#include <vector>

namespace uranus {

struct Vec3 {
    double x = 0.0;
    double y = 0.0;
    double z = 0.0;

    Vec3 operator+(const Vec3& o) const { return {x + o.x, y + o.y, z + o.z}; }
    Vec3 operator-(const Vec3& o) const { return {x - o.x, y - o.y, z - o.z}; }
    Vec3 operator*(double s) const { return {x * s, y * s, z * s}; }

    double length() const { return std::sqrt(x * x + y * y + z * z); }

    Vec3 normalized() const {
        double len = length();
        if (len <= 1e-12) return {0.0, 0.0, 0.0};
        return {x / len, y / len, z / len};
    }
};

struct Moon {
    std::string name;
    double distance;
    double radius;
    double speed;
    double phase;
    double angle;
    Vec3 position;
};

struct RingBand {
    double inner;
    double outer;
    double opacity;
    std::string hex_color;
};

struct SimulationState {
    std::string mode = "solo"; // "solo" | "system"
    bool is_playing = true;
    double rotation_speed = 1.0;
    double axial_tilt_deg = 97.77;
    double hood_intensity = 1.0;
    double band_contrast = 1.0;
    double grain_intensity = 1.0;
    double spot_intensity = 1.0;
    bool labels_enabled = true;
    bool show_rings = false;
    bool show_moons = false;
    bool show_pole = false;
    bool show_stars = true;

    double sim_time = 0.0;
    double spin_angle_rad = 0.0;
    std::vector<Moon> moons;
    std::vector<RingBand> rings;
};

inline double deg_to_rad(double deg) {
    constexpr double kPi = 3.14159265358979323846;
    return deg * kPi / 180.0;
}

inline Vec3 rotate_z(const Vec3& v, double angle_rad) {
    double c = std::cos(angle_rad);
    double s = std::sin(angle_rad);
    return {v.x * c - v.y * s, v.x * s + v.y * c, v.z};
}

inline Vec3 rotate_y(const Vec3& v, double angle_rad) {
    double c = std::cos(angle_rad);
    double s = std::sin(angle_rad);
    return {v.x * c + v.z * s, v.y, -v.x * s + v.z * c};
}

inline SimulationState create_default_simulation() {
    SimulationState state;
    state.moons = {
        {"Miranda", 5.1,  0.055, 1.45, 0.4, 0.4, {}},
        {"Ariel",   6.4,  0.082, 1.05, 2.1, 2.1, {}},
        {"Umbriel", 7.8,  0.080, 0.78, 4.0, 4.0, {}},
        {"Titania", 9.8,  0.105, 0.52, 1.2, 1.2, {}},
        {"Oberon",  11.8, 0.100, 0.38, 5.1, 5.1, {}}
    };
    state.rings = {
        {3.26, 3.28, 0.16, "#7dd3fc"},
        {3.30, 3.32, 0.18, "#7dd3fc"},
        {3.33, 3.35, 0.18, "#7dd3fc"},
        {3.49, 3.52, 0.28, "#bae6fd"},
        {3.57, 3.60, 0.28, "#bae6fd"},
        {3.69, 3.71, 0.22, "#93c5fd"},
        {3.72, 3.74, 0.25, "#bae6fd"},
        {3.78, 3.80, 0.26, "#bae6fd"},
        {3.91, 3.925, 0.14, "#67e8f9"},
        {3.98, 4.07, 0.56, "#e0f2fe"}
    };

    for (auto& m : state.moons) {
        m.position = {
            std::cos(m.angle) * m.distance,
            0.0,
            std::sin(m.angle) * m.distance
        };
    }
    return state;
}

inline void set_view_mode(SimulationState& state, const std::string& mode) {
    state.mode = mode;
    if (mode == "solo") {
        state.show_rings = false;
        state.show_moons = false;
        state.show_pole = false;
        state.show_stars = true;
        state.axial_tilt_deg = 0.0;
    } else {
        state.mode = "system";
        state.show_rings = true;
        state.show_moons = true;
        state.show_pole = true;
        state.show_stars = true;
    }
}

inline void step_simulation(SimulationState& state, double dt) {
    if (dt < 0.0) dt = 0.0;
    if (dt > 0.1) dt = 0.1;

    if (state.is_playing) {
        state.sim_time += dt * state.rotation_speed;
        state.spin_angle_rad -= dt * 0.22 * state.rotation_speed;

        for (auto& m : state.moons) {
            m.angle -= dt * m.speed * 0.35 * state.rotation_speed;
            m.position = {
                std::cos(m.angle) * m.distance,
                0.0,
                std::sin(m.angle) * m.distance
            };
        }
    }
}

inline Vec3 sample_atmosphere_color(const SimulationState& state, const Vec3& local_dir) {
    Vec3 n_pos = local_dir.normalized();
    double lat = n_pos.y;
    double lon = std::atan2(n_pos.x, n_pos.z);

    double zonal_wave = std::sin(lon * 3.0 + state.sim_time * 0.25) * 0.012 +
                       std::sin(lon * 7.0 - state.sim_time * 0.15) * 0.006;
    double eff_lat = lat + zonal_wave;

    Vec3 deep_cobalt{0.015, 0.36, 0.72};
    Vec3 mid_azure{0.055, 0.54, 0.86};
    Vec3 bright_cyan{0.14, 0.76, 0.90};
    Vec3 polar_mint{0.76, 0.97, 0.94};

    auto smoothstep = [](double e0, double e1, double x) {
        double t = (x - e0) / (e1 - e0);
        if (t < 0.0) t = 0.0;
        if (t > 1.0) t = 1.0;
        return t * t * (3.0 - 2.0 * t);
    };

    double hemi = smoothstep(-0.85, 0.78, eff_lat);
    Vec3 color = deep_cobalt * (1.0 - hemi) + mid_azure * hemi;
    double cyan_mix = smoothstep(0.15, 0.85, eff_lat);
    color = color * (1.0 - cyan_mix) + bright_cyan * cyan_mix;

    double band_dist = eff_lat + 0.045;
    double main_band = std::exp(-std::pow(band_dist / 0.042, 2.0));
    double hood_core = smoothstep(0.32, 0.66, eff_lat) * (1.0 - smoothstep(0.84, 0.985, eff_lat));
    double hood_strength = hood_core * state.hood_intensity;
    if (hood_strength > 1.25) hood_strength = 1.25;

    color = color * (1.0 - main_band * 0.35 * state.band_contrast) +
            Vec3{0.24, 0.80, 0.92} * (main_band * 0.35 * state.band_contrast);
    color = color * (1.0 - hood_strength * 0.88) + polar_mint * (hood_strength * 0.88);

    return color;
}

} // namespace uranus

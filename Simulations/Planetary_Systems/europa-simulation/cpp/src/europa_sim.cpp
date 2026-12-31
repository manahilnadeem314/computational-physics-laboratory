#include "europa_sim.hpp"

#include <algorithm>
#include <cmath>

namespace europa {

double clamp01(double value) {
    return std::max(0.0, std::min(1.0, value));
}

Telemetry compute_telemetry(double tidal_intensity) {
    const double intensity = clamp01(tidal_intensity);
    const int pct = static_cast<int>(std::lround(intensity * 100.0));

    Telemetry out;
    out.tidal_intensity = intensity;
    out.tidal_percent = pct;

    if (pct < 30) {
        out.status_label = "Gentle";
    } else if (pct <= 70) {
        out.status_label = "Normal";
    } else {
        out.status_label = "Strong";
    }

    out.ice_shell_km = std::round((25.0 - intensity * 10.0) * 10.0) / 10.0;
    out.ocean_depth_km = static_cast<int>(std::lround(75.0 + intensity * 65.0));
    out.surface_temp_k = static_cast<int>(std::lround(92.0 + intensity * 22.0));
    out.surface_temp_c = out.surface_temp_k - 273;
    out.heat_flux_mw_m2 = static_cast<int>(std::lround(18.0 + intensity * 82.0));
    out.orbit_length_days = std::round(kOrbitalPeriodDays * 100.0) / 100.0;
    return out;
}

Vec3 uv_to_unit_sphere(double u, double v) {
    const double phi = u * 2.0 * kPi;
    const double theta = v * kPi;
    const double sin_theta = std::sin(theta);
    return Vec3{
        -std::cos(phi) * sin_theta,
        std::cos(theta),
        std::sin(phi) * sin_theta
    };
}

const std::vector<Landmark>& default_landmarks() {
    static const std::vector<Landmark> kLandmarks = {
        {"ray-crater", "IMPACT & EJECTA", "Bright Radial Ray Crater", 0.62, 0.68,
         "Young impact structure surrounded by bright water-ice ejecta rays."},
        {"chaos-terrain", "CHAOS TERRAIN", "Conamara-Style Chaos Band", 0.56, 0.36,
         "Jumbled ice blocks in a reddish-brown matrix warmed by tidal flexing."},
        {"lineae-ridges", "LINEAE & RIDGES", "Intersecting Lineae & Double Ridges", 0.72, 0.44,
         "Linear fractures and twin ridges formed as Europa's ice shell flexes."},
        {"polar-ice", "ICY CRUST", "High-Latitude Cryosphere", 0.45, 0.16,
         "Colder, brighter polar ice crust above a global saltwater ocean."},
        {"subsurface-ocean", "SUBSURFACE OCEAN", "Global Liquid Ocean & Hydrothermal Zone", 0.38, 0.58,
         "Subsurface ocean (~60-150 km deep) beneath Europa's ice shell."}
    };
    return kLandmarks;
}

Simulation::Simulation(double tidal_intensity, double rotation_speed, bool playing)
    : tidal_intensity_(clamp01(tidal_intensity)),
      rotation_speed_(std::max(0.0, rotation_speed)),
      playing_(playing) {}

void Simulation::step(double dt_seconds) {
    const double dt = std::max(0.0, dt_seconds);
    if (!playing_) {
        return;
    }
    const double effective_speed = std::max(0.2, rotation_speed_);
    elapsed_seconds_ += dt * effective_speed;
    const double two_pi = 2.0 * kPi;
    rotation_rad_ = std::fmod(rotation_rad_ + dt * 0.14 * rotation_speed_, two_pi);
    if (rotation_rad_ < 0.0) {
        rotation_rad_ += two_pi;
    }
}

void Simulation::set_tidal_intensity(double intensity) {
    tidal_intensity_ = clamp01(intensity);
}

double Simulation::tidal_intensity() const {
    return tidal_intensity_;
}

void Simulation::set_rotation_speed(double speed) {
    rotation_speed_ = std::max(0.0, speed);
}

double Simulation::rotation_speed() const {
    return rotation_speed_;
}

void Simulation::set_playing(bool playing) {
    playing_ = playing;
}

bool Simulation::playing() const {
    return playing_;
}

double Simulation::rotation_rad() const {
    return rotation_rad_;
}

double Simulation::elapsed_seconds() const {
    return elapsed_seconds_;
}

Telemetry Simulation::telemetry() const {
    return compute_telemetry(tidal_intensity_);
}

}  // namespace europa

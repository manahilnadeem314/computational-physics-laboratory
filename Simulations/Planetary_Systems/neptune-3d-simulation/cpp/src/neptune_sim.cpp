#include "neptune_sim.hpp"

#include <algorithm>
#include <cmath>
#include <iomanip>
#include <sstream>

namespace neptune {

namespace {
constexpr double kPi = 3.14159265358979323846;

double deg_to_rad(double deg) {
    return deg * (kPi / 180.0);
}

double wrap_two_pi(double angle) {
    const double two_pi = 2.0 * kPi;
    double wrapped = std::fmod(angle, two_pi);
    if (wrapped < 0.0) {
        wrapped += two_pi;
    }
    return wrapped;
}
} // namespace

NeptuneSimulation::NeptuneSimulation(const SimulationState& initial_state)
    : state_(initial_state) {
    set_speed(state_.speed);
    set_tilt_deg(state_.tilt_deg);
    set_view(state_.active_view);
    step(0.0);
}

void NeptuneSimulation::step(double dt_seconds) {
    const double clamped_dt = std::clamp(dt_seconds, 0.0, 0.05);

    state_.spin_angle_rad = wrap_two_pi(
        state_.spin_angle_rad + clamped_dt * 0.35 * state_.speed
    );

    // Triton moves in a retrograde orbit relative to Neptune's rotation
    state_.triton_angle_rad = wrap_two_pi(
        state_.triton_angle_rad - clamped_dt * 0.25 * (0.2 + state_.speed * 0.8)
    );

    const double inc_rad = deg_to_rad(state_.triton_inclination_deg);
    const double flat_x = std::cos(state_.triton_angle_rad) * state_.triton_orbit_radius;
    const double flat_z = std::sin(state_.triton_angle_rad) * state_.triton_orbit_radius;

    // Rotate around X axis by triton_inclination_deg matching the Three.js setup
    state_.triton_pos.x = flat_x;
    state_.triton_pos.y = -flat_z * std::sin(inc_rad);
    state_.triton_pos.z = flat_z * std::cos(inc_rad);
}

void NeptuneSimulation::set_speed(double speed) {
    if (std::isnan(speed)) {
        state_.speed = 1.0;
        return;
    }
    state_.speed = std::clamp(speed, 0.0, 5.0);
}

void NeptuneSimulation::set_tilt_deg(double tilt_deg) {
    if (std::isnan(tilt_deg)) {
        state_.tilt_deg = TRUE_TILT_DEG;
        return;
    }
    state_.tilt_deg = std::clamp(tilt_deg, 0.0, 45.0);
}

void NeptuneSimulation::set_show_rings_and_triton(bool enabled) {
    state_.show_rings_and_triton = enabled;
}

void NeptuneSimulation::set_view(const std::string& view_name) {
    if (view_name == "bands" || view_name == "Southern Bands") {
        state_.active_view = "bands";
    } else {
        state_.active_view = "full";
    }
}

const SimulationState& NeptuneSimulation::state() const noexcept {
    return state_;
}

std::string NeptuneSimulation::to_json() const {
    std::ostringstream oss;
    oss << std::fixed << std::setprecision(4);
    oss << "{\n"
        << "  \"planet\": \"Neptune\",\n"
        << "  \"classification\": \"Ice Giant\",\n"
        << "  \"mean_radius_km\": " << MEAN_RADIUS_KM << ",\n"
        << "  \"orbital_distance_au\": " << ORBITAL_DISTANCE_AU << ",\n"
        << "  \"sidereal_day_hours\": " << SIDEREAL_DAY_HOURS << ",\n"
        << "  \"orbital_period_years\": " << ORBITAL_PERIOD_YEARS << ",\n"
        << "  \"cloud_top_temp_k\": " << CLOUD_TOP_TEMP_K << ",\n"
        << "  \"cloud_top_temp_c\": " << CLOUD_TOP_TEMP_C << ",\n"
        << "  \"active_view\": \"" << state_.active_view << "\",\n"
        << "  \"speed\": " << state_.speed << ",\n"
        << "  \"tilt_deg\": " << state_.tilt_deg << ",\n"
        << "  \"show_rings_and_triton\": " << (state_.show_rings_and_triton ? "true" : "false") << ",\n"
        << "  \"spin_angle_rad\": " << state_.spin_angle_rad << ",\n"
        << "  \"triton_angle_rad\": " << state_.triton_angle_rad << ",\n"
        << "  \"triton_pos\": {"
        << "\"x\": " << state_.triton_pos.x << ", "
        << "\"y\": " << state_.triton_pos.y << ", "
        << "\"z\": " << state_.triton_pos.z << "}"
        << "\n}";
    return oss.str();
}

} // namespace neptune

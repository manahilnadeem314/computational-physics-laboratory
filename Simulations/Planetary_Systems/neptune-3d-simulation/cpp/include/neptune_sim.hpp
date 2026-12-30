#ifndef NEPTUNE_SIM_HPP
#define NEPTUNE_SIM_HPP

#include <string>
#include <vector>

namespace neptune {

constexpr double TRUE_TILT_DEG = 28.32;
constexpr double MEAN_RADIUS_KM = 24622.0;
constexpr double ORBITAL_DISTANCE_AU = 30.07;
constexpr double SIDEREAL_DAY_HOURS = 16.0 + (6.0 / 60.0);
constexpr double ORBITAL_PERIOD_YEARS = 164.8;
constexpr double CLOUD_TOP_TEMP_K = 72.0;
constexpr double CLOUD_TOP_TEMP_C = -201.0;

struct Vec3 {
    double x{0.0};
    double y{0.0};
    double z{0.0};
};

struct SimulationState {
    double speed{1.0};
    double tilt_deg{TRUE_TILT_DEG};
    bool show_rings_and_triton{true};
    std::string active_view{"full"};
    double spin_angle_rad{0.0};
    double triton_angle_rad{0.0};
    Vec3 triton_pos{2.65, 0.0, 0.0};
    std::vector<double> ring_radii{1.55, 1.82, 2.15};
    double triton_orbit_radius{2.65};
    double triton_inclination_deg{23.0};
};

class NeptuneSimulation {
public:
    explicit NeptuneSimulation(const SimulationState& initial_state = SimulationState{});

    void step(double dt_seconds);
    void set_speed(double speed);
    void set_tilt_deg(double tilt_deg);
    void set_show_rings_and_triton(bool enabled);
    void set_view(const std::string& view_name);

    const SimulationState& state() const noexcept;
    std::string to_json() const;

private:
    SimulationState state_;
};

} // namespace neptune

#endif // NEPTUNE_SIM_HPP

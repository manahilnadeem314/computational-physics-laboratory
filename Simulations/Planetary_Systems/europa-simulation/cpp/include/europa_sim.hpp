#pragma once

#include <string>
#include <vector>

namespace europa {

constexpr double kEuropaRadiusKm = 1560.8;
constexpr double kOrbitalPeriodDays = 3.551181;
constexpr double kPi = 3.14159265358979323846;

struct Vec3 {
    double x = 0.0;
    double y = 0.0;
    double z = 0.0;
};

struct Landmark {
    std::string id;
    std::string tag;
    std::string title;
    double u = 0.0;
    double v = 0.0;
    std::string description;
};

struct Telemetry {
    double tidal_intensity = 0.5;
    int tidal_percent = 50;
    std::string status_label = "Normal";
    double ice_shell_km = 20.0;
    int ocean_depth_km = 108;
    int surface_temp_k = 103;
    int surface_temp_c = -170;
    int heat_flux_mw_m2 = 59;
    double orbit_length_days = 3.55;
};

double clamp01(double value);
Telemetry compute_telemetry(double tidal_intensity);
Vec3 uv_to_unit_sphere(double u, double v);
const std::vector<Landmark>& default_landmarks();

class Simulation {
public:
    explicit Simulation(double tidal_intensity = 0.5,
                        double rotation_speed = 1.0,
                        bool playing = true);

    void step(double dt_seconds);

    void set_tidal_intensity(double intensity);
    double tidal_intensity() const;

    void set_rotation_speed(double speed);
    double rotation_speed() const;

    void set_playing(bool playing);
    bool playing() const;

    double rotation_rad() const;
    double elapsed_seconds() const;
    Telemetry telemetry() const;

private:
    double tidal_intensity_ = 0.5;
    double rotation_speed_ = 1.0;
    bool playing_ = true;
    double rotation_rad_ = 0.0;
    double elapsed_seconds_ = 0.0;
};

}  // namespace europa

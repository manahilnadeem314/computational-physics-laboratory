#ifndef IO_SIM_HPP
#define IO_SIM_HPP

#include <string>
#include <vector>

namespace io_sim {

constexpr double IO_RADIUS_KM = 1821.6;
constexpr double IO_ORBIT_PERIOD_DAYS = 1.77;
constexpr double IO_UNIT_RADIUS = 1.0;

struct Vec3 {
    double x = 0.0;
    double y = 0.0;
    double z = 0.0;
};

struct Volcano {
    std::string id;
    std::string name;
    std::string type;
    double lat_deg = 0.0;
    double lon_deg = 0.0;
    double plume_height = 0.2;
    std::string plume_height_km;
    std::string fallout;
    unsigned int color_hex = 0xff9d2e;
    std::string description;
};

struct PlumeParticle {
    int volcano_index = 0;
    int particle_index = 0;
    double phase = 0.0;
    double cycle_speed = 0.3;
    double arc_reach = 0.15;
    Vec3 radial_dir;
    Vec3 position;
};

struct SimState {
    double sim_speed = 1.0;
    double saved_speed = 1.0;
    bool paused = false;
    double plume_intensity = 1.0;
    double surge_boost = 0.0;
    bool auto_rotate = true;
    bool show_markers = true;
    std::string selected_volcano_id = "loki";
    double target_rot_x = 0.14;
    double target_rot_y = 0.55;
    double current_rot_x = 0.14;
    double current_rot_y = 0.55;
    double camera_distance = 3.35;
    double target_camera_distance = 3.35;
    double elapsed_sim_time = 0.0;
};

const std::vector<Volcano>& get_volcanoes();
double hash_2d(double x, double y, double seed = 1337.0);
double smooth_noise(double x, double y, double seed = 1337.0);
double fbm(double x, double y, int octaves = 5, double seed = 1337.0);
Vec3 lat_lon_to_vec3(double lat_deg, double lon_deg, double radius = IO_UNIT_RADIUS);

class IoSimulation {
public:
    explicit IoSimulation(int particles_per_volcano = 130);

    SimState& state() { return state_; }
    const SimState& state() const { return state_; }
    const std::vector<PlumeParticle>& particles() const { return particles_; }

    void focus_on_volcano(const std::string& volcano_id);
    void trigger_burst();
    void toggle_pause();
    void reset_view();
    void step(double raw_dt);

private:
    int particles_per_volcano_;
    SimState state_;
    std::vector<PlumeParticle> particles_;

    void init_particles();
    void update_plumes(double dt);
};

} // namespace io_sim

#endif // IO_SIM_HPP

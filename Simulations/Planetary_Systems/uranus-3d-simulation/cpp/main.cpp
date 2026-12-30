#include "uranus_sim.hpp"

#include <iomanip>
#include <iostream>

int main() {
    uranus::SimulationState sim = uranus::create_default_simulation();

    std::cout << "=== Uranus 3D Simulation (C++17 Core) ===\n";
    std::cout << "Initial Axial Tilt: " << sim.axial_tilt_deg << " deg\n";
    std::cout << "Ring Bands: " << sim.rings.size() << " | Moons: " << sim.moons.size() << "\n\n";

    // Step simulation forward for 2.0 seconds in 0.5s increments
    for (int step = 1; step <= 4; ++step) {
        uranus::step_simulation(sim, 0.5);
        uranus::Vec3 north_pole_world = uranus::rotate_z(uranus::Vec3{0.0, 3.4, 0.0}, uranus::deg_to_rad(sim.axial_tilt_deg));
        uranus::Vec3 sample_rgb = uranus::sample_atmosphere_color(sim, {0.0, 0.65, 0.76});

        std::cout << std::fixed << std::setprecision(3);
        std::cout << "t=" << sim.sim_time << "s | spin=" << sim.spin_angle_rad
                  << " rad | north_pole=(" << north_pole_world.x << ", "
                  << north_pole_world.y << ", " << north_pole_world.z << ")"
                  << " | polar_rgb=(" << sample_rgb.x << ", " << sample_rgb.y << ", " << sample_rgb.z << ")\n";
    }

    std::cout << "\nSwitching to Full System View...\n";
    uranus::set_view_mode(sim, "system");
    uranus::step_simulation(sim, 0.5);
    for (const auto& moon : sim.moons) {
        std::cout << "  Moon " << std::setw(8) << std::left << moon.name
                  << " -> (" << moon.position.x << ", " << moon.position.y << ", " << moon.position.z << ")\n";
    }

    return 0;
}

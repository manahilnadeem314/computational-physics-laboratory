#include "io_sim.hpp"

#include <iomanip>
#include <iostream>

int main() {
    io_sim::IoSimulation sim(130);
    const auto& volcanoes = io_sim::get_volcanoes();

    std::cout << "=== Io Volcanic Plume Simulation (C++17) ===\n";
    std::cout << "Radius: " << io_sim::IO_RADIUS_KM << " km | Orbit: "
              << io_sim::IO_ORBIT_PERIOD_DAYS << " d | Volcanoes: " << volcanoes.size() << "\n\n";

    sim.focus_on_volcano("pele");
    sim.trigger_burst();

    constexpr double dt = 0.05;
    for (int step_idx = 1; step_idx <= 10; ++step_idx) {
        sim.step(dt);
        if (step_idx == 2 || step_idx == 6 || step_idx == 10) {
            const auto& st = sim.state();
            const auto& pts = sim.particles();
            std::cout << std::fixed << std::setprecision(2)
                      << "Step " << step_idx
                      << " | sim_t=" << st.elapsed_sim_time << "s"
                      << " | surge=" << st.surge_boost
                      << " | rotY=" << st.current_rot_y
                      << " | sample_pele_pt=("
                      << pts[130].position.x << ", "
                      << pts[130].position.y << ", "
                      << pts[130].position.z << ")\n";
        }
    }

    return 0;
}

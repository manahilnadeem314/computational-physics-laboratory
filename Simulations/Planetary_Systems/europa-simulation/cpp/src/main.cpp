#include "europa_sim.hpp"

#include <cassert>
#include <cmath>
#include <cstdlib>
#include <iomanip>
#include <iostream>
#include <string>

namespace {

void run_tests() {
    using namespace europa;

    const Telemetry t0 = compute_telemetry(0.0);
    assert(std::fabs(t0.ice_shell_km - 25.0) < 1e-9);
    assert(t0.ocean_depth_km == 75);
    assert(t0.heat_flux_mw_m2 == 18);

    const Telemetry t1 = compute_telemetry(1.0);
    assert(std::fabs(t1.ice_shell_km - 15.0) < 1e-9);
    assert(t1.ocean_depth_km == 140);
    assert(t1.heat_flux_mw_m2 == 100);

    Simulation sim(0.5, 1.0, true);
    for (int i = 0; i < 10; ++i) {
        sim.step(0.1);
    }
    assert(std::fabs(sim.elapsed_seconds() - 1.0) < 1e-9);
    assert(sim.rotation_rad() > 0.0);

    const Vec3 pt = uv_to_unit_sphere(0.62, 0.68);
    const double norm = std::sqrt(pt.x * pt.x + pt.y * pt.y + pt.z * pt.z);
    assert(std::fabs(norm - 1.0) < 1e-9);

    std::cout << "All C++ simulation checks passed.\n";
}

}  // namespace

int main(int argc, char** argv) {
    double tidal = 0.5;
    double speed = 1.0;
    int steps = 5;
    double dt = 0.25;
    bool run_test_mode = false;

    for (int i = 1; i < argc; ++i) {
        const std::string arg = argv[i];
        if (arg == "--test") {
            run_test_mode = true;
        } else if (arg == "--tidal" && i + 1 < argc) {
            tidal = std::atof(argv[++i]);
        } else if (arg == "--speed" && i + 1 < argc) {
            speed = std::atof(argv[++i]);
        } else if (arg == "--steps" && i + 1 < argc) {
            steps = std::atoi(argv[++i]);
        } else if (arg == "--dt" && i + 1 < argc) {
            dt = std::atof(argv[++i]);
        }
    }

    if (run_test_mode) {
        run_tests();
        return 0;
    }

    europa::Simulation sim(tidal, speed, true);
    for (int s = 0; s < steps; ++s) {
        sim.step(dt);
    }

    const europa::Telemetry tel = sim.telemetry();
    const double rot_deg = sim.rotation_rad() * (180.0 / europa::kPi);

    std::cout << std::fixed << std::setprecision(2);
    std::cout << "Europa Simulation Snapshot (t = " << sim.elapsed_seconds()
              << "s, rot = " << rot_deg << " deg)\n";
    std::cout << "  Tidal Flexing : " << tel.tidal_percent << "% (" << tel.status_label << ")\n";
    std::cout << "  Ice Shell     : " << tel.ice_shell_km << " km\n";
    std::cout << "  Ocean Depth   : " << tel.ocean_depth_km << " km\n";
    std::cout << "  Surface Temp  : " << tel.surface_temp_k << " K (" << tel.surface_temp_c << " C)\n";
    std::cout << "  Heat Flux     : " << tel.heat_flux_mw_m2 << " mW/m^2\n";
    std::cout << "  Orbit Length  : " << tel.orbit_length_days << " days\n";
    std::cout << "  Landmarks     : " << europa::default_landmarks().size() << " defined\n";
    return 0;
}

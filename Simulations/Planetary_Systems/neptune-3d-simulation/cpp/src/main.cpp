#include "neptune_sim.hpp"

#include <cstdlib>
#include <iostream>
#include <string>

int main(int argc, char* argv[]) {
    neptune::NeptuneSimulation sim;
    int steps = 10;
    double dt = 0.05;

    for (int i = 1; i < argc; ++i) {
        std::string arg = argv[i];
        if (arg == "--steps" && i + 1 < argc) {
            steps = std::max(1, std::atoi(argv[++i]));
        } else if (arg == "--dt" && i + 1 < argc) {
            dt = std::atof(argv[++i]);
        } else if (arg == "--speed" && i + 1 < argc) {
            sim.set_speed(std::atof(argv[++i]));
        } else if (arg == "--tilt" && i + 1 < argc) {
            sim.set_tilt_deg(std::atof(argv[++i]));
        } else if (arg == "--view" && i + 1 < argc) {
            sim.set_view(argv[++i]);
        } else if (arg == "--no-triton") {
            sim.set_show_rings_and_triton(false);
        }
    }

    for (int i = 0; i < steps; ++i) {
        sim.step(dt);
    }

    std::cout << sim.to_json() << "\n";
    return 0;
}

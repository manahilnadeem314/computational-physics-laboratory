#include <algorithm>
#include <cmath>
#include <cstdlib>
#include <fstream>
#include <iomanip>
#include <iostream>
#include <string>

double time_rate(double r, const std::string& mode) {
    r = std::max(1.001, r);
    const double g = std::max(0.0, 1.0 - 1.0 / r);
    if (mode == "hover") return std::sqrt(g);
    return std::max(0.015, g);
}

int main(int argc, char* argv[]) {
    double duration = 30.0, dt = 0.02, radius = 2.0, speed = 1.0;
    std::string mode = "hover", output = "time_dilation_output.csv";
    for (int i = 1; i < argc; ++i) {
        const std::string key = argv[i];
        if (i + 1 >= argc) { std::cerr << "Missing value for " << key << '\n'; return 1; }
        const std::string value = argv[++i];
        if (key == "--duration") duration = std::stod(value);
        else if (key == "--dt") dt = std::stod(value);
        else if (key == "--radius") radius = std::stod(value);
        else if (key == "--speed") speed = std::stod(value);
        else if (key == "--mode") mode = value;
        else if (key == "--output") output = value;
        else { std::cerr << "Unknown option: " << key << '\n'; return 1; }
    }
    if (duration <= 0 || dt <= 0 || speed <= 0 || radius <= 1.02 ||
        (mode != "hover" && mode != "infall")) {
        std::cerr << "Invalid parameters. Use positive duration/dt/speed, radius > 1.02, "
                     "and mode hover or infall.\n";
        return 1;
    }

    std::ofstream file(output);
    if (!file) { std::cerr << "Cannot open output file.\n"; return 1; }
    file << "elapsed_wall_s,coordinate_time_s,proper_time_s,radius_over_rs,"
            "d_tau_over_d_t,clock_lag_s\n";
    double elapsed = 0.0, t = 0.0, tau = 0.0, r = radius;
    std::size_t samples = 0;
    while (elapsed <= duration + 1e-12) {
        file << std::fixed << std::setprecision(8)
             << elapsed << ',' << t << ',' << tau << ',' << r << ','
             << time_rate(r, mode) << ',' << std::max(0.0, t - tau) << '\n';
        ++samples;
        const double step = std::min(dt, duration - elapsed);
        if (step <= 0.0) break;
        const double coordinate_step = step * speed;
        t += coordinate_step;
        tau += coordinate_step * time_rate(r, mode);
        if (mode == "infall") {
            const double slowdown = std::max(0.06, 1.0 - 1.0 / std::max(1.005, r));
            r = std::max(1.02, r - coordinate_step * 0.55 * std::sqrt(slowdown));
        }
        elapsed += step;
    }
    std::cout << "Wrote " << samples << " samples to " << output << '\n'
              << "Final coordinate time: " << t << " s\n"
              << "Final probe proper time: " << tau << " s\n"
              << "Final radius: " << r << " r_s\n";
    return 0;
}

#include <algorithm>
#include <cmath>
#include <iomanip>
#include <iostream>
#include <string>

struct StageInfo {
    int index;
    std::string name;
    std::string summary;
};

struct Telemetry {
    double progress;
    StageInfo stage;
    double core_mass_solar;
    std::string radius_label;
    double escape_velocity_c;
    bool has_tidal;
    double tidal_star_distance;
    double tidal_stretch_factor;
};

static const StageInfo STAGES[4] = {
    {
        1,
        "1. Massive Supergiant",
        "A star much heavier than our Sun runs out of fuel. Without outward heat pressure, gravity starts pulling the core inward."
    },
    {
        2,
        "2. Supernova Collapse",
        "Outer layers blast outward in a supernova while the dense core collapses inward fast."
    },
    {
        3,
        "3. Event Horizon & Disk",
        "Once crushed past its Schwarzschild radius, a black hole forms with a dark shadow, glowing light ring, and spinning gas disk."
    },
    {
        4,
        "4. Tidal Disruption",
        "Strong gravity stretches a passing star into a thin stream of gas and pulls it across the event horizon."
    }
};

Telemetry compute_telemetry(double raw_progress) {
    double p = std::max(0.0, std::min(1.0, raw_progress));
    Telemetry out{};
    out.progress = p;
    out.has_tidal = false;
    out.tidal_star_distance = 0.0;
    out.tidal_stretch_factor = 0.0;

    if (p < 0.26) {
        double t = p / 0.26;
        out.stage = STAGES[0];
        out.core_mass_solar = 28.0;
        int r_solar = static_cast<int>(std::round(680.0 - t * 140.0));
        out.radius_label = std::to_string(r_solar) + " R_sun";
        out.escape_velocity_c = 0.002 + t * 0.004;
    } else if (p < 0.48) {
        double t = (p - 0.26) / 0.22;
        out.stage = STAGES[1];
        out.core_mass_solar = std::round((28.0 - t * 16.5) * 10.0) / 10.0;
        out.radius_label = (t < 0.5) ? "Core Imploding" : "42 km";
        out.escape_velocity_c = std::round((0.18 + t * 0.75) * 100.0) / 100.0;
    } else if (p < 0.74) {
        out.stage = STAGES[2];
        out.core_mass_solar = 11.5;
        out.radius_label = "33.9 km (Rs)";
        out.escape_velocity_c = 1.000;
    } else {
        double t = (p - 0.74) / 0.26;
        out.stage = STAGES[3];
        out.core_mass_solar = std::round((11.5 + t * 0.85) * 100.0) / 100.0;
        double rs_km = 33.9 + t * 2.5;
        char buf[64];
        std::snprintf(buf, sizeof(buf), "%.1f km (Rs)", rs_km);
        out.radius_label = buf;
        out.escape_velocity_c = 1.000;
        out.has_tidal = true;
        out.tidal_star_distance = std::round(std::max(0.6, 5.6 * (1.0 - t * 0.88)) * 100.0) / 100.0;
        out.tidal_stretch_factor = std::round((1.0 + t * 1.45) * 100.0) / 100.0;
    }

    return out;
}

void print_step(const Telemetry& tel) {
    int pct = static_cast<int>(std::round(tel.progress * 100.0));
    const int bar_len = 24;
    int filled = static_cast<int>(std::round((pct / 100.0) * bar_len));

    std::string bar(filled, '#');
    bar.append(std::max(0, bar_len - filled), '-');

    std::cout << "[" << bar << "] " << std::setw(3) << pct << "% | "
              << tel.stage.name << " | "
              << "Mass: " << std::fixed << std::setprecision(2) << tel.core_mass_solar << " M_sun | "
              << "Radius: " << tel.radius_label << " | "
              << "Escape: " << std::setprecision(3) << tel.escape_velocity_c << " c";

    if (tel.has_tidal) {
        std::cout << " | Star r=" << std::setprecision(2) << tel.tidal_star_distance
                  << " stretch=" << tel.tidal_stretch_factor << "x";
    }
    std::cout << "\n";
}

int main(int argc, char* argv[]) {
    int steps = 25;
    if (argc > 1) {
        int parsed = std::atoi(argv[1]);
        if (parsed > 0) {
            steps = parsed;
        }
    }

    std::cout << "Black Hole Formation Simulation (C++17)\n";
    std::cout << "------------------------------------------------------------------------------\n";

    for (int i = 0; i <= steps; ++i) {
        double p = static_cast<double>(i) / static_cast<double>(std::max(1, steps));
        Telemetry tel = compute_telemetry(p);
        print_step(tel);
    }

    std::cout << "------------------------------------------------------------------------------\n";
    std::cout << STAGES[3].summary << "\n";
    return 0;
}

#include <algorithm>
#include <cmath>
#include <iomanip>
#include <iostream>
#include <string>

struct RGB {
    int r = 255;
    int g = 255;
    int b = 255;
};

struct StellarState {
    double mass = 1.0;        // Solar masses (0.1 to 40.0 M_sun)
    double progress = 1.35;   // 0.0 .. 3.99 across 4 lifecycle stages
    double sim_time = 0.0;
};

struct StellarTelemetry {
    int stage_index = 1;
    double stage_fraction = 0.35;
    std::string stage_name;
    std::string remnant_type;
    double temperature_k = 5770.0;
    double radius_solar = 1.0;
    double luminosity_solar = 1.0;
    double visual_radius_3d = 1.05;
    RGB color;
};

class StellarLifecycleSimulation {
public:
    static std::string getRemnantType(double mass) {
        if (mass < 8.0) return "White Dwarf";
        if (mass < 20.0) return "Neutron Star";
        return "Black Hole";
    }

    static std::string getStageName(int stage_index) {
        switch (stage_index) {
            case 0: return "Protostar & Accretion";
            case 1: return "Main Sequence";
            case 2: return "Red Giant / Supergiant";
            default: return "Stellar Remnant";
        }
    }

    static RGB kelvinToRgb(double kelvin) {
        const double temp = std::max(18.0, std::min(400.0, std::max(1800.0, std::min(40000.0, kelvin)) / 100.0));
        double r = 255.0;
        double g = 255.0;
        double b = 255.0;

        if (temp <= 66.0) {
            r = 255.0;
            g = 99.4708025861 * std::log(temp) - 161.1195681661;
            b = temp <= 19.0 ? 0.0 : (138.5177312231 * std::log(temp - 10.0) - 305.0447927307);
        } else {
            r = 329.698727446 * std::pow(temp - 60.0, -0.1332047592);
            g = 288.1221695283 * std::pow(temp - 60.0, -0.0755148492);
            b = 255.0;
        }

        return {
            static_cast<int>(std::max(0.0, std::min(255.0, std::round(r)))),
            static_cast<int>(std::max(0.0, std::min(255.0, std::round(g)))),
            static_cast<int>(std::max(0.0, std::min(255.0, std::round(b))))
        };
    }

    static StellarTelemetry evaluate(const StellarState& state) {
        const double m = std::max(0.1, std::min(40.0, state.mass));
        const double p = std::max(0.0, std::min(3.999, state.progress));
        const int stage_idx = std::min(3, static_cast<int>(std::floor(p)));
        const double stage_frac = p - static_cast<double>(stage_idx);

        const double log_norm = (std::log10(m) - std::log10(0.1)) / (std::log10(40.0) - std::log10(0.1));
        const double ms_temp = 3100.0 + std::pow(log_norm, 1.15) * 31000.0;
        const double ms_radius_solar = std::pow(m, 0.74);
        const double ms_lum_solar = std::pow(m, 3.2);
        const std::string remnant = getRemnantType(m);

        double temp = ms_temp;
        double radius_solar = ms_radius_solar;
        double lum_solar = ms_lum_solar;
        double visual_radius_3d = 1.05 + std::pow(log_norm, 0.75) * 0.95;

        if (stage_idx == 0) {
            temp = 2050.0 + (ms_temp * 0.72 - 2050.0) * stage_frac;
            radius_solar = ms_radius_solar * (1.85 - 0.55 * stage_frac);
            lum_solar = ms_lum_solar * (0.45 + 0.55 * stage_frac);
            visual_radius_3d = (1.1 + log_norm * 0.7) * (1.35 - 0.25 * stage_frac);
        } else if (stage_idx == 1) {
            radius_solar = ms_radius_solar * (1.0 + 0.08 * stage_frac);
            lum_solar = ms_lum_solar * (1.0 + 0.18 * stage_frac);
        } else if (stage_idx == 2) {
            const double giant_temp = m < 3.0 ? (3150.0 + log_norm * 550.0) : (3450.0 + log_norm * 1650.0);
            const double swell = std::sin(stage_frac * std::acos(-1.0) * 0.5);
            temp = ms_temp + (giant_temp - ms_temp) * std::min(1.0, stage_frac * 1.45);
            radius_solar = ms_radius_solar * (1.0 + swell * (14.0 + log_norm * 65.0));
            lum_solar = ms_lum_solar * (1.0 + swell * (18.0 + log_norm * 140.0));
            visual_radius_3d = (1.15 + log_norm * 0.85) * (1.45 + swell * 1.15);
        } else {
            if (remnant == "White Dwarf") {
                temp = 26000.0 * (1.0 - stage_frac * 0.45) + 5500.0;
                radius_solar = 0.012;
                lum_solar = std::max(0.001, ms_lum_solar * 0.004 * (1.0 - stage_frac * 0.5));
                visual_radius_3d = 0.56;
            } else if (remnant == "Neutron Star") {
                temp = 40000.0;
                radius_solar = 0.00002;
                lum_solar = ms_lum_solar * 0.08;
                visual_radius_3d = 0.44;
            } else {
                temp = 0.0;
                radius_solar = std::max(0.01, m * 0.0043);
                lum_solar = ms_lum_solar * 0.25;
                visual_radius_3d = 0.72 + log_norm * 0.45;
            }
        }

        return {
            stage_idx,
            stage_frac,
            getStageName(stage_idx),
            remnant,
            temp,
            radius_solar,
            lum_solar,
            visual_radius_3d,
            kelvinToRgb(temp > 0.0 ? temp : 14000.0)
        };
    }
};

int main() {
    const double masses[] = {0.4, 1.0, 12.0, 32.0};
    const double progresses[] = {0.38, 1.35, 2.42, 3.45};

    std::cout << "Stellar Lifecycle Explorer (C++17 Simulation)\n";
    for (double m : masses) {
        for (double p : progresses) {
            StellarState s{m, p, 0.0};
            StellarTelemetry t = StellarLifecycleSimulation::evaluate(s);
            std::cout << std::fixed << std::setprecision(2)
                      << "Mass=" << m << " M_sun | Stage=" << t.stage_name
                      << " (" << t.remnant_type << ") | Temp=" << std::setprecision(0) << t.temperature_k
                      << " K | Radius=" << std::setprecision(3) << t.radius_solar << " R_sun\n";
        }
    }
    return 0;
}

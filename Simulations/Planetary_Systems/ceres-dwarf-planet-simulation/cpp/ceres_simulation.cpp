#include <algorithm>
#include <cmath>
#include <cstdint>
#include <fstream>
#include <iomanip>
#include <iostream>
#include <string>
#include <vector>

namespace ceres {

constexpr double kPi = 3.14159265358979323846;

class Mulberry32 {
public:
    explicit Mulberry32(uint32_t seed) : state_(seed) {}

    double next() {
        state_ = (state_ + 0x6D2B79F5u) & 0xFFFFFFFFu;
        uint64_t t = static_cast<uint64_t>(state_ ^ (state_ >> 15)) * (1u | state_);
        t = (t & 0xFFFFFFFFu);
        uint64_t u = static_cast<uint64_t>(t ^ (t >> 7)) * (61u | t);
        t = (t + (u & 0xFFFFFFFFu)) & 0xFFFFFFFFu;
        uint32_t out = static_cast<uint32_t>((t ^ (t >> 14)) & 0xFFFFFFFFu);
        return static_cast<double>(out) / 4294967296.0;
    }

private:
    uint32_t state_;
};

struct SimulationState {
    double sun_azimuth_deg = 128.0;
    double sun_elevation_deg = 14.0;
    double rotation_speed = 0.35;
    double salt_intensity = 1.0;
    double relief_scale = 1.15;
    bool orbital_mode = false;
    std::string active_preset = "reference";
    double ceres_spin_y = -0.65;
};

SimulationState applyPreset(const std::string& preset) {
    SimulationState s;
    if (preset == "reference") {
        s.sun_azimuth_deg = 128.0;
        s.sun_elevation_deg = 14.0;
        s.rotation_speed = 0.35;
        s.salt_intensity = 1.0;
        s.relief_scale = 1.15;
        s.orbital_mode = false;
        s.ceres_spin_y = -0.65;
        s.active_preset = "reference";
    } else if (preset == "occator") {
        s.sun_azimuth_deg = 42.0;
        s.sun_elevation_deg = 22.0;
        s.rotation_speed = 0.12;
        s.salt_intensity = 1.35;
        s.relief_scale = 1.30;
        s.orbital_mode = false;
        s.ceres_spin_y = 0.0;
        s.active_preset = "occator";
    } else if (preset == "slow") {
        s.sun_azimuth_deg = 128.0;
        s.sun_elevation_deg = 14.0;
        s.rotation_speed = 0.05;
        s.salt_intensity = 1.0;
        s.relief_scale = 1.15;
        s.orbital_mode = false;
        s.ceres_spin_y = -0.65;
        s.active_preset = "slow";
    } else if (preset == "orbital") {
        s.sun_azimuth_deg = 105.0;
        s.sun_elevation_deg = 18.0;
        s.rotation_speed = 0.55;
        s.salt_intensity = 1.0;
        s.relief_scale = 1.15;
        s.orbital_mode = true;
        s.ceres_spin_y = -0.65;
        s.active_preset = "orbital";
    }
    return s;
}

inline double angularDist(double lon1, double lat1, double lon2, double lat2) {
    double d_lat = lat2 - lat1;
    double d_lon = lon2 - lon1;
    double a = std::sin(d_lat * 0.5) * std::sin(d_lat * 0.5) +
               std::cos(lat1) * std::cos(lat2) * std::sin(d_lon * 0.5) * std::sin(d_lon * 0.5);
    return 2.0 * std::atan2(std::sqrt(std::min(1.0, a)), std::sqrt(std::max(0.0, 1.0 - a)));
}

struct CeresMaps {
    int width;
    int height;
    std::vector<double> height_map;
    std::vector<double> salt_map;
};

void stampCrater(
    std::vector<double>& height_map,
    int width,
    int height,
    double center_lon,
    double center_lat,
    double radius_rad,
    double depth_strength,
    double rim_strength,
    bool has_central_peak
) {
    double lat_min = std::max(-kPi * 0.5, center_lat - radius_rad * 1.45);
    double lat_max = std::min(kPi * 0.5, center_lat + radius_rad * 1.45);
    int y_start = std::max(0, static_cast<int>(std::floor(((lat_min / kPi) + 0.5) * (height - 1))));
    int y_end = std::min(height - 1, static_cast<int>(std::ceil(((lat_max / kPi) + 0.5) * (height - 1))));

    double span_lon = std::min(kPi, radius_rad * 1.6 / std::max(0.22, std::cos(center_lat)));
    bool full_lon_scan = span_lon >= kPi * 0.95;

    for (int y = y_start; y <= y_end; ++y) {
        double v = static_cast<double>(y) / std::max(1, height - 1);
        double lat = (v - 0.5) * kPi;

        for (int x = 0; x < width; ++x) {
            double u = static_cast<double>(x) / width;
            double lon = u * kPi * 2.0;

            if (!full_lon_scan) {
                double diff = std::abs(lon - center_lon);
                if (diff > kPi) diff = kPi * 2.0 - diff;
                if (diff > span_lon) continue;
            }

            double dist = angularDist(lon, lat, center_lon, center_lat);
            double r_norm = dist / radius_rad;
            if (r_norm > 1.42) continue;

            int idx = y * width + x;
            double delta = 0.0;
            if (r_norm < 0.85) {
                double bowl_t = r_norm / 0.85;
                delta = -depth_strength * (1.0 - bowl_t * bowl_t);
                if (has_central_peak && r_norm < 0.22) {
                    double peak_t = 1.0 - r_norm / 0.22;
                    delta += depth_strength * 0.34 * peak_t * peak_t;
                }
            } else if (r_norm <= 1.38) {
                double rim_phase = (r_norm - 0.85) / (1.38 - 0.85);
                double rim_profile = std::sin(rim_phase * kPi);
                delta = rim_strength * std::pow(rim_profile, 1.35);
            }

            height_map[idx] = std::max(0.0, std::min(1.0, height_map[idx] + delta));
        }
    }
}

CeresMaps generateCeresMaps(int width, int height) {
    CeresMaps maps{width, height, std::vector<double>(width * height, 0.0), std::vector<double>(width * height, 0.0)};
    Mulberry32 rng(4701801u);

    double phase1 = rng.next() * kPi * 2.0;
    double phase2 = rng.next() * kPi * 2.0;
    double phase3 = rng.next() * kPi * 2.0;

    for (int y = 0; y < height; ++y) {
        double v = static_cast<double>(y) / std::max(1, height - 1);
        double lat = (v - 0.5) * kPi;
        double cos_lat = std::cos(lat);
        double sin_lat = std::sin(lat);

        for (int x = 0; x < width; ++x) {
            double u = static_cast<double>(x) / width;
            double lon = u * kPi * 2.0;

            double dx = cos_lat * std::cos(lon);
            double dy = sin_lat;
            double dz = cos_lat * std::sin(lon);

            double h1 = std::sin(dx * 3.1 + phase1) * std::cos(dy * 2.7 - phase2);
            double h2 = std::cos(dz * 6.4 + phase3) * std::sin(dx * 5.8 + dy * 4.2);
            double h3 = std::sin(dx * 13.5 - dz * 12.1) * std::cos(dy * 14.0);
            double fine = (rng.next() - 0.5) * 0.08;

            double h = 0.5 + h1 * 0.14 + h2 * 0.08 + h3 * 0.04 + fine;
            maps.height_map[y * width + x] = std::max(0.0, std::min(1.0, h));
        }
    }

    struct CraterSpec {
        double lon, lat, r, d, rim;
        bool peak;
    };
    std::vector<CraterSpec> large_craters = {
        {0.25, -0.22, 0.42, 0.16, 0.09, false},
        {2.15, 0.38, 0.36, 0.15, 0.08, true},
        {4.10, -0.15, 0.45, 0.17, 0.09, false},
        {5.35, 0.44, 0.31, 0.14, 0.08, true},
        {1.25, 0.62, 0.28, 0.13, 0.07, false},
        {3.30, -0.58, 0.34, 0.15, 0.08, true},
    };
    for (const auto& c : large_craters) {
        stampCrater(maps.height_map, width, height, c.lon, c.lat, c.r, c.d, c.rim, c.peak);
    }

    for (int i = 0; i < 42; ++i) {
        stampCrater(
            maps.height_map, width, height,
            rng.next() * kPi * 2.0,
            (rng.next() - 0.5) * kPi * 0.88,
            0.07 + rng.next() * 0.13,
            0.09 + rng.next() * 0.10,
            0.05 + rng.next() * 0.06,
            rng.next() > 0.72
        );
    }

    for (int i = 0; i < 165; ++i) {
        stampCrater(
            maps.height_map, width, height,
            rng.next() * kPi * 2.0,
            (rng.next() - 0.5) * kPi * 0.94,
            0.018 + rng.next() * 0.052,
            0.06 + rng.next() * 0.09,
            0.04 + rng.next() * 0.05,
            false
        );
    }

    for (int s = 0; s < 10; ++s) {
        double start_lon = rng.next() * kPi * 2.0;
        double start_lat = (rng.next() - 0.5) * kPi * 0.7;
        double angle = rng.next() * kPi * 2.0;
        double length = 0.35 + rng.next() * 0.45;
        int steps = 45;
        for (int step = 0; step < steps; ++step) {
            double t = static_cast<double>(step) / steps;
            double p_lon = start_lon + std::cos(angle) * length * t;
            double p_lat = std::max(-1.35, std::min(1.35, start_lat + std::sin(angle) * length * t));
            stampCrater(maps.height_map, width, height, p_lon, p_lat, 0.025, -0.025, 0.032, false);
        }
    }

    double occator_lon = 0.42;
    double occator_lat = 0.12;
    double occator_radius = 0.155;
    stampCrater(maps.height_map, width, height, occator_lon, occator_lat, occator_radius, 0.24, 0.11, false);

    struct SaltPatch {
        double lon, lat, r, strength;
    };
    std::vector<SaltPatch> salt_patches = {
        {occator_lon, occator_lat, 0.036, 1.0},
        {occator_lon + 0.045, occator_lat + 0.028, 0.017, 0.78},
        {occator_lon - 0.042, occator_lat - 0.024, 0.015, 0.72},
        {occator_lon + 0.022, occator_lat - 0.046, 0.014, 0.68},
        {occator_lon - 0.028, occator_lat + 0.042, 0.013, 0.65},
        {2.48, -0.18, 0.022, 0.72},
        {4.55, 0.24, 0.019, 0.62},
    };

    for (int y = 0; y < height; ++y) {
        double v = static_cast<double>(y) / std::max(1, height - 1);
        double lat = (v - 0.5) * kPi;
        for (int x = 0; x < width; ++x) {
            double u = static_cast<double>(x) / width;
            double lon = u * kPi * 2.0;
            double s_val = 0.0;
            for (const auto& p : salt_patches) {
                double d = angularDist(lon, lat, p.lon, p.lat);
                if (d < p.r * 1.45) {
                    double falloff = std::max(0.0, 1.0 - d / (p.r * 1.45));
                    double core_boost = (d < p.r * 0.45) ? 1.0 : std::pow(falloff, 1.8);
                    s_val = std::max(s_val, p.strength * core_boost);
                }
            }
            maps.salt_map[y * width + x] = std::min(1.0, s_val);
        }
    }

    return maps;
}

void printAsciiDisk(const SimulationState& state, const CeresMaps& maps, int cols = 80, int rows = 36) {
    double az = state.sun_azimuth_deg * kPi / 180.0;
    double el = state.sun_elevation_deg * kPi / 180.0;
    double cos_el = std::cos(el);
    double sun_x = cos_el * std::cos(az);
    double sun_y = std::sin(el);
    double sun_z = cos_el * std::sin(az);

    const std::string ramp = " .:-=+*#%@";

    for (int r = 0; r < rows; ++r) {
        double ny = (1.0 - (static_cast<double>(r) / std::max(1, rows - 1)) * 2.0) * 1.05;
        std::string line;
        line.reserve(cols);

        for (int c = 0; c < cols; ++c) {
            double nx = ((static_cast<double>(c) / std::max(1, cols - 1)) * 2.0 - 1.0) *
                        1.05 * (static_cast<double>(cols) / std::max(1, rows)) * 0.52;
            double r2 = nx * nx + ny * ny;
            if (r2 > 1.0) {
                line.push_back(' ');
                continue;
            }

            double nz = std::sqrt(std::max(0.0, 1.0 - r2));
            double angle = -state.ceres_spin_y;
            double bx = nx * std::cos(angle) + nz * std::sin(angle);
            double by = ny;
            double bz = -nx * std::sin(angle) + nz * std::cos(angle);

            double lat = std::asin(std::max(-1.0, std::min(1.0, by)));
            double lon = std::fmod(std::atan2(bz, bx) + 2.0 * kPi, 2.0 * kPi);

            double u = lon / (2.0 * kPi);
            double v = (lat / kPi) + 0.5;
            int mx = std::min(maps.width - 1, std::max(0, static_cast<int>(u * maps.width)));
            int my = std::min(maps.height - 1, std::max(0, static_cast<int>(v * maps.height)));

            double h_val = maps.height_map[my * maps.width + mx];
            double s_val = maps.salt_map[my * maps.width + mx] * state.salt_intensity;

            double relief_offset = (h_val - 0.5) * 0.35 * state.relief_scale;
            double n_len = std::sqrt(nx * nx + ny * ny + nz * nz);
            if (n_len < 1e-6) n_len = 1.0;
            double n0 = nx / n_len + relief_offset * 0.4;
            double n1 = ny / n_len + relief_offset * 0.4;
            double n2 = nz / n_len;
            double n_mag = std::sqrt(n0 * n0 + n1 * n1 + n2 * n2);
            if (n_mag < 1e-6) n_mag = 1.0;
            n0 /= n_mag;
            n1 /= n_mag;
            n2 /= n_mag;

            double ndotl = std::max(0.0, n0 * sun_x + n1 * sun_y + n2 * sun_z);
            double illum = 0.08 + ndotl * (0.75 + (h_val - 0.5) * 0.25 * state.relief_scale);

            if (s_val > 0.25 && ndotl > 0.05) {
                line.push_back(s_val > 0.65 ? '@' : '*');
            } else {
                int idx = static_cast<int>(illum * (ramp.size() - 1));
                idx = std::min<int>(static_cast<int>(ramp.size()) - 1, std::max(0, idx));
                line.push_back(ramp[idx]);
            }
        }
        std::cout << line << '\n';
    }
}

bool writePpm(const std::string& path, const CeresMaps& maps, double salt_intensity) {
    std::ofstream out(path);
    if (!out) return false;
    out << "P3\n" << maps.width << " " << maps.height << "\n255\n";
    for (int i = 0; i < maps.width * maps.height; ++i) {
        double h = maps.height_map[i];
        double salt = maps.salt_map[i] * salt_intensity;

        double base_tone = 68.0 + h * 92.0;
        double r = base_tone * 1.04 + 6.0;
        double g = base_tone * 1.00 + 3.0;
        double b = base_tone * 0.96;

        double mineral_tint = std::max(0.0, (0.55 - h) * 28.0);
        r += mineral_tint * 0.85;
        g += mineral_tint * 0.45;
        b -= mineral_tint * 0.25;

        if (salt > 0.01) {
            double s = std::min(1.0, salt * 1.25);
            r = r * (1.0 - s) + 238.0 * s;
            g = g * (1.0 - s) + 236.0 * s;
            b = b * (1.0 - s) + 228.0 * s;
        }

        auto clamp_u8 = [](double val) -> int {
            return std::max(0, std::min(255, static_cast<int>(val)));
        };
        out << clamp_u8(r) << " " << clamp_u8(g) << " " << clamp_u8(b) << "\n";
    }
    return true;
}

} // namespace ceres

int main(int argc, char* argv[]) {
    std::string preset = "reference";
    std::string ppm_out;

    for (int i = 1; i < argc; ++i) {
        std::string arg = argv[i];
        if (arg == "--preset" && i + 1 < argc) {
            preset = argv[++i];
        } else if (arg == "--export-ppm" && i + 1 < argc) {
            ppm_out = argv[++i];
        }
    }

    ceres::SimulationState state = ceres::applyPreset(preset);
    ceres::CeresMaps maps = ceres::generateCeresMaps(256, 128);

    std::cout << "=== Ceres Dwarf Planet Simulation (Preset: " << state.active_preset << ") ===\n";
    std::cout << std::fixed << std::setprecision(1)
              << "Sun Azimuth: " << state.sun_azimuth_deg << " deg | "
              << "Sun Elevation: " << std::showpos << state.sun_elevation_deg << std::noshowpos << " deg | "
              << std::setprecision(2)
              << "Salt Intensity: " << state.salt_intensity << " | "
              << "Relief Scale: " << state.relief_scale << "\n";

    ceres::printAsciiDisk(state, maps);

    if (!ppm_out.empty()) {
        if (ceres::writePpm(ppm_out, maps, state.salt_intensity)) {
            std::cout << "Wrote PPM texture to " << ppm_out << "\n";
        } else {
            std::cerr << "Failed to write PPM file: " << ppm_out << "\n";
            return 1;
        }
    }

    return 0;
}

#include <algorithm>
#include <array>
#include <cmath>
#include <iomanip>
#include <iostream>
#include <sstream>
#include <string>
#include <vector>

namespace titan {

constexpr double kPi = 3.14159265358979323846;

struct Vec3 {
    double x{0.0};
    double y{0.0};
    double z{0.0};

    Vec3 operator+(const Vec3& o) const { return {x + o.x, y + o.y, z + o.z}; }
    Vec3 operator-(const Vec3& o) const { return {x - o.x, y - o.y, z - o.z}; }
    Vec3 operator*(double s) const { return {x * s, y * s, z * s}; }

    double dot(const Vec3& o) const { return x * o.x + y * o.y + z * o.z; }

    double length() const { return std::sqrt(dot(*this)); }

    Vec3 normalized() const {
        double len = length();
        if (len <= 1e-12) return {0.0, 0.0, 0.0};
        return {x / len, y / len, z / len};
    }
};

struct Landmark {
    std::string id;
    std::string name;
    std::string type;
    double lat;
    double lon;
    std::string coords_text;
    std::string composition;
    std::string elevation;
    std::string description;
};

struct SimulationState {
    std::string view_mode = "ir"; // "ir" or "haze"
    double haze_intensity = 1.0;
    double sun_angle_deg = 18.0;
    double rotation_speed = 0.10;
    double planet_rotation_y = 0.45;
    bool show_markers = true;
};

const std::vector<Landmark>& getLandmarks() {
    static const std::vector<Landmark> kLandmarks = {
        {
            "shangri-la", "Shangri-La", "Dark Dune Sea", -10.0, 165.0,
            "10°S, 165°W", "Organic Hydrocarbon Sand", "-0.3 km",
            "An immense, dark equatorial region filled with linear dunes of dark organic "tholin" particles that have settled out of Titan's upper atmosphere and been sculpted by equatorial winds."
        },
        {
            "xanadu", "Xanadu Regio", "Bright Highland", -15.0, 100.0,
            "15°S, 100°W", "Water-Ice Bedrock", "+1.2 km",
            "A continent-sized, rugged bright highland terrain roughly the size of Australia. Radar reveals river-like dendritic channels carved by liquid methane rain."
        },
        {
            "huygens", "Huygens Landing Site", "Probe Touchdown", -10.2, 192.4,
            "10.2°S, 192.4°W", "Methane-Dampened Ice Pebbles", "-0.1 km",
            "On January 14, 2005, ESA's Huygens probe touched down near the edge of bright Adiri and dark Shangri-La—the most distant landing ever accomplished in the Solar System."
        },
        {
            "kraken", "Kraken Mare", "Liquid Methane Sea", 68.0, 310.0,
            "68°N, 310°W", "Liquid Methane & Ethane", "-0.8 km",
            "Titan's largest known body of liquid hydrocarbons, covering ~400,000 km² near the north pole—larger than the Caspian Sea on Earth."
        },
        {
            "adiri", "Adiri", "Albedo Highland", -10.0, 210.0,
            "10°S, 210°W", "Fractured Water Ice", "+0.8 km",
            "A prominent bright, jagged highland island rising above the dark organic sand seas of Shangri-La, exhibiting sharp tectonic and fluvial shorelines."
        },
        {
            "belet", "Belet Sand Sea", "Equatorial Dunes", -5.0, 255.0,
            "5°S, 255°W", "Dark Tholin Dunes", "-0.2 km",
            "A vast dark equatorial belt composed of east-west longitudinal dunes hundreds of kilometers long and up to 100 meters high."
        }
    };
    return kLandmarks;
}

double degToRad(double deg) {
    return deg * kPi / 180.0;
}

double clampVal(double v, double lo, double hi) {
    return std::max(lo, std::min(hi, v));
}

double smoothstep(double edge0, double edge1, double x) {
    double t = clampVal((x - edge0) / (edge1 - edge0), 0.0, 1.0);
    return t * t * (3.0 - 2.0 * t);
}

Vec3 computeSunVector(double angle_deg) {
    double rad = degToRad(angle_deg);
    Vec3 v{std::sin(rad) * 1.1, 0.32, std::cos(rad)};
    return v.normalized();
}

Vec3 latLonToLocalVector(double lat_deg, double lon_deg, double radius = 1.005) {
    double phi = degToRad(90.0 - lat_deg);
    double theta = degToRad(-lon_deg + 90.0);
    double x = -radius * std::sin(phi) * std::cos(theta);
    double y = radius * std::cos(phi);
    double z = radius * std::sin(phi) * std::sin(theta);
    return {x, y, z};
}

double hash3(int ix, int iy, int iz) {
    int n = ix * 374761393 + iy * 668265263 + iz * 2147483647;
    n = (n ^ (n >> 13)) * 1274126177;
    n = n ^ (n >> 16);
    return (static_cast<double>(n & 0x7fffffff) / static_cast<double>(0x7fffffff)) * 2.0 - 1.0;
}

double valueNoise3D(const Vec3& p) {
    int ix = static_cast<int>(std::floor(p.x));
    int iy = static_cast<int>(std::floor(p.y));
    int iz = static_cast<int>(std::floor(p.z));

    double fx = p.x - ix;
    double fy = p.y - iy;
    double fz = p.z - iz;

    double ux = fx * fx * (3.0 - 2.0 * fx);
    double uy = fy * fy * (3.0 - 2.0 * fy);
    double uz = fz * fz * (3.0 - 2.0 * fz);

    auto lerp = [](double a, double b, double t) { return a + (b - a) * t; };

    double c000 = hash3(ix, iy, iz);
    double c100 = hash3(ix + 1, iy, iz);
    double c010 = hash3(ix, iy + 1, iz);
    double c110 = hash3(ix + 1, iy + 1, iz);
    double c001 = hash3(ix, iy, iz + 1);
    double c101 = hash3(ix + 1, iy, iz + 1);
    double c011 = hash3(ix, iy + 1, iz + 1);
    double c111 = hash3(ix + 1, iy + 1, iz + 1);

    double x00 = lerp(c000, c100, ux);
    double x10 = lerp(c010, c110, ux);
    double x01 = lerp(c001, c101, ux);
    double x11 = lerp(c011, c111, ux);

    double y0 = lerp(x00, x10, uy);
    double y1 = lerp(x01, x11, uy);

    return lerp(y0, y1, uz);
}

double fbm(Vec3 p, int octaves = 6) {
    double v = 0.0;
    double a = 0.5;
    Vec3 shift{100.0, 100.0, 100.0};
    for (int i = 0; i < octaves; ++i) {
        v += a * valueNoise3D(p);
        p = p * 2.04 + shift;
        a *= 0.5;
    }
    return v;
}

double ridgedFbm(Vec3 p, int octaves = 5) {
    double v = 0.0;
    double a = 0.5;
    for (int i = 0; i < octaves; ++i) {
        double n = 1.0 - std::abs(valueNoise3D(p));
        v += a * n * n;
        p = p * 2.15;
        a *= 0.48;
    }
    return v;
}

double sampleElevation(const Vec3& unit_dir) {
    Vec3 p = unit_dir.normalized();
    double lat = p.y;
    double eq_belt = std::exp(-std::pow((lat + 0.08) * 2.4, 2.0));

    Vec3 warp{
        fbm(p * 2.3 + Vec3{1.4, 2.1, 0.7}),
        fbm(p * 2.3 + Vec3{5.2, 1.3, 3.8}),
        fbm(p * 2.3 + Vec3{2.8, 6.4, 1.9})
    };
    Vec3 warped_p = p + warp * 0.38;

    double macro = fbm(warped_p * 1.85 + Vec3{0.4, -0.3, 0.8});
    double detail = fbm(warped_p * 7.5);
    double micro = ridgedFbm(warped_p * 16.0);

    double elevation = macro + detail * 0.28 + micro * 0.10 - eq_belt * 0.26;

    double north_pole_mask = smoothstep(0.68, 0.92, lat);
    double polar_lakes = fbm(p * 6.5 + Vec3{3.1, 0.0, 2.2});
    if (north_pole_mask > 0.01 && polar_lakes < -0.12) {
        elevation = elevation + (-0.45 - elevation) * (north_pole_mask * smoothstep(-0.12, -0.28, polar_lakes));
    }
    return elevation;
}

Vec3 shadeSurfacePoint(const Vec3& local_unit, const SimulationState& state, double time_sec) {
    // Apply axial tilt (-12 deg around Z) and Y rotation matching the web simulation
    double rot_z = degToRad(-12.0);
    double rot_y = state.planet_rotation_y + state.rotation_speed * time_sec * 0.45;

    // Rotate around Z
    Vec3 rz{
        local_unit.x * std::cos(rot_z) - local_unit.y * std::sin(rot_z),
        local_unit.x * std::sin(rot_z) + local_unit.y * std::cos(rot_z),
        local_unit.z
    };
    // Rotate around Y
    Vec3 N{
        rz.x * std::cos(rot_y) + rz.z * std::sin(rot_y),
        rz.y,
        -rz.x * std::sin(rot_y) + rz.z * std::cos(rot_y)
    };
    N = N.normalized();

    Vec3 V{0.0, 0.08, 1.0};
    V = V.normalized();
    Vec3 L = computeSunVector(state.sun_angle_deg);

    double elev = sampleElevation(local_unit);
    double coast_mask = smoothstep(-0.14, 0.04, elev);
    double highland_mask = smoothstep(0.02, 0.38, elev);

    Vec3 dark_col{0.08, 0.06, 0.035};
    Vec3 warm_ochre{0.56, 0.40, 0.23};
    Vec3 golden_amber{0.84, 0.63, 0.38};
    Vec3 highland_col = warm_ochre * (1.0 - highland_mask) + golden_amber * highland_mask;
    Vec3 albedo = dark_col * (1.0 - coast_mask) + highland_col * coast_mask;

    double dense_mode = (state.view_mode == "haze") ? 1.0 : 0.0;
    double ndotv = std::max(N.dot(V), 0.0);
    double fresnel = std::pow(1.0 - ndotv, 2.8);
    double base_veil = 0.14 * (1.0 - dense_mode) + 0.76 * dense_mode;
    double total_haze = clampVal(base_veil + fresnel * 0.68 * state.haze_intensity, 0.0, 0.96);

    Vec3 haze_col{0.91, 0.64, 0.33};
    Vec3 composited = albedo * (1.0 - total_haze) + haze_col * total_haze;

    double ndotl = N.dot(L);
    double diffuse = smoothstep(-0.14, 0.85, ndotl);
    double night_ambient = 0.025;

    return composited * (diffuse + night_ambient);
}

void renderAsciiPreview(const SimulationState& state, double time_sec = 0.0) {
    const int cols = 64;
    const int rows = 28;
    const std::string ramp = " .:-=+*#%@";

    std::cout << "
--- Titan Ascii Preview (" << state.view_mode
              << " | Sun: " << state.sun_angle_deg << " deg | Haze: "
              << static_cast<int>(state.haze_intensity * 100) << "%) ---
";

    for (int r = 0; r < rows; ++r) {
        double ny = 1.0 - (static_cast<double>(r) / (rows - 1)) * 2.0;
        for (int c = 0; c < cols; ++c) {
            double nx = ((static_cast<double>(c) / (cols - 1)) * 2.0 - 1.0) * 1.15;
            double r2 = nx * nx + ny * ny;
            if (r2 > 1.0) {
                std::cout << ' ';
                continue;
            }
            double nz = std::sqrt(std::max(0.0, 1.0 - r2));
            Vec3 shaded = shadeSurfacePoint({nx, ny, nz}, state, time_sec);
            double lum = clampVal(0.299 * shaded.x + 0.587 * shaded.y + 0.114 * shaded.z, 0.0, 1.0);
            size_t idx = static_cast<size_t>(lum * (ramp.size() - 1));
            std::cout << ramp[idx];
        }
        std::cout << '
';
    }
}

void stepSimulation(SimulationState& state, double dt_sec) {
    state.planet_rotation_y += state.rotation_speed * dt_sec * 0.45;
}

} // namespace titan

int main(int argc, char* argv[]) {
    titan::SimulationState state;

    for (int i = 1; i < argc; ++i) {
        std::string arg = argv[i];
        if (arg == "--mode" && i + 1 < argc) {
            state.view_mode = argv[++i];
        } else if (arg == "--sun" && i + 1 < argc) {
            state.sun_angle_deg = std::stod(argv[++i]);
        } else if (arg == "--haze" && i + 1 < argc) {
            state.haze_intensity = std::stod(argv[++i]) / 100.0;
        } else if (arg == "--speed" && i + 1 < argc) {
            state.rotation_speed = std::stod(argv[++i]);
        }
    }

    titan::renderAsciiPreview(state, 0.0);

    std::cout << "
Cassini-Huygens Landmarks:
";
    for (const auto& lm : titan::getLandmarks()) {
        titan::Vec3 pos = titan::latLonToLocalVector(lm.lat, lm.lon, 1.008);
        std::cout << "  - " << lm.name << " (" << lm.coords_text << ") | "
                  << lm.type << " | Elev: " << lm.elevation
                  << " | Local Vec: (" << std::fixed << std::setprecision(3)
                  << pos.x << ", " << pos.y << ", " << pos.z << ")
";
    }

    return 0;
}

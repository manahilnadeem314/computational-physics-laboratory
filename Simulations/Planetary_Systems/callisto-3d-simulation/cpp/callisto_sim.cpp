#include <algorithm>
#include <array>
#include <cmath>
#include <cstdint>
#include <iomanip>
#include <iostream>
#include <numeric>
#include <string>
#include <vector>

namespace callisto {

constexpr double kPi = 3.14159265358979323846;

struct Feature {
    std::string id;
    std::string name;
    std::string type;
    double lat_deg;
    double lon_deg;
    std::string description;
};

struct RGB {
    int r;
    int g;
    int b;
};

struct Vec3 {
    double x;
    double y;
    double z;
};

const std::vector<Feature> kFeatures = {
    {"valhalla", "Valhalla", "Basin", 15.0, -56.0, "Large multi-ring impact basin with concentric rings."},
    {"asgard", "Asgard", "Basin", 32.0, -140.0, "Multi-ring basin with a bright central crater."},
    {"burr", "Burr Crater", "Crater", -42.0, 12.0, "Bright crater with radiating icy ejecta."},
    {"lofn", "Lofn Crater", "Crater", -56.5, -22.0, "Shallow impact crater with a bright icy floor."},
    {"gipul", "Gipul Catena", "Crater Chain", 68.0, -54.0, "Linear chain of impact craters."}
};

class Mulberry32 {
public:
    explicit Mulberry32(uint32_t seed) : state_(seed) {}

    double next() {
        state_ = (state_ + 0x6D2B79F5u) & 0xFFFFFFFFu;
        uint32_t t = state_;
        t = ((t ^ (t >> 15)) * (1u | t)) & 0xFFFFFFFFu;
        t = (t + (((t ^ (t >> 7)) * (61u | t)) & 0xFFFFFFFFu)) & 0xFFFFFFFFu;
        return static_cast<double>((t ^ (t >> 14)) & 0xFFFFFFFFu) / 4294967296.0;
    }

private:
    uint32_t state_;
};

class SphericalNoise {
public:
    explicit SphericalNoise(uint32_t seed = 1337u) {
        Mulberry32 rng(seed);
        std::array<int, 256> p{};
        std::iota(p.begin(), p.end(), 0);
        for (int i = 255; i > 0; --i) {
            int j = static_cast<int>(rng.next() * (i + 1));
            std::swap(p[i], p[j]);
        }
        for (int i = 0; i < 512; ++i) {
            perm_[i] = p[i & 255];
        }
    }

    double noise3D(double x, double y, double z) const {
        int xi = static_cast<int>(std::floor(x));
        int yi = static_cast<int>(std::floor(y));
        int zi = static_cast<int>(std::floor(z));

        double xf = x - xi;
        double yf = y - yi;
        double zf = z - zi;

        double u = fade(xf);
        double v = fade(yf);
        double w = fade(zf);

        double c000 = hash(xi, yi, zi);
        double c100 = hash(xi + 1, yi, zi);
        double c010 = hash(xi, yi + 1, zi);
        double c110 = hash(xi + 1, yi + 1, zi);
        double c001 = hash(xi, yi, zi + 1);
        double c101 = hash(xi + 1, yi, zi + 1);
        double c011 = hash(xi, yi + 1, zi + 1);
        double c111 = hash(xi + 1, yi + 1, zi + 1);

        double x00 = lerp(c000, c100, u);
        double x10 = lerp(c010, c110, u);
        double x01 = lerp(c001, c101, u);
        double x11 = lerp(c011, c111, u);

        double y0 = lerp(x00, x10, v);
        double y1 = lerp(x01, x11, v);

        return lerp(y0, y1, w);
    }

    double fbm(double x, double y, double z, int octaves = 5) const {
        double value = 0.0;
        double amp = 0.5;
        double freq = 1.0;
        for (int i = 0; i < octaves; ++i) {
            value += amp * noise3D(x * freq, y * freq, z * freq);
            freq *= 2.05;
            amp *= 0.5;
        }
        return value;
    }

private:
    std::array<int, 512> perm_{};

    static double fade(double t) {
        return t * t * t * (t * (t * 6.0 - 15.0) + 10.0);
    }

    static double lerp(double a, double b, double t) {
        return a + t * (b - a);
    }

    double hash(int x, int y, int z) const {
        int idx1 = perm_[(x & 255) + (y & 255)];
        int idx2 = perm_[(idx1 + (z & 255)) & 511];
        return static_cast<double>(perm_[idx2]) / 255.0;
    }
};

Vec3 latLonToUnitVec3(double lat_deg, double lon_deg) {
    double lat_rad = lat_deg * kPi / 180.0;
    double lon_rad = lon_deg * kPi / 180.0;
    double cos_lat = std::cos(lat_rad);
    return {
        cos_lat * std::cos(lon_rad),
        std::sin(lat_rad),
        cos_lat * std::sin(lon_rad)
    };
}

double angularDistanceDeg(double lat1, double lon1, double lat2, double lon2) {
    Vec3 v1 = latLonToUnitVec3(lat1, lon1);
    Vec3 v2 = latLonToUnitVec3(lat2, lon2);
    double dot = v1.x * v2.x + v1.y * v2.y + v1.z * v2.z;
    dot = std::max(-1.0, std::min(1.0, dot));
    return std::acos(dot) * 180.0 / kPi;
}

RGB sampleSurfaceAlbedo(
    double lat_deg,
    double lon_deg,
    const SphericalNoise& n_macro,
    const SphericalNoise& n_meso,
    const SphericalNoise& n_micro
) {
    double theta = (90.0 - lat_deg) * kPi / 180.0;
    double phi = (lon_deg + 180.0) * kPi / 180.0;
    double sin_t = std::sin(theta);
    double cos_t = std::cos(theta);

    double sx = sin_t * std::cos(phi);
    double sy = cos_t;
    double sz = sin_t * std::sin(phi);

    double nMacro = n_macro.fbm(sx * 2.4, sy * 2.4, sz * 2.4, 5);
    double nMeso = n_meso.fbm(sx * 6.5 + 3.1, sy * 6.5 - 1.4, sz * 6.5 + 2.2, 4);
    double nMicro = n_micro.fbm(sx * 24.0, sy * 24.0, sz * 24.0, 3);

    double warmMask = std::max(0.0, std::min(1.0, (nMacro - 0.32) * 2.4 + (0.25 - sx * 0.25)));
    double oliveMask = std::max(0.0, std::min(1.0, (nMeso - 0.38) * 2.2 + (sy * 0.22)));
    double darkSlateMask = std::max(0.0, std::min(1.0, (0.55 - nMacro) * 1.9 + (-sy * 0.25)));

    double r = 64.0 + nMicro * 26.0 + warmMask * 44.0 + oliveMask * 28.0 - darkSlateMask * 24.0;
    double g = 58.0 + nMicro * 24.0 + warmMask * 21.0 + oliveMask * 32.0 - darkSlateMask * 18.0;
    double b = 55.0 + nMicro * 22.0 + warmMask * 14.0 + oliveMask * 18.0 - darkSlateMask * 10.0;

    double grain = (n_micro.noise3D(sx * 68.0, sy * 68.0, sz * 68.0) - 0.5) * 18.0;

    return {
        static_cast<int>(std::round(std::max(16.0, std::min(245.0, r + grain)))),
        static_cast<int>(std::round(std::max(16.0, std::min(245.0, g + grain)))),
        static_cast<int>(std::round(std::max(18.0, std::min(245.0, b + grain))))
    };
}

double simulateRotationStep(double rotation_rad, double dt_seconds, double rotation_speed = 0.35) {
    return rotation_rad + dt_seconds * 0.12 * rotation_speed;
}

} // namespace callisto

int main() {
    using namespace callisto;

    SphericalNoise n_macro(4021u);
    SphericalNoise n_meso(8819u);
    SphericalNoise n_micro(1923u);

    const double sun_angle_deg = 18.0;
    const double rotation_speed = 0.35;
    const double dt = 0.5;
    const int steps = 5;

    std::cout << "Callisto Planetary Simulation (C++17)
";
    std::cout << "Sun Angle: " << sun_angle_deg << " deg | Rotation Speed: " << rotation_speed << "x
";
    std::cout << "----------------------------------------------------------------
";

    for (const auto& feat : kFeatures) {
        RGB rgb = sampleSurfaceAlbedo(feat.lat_deg, feat.lon_deg, n_macro, n_meso, n_micro);
        double dist_burr = angularDistanceDeg(feat.lat_deg, feat.lon_deg, -42.0, 12.0);
        std::cout << std::left << std::setw(15) << feat.name
                  << "[" << std::setw(12) << feat.type << "] "
                  << "(" << std::showpos << std::fixed << std::setprecision(1)
                  << feat.lat_deg << " deg, " << feat.lon_deg << " deg) "
                  << std::noshowpos << "RGB=(" << rgb.r << ", " << rgb.g << ", " << rgb.b << ") "
                  << "| Dist to Burr=" << std::setprecision(1) << dist_burr << " deg
";
    }

    std::cout << "----------------------------------------------------------------
";
    double rot = 0.0;
    for (int s = 1; s <= steps; ++s) {
        rot = simulate_rotation_step(rot, dt, rotation_speed);
        double deg = std::fmod(rot * 180.0 / kPi, 360.0);
        if (deg < 0.0) deg += 360.0;
        std::cout << "Step " << s << ": Spin = " << std::setprecision(4) << rot
                  << " rad (" << std::setprecision(2) << deg << " deg)
";
    }

    return 0;
}

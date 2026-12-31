#include <cmath>
#include <iomanip>
#include <iostream>
#include <random>
#include <string>
#include <vector>

struct Vec3 {
    double x = 0.0;
    double y = 0.0;
    double z = 0.0;
};

struct AsteroidProfile {
    std::string code;
    std::string name;
    std::string summary;
    std::string look;
    std::string howCommon;
    Vec3 spinSpeed;
    double displacementAmp;
    double ridgeWeight;
    int terraceSteps;
    double facetSnap;
    unsigned int seed;
};

static const std::vector<AsteroidProfile>& getProfiles() {
    static const std::vector<AsteroidProfile> profiles = {
        {
            "C-TYPE",
            "Carbon Rock",
            "Made mostly of dark carbon and clay. Very dark like charcoal and barely reflects sunlight.",
            "Charcoal black, dull matte finish, rough pits.",
            "Most common (~75% of asteroids)",
            {0.0032, 0.0068, 0.0014},
            0.30, 0.36, 6, 0.38, 101u
        },
        {
            "S-TYPE",
            "Stony Rock",
            "Made of silicate minerals mixed with small bits of iron and nickel. Brighter than carbon asteroids.",
            "Sandy brown and tan, dusty stony grain.",
            "Second most common (~17%)",
            {-0.0024, 0.0082, 0.0021},
            0.28, 0.44, 7, 0.44, 202u
        },
        {
            "M-TYPE",
            "Metal Rock",
            "Packed with solid iron and nickel metal, likely left over from the cores of ancient shattered worlds.",
            "Dark silver and steel gray, shiny metal edges.",
            "Rare (~8% of asteroids)",
            {0.0041, -0.0074, 0.0019},
            0.32, 0.52, 8, 0.50, 303u
        }
    };
    return profiles;
}

static double snapValue(double val, int steps, double strength) {
    double snapped = std::round(val * steps) / static_cast<double>(steps);
    return val + (snapped - val) * strength;
}

static std::vector<Vec3> generateFacetedVertices(const AsteroidProfile& profile, double sharpness = 1.15, int count = 64) {
    std::mt19937 rng(profile.seed + 42u);
    std::uniform_real_distribution<double> dist(-1.0, 1.0);

    std::vector<Vec3> sites;
    sites.reserve(16);
    for (int i = 0; i < 16; ++i) {
        Vec3 s{dist(rng), dist(rng), dist(rng)};
        double len = std::sqrt(s.x * s.x + s.y * s.y + s.z * s.z);
        if (len > 1e-6) {
            s.x /= len;
            s.y /= len;
            s.z /= len;
        }
        sites.push_back(s);
    }

    std::vector<Vec3> verts;
    verts.reserve(count);
    constexpr double kPi = 3.14159265358979323846;
    const double goldenAngle = kPi * (3.0 - std::sqrt(5.0));
    const double snapStrength = std::min(0.92, std::max(0.15, profile.facetSnap * (0.55 + sharpness * 0.45)));

    for (int i = 0; i < count; ++i) {
        double y = 1.0 - (static_cast<double>(i) / static_cast<double>(std::max(1, count - 1))) * 2.0;
        double r = std::sqrt(std::max(0.0, 1.0 - y * y));
        double theta = goldenAngle * i;
        double x = std::cos(theta) * r;
        double z = std::sin(theta) * r;

        double d1 = 1e9, d2 = 1e9;
        for (const auto& s : sites) {
            double dx = x - s.x;
            double dy = y - s.y;
            double dz = z - s.z;
            double d = std::sqrt(dx * dx + dy * dy + dz * dz);
            if (d < d1) {
                d2 = d1;
                d1 = d;
            } else if (d < d2) {
                d2 = d;
            }
        }

        double crease = std::exp(-std::max(0.0, d2 - d1) * (10.5 * sharpness));
        double wave = snapValue(0.5 + 0.5 * std::sin(x * 3.1 + z * 2.7), profile.terraceSteps, snapStrength);
        double scale = 1.55 * (
            1.0
            + (wave - 0.5) * profile.displacementAmp * (1.25 + 0.45 * sharpness)
            - crease * profile.ridgeWeight * 0.16 * sharpness
        );
        verts.push_back({x * scale, y * scale, z * scale});
    }
    return verts;
}

class AsteroidSimulation {
public:
    AsteroidSimulation(std::string mode = "all", double speed = 1.0, bool guides = true)
        : viewMode_(std::move(mode)), speedMultiplier_(speed), showGuides_(guides), rotations_(3) {}

    void step(double dtTicks = 1.0) {
        if (!isPlaying_) return;
        ++stepCount_;
        const auto& profiles = getProfiles();
        constexpr double kTwoPi = 6.28318530717958647692;
        for (size_t i = 0; i < profiles.size(); ++i) {
            const auto& sp = profiles[i].spinSpeed;
            rotations_[i].x = std::fmod(rotations_[i].x + sp.x * speedMultiplier_ * dtTicks + kTwoPi, kTwoPi);
            rotations_[i].y = std::fmod(rotations_[i].y + sp.y * speedMultiplier_ * dtTicks + kTwoPi, kTwoPi);
            rotations_[i].z = std::fmod(rotations_[i].z + sp.z * speedMultiplier_ * dtTicks + kTwoPi, kTwoPi);
        }
    }

    void printStatus() const {
        const auto& profiles = getProfiles();
        std::cout << "Step: " << stepCount_
                  << " | Mode: " << viewMode_
                  << " | Spin: " << (isPlaying_ ? "ON" : "PAUSED")
                  << " (" << std::fixed << std::setprecision(2) << speedMultiplier_ << "x)"
                  << " | Guides: " << (showGuides_ ? "ON" : "OFF") << "\n";

        for (size_t i = 0; i < profiles.size(); ++i) {
            char key = (i == 0) ? 'C' : (i == 1 ? 'S' : 'M');
            if (viewMode_ != "all" && viewMode_ != std::string(1, key)) continue;
            auto verts = generateFacetedVertices(profiles[i]);
            std::cout << "  [" << profiles[i].code << " - " << profiles[i].name << "]"
                      << " rot=(" << std::setprecision(3)
                      << rotations_[i].x << ", " << rotations_[i].y << ", " << rotations_[i].z << ")"
                      << " verts=" << verts.size() << "\n";
        }
    }

private:
    std::string viewMode_;
    bool isPlaying_ = true;
    double speedMultiplier_ = 1.0;
    bool showGuides_ = true;
    std::vector<Vec3> rotations_;
    int stepCount_ = 0;
};

int main() {
    AsteroidSimulation sim("all", 1.0, true);
    for (int i = 0; i < 5; ++i) {
        sim.step();
        sim.printStatus();
    }
    return 0;
}

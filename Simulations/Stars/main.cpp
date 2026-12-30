#include <iostream>
#include <vector>
#include <cmath>
#include <algorithm>
#include <random>

struct Vec3 {
    float x, y, z;
};

struct SimulationConfig {
    double effectiveTempK = 2900.0;
    double massSolar = 0.122;
    double radiusSolar = 0.154;
    double luminositySolar = 0.0017;
    double convectionActivity = 1.0;
    double coronaGlow = 1.0;
    double rotationRate = 1.0;
};

class ProximaCentauriSimulation {
public:
    explicit ProximaCentauriSimulation(const SimulationConfig& cfg)
        : config_(cfg), timeSec_(0.0), flareIntensity_(0.0) {}

    void triggerMagneticFlare(double boost = 1.0) {
        flareIntensity_ = std::min(1.5, flareIntensity_ + boost);
    }

    void step(double dt) {
        timeSec_ += dt;
        flareIntensity_ = std::max(0.0, flareIntensity_ - dt * 0.45);
    }

    double surfaceGranulationIndex(double lat, double lon) const {
        double wave1 = std::sin(lat * 5.0 + timeSec_ * 0.35 * config_.convectionActivity);
        double wave2 = std::cos(lon * 7.0 - timeSec_ * 0.25 * config_.rotationRate);
        double cell = 0.5 + 0.25 * wave1 + 0.25 * wave2;
        return std::clamp(cell * config_.convectionActivity + flareIntensity_ * 0.35, 0.0, 1.5);
    }

    double currentTime() const { return timeSec_; }
    double currentFlare() const { return flareIntensity_; }

private:
    SimulationConfig config_;
    double timeSec_;
    double flareIntensity_;
};

int main() {
    SimulationConfig config;
    ProximaCentauriSimulation sim(config);

    std::cout << "=== Proxima Centauri (M5.5Ve) Simulation Engine (C++) ===" << std::endl;
    std::cout << "Effective Temp: " << config.effectiveTempK << " K | "
              << "Mass: " << config.massSolar << " M_sun | "
              << "Radius: " << config.radiusSolar << " R_sun" << std::endl;

    sim.triggerMagneticFlare(0.9);
    for (int stepIdx = 0; stepIdx < 5; ++stepIdx) {
        sim.step(0.5);
        double gran = sim.surfaceGranulationIndex(0.42, 1.15);
        std::cout << "t=" << sim.currentTime() << "s | "
                  << "Granulation=" << gran << " | "
                  << "Flare=" << sim.currentFlare() << std::endl;
    }
    return 0;
}
#include <algorithm>
#include <cmath>
#include <iomanip>
#include <iostream>
#include <sstream>
#include <stdexcept>
#include <string>
#include <vector>

namespace pulsar {

constexpr double PI = 3.14159265358979323846;
constexpr double G_CONST = 6.67430e-11;
constexpr double C_LIGHT = 2.99792458e8;
constexpr double SOLAR_MASS_KG = 1.98847e30;

struct Vec3 {
    double x = 0.0;
    double y = 0.0;
    double z = 0.0;

    Vec3 operator+(const Vec3& rhs) const noexcept {
        return {x + rhs.x, y + rhs.y, z + rhs.z};
    }

    Vec3 operator-(const Vec3& rhs) const noexcept {
        return {x - rhs.x, y - rhs.y, z - rhs.z};
    }

    Vec3 operator*(double s) const noexcept {
        return {x * s, y * s, z * s};
    }

    double norm() const noexcept {
        return std::sqrt(x * x + y * y + z * z);
    }

    Vec3 normalized() const {
        const double n = norm();
        if (n <= 1e-12) {
            return {0.0, 1.0, 0.0};
        }
        return {x / n, y / n, z / n};
    }

    double dot(const Vec3& rhs) const noexcept {
        return x * rhs.x + y * rhs.y + z * rhs.z;
    }
};

struct SimulationConfig {
    double massSolar = 1.4;          // Neutron star mass in solar masses
    double radiusKm = 12.0;          // Radius in km
    double baseSpinHz = 30.2;        // Base rotation frequency in Hz
    double spinMultiplier = 1.0;     // User speed multiplier
    double magneticTiltDeg = 28.0;   // Magnetic dipole inclination in degrees
    double surfaceFieldGauss = 3.8e12;
    double dtSeconds = 0.001;
};

class PulsarSimulation {
public:
    explicit PulsarSimulation(SimulationConfig cfg) : cfg_(cfg) {
        validateConfig();
    }

    void step(double dt) {
        if (dt < 0.0) {
            throw std::invalid_argument("Time step dt must be non-negative.");
        }
        simTime_ += dt * cfg_.spinMultiplier;
        const double omega = 2.0 * PI * currentSpinHz();
        spinPhase_ = std::fmod(spinPhase_ + omega * dt, 2.0 * PI);
        if (spinPhase_ < 0.0) {
            spinPhase_ += 2.0 * PI;
        }
    }

    double currentSpinHz() const noexcept {
        return cfg_.baseSpinHz * cfg_.spinMultiplier;
    }

    double spinDownLuminosityErgPerSec() const noexcept {
        // Magnetic dipole spin-down scaling L_sd ~ B^2 * R^6 * Omega^4 / (6 c^3)
        const double rMeters = cfg_.radiusKm * 1000.0;
        const double omega = 2.0 * PI * currentSpinHz();
        const double dipoleMoment = cfg_.surfaceFieldGauss * 1e-4 * std::pow(rMeters, 3);
        const double watts = (2.0 * std::pow(dipoleMoment, 2) * std::pow(omega, 4)) /
                             (3.0 * std::pow(C_LIGHT, 3));
        return watts * 1e7; // Convert W to erg/s
    }

    Vec3 magneticAxisDirection() const noexcept {
        const double tiltRad = cfg_.magneticTiltDeg * (PI / 180.0);
        const double sinTilt = std::sin(tiltRad);
        const double cosTilt = std::cos(tiltRad);
        // Local pole (0, 1, 0) rotated around Z by tiltRad, then around Y by spinPhase_
        const double xLocal = -sinTilt;
        const double yLocal = cosTilt;
        const double zLocal = 0.0;

        const double cosRot = std::cos(spinPhase_);
        const double sinRot = std::sin(spinPhase_);
        return {
            xLocal * cosRot + zLocal * sinRot,
            yLocal,
            -xLocal * sinRot + zLocal * cosRot
        };
    }

    double beamPulseIntensity(const Vec3& lineOfSight) const {
        const Vec3 los = lineOfSight.normalized();
        const Vec3 axis = magneticAxisDirection().normalized();
        const double alignment = std::abs(axis.dot(los));
        return std::pow(std::clamp(alignment, 0.0, 1.0), 12.0);
    }

    std::string telemetryLine() const {
        std::ostringstream oss;
        oss << "t=" << std::fixed << std::setprecision(4) << simTime_ << "s"
            << " | spin=" << std::setprecision(1) << currentSpinHz() << " Hz"
            << " | phase=" << std::setprecision(2) << spinPhase_ << " rad"
            << " | L_sd=" << std::scientific << std::setprecision(2)
            << spinDownLuminosityErgPerSec() << " erg/s";
        return oss.str();
    }

private:
    void validateConfig() const {
        if (cfg_.massSolar <= 0.1 || cfg_.massSolar > 3.5) {
            throw std::invalid_argument("Neutron star mass must be within (0.1, 3.5] solar masses.");
        }
        if (cfg_.radiusKm <= 5.0 || cfg_.radiusKm > 30.0) {
            throw std::invalid_argument("Neutron star radius must be within (5.0, 30.0] km.");
        }
        if (cfg_.baseSpinHz <= 0.0) {
            throw std::invalid_argument("Base spin frequency must be positive.");
        }
        if (cfg_.spinMultiplier <= 0.0) {
            throw std::invalid_argument("Spin multiplier must be positive.");
        }
    }

    SimulationConfig cfg_;
    double simTime_ = 0.0;
    double spinPhase_ = 0.4;
};

} // namespace pulsar

int main() {
    try {
        pulsar::SimulationConfig cfg;
        cfg.massSolar = 1.4;
        cfg.radiusKm = 12.0;
        cfg.baseSpinHz = 30.2;
        cfg.spinMultiplier = 1.0;
        cfg.magneticTiltDeg = 28.0;
        cfg.surfaceFieldGauss = 3.8e12;

        pulsar::PulsarSimulation sim(cfg);
        const pulsar::Vec3 viewerDir{0.25, 0.35, 0.90};

        for (int stepIdx = 0; stepIdx < 10; ++stepIdx) {
            sim.step(0.005);
            const double pulse = sim.beamPulseIntensity(viewerDir);
            std::cout << sim.telemetryLine()
                      << " | pulse=" << std::fixed << std::setprecision(3) << pulse
                      << "\n";
        }
        return 0;
    } catch (const std::exception& ex) {
        std::cerr << "Simulation error: " << ex.what() << "\n";
        return 1;
    }
}

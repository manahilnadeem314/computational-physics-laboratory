#include <cmath>
#include <iomanip>
#include <iostream>
#include <sstream>
#include <stdexcept>
#include <string>
#include <vector>

namespace roche_sandbox {

constexpr double PI = 3.14159265358979323846;
constexpr double FLUID_ROCHE_COEFF = 2.44;
constexpr double RIGID_ROCHE_COEFF = 1.26;
constexpr double GRAV_CONST = 145.0;

struct Body {
    std::string name;
    double x = 0.0;
    double z = 0.0;
    double vx = 0.0;
    double vz = 0.0;
    double mass = 15.0;
    double density = 1.12;
    bool disrupted = false;
};

class RingSandbox {
public:
    RingSandbox(double giantRadius, double giantMass, double giantDensity)
        : giantRadius_(giantRadius), giantMass_(giantMass), giantDensity_(giantDensity) {
        if (giantRadius_ <= 0.0 || giantMass_ <= 0.0 || giantDensity_ <= 0.0) {
            throw std::invalid_argument("Giant planet parameters must be positive.");
        }
    }

    double fluidRocheLimit(double moonDensity) const {
        const double safeDensity = (moonDensity > 0.1) ? moonDensity : 0.1;
        return giantRadius_ * FLUID_ROCHE_COEFF * std::cbrt(giantDensity_ / safeDensity);
    }

    double rigidRocheLimit(double moonDensity) const {
        const double safeDensity = (moonDensity > 0.1) ? moonDensity : 0.1;
        return giantRadius_ * RIGID_ROCHE_COEFF * std::cbrt(giantDensity_ / safeDensity);
    }

    void addCircularMoon(const std::string& name, double orbitR, double angleRad, double mass, double density) {
        if (orbitR <= giantRadius_) {
            throw std::invalid_argument("Orbit radius must exceed primary radius.");
        }
        const double speed = std::sqrt((GRAV_CONST * giantMass_) / orbitR);
        Body moon;
        moon.name = name;
        moon.x = std::cos(angleRad) * orbitR;
        moon.z = std::sin(angleRad) * orbitR;
        moon.vx = -std::sin(angleRad) * speed;
        moon.vz = std::cos(angleRad) * speed;
        moon.mass = mass;
        moon.density = density;
        moons_.push_back(moon);
    }

    void step(double dt) {
        if (dt < 0.0) {
            throw std::invalid_argument("Time step dt must be non-negative.");
        }
        simTime_ += dt;
        for (auto& moon : moons_) {
            if (moon.disrupted) {
                continue;
            }
            const double r = std::hypot(moon.x, moon.z);
            if (r <= 1e-6) {
                continue;
            }
            const double invR3 = 1.0 / (r * r * r);
            moon.vx += -GRAV_CONST * giantMass_ * moon.x * invR3 * dt;
            moon.vz += -GRAV_CONST * giantMass_ * moon.z * invR3 * dt;
            moon.x += moon.vx * dt;
            moon.z += moon.vz * dt;

            const double updatedR = std::hypot(moon.x, moon.z);
            const double limit = fluidRocheLimit(moon.density);
            if (updatedR <= limit || updatedR <= giantRadius_) {
                moon.disrupted = true;
                debrisCount_ += 45;
            }
        }
    }

    std::string statusLine() const {
        std::ostringstream oss;
        oss << "t=" << std::fixed << std::setprecision(2) << simTime_ << "s"
            << " | roche=" << std::setprecision(2) << (fluidRocheLimit(1.0) / giantRadius_) << " R_p"
            << " | debris=" << debrisCount_;
        for (const auto& m : moons_) {
            const double r = std::hypot(m.x, m.z);
            oss << " | " << m.name << ": r=" << std::setprecision(1) << r
                << (m.disrupted ? " [DISRUPTED]" : " [INTACT]");
        }
        return oss.str();
    }

private:
    double giantRadius_;
    double giantMass_;
    double giantDensity_;
    double simTime_ = 0.0;
    int debrisCount_ = 340;
    std::vector<Body> moons_;
};

} // namespace roche_sandbox

int main() {
    try {
        roche_sandbox::RingSandbox sim(56.0, 1150.0, 0.69);
        sim.addCircularMoon("OuterMoon", 165.0, 0.4, 15.0, 1.12);
        sim.addCircularMoon("InwardMoon", 125.0, 1.2, 13.0, 0.92);

        for (int i = 0; i < 12; ++i) {
            sim.step(0.05);
            std::cout << sim.statusLine() << "
";
        }
        return 0;
    } catch (const std::exception& ex) {
        std::cerr << "Error: " << ex.what() << "
";
        return 1;
    }
}

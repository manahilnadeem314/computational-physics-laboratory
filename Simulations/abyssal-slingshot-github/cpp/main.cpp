// Abyssal Slingshot - C++17 Simulation
// Includes full multi-black-hole gravity + spin frame-dragging physics,
// checkpoint gate progression, and ASCII arena visualizer (no external dependencies required).

#include <algorithm>
#include <chrono>
#include <cmath>
#include <iomanip>
#include <iostream>
#include <string>
#include <thread>
#include <vector>

struct Vec2 {
    double x = 0.0;
    double y = 0.0;
};

struct BlackHole {
    std::string id;
    double x;
    double y;
    double mass;
    double spin;
    double horizonRadius;
    double influenceRadius;
};

struct Gate {
    int id;
    double x;
    double y;
    double radius;
    bool collected = false;
};

struct StageConfig {
    int id;
    std::string name;
    double launcherX;
    double launcherY;
    double defaultAngleDeg;
    double defaultSpeed;
    std::vector<BlackHole> blackHoles;
    std::vector<Gate> gates;
};

static std::vector<StageConfig> createStages(int width, int height) {
    double scale = std::max(0.62, std::min(1.18, std::min(width / 1280.0, height / 760.0)));
    double massScale = std::pow(scale, 1.35);

    std::vector<StageConfig> stages;

    // Stage 1
    {
        StageConfig s;
        s.id = 1;
        s.name = "Stage 1";
        s.launcherX = width * 0.13;
        s.launcherY = height * 0.54;
        s.defaultAngleDeg = -18.0;
        s.defaultSpeed = 620.0;
        s.blackHoles.push_back({"bh1-a", width * 0.54, height * 0.48, 115000.0 * massScale, 0.24, 19.0 * scale, 230.0 * scale});
        s.gates.push_back({1, width * 0.34, height * 0.39, 48.0 * scale, false});
        s.gates.push_back({2, width * 0.62, height * 0.34, 48.0 * scale, false});
        s.gates.push_back({3, width * 0.82, height * 0.52, 50.0 * scale, false});
        stages.push_back(s);
    }

    // Stage 2
    {
        StageConfig s;
        s.id = 2;
        s.name = "Stage 2";
        s.launcherX = width * 0.12;
        s.launcherY = height * 0.56;
        s.defaultAngleDeg = -22.0;
        s.defaultSpeed = 660.0;
        s.blackHoles.push_back({"bh2-a", width * 0.44, height * 0.33, 120000.0 * massScale, -0.28, 18.0 * scale, 225.0 * scale});
        s.blackHoles.push_back({"bh2-b", width * 0.68, height * 0.64, 125000.0 * massScale, 0.28, 19.0 * scale, 235.0 * scale});
        s.gates.push_back({1, width * 0.29, height * 0.43, 47.0 * scale, false});
        s.gates.push_back({2, width * 0.55, height * 0.47, 48.0 * scale, false});
        s.gates.push_back({3, width * 0.77, height * 0.38, 48.0 * scale, false});
        s.gates.push_back({4, width * 0.89, height * 0.55, 50.0 * scale, false});
        stages.push_back(s);
    }

    // Stage 3
    {
        StageConfig s;
        s.id = 3;
        s.name = "Stage 3";
        s.launcherX = width * 0.11;
        s.launcherY = height * 0.50;
        s.defaultAngleDeg = -15.0;
        s.defaultSpeed = 700.0;
        s.blackHoles.push_back({"bh3-a", width * 0.38, height * 0.65, 115000.0 * massScale, 0.30, 18.0 * scale, 220.0 * scale});
        s.blackHoles.push_back({"bh3-b", width * 0.58, height * 0.29, 125000.0 * massScale, -0.30, 19.0 * scale, 230.0 * scale});
        s.blackHoles.push_back({"bh3-c", width * 0.76, height * 0.61, 120000.0 * massScale, 0.26, 18.0 * scale, 225.0 * scale});
        s.gates.push_back({1, width * 0.26, height * 0.39, 46.0 * scale, false});
        s.gates.push_back({2, width * 0.49, height * 0.46, 46.0 * scale, false});
        s.gates.push_back({3, width * 0.70, height * 0.42, 47.0 * scale, false});
        s.gates.push_back({4, width * 0.88, height * 0.49, 50.0 * scale, false});
        stages.push_back(s);
    }

    return stages;
}

static void computeAcceleration(
    const std::vector<BlackHole>& blackHoles,
    double x, double y, double vx, double vy,
    double& outAx, double& outAy
) {
    outAx = 0.0;
    outAy = 0.0;

    for (const auto& bh : blackHoles) {
        double dx = bh.x - x;
        double dy = bh.y - y;
        double dist = std::hypot(dx, dy);
        if (dist < 0.001) dist = 0.001;

        double minSafe = std::max(bh.horizonRadius * 1.4, 34.0);
        double effDist = std::max(dist, minSafe);
        double gravMag = bh.mass / (effDist * effDist);

        double falloff = (dist < bh.influenceRadius)
            ? 1.0
            : std::max(0.0, 1.0 - (dist - bh.influenceRadius) / (bh.influenceRadius * 0.75));

        double nx = dx / dist;
        double ny = dy / dist;
        double tx = -ny;
        double ty = nx;

        double spinForce = (bh.spin * bh.mass * 0.14) /
            std::pow(std::max(dist, bh.horizonRadius * 1.5), 1.65);

        double radialVel = vx * nx + vy * ny;
        double tangentialBoost = (dist < bh.influenceRadius * 0.9 && radialVel > -50.0)
            ? (std::abs(bh.spin) * 32.0 * falloff)
            : 0.0;

        double totalRadial = gravMag * falloff;
        double totalTangent = (spinForce + tangentialBoost) * falloff;

        outAx += nx * totalRadial + tx * totalTangent;
        outAy += ny * totalRadial + ty * totalTangent;
    }
}

static void renderAsciiFrame(
    int cols, int rows,
    int worldW, int worldH,
    const StageConfig& stage,
    double px, double py,
    const std::vector<Vec2>& trail
) {
    std::vector<std::string> grid(rows, std::string(cols, '.'));

    auto toCol = [&](double wx) {
        return std::max(0, std::min(cols - 1, static_cast<int>((wx / worldW) * cols)));
    };
    auto toRow = [&](double wy) {
        return std::max(0, std::min(rows - 1, static_cast<int>((wy / worldH) * rows)));
    };

    for (const auto& pt : trail) {
        grid[toRow(pt.y)][toCol(pt.x)] = '*';
    }

    for (const auto& bh : stage.blackHoles) {
        grid[toRow(bh.y)][toCol(bh.x)] = '@';
    }

    for (const auto& g : stage.gates) {
        char ch = g.collected ? 'V' : static_cast<char>('0' + (g.id % 10));
        grid[toRow(g.y)][toCol(g.x)] = ch;
    }

    grid[toRow(stage.launcherY)][toCol(stage.launcherX)] = 'L';
    grid[toRow(py)][toCol(px)] = 'O';

    for (int r = 0; r < rows; ++r) {
        std::cout << grid[r] << "\n";
    }
}

int main() {
    const int worldW = 1280;
    const int worldH = 720;
    auto stages = createStages(worldW, worldH);

    int stageIdx = 0;
    double angleDeg = stages[stageIdx].defaultAngleDeg;
    double speed = stages[stageIdx].defaultSpeed;

    std::cout << "Abyssal Slingshot C++ Simulation\n";
    std::cout << "Select Stage (1-3) or press Enter for Stage 1: ";
    std::string line;
    if (std::getline(std::cin, line) && !line.empty()) {
        int picked = std::stoi(line);
        if (picked >= 1 && picked <= static_cast<int>(stages.size())) {
            stageIdx = picked - 1;
            angleDeg = stages[stageIdx].defaultAngleDeg;
            speed = stages[stageIdx].defaultSpeed;
        }
    }

    std::cout << "Launch Angle (deg, e.g. -25, or Enter for " << angleDeg << "): ";
    if (std::getline(std::cin, line) && !line.empty()) {
        angleDeg = std::stod(line);
    }

    std::cout << "Launch Speed (260-1050, or Enter for " << speed << "): ";
    if (std::getline(std::cin, line) && !line.empty()) {
        speed = std::stod(line);
    }

    StageConfig stage = stages[stageIdx];
    const double pi = 3.14159265358979323846;
    double rad = angleDeg * pi / 180.0;

    double px = stage.launcherX + std::cos(rad) * 54.0;
    double py = stage.launcherY + std::sin(rad) * 54.0;
    double vx = std::cos(rad) * speed;
    double vy = std::sin(rad) * speed;

    std::vector<Vec2> trail;
    const double dt = 0.016;
    const int subSteps = 4;
    const double subDt = dt / subSteps;

    bool won = false;
    bool lost = false;
    int stepCounter = 0;

    for (int tick = 0; tick < 500; ++tick) {
        for (int s = 0; s < subSteps; ++s) {
            double ax = 0.0, ay = 0.0;
            computeAcceleration(stage.blackHoles, px, py, vx, vy, ax, ay);
            vx += ax * subDt;
            vy += ay * subDt;

            double curSpd = std::hypot(vx, vy);
            if (curSpd > 1650.0) {
                vx *= 1650.0 / curSpd;
                vy *= 1650.0 / curSpd;
            }

            px += vx * subDt;
            py += vy * subDt;

            for (const auto& bh : stage.blackHoles) {
                if (std::hypot(px - bh.x, py - bh.y) <= bh.horizonRadius * 0.88) {
                    lost = true;
                    break;
                }
            }
            if (lost) break;

            for (auto& g : stage.gates) {
                if (!g.collected) {
                    double d = std::hypot(px - g.x, py - g.y);
                    if (d <= g.radius * 1.65 + 8.5) {
                        g.collected = true;
                    }
                }
            }

            bool allCollected = !stage.gates.empty();
            for (const auto& g : stage.gates) {
                if (!g.collected) {
                    allCollected = false;
                    break;
                }
            }
            if (allCollected) {
                won = true;
                break;
            }

            if (px < -55 || px > worldW + 55 || py < -55 || py > worldH + 55) {
                lost = true;
                break;
            }
        }

        if (trail.empty() || std::hypot(px - trail.back().x, py - trail.back().y) >= 14.0) {
            trail.push_back({px, py});
        }

        if (tick % 12 == 0 || won || lost) {
            int collectedCount = 0;
            for (const auto& g : stage.gates) {
                if (g.collected) ++collectedCount;
            }
            std::cout << "\n--- Step " << (++stepCounter)
                      << " | Gates: " << collectedCount << "/" << stage.gates.size()
                      << " | Pos: (" << static_cast<int>(px) << ", " << static_cast<int>(py) << ") ---\n";
            renderAsciiFrame(80, 22, worldW, worldH, stage, px, py, trail);
        }

        if (won || lost) break;
    }

    int finalGates = 0;
    for (const auto& g : stage.gates) {
        if (g.collected) ++finalGates;
    }

    std::cout << "\nResult: " << (won ? "STAGE CLEARED" : "PROBE LOST")
              << " | Gates: " << finalGates << "/" << stage.gates.size() << "\n";
    return 0;
}

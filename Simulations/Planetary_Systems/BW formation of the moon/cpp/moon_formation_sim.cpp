#include <algorithm>
#include <cmath>
#include <cstdint>
#include <cstdlib>
#include <fstream>
#include <iostream>
#include <random>
#include <string>
#include <vector>

#ifndef M_PI
#define M_PI 3.14159265358979323846
#endif

struct StageInfo {
    int number;
    std::string title;
    std::string description;
};

static const std::vector<StageInfo> STAGES = {
    {1, "Proto-Earth", "Early molten Earth with thermal patches and dark cooling crust."},
    {2, "Earth-Theia Impact", "Oblique impact between Theia and Proto-Earth with ejected debris."},
    {3, "Debris Ring Around Earth", "Tilted ring of debris and rock clasts orbiting a heated Earth."},
    {4, "Debris Coalesces", "Accreting Moon gathering along the outer ring while Earth cools."},
    {5, "Earth and Moon Fully Formed", "Cooled Earth and formed Moon orbiting in clean separation."},
    {6, "Present Day", "Modern Earth tonal bands and cratered Moon in monochrome."}
};

constexpr double UNITS_PER_STAGE = 100.0;

struct Patch {
    double lon;
    double lat;
    double rad;
    double phase;
};

struct Debris {
    double angle;
    double normR;
    double speed;
    double size;
    bool isRock;
    double yOff;
};

struct Crater {
    double dx;
    double dy;
    double r;
    double shade;
};

class BWCanvas {
public:
    BWCanvas(int w, int h) : width_(w), height_(h), pixels_(w * h, 255) {}

    void clear(uint8_t val = 255) {
        std::fill(pixels_.begin(), pixels_.end(), val);
    }

    void setPixel(int x, int y, uint8_t val) {
        if (x >= 0 && x < width_ && y >= 0 && y < height_) {
            pixels_[y * width_ + x] = val;
        }
    }

    void fillCircle(double cx, double cy, double r, uint8_t val) {
        int x0 = std::max(0, static_cast<int>(std::floor(cx - r)));
        int x1 = std::min(width_ - 1, static_cast<int>(std::ceil(cx + r)));
        int y0 = std::max(0, static_cast<int>(std::floor(cy - r)));
        int y1 = std::min(height_ - 1, static_cast<int>(std::ceil(cy + r)));
        double r2 = r * r;
        for (int y = y0; y <= y1; ++y) {
            for (int x = x0; x <= x1; ++x) {
                double dx = x - cx;
                double dy = y - cy;
                if (dx * dx + dy * dy <= r2) {
                    setPixel(x, y, val);
                }
            }
        }
    }

    void strokeCircle(double cx, double cy, double r, uint8_t val, double thickness = 1.5) {
        int steps = std::max(64, static_cast<int>(2.0 * M_PI * r * 2.0));
        double halfT = thickness * 0.5;
        for (int i = 0; i < steps; ++i) {
            double a = (static_cast<double>(i) / steps) * 2.0 * M_PI;
            double px = cx + std::cos(a) * r;
            double py = cy + std::sin(a) * r;
            fillCircle(px, py, halfT, val);
        }
    }

    void writePGM(const std::string& path) const {
        std::ofstream out(path);
        out << "P2\n" << width_ << " " << height_ << "\n255\n";
        for (int y = 0; y < height_; ++y) {
            for (int x = 0; x < width_; ++x) {
                out << static_cast<int>(pixels_[y * width_ + x]) << (x + 1 == width_ ? "\n" : " ");
            }
        }
    }

    void printAscii(int cols = 72, int rows = 20) const {
        const std::string ramp = "@%#*+=-:. ";
        for (int r = 0; r < rows; ++r) {
            int sy = std::min(height_ - 1, (r * height_) / rows);
            for (int c = 0; c < cols; ++c) {
                int sx = std::min(width_ - 1, (c * width_) / cols);
                uint8_t v = pixels_[sy * width_ + sx];
                size_t idx = std::min(ramp.size() - 1, static_cast<size_t>((v / 256.0) * ramp.size()));
                std::cout << ramp[idx];
            }
            std::cout << "\n";
        }
    }

private:
    int width_;
    int height_;
    std::vector<uint8_t> pixels_;
};

class MoonFormationCppSim {
public:
    MoonFormationCppSim() {
        std::mt19937 rngPatches(202);
        std::uniformreal_distribution<double> u01(0.0, 1.0);
        for (int i = 0; i < 20; ++i) {
            patches_.push_back({
                (u01(rngPatches) - 0.5) * M_PI * 1.6,
                (u01(rngPatches) - 0.5) * M_PI * 0.75,
                0.08 + u01(rngPatches) * 0.15,
                u01(rngPatches) * M_PI * 2.0
            });
        }

        std::mt19937 rngDebris(303);
        for (int i = 0; i < 150; ++i) {
            debris_.push_back({
                u01(rngDebris) * M_PI * 2.0,
                0.2 + u01(rngDebris) * 0.85,
                0.4 + u01(rngDebris) * 0.8,
                1.2 + u01(rngDebris) * 2.4,
                u01(rngDebris) > 0.85,
                (u01(rngDebris) - 0.5) * 0.16
            });
        }

        std::mt19937 rngCraters(505);
        for (int i = 0; i < 14; ++i) {
            craters_.push_back({
                (u01(rngCraters) - 0.5) * 1.0,
                (u01(rngCraters) - 0.5) * 1.0,
                0.08 + u01(rngCraters) * 0.12,
                0.25 + u01(rngCraters) * 0.25
            });
        }
    }

    void renderFrame(BWCanvas& canvas, double timelinePos, double simTime, int w, int h) const {
        canvas.clear(255);
        int stageIdx = std::min(5, static_cast<int>(std::floor(timelinePos / UNITS_PER_STAGE)));
        double frac = std::fmod(timelinePos, UNITS_PER_STAGE) / UNITS_PER_STAGE;
        double minDim = std::min(w, h);
        double cx = w * 0.5;
        double cy = h * 0.5;

        if (stageIdx == 0) {
            drawSphere(canvas, cx, cy, minDim * 0.24, simTime * 0.4, "proto", simTime);
        } else if (stageIdx == 1) {
            double earthR = minDim * 0.21;
            double theiaR = minDim * 0.11;
            double hitX = cx - earthR * 0.55;
            double hitY = cy + earthR * 0.35;
            double approach = std::min(1.0, frac / 0.45);
            double impact = std::max(0.0, (frac - 0.45) / 0.55);
            double startX = hitX - minDim * 0.42;
            double startY = hitY + minDim * 0.22;
            double tx = (frac < 0.45) ? (startX + (hitX - startX) * approach) : (hitX + impact * earthR * 0.1);
            double ty = (frac < 0.45) ? (startY + (hitY - startY) * approach) : (hitY + impact * earthR * 0.04);

            drawSphere(canvas, cx + earthR * 0.16, cy - earthR * 0.06, earthR, simTime * 0.6,
                       frac > 0.4 ? "hot" : "proto", simTime);
            drawSphere(canvas, tx, ty, theiaR, -simTime * 0.9, "hot", simTime);
            if (frac >= 0.4) {
                canvas.strokeCircle(hitX, hitY, minDim * (0.08 + impact * 0.36), 0, 2.0);
            }
        } else if (stageIdx == 2) {
            double earthR = minDim * 0.18;
            double innerRx = earthR * 1.25;
            double outerRx = std::min(w * 0.44, minDim * 0.5);
            drawRing(canvas, cx, cy, innerRx, outerRx, -0.32, 0.35, false, simTime);
            drawSphere(canvas, cx, cy, earthR, simTime * 0.75, "hot", simTime);
        } else if (stageIdx == 3) {
            double earthR = minDim * 0.18;
            double innerRx = earthR * 1.25;
            double outerRx = std::min(w * 0.44, minDim * 0.48);
            double tilt = -0.30;
            double squashY = 0.34;
            drawRing(canvas, cx, cy, innerRx, outerRx, tilt, squashY, true, simTime);
            drawSphere(canvas, cx, cy, earthR, simTime * 0.55, "cooling", simTime);

            double ang = -0.3 + frac * 0.7 + simTime * 0.15;
            double mx = cx + std::cos(ang) * outerRx * 0.96 * std::cos(tilt);
            double my = cy + std::cos(ang) * outerRx * 0.96 * std::sin(tilt) +
                        std::sin(ang) * outerRx * squashY * 0.96;
            drawMoon(canvas, mx, my, minDim * (0.045 + frac * 0.015), false);
        } else if (stageIdx == 4) {
            double earthR = minDim * 0.21;
            double moonR = minDim * 0.068;
            double ex = cx + minDim * 0.05;
            double ey = cy;
            double ang = 2.4 + frac * 0.6 + std::sin(simTime * 0.4) * 0.06;
            double mx = ex + std::cos(ang) * minDim * 0.25;
            double my = ey + std::sin(ang) * minDim * 0.11;
            drawSphere(canvas, ex, ey, earthR, simTime * 0.4, "early-cooled", simTime);
            drawMoon(canvas, mx, my, moonR, true);
        } else {
            double earthR = minDim * 0.22;
            double moonR = minDim * 0.065;
            double ex = cx + minDim * 0.05;
            double ey = cy;
            double ang = 2.5 + frac * 0.6 + std::sin(simTime * 0.35) * 0.05;
            double mx = ex + std::cos(ang) * minDim * 0.27;
            double my = ey + std::sin(ang) * minDim * 0.12;
            drawSphere(canvas, ex, ey, earthR, simTime * 0.35, "present", simTime);
            drawMoon(canvas, mx, my, moonR, true);
        }
    }

private:
    std::vector<Patch> patches_;
    std::vector<Debris> debris_;
    std::vector<Crater> craters_;

    void drawSphere(BWCanvas& canvas, double cx, double cy, double r, double rot,
                    const std::string& style, double t) const {
        uint8_t baseTone = (style == "present") ? 225 : ((style == "early-cooled") ? 205 : ((style == "hot") ? 95 : 42));
        canvas.fillCircle(cx, cy, r, baseTone);

        if (style == "present") {
            canvas.fillCircle(cx - r * 0.25, cy - r * 0.15, r * 0.24, 65);
            canvas.fillCircle(cx + r * 0.22, cy - r * 0.08, r * 0.26, 85);
            canvas.fillCircle(cx + r * 0.12, cy + r * 0.28, r * 0.18, 105);
        } else if (style == "early-cooled") {
            canvas.fillCircle(cx - r * 0.2, cy - r * 0.1, r * 0.18, 165);
            canvas.fillCircle(cx + r * 0.22, cy + r * 0.15, r * 0.15, 165);
        } else {
            double brightFactor = (style == "hot") ? 0.9 : ((style == "cooling") ? 0.45 : 0.7);
            for (const auto& p : patches_) {
                double lonWrap = std::fmod(p.lon + rot + M_PI, 2.0 * M_PI) - M_PI;
                if (std::cos(lonWrap) > -0.2) {
                    double px = cx + std::sin(lonWrap) * std::cos(p.lat) * r * 0.75;
                    double py = cy + std::sin(p.lat) * r * 0.75;
                    double pulse = 0.75 + 0.25 * std::sin(t * 2.5 + p.phase);
                    double pr = r * p.rad * pulse;
                    int val = std::min(255, static_cast<int>(baseTone + 110 * brightFactor * pulse));
                    canvas.fillCircle(px, py, pr, static_cast<uint8_t>(val));
                }
            }
        }

        canvas.strokeCircle(cx, cy, r, 0, 1.5);
    }

    void drawMoon(BWCanvas& canvas, double cx, double cy, double r, bool cratered) const {
        canvas.fillCircle(cx, cy, r, 212);
        if (cratered) {
            for (const auto& c : craters_) {
                canvas.fillCircle(cx + c.dx * r * 0.75, cy + c.dy * r * 0.75, std::max(1.5, c.r * r), 130);
            }
        }
        canvas.strokeCircle(cx, cy, r, 0, 1.2);
    }

    void drawRing(BWCanvas& canvas, double cx, double cy, double innerRx, double outerRx,
                  double tilt, double squashY, bool banded, double t) const {
        double cosT = std::cos(tilt);
        double sinT = std::sin(tilt);
        int ringCount = banded ? 5 : 8;
        for (int i = 0; i < ringCount; ++i) {
            double f = static_cast<double>(i) / std::max(1, ringCount - 1);
            double rx = innerRx + f * (outerRx - innerRx);
            double ry = rx * squashY;
            int steps = 120;
            for (int s = 0; s < steps; ++s) {
                double a = (static_cast<double>(s) / steps) * 2.0 * M_PI;
                double lx = std::cos(a) * rx;
                double ly = std::sin(a) * ry;
                double px = cx + lx * cosT - ly * sinT;
                double py = cy + lx * sinT + ly * cosT;
                canvas.setPixel(static_cast<int>(std::round(px)), static_cast<int>(std::round(py)), 90);
            }
        }

        for (const auto& item : debris_) {
            double rx = innerRx + item.normR * (outerRx - innerRx);
            double ry = rx * squashY;
            double ang = item.angle + t * item.speed * 0.35;
            double lx = std::cos(ang) * rx;
            double ly = std::sin(ang) * ry + item.yOff * ry;
            double px = cx + lx * cosT - ly * sinT;
            double py = cy + lx * sinT + ly * cosT;
            canvas.fillCircle(px, py, item.size * (item.isRock ? 0.9 : 0.55), item.isRock ? 0 : 110);
        }
    }
};

int main(int argc, char* argv[]) {
    int stageSelect = -1;
    if (argc > 1) {
        stageSelect = std::atoi(argv[1]);
    }

    MoonFormationCppSim sim;
    const int w = 480;
    const int h = 320;
    BWCanvas canvas(w, h);

    if (stageSelect >= 1 && stageSelect <= 6) {
        double pos = (stageSelect - 1) * UNITS_PER_STAGE + 25.0;
        sim.renderFrame(canvas, pos, 1.5, w, h);
        std::string filename = "stage_0" + std::to_string(stageSelect) + ".pgm";
        canvas.writePGM(filename);
        std::cout << "Stage 0" << stageSelect << ": " << STAGES[stageSelect - 1].title << "\n";
        std::cout << STAGES[stageSelect - 1].description << "\n";
        canvas.printAscii(72, 20);
        std::cout << "Saved " << filename << "\n";
        return 0;
    }

    for (size_t i = 0; i < STAGES.size(); ++i) {
        double pos = i * UNITS_PER_STAGE + 25.0;
        sim.renderFrame(canvas, pos, 1.5 + i * 0.4, w, h);
        std::string filename = "stage_0" + std::to_string(i + 1) + ".pgm";
        canvas.writePGM(filename);
        std::cout << "=== Stage 0" << (i + 1) << ": " << STAGES[i].title << " ===\n";
        canvas.printAscii(72, 18);
    }

    return 0;
}

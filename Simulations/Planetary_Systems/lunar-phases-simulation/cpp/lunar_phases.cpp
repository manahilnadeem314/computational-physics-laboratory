/**
 * Lunar Phases — Observation Notes (C++17 Interactive Simulation)
 *
 * Top-down orbit geometry and Earth-view lunar phase simulation over a 29.53-day synodic cycle.
 * Zero external dependencies — compiles cleanly with any C++17 compiler (g++, clang++, MSVC).
 */

#include <algorithm>
#include <chrono>
#include <cmath>
#include <iomanip>
#include <iostream>
#include <sstream>
#include <string>
#include <thread>
#include <vector>

constexpr double PI = 3.14159265358979323846;
constexpr double SYNODIC_DAYS = 29.530588;

struct PhaseInfo {
    std::string id;
    std::string name;
    std::string short_name;
    double angle;
    std::string note;
};

const std::vector<PhaseInfo> PHASES = {
    {"new", "New Moon", "New", 0.0,
     "The Moon is nearly between the Sun and Earth, with its sunlit half turned away from Earth."},
    {"wax-crescent", "Waxing Crescent", "Wax. Crescent", 45.0,
     "A narrow lit arc appears along the right edge (Northern Hemisphere view) as the Moon moves ahead of the Sun."},
    {"first-qtr", "First Quarter", "First Quarter", 90.0,
     "The Sun, Earth, and Moon form about a 90 deg angle, showing half of the Moon's Earth-facing side illuminated."},
    {"wax-gibbous", "Waxing Gibbous", "Wax. Gibbous", 135.0,
     "More than half of the visible face is sunlit and still growing toward Full Moon."},
    {"full", "Full Moon", "Full", 180.0,
     "The Moon is roughly opposite the Sun from Earth, so its near side is fully lit."},
    {"wan-gibbous", "Waning Gibbous", "Wan. Gibbous", 225.0,
     "Past Full Moon, illumination decreases while more than half of the near side remains lit."},
    {"third-qtr", "Third Quarter", "Third Quarter", 270.0,
     "Three-quarters of the cycle is complete; half of the visible disk is lit on the opposite side from First Quarter."},
    {"wan-crescent", "Waning Crescent", "Wan. Crescent", 315.0,
     "A thin crescent remains before the cycle returns to New Moon."}
};

double norm_angle(double deg) {
    double m = std::fmod(deg, 360.0);
    return (m < 0.0) ? (m + 360.0) : m;
}

double illumination_frac(double angle_deg) {
    double rad = norm_angle(angle_deg) * PI / 180.0;
    return (1.0 - std::cos(rad)) / 2.0;
}

double cycle_day(double angle_deg) {
    return (norm_angle(angle_deg) / 360.0) * SYNODIC_DAYS;
}

struct AngleDescription {
    std::string name;
    std::string trend;
    std::string note;
};

AngleDescription describe_angle(double angle_deg) {
    double a = norm_angle(angle_deg);
    const PhaseInfo* nearest = &PHASES[0];
    double best = 360.0;
    for (const auto& p : PHASES) {
        double d = std::abs(a - p.angle);
        if (d > 180.0) d = 360.0 - d;
        if (d < best) {
            best = d;
            nearest = &p;
        }
    }

    std::string name = nearest->name;
    if (a < 3.0 || a > 357.0) name = "New Moon";
    else if (std::abs(a - 90.0) < 2.5) name = "First Quarter";
    else if (std::abs(a - 180.0) < 2.5) name = "Full Moon";
    else if (std::abs(a - 270.0) < 2.5) name = "Third Quarter";
    else if (a > 3.0 && a < 87.5) name = "Waxing Crescent";
    else if (a >= 87.5 && a < 177.5) name = "Waxing Gibbous";
    else if (a > 182.5 && a < 267.5) name = "Waning Gibbous";
    else if (a >= 272.5 && a < 357.0) name = "Waning Crescent";

    std::string trend = "New / Full Alignment";
    if (a > 0.0 && a < 180.0) trend = "Waxing";
    else if (a > 180.0 && a < 360.0) trend = "Waning";

    return {name, trend, nearest->note};
}

std::vector<std::string> render_orbit_grid(double angle_deg, bool show_rays) {
    const int W = 45;
    const int H = 19;
    std::vector<std::string> grid(H, std::string(W, ' '));

    const int cx = 24;
    const int cy = 9;
    const double rx = 14.0;
    const double ry = 7.0;

    // Sunlight rays from left
    if (show_rays) {
        for (int y = 2; y < H - 2; y += 4) {
            for (int x = 4; x < W - 2; x += 3) {
                grid[y][x] = '-';
            }
        }
    }

    // Sun on left
    grid[cy - 1][1] = '(';
    grid[cy][0] = 'S';
    grid[cy][1] = 'U';
    grid[cy][2] = 'N';
    grid[cy + 1][1] = '(';

    // Orbit ring
    for (int deg = 0; deg < 360; deg += 5) {
        double r = deg * PI / 180.0;
        int ox = static_cast<int>(std::round(cx - std::cos(r) * rx));
        int oy = static_cast<int>(std::round(cy - std::sin(r) * ry));
        if (oy >= 0 && oy < H && ox >= 0 && ox < W) {
            grid[oy][ox] = '.';
        }
    }

    // Earth at center
    grid[cy][cx - 1] = '(';
    grid[cy][cx] = 'E';
    grid[cy][cx + 1] = ')';

    // Moon position (counter-clockwise from left = 0 deg)
    double rad = norm_angle(angle_deg) * PI / 180.0;
    int mx = static_cast<int>(std::round(cx - std::cos(rad) * rx));
    int my = static_cast<int>(std::round(cy - std::sin(rad) * ry));
    if (my >= 0 && my < H && mx >= 1 && mx < W - 1) {
        grid[my][mx - 1] = '[';
        grid[my][mx] = 'M';
        grid[my][mx + 1] = ']';
    }

    return grid;
}

std::vector<std::string> render_earth_moon_grid(double angle_deg) {
    const int W = 31;
    const int H = 15;
    std::vector<std::string> grid(H, std::string(W, ' '));

    const double cx = (W - 1) / 2.0;
    const double cy = (H - 1) / 2.0;
    const double R = 6.5;

    double a = norm_angle(angle_deg);
    double rad = a * PI / 180.0;
    double cos_a = std::cos(rad);
    bool is_waxing = (a > 0.0 && a < 180.0);
    bool is_waning = (a > 180.0 && a < 360.0);

    for (int y = 0; y < H; ++y) {
        for (int x = 0; x < W; ++x) {
            // Adjust horizontal scale by ~0.5 to compensate for terminal character aspect ratio
            double dx = (x - cx) * 0.5;
            double dy = (y - cy);
            double dist = std::hypot(dx, dy);
            if (dist <= R) {
                double max_x = std::sqrt(std::max(0.0, R * R - dy * dy));
                double terminator_x = cos_a * max_x;
                bool lit = false;
                if (std::abs(a - 180.0) < 0.5) {
                    lit = true;
                } else if (is_waxing) {
                    lit = (dx >= terminator_x);
                } else if (is_waning) {
                    lit = (dx <= -terminator_x);
                }
                grid[y][x] = lit ? '@' : '.';
            }
        }
    }
    return grid;
}

void render_dashboard(double angle_deg, bool show_rays) {
    double a = norm_angle(angle_deg);
    double day = cycle_day(a);
    double illum = illumination_frac(a) * 100.0;
    AngleDescription info = describe_angle(a);

    auto orbit = render_orbit_grid(a, show_rays);
    auto earth_view = render_earth_moon_grid(a);

    std::cout << "\n================================================================================\n";
    std::cout << " LUNAR PHASES — OBSERVATION NOTES   |   Day "
              << std::fixed << std::setprecision(1) << day << " / " << SYNODIC_DAYS
              << " d   |   Angle: " << a << " deg\n";
    std::cout << "================================================================================\n";
    std::cout << "   ORBIT PLANE (TOP VIEW, SUN ON LEFT)       |      VIEW FROM EARTH (" << info.trend << ")\n";
    std::cout << "---------------------------------------------+----------------------------------\n";

    int max_rows = std::max(orbit.size(), earth_view.size());
    for (int r = 0; r < max_rows; ++r) {
        std::string left = (r < static_cast<int>(orbit.size())) ? orbit[r] : std::string(45, ' ');
        std::string right = (r < static_cast<int>(earth_view.size())) ? earth_view[r] : std::string(31, ' ');
        std::cout << left << "|  " << right << "\n";
    }

    std::cout << "---------------------------------------------+----------------------------------\n";
    std::cout << " Phase: " << info.name
              << "   |   Illuminated: " << std::fixed << std::setprecision(1) << illum << "%"
              << "   |   Trend: " << info.trend << "\n";
    std::cout << " Note:  " << info.note << "\n";
    std::cout << "================================================================================\n";
}

void print_help() {
    std::cout << "\nCommands:\n"
              << "  a <deg>   Set orbit angle in degrees (0 - 360), e.g. 'a 90'\n"
              << "  s <deg>   Step forward by <deg> degrees (default 15), e.g. 's' or 's 45'\n"
              << "  p <0-7>   Jump to one of the 8 primary phases:\n"
              << "              0: New Moon (0 deg)        4: Full Moon (180 deg)\n"
              << "              1: Wax. Crescent (45 deg)  5: Wan. Gibbous (225 deg)\n"
              << "              2: First Quarter (90 deg)  6: Third Quarter (270 deg)\n"
              << "              3: Wax. Gibbous (135 deg)  7: Wan. Crescent (315 deg)\n"
              << "  play [n]  Animate n steps (default 8 steps of 45 deg)\n"
              << "  r         Toggle sunlight rays on/off\n"
              << "  h         Show this command list\n"
              << "  q         Quit\n";
}

int main() {
    double angle_deg = 45.0;
    bool show_rays = true;

    render_dashboard(angle_deg, show_rays);
    print_help();

    std::string line;
    while (true) {
        std::cout << "\n> ";
        if (!std::getline(std::cin, line)) break;

        std::istringstream iss(line);
        std::string cmd;
        if (!(iss >> cmd)) continue;

        if (cmd == "q" || cmd == "quit" || cmd == "exit") {
            break;
        } else if (cmd == "h" || cmd == "help") {
            print_help();
        } else if (cmd == "r") {
            show_rays = !show_rays;
            render_dashboard(angle_deg, show_rays);
        } else if (cmd == "a") {
            double val = 0.0;
            if (iss >> val) {
                angle_deg = norm_angle(val);
                render_dashboard(angle_deg, show_rays);
            } else {
                std::cout << "Usage: a <angle_in_degrees>\n";
            }
        } else if (cmd == "s") {
            double step = 15.0;
            iss >> step;
            angle_deg = norm_angle(angle_deg + step);
            render_dashboard(angle_deg, show_rays);
        } else if (cmd == "p") {
            int idx = -1;
            if (iss >> idx && idx >= 0 && idx < static_cast<int>(PHASES.size())) {
                angle_deg = PHASES[idx].angle;
                render_dashboard(angle_deg, show_rays);
            } else {
                std::cout << "Usage: p <0..7>\n";
            }
        } else if (cmd == "play") {
            int steps = 8;
            iss >> steps;
            steps = std::max(1, std::min(36, steps));
            for (int i = 0; i < steps; ++i) {
                angle_deg = norm_angle(angle_deg + 45.0);
                render_dashboard(angle_deg, show_rays);
                std::this_thread::sleep_for(std::chrono::milliseconds(350));
            }
        } else {
            std::cout << "Unknown command '" << cmd << "'. Type 'h' for help.\n";
        }
    }

    return 0;
}

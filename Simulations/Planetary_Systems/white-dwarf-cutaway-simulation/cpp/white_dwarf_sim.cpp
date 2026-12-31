#include <algorithm>
#include <cmath>
#include <iomanip>
#include <iostream>
#include <map>
#include <sstream>
#include <string>
#include <utility>
#include <vector>

struct Vec3 {
    double x;
    double y;
    double z;
};

struct Face {
    int a;
    int b;
    int c;
};

struct Mesh {
    std::vector<Vec3> vertices;
    std::vector<Face> faces;
};

struct SimulationState {
    std::string mode = "cutaway"; // "cutaway" or "full"
    bool paused = false;
    double crystal = 78.0;        // 10.0 to 100.0 (%)
    double temp = 24500.0;        // 8000.0 to 50000.0 (K)
    double mass = 0.84;           // 0.20 to 1.40 (M_sun)
    double cutaway_angle = 115.0; // 30.0 to 180.0 (deg)
    double speed = 1.0;           // 0.0 to 3.0 (x)
    double rotation_y = 0.55;
    double rotation_x = 0.22;
    double pulse_time = 0.0;
};

static Vec3 normalize(const Vec3& v) {
    double len = std::hypot(v.x, v.y, v.z);
    if (len == 0.0) return {0.0, 0.0, 0.0};
    return {v.x / len, v.y / len, v.z / len};
}

static int get_midpoint(
    int i1,
    int i2,
    std::vector<Vec3>& vertices,
    std::map<std::pair<int, int>, int>& cache
) {
    std::pair<int, int> key = (i1 < i2) ? std::make_pair(i1, i2) : std::make_pair(i2, i1);
    auto it = cache.find(key);
    if (it != cache.end()) {
        return it->second;
    }

    const Vec3& v1 = vertices[i1];
    const Vec3& v2 = vertices[i2];
    Vec3 mid = normalize({
        (v1.x + v2.x) * 0.5,
        (v1.y + v2.y) * 0.5,
        (v1.z + v2.z) * 0.5
    });

    int idx = static_cast<int>(vertices.size());
    vertices.push_back(mid);
    cache[key] = idx;
    return idx;
}

static Mesh build_core_mesh(int subdivisions = 2) {
    const double t = (1.0 + std::sqrt(5.0)) / 2.0;
    std::vector<Vec3> raw_verts = {
        {-1.0, t, 0.0}, {1.0, t, 0.0}, {-1.0, -t, 0.0}, {1.0, -t, 0.0},
        {0.0, -1.0, t}, {0.0, 1.0, t}, {0.0, -1.0, -t}, {0.0, 1.0, -t},
        {t, 0.0, -1.0}, {t, 0.0, 1.0}, {-t, 0.0, -1.0}, {-t, 0.0, 1.0}
    };

    Mesh mesh;
    mesh.vertices.reserve(raw_verts.size());
    for (const auto& v : raw_verts) {
        mesh.vertices.push_back(normalize(v));
    }

    mesh.faces = {
        {0, 11, 5}, {0, 5, 1}, {0, 1, 7}, {0, 7, 10}, {0, 10, 11},
        {1, 5, 9}, {5, 11, 4}, {11, 10, 2}, {10, 7, 6}, {7, 1, 8},
        {3, 9, 4}, {3, 4, 2}, {3, 2, 6}, {3, 6, 8}, {3, 8, 9},
        {4, 9, 5}, {2, 4, 11}, {6, 2, 10}, {8, 6, 7}, {9, 8, 1}
    };

    std::map<std::pair<int, int>, int> mid_cache;
    for (int s = 0; s < subdivisions; ++s) {
        std::vector<Face> next_faces;
        next_faces.reserve(mesh.faces.size() * 4);
        for (const auto& f : mesh.faces) {
            int ab = get_midpoint(f.a, f.b, mesh.vertices, mid_cache);
            int bc = get_midpoint(f.b, f.c, mesh.vertices, mid_cache);
            int ca = get_midpoint(f.c, f.a, mesh.vertices, mid_cache);
            next_faces.push_back({f.a, ab, ca});
            next_faces.push_back({f.b, bc, ab});
            next_faces.push_back({f.c, ca, bc});
            next_faces.push_back({ab, bc, ca});
        }
        mesh.faces = std::move(next_faces);
    }

    return mesh;
}

static Vec3 rotate_point(const Vec3& p, double rot_x, double rot_y) {
    double cos_y = std::cos(rot_y);
    double sin_y = std::sin(rot_y);
    double x1 = p.x * cos_y + p.z * sin_y;
    double z1 = -p.x * sin_y + p.z * cos_y;

    double cos_x = std::cos(rot_x);
    double sin_x = std::sin(rot_x);
    double y2 = p.y * cos_x - z1 * sin_x;
    double z2 = p.y * sin_x + z1 * cos_x;

    return {x1, y2, z2};
}

static double compute_mean_density_e6(double mass) {
    return 0.22 + std::pow(mass, 2.05) * 1.75;
}

static std::string classify_core_phase(double crystal_pct) {
    if (crystal_pct >= 75.0) return "BCC CRYSTAL LATTICE";
    if (crystal_pct >= 40.0) return "PARTIAL CRYSTALLIZATION";
    return "COULOMB LIQUID / PLASMA";
}

static void step_simulation(SimulationState& state, double dt) {
    double clamped_dt = std::clamp(dt, 0.0, 0.05);
    if (!state.paused) {
        state.rotation_y += clamped_dt * 0.45 * state.speed;
        state.pulse_time += clamped_dt * state.speed;
    }
}

static void render_ascii_cutaway(const SimulationState& state, const Mesh& mesh, int cols = 61, int rows = 25) {
    double mass_scale = 0.86 + (1.4 - state.mass) * 0.16;
    double outer_r = std::min(cols * 0.42, rows * 0.44) * mass_scale;
    double shell_inner_r = outer_r * 0.78;
    double core_r = outer_r * 0.56;
    double cx = (cols - 1) * 0.5;
    double cy = (rows - 1) * 0.5;

    std::vector<std::string> grid(rows, std::string(cols, ' '));
    const double pi = 3.14159265358979323846;
    double wedge_rad = state.cutaway_angle * pi / 180.0;
    double start_ang = -0.42 * pi;
    double end_ang = start_ang + wedge_rad;

    auto angle_in_wedge = [&](double ang) {
        auto wrap = [&](double a) {
            while (a < -pi) a += 2.0 * pi;
            while (a > pi) a -= 2.0 * pi;
            return a;
        };
        double diff = wrap(ang - start_ang);
        return diff >= 0.0 && diff <= wedge_rad;
    };

    for (int r = 0; r < rows; ++r) {
        for (int c = 0; c < cols; ++c) {
            double dx = (c - cx) * 0.62;
            double dy = (r - cy);
            double dist = std::hypot(dx, dy);
            double ang = std::atan2(dy, dx);

            bool in_cut = (state.mode == "cutaway") && angle_in_wedge(ang) && dist <= outer_r * 1.02;
            if (in_cut) {
                if (dist <= core_r) {
                    grid[r][c] = '#';
                } else if (dist <= outer_r && dist >= shell_inner_r) {
                    grid[r][c] = '+';
                } else {
                    grid[r][c] = '.';
                }
            } else if (dist <= outer_r) {
                grid[r][c] = (dist > outer_r * 0.85) ? '@' : '*';
            }
        }
    }

    // Project rotating core vertices onto ASCII grid
    for (const auto& v : mesh.vertices) {
        Vec3 rot = rotate_point({v.x * core_r, v.y * core_r, v.z * core_r}, state.rotation_x, state.rotation_y);
        if (rot.z < 0.0) continue;
        int col = static_cast<int>(std::round(cx + rot.x / 0.62));
        int row = static_cast<int>(std::round(cy + rot.y));
        if (row >= 0 && row < rows && col >= 0 && col < cols) {
            double dx = (col - cx) * 0.62;
            double dy = (row - cy);
            double ang = std::atan2(dy, dx);
            if (state.mode == "full" || angle_in_wedge(ang)) {
                grid[row][col] = 'O';
            }
        }
    }

    std::cout << "\n--- WHITE DWARF (" << state.mode << ") ---\n";
    for (const auto& line : grid) {
        std::cout << line << "\n";
    }
}

int main() {
    Mesh core_mesh = build_core_mesh(2);
    SimulationState state;

    for (int step = 0; step < 6; ++step) {
        step_simulation(state, 0.033);
    }

    double density_e6 = compute_mean_density_e6(state.mass);
    std::string phase = classify_core_phase(state.crystal);

    std::cout << "MEAN DENSITY : " << std::fixed << std::setprecision(2) << density_e6 << "e6 g/cm^3\n";
    std::cout << "CORE PHASE   : " << phase << "\n";
    std::cout << "TEMPERATURE  : " << static_cast<int>(state.temp) << " K\n";
    std::cout << "MASS         : " << std::setprecision(2) << state.mass << " M_sun\n";
    std::cout << "MESH VERTS   : " << core_mesh.vertices.size() << ", FACES: " << core_mesh.faces.size() << "\n";

    render_ascii_cutaway(state, core_mesh);
    return 0;
}

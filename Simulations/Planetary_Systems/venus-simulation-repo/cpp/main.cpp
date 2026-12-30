#include <algorithm>
#include <cmath>
#include <cstdint>
#include <fstream>
#include <iostream>
#include <string>
#include <vector>

namespace venus {

struct Vec3 {
    float x, y, z;
};

static inline float clamp01(float v) {
    return std::max(0.0f, std::min(1.0f, v));
}

static inline float hash3(float x, float y, float z) {
    float n = std::sin(x * 127.1f + y * 311.7f + z * 74.7f) * 43758.5453123f;
    return n - std::floor(n);
}

static float noise3D(float x, float y, float z) {
    int ix = static_cast<int>(std::floor(x));
    int iy = static_cast<int>(std::floor(y));
    int iz = static_cast<int>(std::floor(z));

    float fx = x - static_cast<float>(ix);
    float fy = y - static_cast<float>(iy);
    float fz = z - static_cast<float>(iz);

    float ux = fx * fx * (3.0f - 2.0f * fx);
    float uy = fy * fy * (3.0f - 2.0f * fy);
    float uz = fz * fz * (3.0f - 2.0f * fz);

    float n000 = hash3(static_cast<float>(ix), static_cast<float>(iy), static_cast<float>(iz));
    float n100 = hash3(static_cast<float>(ix + 1), static_cast<float>(iy), static_cast<float>(iz));
    float n010 = hash3(static_cast<float>(ix), static_cast<float>(iy + 1), static_cast<float>(iz));
    float n110 = hash3(static_cast<float>(ix + 1), static_cast<float>(iy + 1), static_cast<float>(iz));
    float n001 = hash3(static_cast<float>(ix), static_cast<float>(iy), static_cast<float>(iz + 1));
    float n101 = hash3(static_cast<float>(ix + 1), static_cast<float>(iy), static_cast<float>(iz + 1));
    float n011 = hash3(static_cast<float>(ix), static_cast<float>(iy + 1), static_cast<float>(iz + 1));
    float n111 = hash3(static_cast<float>(ix + 1), static_cast<float>(iy + 1), static_cast<float>(iz + 1));

    float nx00 = n000 + (n100 - n000) * ux;
    float nx10 = n010 + (n110 - n010) * ux;
    float nx01 = n001 + (n101 - n001) * ux;
    float nx11 = n011 + (n111 - n011) * ux;

    float nxy0 = nx00 + (nx10 - nx00) * uy;
    float nxy1 = nx01 + (nx11 - nx01) * uy;

    return nxy0 + (nxy1 - nxy0) * uz;
}

static float fbm3D(float x, float y, float z, int octaves = 4) {
    float val = 0.0f;
    float amp = 0.5f;
    float freq = 1.0f;
    for (int i = 0; i < octaves; ++i) {
        val += amp * noise3D(x * freq, y * freq, z * freq);
        freq *= 2.05f;
        amp *= 0.5f;
    }
    return val;
}

static float ridged3D(float x, float y, float z, int octaves = 3) {
    float sum = 0.0f;
    float amp = 0.5f;
    float freq = 1.0f;
    for (int i = 0; i < octaves; ++i) {
        float n = 1.0f - std::fabs(noise3D(x * freq, y * freq, z * freq) * 2.0f - 1.0f);
        sum += n * n * amp;
        freq *= 2.1f;
        amp *= 0.5f;
    }
    return sum;
}

struct SimulationConfig {
    int width = 512;
    int height = 256;
    std::string mode = "radar"; // "radar" or "relief"
    bool clouds = false;
    float rotationRate = -0.06f;
    float sunAngleDeg = 38.0f;
    float limbGlow = 0.75f;
    std::string outputPath = "venus_surface.ppm";
};

static void renderVenusEquirectangular(const SimulationConfig& cfg) {
    const float pi = 3.14159265358979323846f;
    std::vector<uint8_t> pixels(static_cast<size_t>(cfg.width) * cfg.height * 3, 0);

    float sunRad = cfg.sunAngleDeg * (pi / 180.0f);
    Vec3 sunDir{std::sin(sunRad), 0.28f, std::cos(sunRad)};
    float sLen = std::sqrt(sunDir.x * sunDir.x + sunDir.y * sunDir.y + sunDir.z * sunDir.z);
    sunDir.x /= sLen;
    sunDir.y /= sLen;
    sunDir.z /= sLen;

    for (int y = 0; y < cfg.height; ++y) {
        float v = static_cast<float>(y) / static_cast<float>(cfg.height - 1);
        float phi = (1.0f - v) * pi;
        float sinPhi = std::sin(phi);
        float cosPhi = std::cos(phi);

        for (int x = 0; x < cfg.width; ++x) {
            float u = static_cast<float>(x) / static_cast<float>(cfg.width);
            float theta = u * 2.0f * pi + cfg.rotationRate * 0.5f;

            Vec3 n{
                sinPhi * std::cos(theta),
                cosPhi,
                sinPhi * std::sin(theta)
            };

            float base = fbm3D(n.x * 2.6f, n.y * 2.6f, n.z * 2.6f, 4);
            float ridges = ridged3D(n.x * 4.0f + base * 1.3f, n.y * 4.0f, n.z * 4.0f - base * 1.1f, 3);

            float riftWave = std::sin(theta * 2.0f + base * 4.0f) * 0.16f;
            float riftFactor = clamp01(1.0f - std::fabs(n.y - riftWave) / 0.24f);

            float tesseraField = fbm3D(n.x * 3.1f + 4.5f, n.y * 3.1f - 2.1f, n.z * 3.1f + 1.7f, 3);
            float tesseraMask = std::pow(clamp01((tesseraField - 0.52f) / 0.48f), 1.4f);

            float basinField = noise3D(n.x * 5.0f - 3.2f, n.y * 5.0f + 1.8f, n.z * 5.0f - 4.4f);
            float basinMask = basinField < 0.24f ? (0.24f - basinField) / 0.24f : 0.0f;

            float ret = clamp01(
                base * 0.58f + ridges * 0.35f + tesseraMask * 0.42f - basinMask * 0.45f - riftFactor * 0.15f
            );

            float r, g, b;
            if (cfg.mode == "relief") {
                r = 42.0f + ret * 213.0f;
                g = 34.0f + std::pow(ret, 0.95f) * 204.0f;
                b = 18.0f + std::pow(ret, 1.6f) * 145.0f;
            } else {
                r = 56.0f + ret * 199.0f;
                g = 22.0f + std::pow(ret, 1.15f) * 182.0f;
                b = 6.0f + std::pow(ret, 2.2f) * 86.0f;
            }

            if (cfg.clouds) {
                float chevron = std::sin(theta * 2.0f + cosPhi * 3.2f) * 0.12f;
                float cNoise = fbm3D(
                    sinPhi * std::cos(theta + chevron) * 3.0f,
                    cosPhi * 5.2f,
                    sinPhi * std::sin(theta + chevron) * 3.0f,
                    3
                );
                float alpha = clamp01((cNoise - 0.34f) * 1.55f) * 0.42f;
                r = r * (1.0f - alpha) + 246.0f * alpha;
                g = g * (1.0f - alpha) + 214.0f * alpha;
                b = b * (1.0f - alpha) + 148.0f * alpha;
            }

            float ndotl = clamp01(n.x * sunDir.x + n.y * sunDir.y + n.z * sunDir.z);
            float shade = 0.32f + 0.88f * ndotl;
            float polarLimb = std::pow(std::fabs(cosPhi), 2.5f) * cfg.limbGlow * 35.0f;

            size_t idx = (static_cast<size_t>(y) * cfg.width + x) * 3;
            pixels[idx + 0] = static_cast<uint8_t>(clamp01((r * shade + polarLimb) / 255.0f) * 255.0f);
            pixels[idx + 1] = static_cast<uint8_t>(clamp01((g * shade + polarLimb) / 255.0f) * 255.0f);
            pixels[idx + 2] = static_cast<uint8_t>(clamp01((b * shade + polarLimb) / 255.0f) * 255.0f);
        }
    }

    std::ofstream out(cfg.outputPath, std::ios::binary);
    out << "P6\n" << cfg.width << " " << cfg.height << "\n255\n";
    out.write(reinterpret_cast<const char*>(pixels.data()), static_cast<std::streamsize>(pixels.size()));
}

} // namespace venus

int main(int argc, char** argv) {
    venus::SimulationConfig cfg;
    for (int i = 1; i < argc; ++i) {
        std::string arg = argv[i];
        if (arg == "--relief") cfg.mode = "relief";
        else if (arg == "--radar") cfg.mode = "radar";
        else if (arg == "--clouds") cfg.clouds = true;
        else if (arg == "--rotation" && i + 1 < argc) cfg.rotationRate = std::stof(argv[++i]);
        else if (arg == "--sun" && i + 1 < argc) cfg.sunAngleDeg = std::stof(argv[++i]);
        else if (arg == "--limb" && i + 1 < argc) cfg.limbGlow = std::stof(argv[++i]);
        else if (arg == "--out" && i + 1 < argc) cfg.outputPath = argv[++i];
    }

    venus::renderVenusEquirectangular(cfg);
    std::cout << "Generated " << cfg.outputPath
              << " (mode=" << cfg.mode
              << ", clouds=" << (cfg.clouds ? "on" : "off")
              << ", rotation=" << cfg.rotationRate
              << ", sun=" << cfg.sunAngleDeg << ")\n";
    return 0;
}

/**
 * Binary Black Hole Inspiral & Merger Visualization (C++17 / OpenGL 3.3 + GLFW)
 * ---------------------------------------------------------------------------
 * Real-time GPU gravitational raymarching, quadrupole-inspired radiation reaction,
 * relativistic Doppler beaming, and gravitational-wave strain h+(t) output.
 *
 * Controls:
 *   - Left-drag: Orbit camera
 *   - Scroll wheel: Zoom in/out
 *   - SPACE: Play / Pause
 *   - R: Reset simulation
 *   - W: Toggle gravitational wave ripples
 *   - 1 / 2 / 3 / 4: Speed (0.5x, 1x, 2x, 4x)
 *   - Q / A: Increase / Decrease Black Hole 1 Mass
 *   - E / D: Increase / Decrease Black Hole 2 Mass
 *   - Z / X: Decrease / Increase Initial Separation
 */

#include <GLFW/glfw3.h>
#include <algorithm>
#include <cmath>
#include <cstdio>
#include <cstdlib>
#include <deque>
#include <iostream>
#include <string>
#include <vector>

// Minimal OpenGL 3.3 Core function loader via glfwGetProcAddress
#ifndef GL_FRAGMENT_SHADER
#define GL_FRAGMENT_SHADER 0x8B30
#define GL_VERTEX_SHADER 0x8B31
#define GL_COMPILE_STATUS 0x8B81
#define GL_LINK_STATUS 0x8B82
#define GL_ARRAY_BUFFER 0x8892
#define GL_STATIC_DRAW 0x88E4
#endif

typedef char GLchar;
typedef ptrdiff_t GLsizeiptr;

static GLuint (*pglCreateShader)(GLenum) = nullptr;
static void (*pglShaderSource)(GLuint, GLsizei, const GLchar* const*, const GLint*) = nullptr;
static void (*pglCompileShader)(GLuint) = nullptr;
static void (*pglGetShaderiv)(GLuint, GLenum, GLint*) = nullptr;
static void (*pglGetShaderInfoLog)(GLuint, GLsizei, GLsizei*, GLchar*) = nullptr;
static GLuint (*pglCreateProgram)(void) = nullptr;
static void (*pglAttachShader)(GLuint, GLuint) = nullptr;
static void (*pglLinkProgram)(GLuint) = nullptr;
static void (*pglGetProgramiv)(GLuint, GLenum, GLint*) = nullptr;
static void (*pglGetProgramInfoLog)(GLuint, GLsizei, GLsizei*, GLchar*) = nullptr;
static void (*pglUseProgram)(GLuint) = nullptr;
static GLint (*pglGetUniformLocation)(GLuint, const GLchar*) = nullptr;
static void (*pglUniform1f)(GLint, GLfloat) = nullptr;
static void (*pglUniform2f)(GLint, GLfloat, GLfloat) = nullptr;
static void (*pglUniform3f)(GLint, GLfloat, GLfloat, GLfloat) = nullptr;
static void (*pglGenVertexArrays)(GLsizei, GLuint*) = nullptr;
static void (*pglBindVertexArray)(GLuint) = nullptr;
static void (*pglGenBuffers)(GLsizei, GLuint*) = nullptr;
static void (*pglBindBuffer)(GLenum, GLuint) = nullptr;
static void (*pglBufferData)(GLenum, GLsizeiptr, const void*, GLenum) = nullptr;
static void (*pglEnableVertexAttribArray)(GLuint) = nullptr;
static void (*pglVertexAttribPointer)(GLuint, GLint, GLenum, GLboolean, GLsizei, const void*) = nullptr;

template <typename T>
static void loadProc(T& fn, const char* name) {
    fn = reinterpret_cast<T>(glfwGetProcAddress(name));
}

static bool initGLFunctions() {
    loadProc(pglCreateShader, "glCreateShader");
    loadProc(pglShaderSource, "glShaderSource");
    loadProc(pglCompileShader, "glCompileShader");
    loadProc(pglGetShaderiv, "glGetShaderiv");
    loadProc(pglGetShaderInfoLog, "glGetShaderInfoLog");
    loadProc(pglCreateProgram, "glCreateProgram");
    loadProc(pglAttachShader, "glAttachShader");
    loadProc(pglLinkProgram, "glLinkProgram");
    loadProc(pglGetProgramiv, "glGetProgramiv");
    loadProc(pglGetProgramInfoLog, "glGetProgramInfoLog");
    loadProc(pglUseProgram, "glUseProgram");
    loadProc(pglGetUniformLocation, "glGetUniformLocation");
    loadProc(pglUniform1f, "glUniform1f");
    loadProc(pglUniform2f, "glUniform2f");
    loadProc(pglUniform3f, "glUniform3f");
    loadProc(pglGenVertexArrays, "glGenVertexArrays");
    loadProc(pglBindVertexArray, "glBindVertexArray");
    loadProc(pglGenBuffers, "glGenBuffers");
    loadProc(pglBindBuffer, "glBindBuffer");
    loadProc(pglBufferData, "glBufferData");
    loadProc(pglEnableVertexAttribArray, "glEnableVertexAttribArray");
    loadProc(pglVertexAttribPointer, "glVertexAttribPointer");
    return pglCreateShader && pglCreateProgram && pglGenVertexArrays;
}

static const char* kVertexShader = R"(#version 330 core
layout(location = 0) in vec2 aPosition;
out vec2 vUv;
void main() {
    vUv = aPosition * 0.5 + 0.5;
    gl_Position = vec4(aPosition, 0.0, 1.0);
}
)";

static const char* kFragmentShader = R"(#version 330 core
in vec2 vUv;
out vec4 fragColor;

uniform vec2 uResolution;
uniform float uTime;
uniform float uPhase;
uniform vec3 uCamPos;
uniform vec3 uCamTarget;
uniform float uFov;
uniform vec3 uPosA;
uniform vec3 uPosB;
uniform float uRsA;
uniform float uRsB;
uniform float uMerged;
uniform float uMergerBlend;
uniform float uRingdownAmp;
uniform float uBurstRadius;
uniform float uBurstStrength;
uniform float uShowWaves;

float hash13(vec3 p) {
    p = fract(p * 0.1031);
    p += dot(p, p.zyx + 31.32);
    return fract((p.x + p.y) * p.z);
}

vec3 hash33(vec3 p) {
    p = fract(p * vec3(0.1031, 0.1030, 0.0973));
    p += dot(p, p.yxz + 33.33);
    return fract((p.xxy + p.yxx) * p.zyx);
}

float noise3(vec3 p) {
    vec3 i = floor(p), f = fract(p);
    f = f * f * (3.0 - 2.0 * f);
    float a = hash13(i + vec3(0,0,0)), b = hash13(i + vec3(1,0,0));
    float c = hash13(i + vec3(0,1,0)), d = hash13(i + vec3(1,1,0));
    float e = hash13(i + vec3(0,0,1)), f1 = hash13(i + vec3(1,0,1));
    float g = hash13(i + vec3(0,1,1)), h = hash13(i + vec3(1,1,1));
    return mix(
        mix(mix(a, b, f.x), mix(c, d, f.x), f.y),
        mix(mix(e, f1, f.x), mix(g, h, f.x), f.y),
        f.z
    );
}

float fbm(vec3 p) {
    float v = 0.0, amp = 0.5;
    for (int i = 0; i < 4; i++) {
        v += amp * noise3(p);
        p = p * 2.03 + vec3(17.1, 31.7, 11.3);
        amp *= 0.5;
    }
    return v;
}

vec3 starLayer(vec3 dir, float scale, float density, float brightness) {
    vec3 p = dir * scale, cell = floor(p), local = fract(p) - 0.5, rnd = hash33(cell);
    if (rnd.x > density) return vec3(0.0);
    vec3 offset = (rnd - 0.5) * 0.68;
    float d = length(local - offset), size = mix(0.018, 0.052, rnd.y);
    float core = smoothstep(size, 0.0, d);
    float halo = exp(-d * 22.0) * 0.22;
    float twinkle = 0.68 + 0.32 * sin(uTime * (0.75 + rnd.z * 2.2) + rnd.y * 31.0);
    vec3 c = mix(vec3(0.65, 0.78, 1.0), vec3(1.0, 0.82, 0.62), rnd.z);
    c = mix(c, vec3(1.0), 0.45);
    float glint = pow(max(0.0, 1.0 - d / (size * 2.8)), 8.0) * step(0.88, rnd.y) * 0.35;
    return c * (core * core + halo + glint) * brightness * twinkle * (0.56 + 0.44 * rnd.y);
}

vec3 sampleSky(vec3 dir) {
    dir = normalize(dir);
    vec3 galN = normalize(vec3(0.36, 0.84, -0.40));
    float lat = dot(dir, galN), band = exp(-lat * lat * 13.0), halo = exp(-lat * lat * 3.4);
    float n1 = fbm(dir * 3.4 + vec3(1.2, 4.5, 2.1));
    float n2 = fbm(dir * 8.2 - vec3(3.1, 1.7, 5.4));
    float dust = smoothstep(0.39, 0.72, n2) * exp(-lat * lat * 40.0);
    vec3 col = vec3(0.006, 0.009, 0.018);
    vec3 nebulaWarm = vec3(0.14, 0.10, 0.18) * band * n1;
    vec3 nebulaCool = vec3(0.05, 0.11, 0.24) * halo * (0.4 + 0.6 * n1);
    col += (nebulaWarm + nebulaCool) * (1.0 - 0.72 * dust);
    col += vec3(0.22, 0.26, 0.36) * pow(band, 1.6) * smoothstep(0.32, 0.85, n1) * (1.0 - 0.85 * dust);
    col += starLayer(dir, 55.0, 0.14, 1.65);
    col += starLayer(dir, 115.0, 0.18, 1.05);
    col += starLayer(dir, 220.0, 0.22, 0.55);
    return col;
}

float smin(float a, float b, float k) {
    float h = clamp(0.5 + 0.5 * (b - a) / k, 0.0, 1.0);
    return mix(b, a, h) - k * h * (1.0 - h);
}

void main() {
    vec2 ndc = (vUv * 2.0 - 1.0);
    ndc.x *= uResolution.x / max(uResolution.y, 1.0);
    vec3 fwd = normalize(uCamTarget - uCamPos), worldUp = vec3(0, 1, 0);
    vec3 right = normalize(cross(fwd, worldUp)), up = cross(right, fwd);
    vec3 rayPos = uCamPos, rayDir = normalize(fwd + (ndc.x * right + ndc.y * up) * uFov);

    const int STEPS = 124;
    bool captured = false;
    float nearA = 1e5, nearB = 1e5, minBridge = 1e5, photonGlow = 0.0, waveGlow = 0.0, doppler = 0.0;
    vec3 velA = normalize(vec3(-uPosA.z, 0.0, uPosA.x) + vec3(1e-5, 0, 0));
    vec3 velB = normalize(vec3(-uPosB.z, 0.0, uPosB.x) + vec3(-1e-5, 0, 0));

    for (int i = 0; i < STEPS; i++) {
        vec3 toA = uPosA - rayPos, toB = uPosB - rayPos;
        float dA = length(toA), dB = length(toB);
        float rA = uRsA, rB = uRsB;
        if (uMerged > 0.5) {
            float nrm = length(toA) > 1e-4 ? toA.y / length(toA) : 0.0;
            rA *= 1.0 + uRingdownAmp * cos(2.0 * atan(toA.z, toA.x) - uPhase * 2.0) * (1.0 - nrm * nrm);
        }
        float surfA = dA - rA, surfB = uMerged > 0.5 ? 1e4 : dB - rB;
        float bridge = smin(surfA, surfB, mix(0.06, max(rA, rB) * 0.9, uMergerBlend));
        nearA = min(nearA, dA / max(rA, 0.01));
        if (uMerged < 0.5) nearB = min(nearB, dB / max(rB, 0.01));
        minBridge = min(minBridge, bridge);
        if (bridge <= 0.0) { captured = true; break; }

        float nearest = uMerged > 0.5 ? dA : min(dA, dB);
        float ds = clamp(nearest * 0.10, 0.025, 0.22);
        float shellA = exp(-abs(dA - rA * 1.52) * 5.0 / max(rA, 0.15));
        float betaA = clamp(sqrt(rA / max(2.0 * length(uPosA) + rA, 0.5)) * 0.55, 0.0, 0.62);
        float beamA = 1.0 / max(0.34, 1.0 - betaA * dot(-rayDir, velA));
        photonGlow += shellA * ds * 0.56 * mix(1.0, beamA, 0.65);
        doppler += shellA * ds * (beamA - 1.0);

        if (uMerged < 0.5) {
            float shellB = exp(-abs(dB - rB * 1.52) * 5.0 / max(rB, 0.15));
            float betaB = clamp(sqrt(rB / max(2.0 * length(uPosB) + rB, 0.5)) * 0.55, 0.0, 0.62);
            float beamB = 1.0 / max(0.34, 1.0 - betaB * dot(-rayDir, velB));
            photonGlow += shellB * ds * 0.56 * mix(1.0, beamB, 0.65);
            doppler += shellB * ds * (beamB - 1.0);
        }

        if (uShowWaves > 0.5) {
            float plane = abs(rayPos.y), rad = length(rayPos.xz), th = atan(rayPos.z, rayPos.x);
            float phase = 2.0 * th - uPhase * 2.0 + rad * 1.28;
            waveGlow += max(0.0, cos(phase)) * exp(-plane * 1.8) * exp(-rad * 0.11) * smoothstep(1.0, 2.6, rad) * ds * 0.045;
        }

        vec3 accel = vec3(0.0);
        float r2a = max(dot(toA, toA), rA * rA * 0.7), invA = inversesqrt(r2a);
        accel += (toA * invA) * (1.5 * rA / r2a) * (1.0 + 1.25 * rA * invA);
        if (uMerged < 0.5) {
            float r2b = max(dot(toB, toB), rB * rB * 0.7), invB = inversesqrt(r2b);
            accel += (toB * invB) * (1.5 * rB / r2b) * (1.0 + 1.25 * rB * invB);
        }
        if (uShowWaves > 0.5) {
            float rad = length(rayPos.xz) + 0.5, th = atan(rayPos.z, rayPos.x);
            float hplus = 0.010 * cos(2.0 * th - uPhase * 2.0 + rad * 1.25) / sqrt(rad);
            accel.xz += normalize(rayPos.xz + vec2(1e-4)) * hplus;
        }
        rayDir = normalize(rayDir + accel * ds);
        rayPos += rayDir * ds;
        if (dot(rayPos, rayPos) > 42.0 * 42.0) break;
    }

    vec3 col = captured ? vec3(0.0) : sampleSky(rayDir);
    if (!captured) {
        float ringA = exp(-max(0.0, nearA - 1.02) * 3.5);
        float ringB = uMerged < 0.5 ? exp(-max(0.0, nearB - 1.02) * 3.5) : 0.0;
        float bridgeGlow = exp(-max(0.0, minBridge) * 5.2) * uMergerBlend;
        col *= 1.0 + 0.7 * (ringA + ringB) + 1.12 * bridgeGlow;
        vec3 base = mix(vec3(0.76, 0.88, 1.0), vec3(1.0, 0.82, 0.62), clamp(-doppler * 1.2 + 0.35, 0.0, 1.0));
        vec3 blue = vec3(0.61, 0.82, 1.0);
        vec3 rim = mix(base, blue, clamp(doppler * 1.45, 0.0, 0.82));
        col += rim * photonGlow * 0.82 + vec3(0.83, 0.91, 1.0) * bridgeGlow * 0.36;
        if (uShowWaves > 0.5) col += vec3(0.34, 0.57, 0.95) * waveGlow;
        if (uBurstStrength > 0.001) {
            float t = -uCamPos.y / (rayDir.y + (abs(rayDir.y) < 0.001 ? 0.001 : 0.0));
            if (t > 0.0 && t < 40.0) {
                vec3 hit = uCamPos + rayDir * t;
                float rr = length(hit.xz);
                float pulse = exp(-pow((rr - uBurstRadius) * 1.4, 2.0));
                col += vec3(0.55, 0.76, 1.0) * pulse * uBurstStrength * 0.75;
            }
        }
    }
    col = col / (1.0 + col * 0.42);
    col = pow(max(col, vec3(0.0)), vec3(0.94));
    vec2 v = vUv * (1.0 - vUv.yx);
    col *= pow(max(v.x * v.y * 16.0, 0.0001), 0.14);
    fragColor = vec4(col, 1.0);
}
)";

struct SimState {
    double massA = 36.0;
    double massB = 29.0;
    double sepFactor = 1.00;
    bool running = true;
    double speed = 1.0;
    bool showWaves = true;

    double yaw = 0.28, pitch = 0.56, distance = 12.2;
    double targetYaw = 0.28, targetPitch = 0.56, targetDistance = 12.2;
    bool dragging = false;
    double lastX = 0.0, lastY = 0.0;

    double simTime = 0.0;
    double phase = 0.0;
    double separation = 4.6;
    bool merged = false;
    double ringdownTime = 0.0;
    double burstRadius = 0.0;
    double burstStrength = 0.0;

    void reset() {
        simTime = 0.0;
        phase = 0.0;
        separation = 4.6 * sepFactor;
        merged = false;
        ringdownTime = 0.0;
        burstRadius = 0.0;
        burstStrength = 0.0;
    }
};

static SimState gSim;

static GLuint compileShader(GLenum type, const char* src) {
    GLuint sh = pglCreateShader(type);
    pglShaderSource(sh, 1, &src, nullptr);
    pglCompileShader(sh);
    GLint ok = 0;
    pglGetShaderiv(sh, GL_COMPILE_STATUS, &ok);
    if (!ok) {
        char log[2048];
        pglGetShaderInfoLog(sh, sizeof(log), nullptr, log);
        std::cerr << "Shader error:\n" << log << std::endl;
        std::exit(1);
    }
    return sh;
}

int main() {
    if (!glfwInit()) return 1;
    glfwWindowHint(GLFW_CONTEXT_VERSION_MAJOR, 3);
    glfwWindowHint(GLFW_CONTEXT_VERSION_MINOR, 3);
    glfwWindowHint(GLFW_OPENGL_PROFILE, GLFW_OPENGL_CORE_PROFILE);

    GLFWwindow* window = glfwCreateWindow(1280, 800, "Binary Black Hole Merger (C++ / OpenGL)", nullptr, nullptr);
    if (!window) {
        glfwTerminate();
        return 1;
    }
    glfwMakeContextCurrent(window);
    glfwSwapInterval(1);

    if (!initGLFunctions()) {
        std::cerr << "Failed to load OpenGL 3.3 functions.\n";
        return 1;
    }

    glfwSetMouseButtonCallback(window, [](GLFWwindow* w, int button, int action, int) {
        if (button == GLFW_MOUSE_BUTTON_LEFT) {
            gSim.dragging = (action == GLFW_PRESS);
            glfwGetCursorPos(w, &gSim.lastX, &gSim.lastY);
        }
    });
    glfwSetCursorPosCallback(window, [](GLFWwindow*, double x, double y) {
        if (!gSim.dragging) return;
        double dx = x - gSim.lastX;
        double dy = y - gSim.lastY;
        gSim.lastX = x;
        gSim.lastY = y;
        gSim.targetYaw -= dx * 0.006;
        gSim.targetPitch = std::max(0.04, std::min(1.48, gSim.targetPitch + dy * 0.0055));
    });
    glfwSetScrollCallback(window, [](GLFWwindow*, double, double yoffset) {
        double factor = (yoffset < 0.0) ? 1.07 : 0.93;
        gSim.targetDistance = std::max(4.6, std::min(22.0, gSim.targetDistance * factor));
    });
    glfwSetKeyCallback(window, [](GLFWwindow*, int key, int, int action, int) {
        if (action != GLFW_PRESS) return;
        if (key == GLFW_KEY_SPACE) gSim.running = !gSim.running;
        else if (key == GLFW_KEY_R) gSim.reset();
        else if (key == GLFW_KEY_W) gSim.showWaves = !gSim.showWaves;
        else if (key == GLFW_KEY_1) gSim.speed = 0.5;
        else if (key == GLFW_KEY_2) gSim.speed = 1.0;
        else if (key == GLFW_KEY_3) gSim.speed = 2.0;
        else if (key == GLFW_KEY_4) gSim.speed = 4.0;
        else if (key == GLFW_KEY_Q) { gSim.massA = std::min(80.0, gSim.massA + 1.0); gSim.reset(); }
        else if (key == GLFW_KEY_A) { gSim.massA = std::max(10.0, gSim.massA - 1.0); gSim.reset(); }
        else if (key == GLFW_KEY_E) { gSim.massB = std::min(80.0, gSim.massB + 1.0); gSim.reset(); }
        else if (key == GLFW_KEY_D) { gSim.massB = std::max(10.0, gSim.massB - 1.0); gSim.reset(); }
        else if (key == GLFW_KEY_Z) { gSim.sepFactor = std::max(0.55, gSim.sepFactor - 0.05); gSim.reset(); }
        else if (key == GLFW_KEY_X) { gSim.sepFactor = std::min(1.35, gSim.sepFactor + 0.05); gSim.reset(); }
    });

    GLuint vs = compileShader(GL_VERTEX_SHADER, kVertexShader);
    GLuint fs = compileShader(GL_FRAGMENT_SHADER, kFragmentShader);
    GLuint prog = pglCreateProgram();
    pglAttachShader(prog, vs);
    pglAttachShader(prog, fs);
    pglLinkProgram(prog);

    float quad[] = {-1.f, -1.f, 1.f, -1.f, -1.f, 1.f, -1.f, 1.f, 1.f, -1.f, 1.f, 1.f};
    GLuint vao = 0, vbo = 0;
    pglGenVertexArrays(1, &vao);
    pglBindVertexArray(vao);
    pglGenBuffers(1, &vbo);
    pglBindBuffer(GL_ARRAY_BUFFER, vbo);
    pglBufferData(GL_ARRAY_BUFFER, sizeof(quad), quad, GL_STATIC_DRAW);
    pglEnableVertexAttribArray(0);
    pglVertexAttribPointer(0, 2, GL_FLOAT, GL_FALSE, 0, nullptr);

    gSim.reset();
    double lastTime = glfwGetTime();

    while (!glfwWindowShouldClose(window)) {
        double now = glfwGetTime();
        double dt = std::min(std::max(now - lastTime, 0.0), 0.05);
        lastTime = now;

        double total = gSim.massA + gSim.massB;
        double eta = (gSim.massA * gSim.massB) / (total * total);
        double rsABase = 0.46 * (gSim.massA / 36.0);
        double rsBBase = 0.46 * (gSim.massB / 36.0);

        double alpha = std::min(1.0, dt * 8.0);
        gSim.yaw += (gSim.targetYaw - gSim.yaw) * alpha;
        gSim.pitch += (gSim.targetPitch - gSim.pitch) * alpha;
        gSim.distance += (gSim.targetDistance - gSim.distance) * alpha;

        if (gSim.running) {
            double t = dt * gSim.speed;
            gSim.simTime += t;
            double contact = (rsABase + rsBBase) * 1.15;
            if (!gSim.merged) {
                double safe = std::max(gSim.separation, contact * 0.92);
                double massNorm = total / 65.0;
                double k = 6.2 * (eta / 0.247) * std::pow(massNorm, 1.35);
                gSim.separation -= (k / std::pow(safe, 3.0)) * t;
                double omega = 15.5 * std::sqrt(massNorm) / std::pow(safe, 1.5) * (1.0 + 0.45 * (rsABase + rsBBase) / safe);
                gSim.phase += omega * t;
                if (gSim.separation <= contact) {
                    gSim.separation = 0.0;
                    gSim.merged = true;
                    gSim.ringdownTime = 0.0;
                    gSim.burstRadius = (rsABase + rsBBase) * 1.2;
                    gSim.burstStrength = 1.0;
                }
            } else {
                gSim.ringdownTime += t;
                double qnm = 18.0 * std::sqrt(total / 65.0);
                gSim.phase += qnm * 0.5 * t;
                gSim.burstRadius += t * 7.5;
                gSim.burstStrength = std::max(0.0, gSim.burstStrength - t * 0.55);
            }
        }

        float camX = static_cast<float>(gSim.distance * std::cos(gSim.pitch) * std::sin(gSim.yaw));
        float camY = static_cast<float>(gSim.distance * std::sin(gSim.pitch));
        float camZ = static_cast<float>(gSim.distance * std::cos(gSim.pitch) * std::cos(gSim.yaw));

        float posA[3] = {0.f, 0.f, 0.f};
        float posB[3] = {0.f, 0.f, 0.f};
        float rsA = static_cast<float>(rsABase);
        float rsB = static_cast<float>(rsBBase);
        float blend = 0.f, ringAmp = 0.f;

        if (gSim.merged) {
            rsA = static_cast<float>(std::sqrt(rsABase * rsABase + rsBBase * rsBBase) * 1.10);
            rsB = 0.001f;
            blend = 1.0f;
            ringAmp = static_cast<float>(0.13 * std::exp(-gSim.ringdownTime * 1.55));
        } else {
            double ra = gSim.separation * (gSim.massB / total);
            double rb = gSim.separation * (gSim.massA / total);
            posA[0] = static_cast<float>(std::cos(gSim.phase) * ra);
            posA[2] = static_cast<float>(std::sin(gSim.phase) * ra);
            posB[0] = static_cast<float>(-std::cos(gSim.phase) * rb);
            posB[2] = static_cast<float>(-std::sin(gSim.phase) * rb);
            double thresh = 2.45 * (rsABase + rsBBase);
            if (gSim.separation < thresh) {
                blend = static_cast<float>(std::max(0.0, std::min(1.0, 1.0 - (gSim.separation - (rsABase + rsBBase) * 1.15) / (thresh - (rsABase + rsBBase) * 1.15))));
            }
        }

        int fbw = 1, fbh = 1;
        glfwGetFramebufferSize(window, &fbw, &fbh);
        glViewport(0, 0, fbw, fbh);

        char title[200];
        std::snprintf(title, sizeof(title),
                      "Binary Black Hole Merger (C++) | M1: %.0f M_sun, M2: %.0f M_sun | Phase: %s | Speed: %.1fx",
                      gSim.massA, gSim.massB, gSim.merged ? "RINGDOWN" : "INSPIRAL", gSim.speed);
        glfwSetWindowTitle(window, title);

        pglUseProgram(prog);
        pglBindVertexArray(vao);
        pglUniform2f(pglGetUniformLocation(prog, "uResolution"), static_cast<float>(fbw), static_cast<float>(fbh));
        pglUniform1f(pglGetUniformLocation(prog, "uTime"), static_cast<float>(gSim.simTime));
        pglUniform1f(pglGetUniformLocation(prog, "uPhase"), static_cast<float>(gSim.phase));
        pglUniform3f(pglGetUniformLocation(prog, "uCamPos"), camX, camY, camZ);
        pglUniform3f(pglGetUniformLocation(prog, "uCamTarget"), 0.f, 0.f, 0.f);
        pglUniform1f(pglGetUniformLocation(prog, "uFov"), 0.68f);
        pglUniform3f(pglGetUniformLocation(prog, "uPosA"), posA[0], posA[1], posA[2]);
        pglUniform3f(pglGetUniformLocation(prog, "uPosB"), posB[0], posB[1], posB[2]);
        pglUniform1f(pglGetUniformLocation(prog, "uRsA"), rsA);
        pglUniform1f(pglGetUniformLocation(prog, "uRsB"), rsB);
        pglUniform1f(pglGetUniformLocation(prog, "uMerged"), gSim.merged ? 1.f : 0.f);
        pglUniform1f(pglGetUniformLocation(prog, "uMergerBlend"), blend);
        pglUniform1f(pglGetUniformLocation(prog, "uRingdownAmp"), ringAmp);
        pglUniform1f(pglGetUniformLocation(prog, "uBurstRadius"), static_cast<float>(gSim.burstRadius));
        pglUniform1f(pglGetUniformLocation(prog, "uBurstStrength"), static_cast<float>(gSim.burstStrength));
        pglUniform1f(pglGetUniformLocation(prog, "uShowWaves"), gSim.showWaves ? 1.f : 0.f);

        glDrawArrays(GL_TRIANGLES, 0, 6);
        glfwSwapBuffers(window);
        glfwPollEvents();
    }

    glfwTerminate();
    return 0;
}

/**
 * Jupiter 3D Planet Simulation (C++17 / OpenGL 3.3 Core / GLFW / GLM)
 * Native desktop port of the WebGL procedural GLSL Jupiter shader, atmospheric halo,
 * deep-space starfield, damped spherical camera, and interactive controls.
 */

#define GL_GLEXT_PROTOTYPES
#include <GLFW/glfw3.h>
#include <glm/glm.hpp>
#include <glm/gtc/matrix_transform.hpp>
#include <glm/gtc/type_ptr.hpp>

#include <algorithm>
#include <cmath>
#include <cstdio>
#include <iostream>
#include <random>
#include <string>
#include <vector>

constexpr float PI = 3.14159265358979323846f;

// ---------------------------------------------------------------------------
// Simulation & Camera State
// ---------------------------------------------------------------------------

struct SimulationState {
    int width = 1280;
    int height = 800;

    bool autoRotate = true;
    float rotationSpeed = 1.0f;
    float sunAzimuthDeg = -46.0f;
    float sunElevationDeg = 28.0f;
    bool showAtmosphere = true;

    float time = 0.0f;
    float planetSpin = 0.0f;

    float radius = 3.15f;
    float phi = PI * 0.5f;
    float theta = 0.0f;

    float desiredRadius = 3.15f;
    float desiredPhi = PI * 0.5f;
    float desiredTheta = 0.0f;

    glm::vec3 lookAt{0.0f, 0.0f, 0.0f};
    glm::vec3 desiredLookAt{0.0f, 0.0f, 0.0f};

    bool isDragging = false;
    double prevX = 0.0;
    double prevY = 0.0;
};

static SimulationState gState;

glm::vec3 computeSunDirection() {
    float az = glm::radians(gState.sunAzimuthDeg);
    float el = glm::radians(gState.sunElevationDeg);
    float cosEl = std::cos(el);
    return glm::normalize(glm::vec3(
        std::sin(az) * cosEl,
        std::sin(el),
        std::cos(az) * cosEl
    ));
}

glm::vec3 sphericalToCartesian(float radius, float phi, float theta) {
    float sinPhi = std::sin(phi);
    return glm::vec3(
        radius * sinPhi * std::sin(theta),
        radius * std::cos(phi),
        radius * sinPhi * std::cos(theta)
    );
}

void applyCameraPreset(int preset) {
    if (preset == 1) {
        gState.desiredLookAt = glm::vec3(0.0f, 0.0f, 0.0f);
        gState.desiredRadius = 3.15f;
        gState.desiredPhi = PI * 0.5f;
        gState.desiredTheta = 0.0f;
    } else if (preset == 2) {
        gState.desiredLookAt = glm::vec3(0.16f, -0.24f, 0.0f);
        gState.desiredRadius = 2.05f;
        gState.desiredPhi = PI * 0.58f;
        gState.desiredTheta = 0.36f - gState.planetSpin;
    } else if (preset == 3) {
        gState.desiredLookAt = glm::vec3(0.0f, 0.22f, 0.0f);
        gState.desiredRadius = 2.65f;
        gState.desiredPhi = PI * 0.22f;
        gState.desiredTheta = 0.0f;
    } else if (preset == 4) {
        gState.autoRotate = true;
        gState.desiredLookAt = glm::vec3(0.0f, 0.0f, 0.0f);
        gState.desiredRadius = 3.35f;
        gState.desiredPhi = PI * 0.48f;
        gState.desiredTheta = 0.25f;
    }
}

void updateWindowTitle(GLFWwindow* window) {
    char title[256];
    std::snprintf(
        title, sizeof(title),
        "JUPITER 3D | Rot: %s (%.2fx) | Sun Az: %.0f deg El: %+.0f deg | Atmo: %s | [1-4] Views [Space] Pause",
        gState.autoRotate ? "ON" : "OFF",
        gState.rotationSpeed,
        gState.sunAzimuthDeg,
        gState.sunElevationDeg,
        gState.showAtmosphere ? "ON" : "OFF"
    );
    glfwSetWindowTitle(window, title);
}

// ---------------------------------------------------------------------------
// GLFW Callbacks
// ---------------------------------------------------------------------------

void framebufferSizeCallback(GLFWwindow*, int width, int height) {
    gState.width = std::max(width, 1);
    gState.height = std::max(height, 1);
    glViewport(0, 0, gState.width, gState.height);
}

void mouseButtonCallback(GLFWwindow* window, int button, int action, int) {
    if (button == GLFW_MOUSE_BUTTON_LEFT) {
        if (action == GLFW_PRESS) {
            gState.isDragging = true;
            glfwGetCursorPos(window, &gState.prevX, &gState.prevY);
        } else if (action == GLFW_RELEASE) {
            gState.isDragging = false;
        }
    }
}

void cursorPosCallback(GLFWwindow*, double xpos, double ypos) {
    if (!gState.isDragging) return;
    double dx = xpos - gState.prevX;
    double dy = ypos - gState.prevY;
    gState.prevX = xpos;
    gState.prevY = ypos;

    gState.desiredTheta -= static_cast<float>(dx) * 0.0065f;
    gState.desiredPhi = std::clamp(
        gState.desiredPhi - static_cast<float>(dy) * 0.0065f,
        0.12f,
        PI - 0.12f
    );
}

void scrollCallback(GLFWwindow*, double, double yoffset) {
    float zoomFactor = 1.0f - static_cast<float>(yoffset) * 0.08f;
    gState.desiredRadius = std::clamp(gState.desiredRadius * zoomFactor, 1.45f, 8.0f);
}

void keyCallback(GLFWwindow* window, int key, int, int action, int) {
    if (action != GLFW_PRESS && action != GLFW_REPEAT) return;

    if (key == GLFW_KEY_ESCAPE && action == GLFW_PRESS) {
        glfwSetWindowShouldClose(window, GLFW_TRUE);
    } else if (key == GLFW_KEY_SPACE && action == GLFW_PRESS) {
        gState.autoRotate = !gState.autoRotate;
    } else if (key == GLFW_KEY_UP) {
        gState.rotationSpeed = std::min(4.0f, gState.rotationSpeed + 0.1f);
    } else if (key == GLFW_KEY_DOWN) {
        gState.rotationSpeed = std::max(0.0f, gState.rotationSpeed - 0.1f);
    } else if (key == GLFW_KEY_LEFT) {
        gState.sunAzimuthDeg = std::max(-165.0f, gState.sunAzimuthDeg - 5.0f);
    } else if (key == GLFW_KEY_RIGHT) {
        gState.sunAzimuthDeg = std::min(165.0f, gState.sunAzimuthDeg + 5.0f);
    } else if (key == GLFW_KEY_W) {
        gState.sunElevationDeg = std::min(75.0f, gState.sunElevationDeg + 5.0f);
    } else if (key == GLFW_KEY_S) {
        gState.sunElevationDeg = std::max(-45.0f, gState.sunElevationDeg - 5.0f);
    } else if (key == GLFW_KEY_A && action == GLFW_PRESS) {
        gState.showAtmosphere = !gState.showAtmosphere;
    } else if (key == GLFW_KEY_1 && action == GLFW_PRESS) {
        applyCameraPreset(1);
    } else if (key == GLFW_KEY_2 && action == GLFW_PRESS) {
        applyCameraPreset(2);
    } else if (key == GLFW_KEY_3 && action == GLFW_PRESS) {
        applyCameraPreset(3);
    } else if (key == GLFW_KEY_4 && action == GLFW_PRESS) {
        applyCameraPreset(4);
    }
    updateWindowTitle(window);
}

// ---------------------------------------------------------------------------
// Shader Compilation Utilities
// ---------------------------------------------------------------------------

GLuint compileShader(GLenum type, const char* source) {
    GLuint shader = glCreateShader(type);
    glShaderSource(shader, 1, &source, nullptr);
    glCompileShader(shader);

    GLint success = 0;
    glGetShaderiv(shader, GL_COMPILE_STATUS, &success);
    if (!success) {
        char infoLog[1024];
        glGetShaderInfoLog(shader, sizeof(infoLog), nullptr, infoLog);
        std::cerr << "Shader compilation error:\n" << infoLog << std::endl;
    }
    return shader;
}

GLuint createShaderProgram(const char* vsSource, const char* fsSource) {
    GLuint vs = compileShader(GL_VERTEX_SHADER, vsSource);
    GLuint fs = compileShader(GL_FRAGMENT_SHADER, fsSource);

    GLuint program = glCreateProgram();
    glAttachShader(program, vs);
    glAttachShader(program, fs);
    glLinkProgram(program);

    GLint success = 0;
    glGetProgramiv(program, GL_LINK_STATUS, &success);
    if (!success) {
        char infoLog[1024];
        glGetProgramInfoLog(program, sizeof(infoLog), nullptr, infoLog);
        std::cerr << "Program link error:\n" << infoLog << std::endl;
    }

    glDeleteShader(vs);
    glDeleteShader(fs);
    return program;
}

// ---------------------------------------------------------------------------
// Geometry Construction
// ---------------------------------------------------------------------------

struct Mesh {
    GLuint vao = 0;
    GLuint vbo = 0;
    GLuint ebo = 0;
    GLsizei indexCount = 0;
};

Mesh createSphereMesh(float radius, int widthSegments, int heightSegments) {
    std::vector<float> vertices;
    std::vector<unsigned int> indices;

    for (int iy = 0; iy <= heightSegments; ++iy) {
        float v = static_cast<float>(iy) / static_cast<float>(heightSegments);
        float phi = v * PI;
        for (int ix = 0; ix <= widthSegments; ++ix) {
            float u = static_cast<float>(ix) / static_cast<float>(widthSegments);
            float theta = u * 2.0f * PI;

            float nx = -std::cos(theta) * std::sin(phi);
            float ny = std::cos(phi);
            float nz = std::sin(theta) * std::sin(phi);

            vertices.push_back(radius * nx);
            vertices.push_back(radius * ny);
            vertices.push_back(radius * nz);
            vertices.push_back(nx);
            vertices.push_back(ny);
            vertices.push_back(nz);
        }
    }

    int stride = widthSegments + 1;
    for (int iy = 0; iy < heightSegments; ++iy) {
        for (int ix = 0; ix < widthSegments; ++ix) {
            unsigned int a = iy * stride + ix;
            unsigned int b = a + 1;
            unsigned int c = (iy + 1) * stride + ix;
            unsigned int d = c + 1;

            if (iy != 0) {
                indices.push_back(a);
                indices.push_back(c);
                indices.push_back(b);
            }
            if (iy != heightSegments - 1) {
                indices.push_back(b);
                indices.push_back(c);
                indices.push_back(d);
            }
        }
    }

    Mesh mesh;
    mesh.indexCount = static_cast<GLsizei>(indices.size());

    glGenVertexArrays(1, &mesh.vao);
    glGenBuffers(1, &mesh.vbo);
    glGenBuffers(1, &mesh.ebo);

    glBindVertexArray(mesh.vao);

    glBindBuffer(GL_ARRAY_BUFFER, mesh.vbo);
    glBufferData(GL_ARRAY_BUFFER, vertices.size() * sizeof(float), vertices.data(), GL_STATIC_DRAW);

    glBindBuffer(GL_ELEMENT_ARRAY_BUFFER, mesh.ebo);
    glBufferData(GL_ELEMENT_ARRAY_BUFFER, indices.size() * sizeof(unsigned int), indices.data(), GL_STATIC_DRAW);

    glVertexAttribPointer(0, 3, GL_FLOAT, GL_FALSE, 6 * sizeof(float), reinterpret_cast<void*>(0));
    glEnableVertexAttribArray(0);
    glVertexAttribPointer(1, 3, GL_FLOAT, GL_FALSE, 6 * sizeof(float), reinterpret_cast<void*>(3 * sizeof(float)));
    glEnableVertexAttribArray(1);

    glBindVertexArray(0);
    return mesh;
}

Mesh createStarfield(int starCount) {
    const glm::vec3 palette[5] = {
        glm::vec3(0.792f, 0.847f, 1.000f),
        glm::vec3(0.933f, 0.953f, 1.000f),
        glm::vec3(1.000f, 1.000f, 1.000f),
        glm::vec3(1.000f, 0.957f, 0.878f),
        glm::vec3(1.000f, 0.875f, 0.722f)
    };

    std::mt19937 rng(42);
    std::uniform_real_distribution<float> dist(0.0f, 1.0f);
    std::uniform_int_distribution<int> palDist(0, 4);

    std::vector<float> data;
    data.reserve(starCount * 6);

    for (int i = 0; i < starCount; ++i) {
        float u = dist(rng);
        float v = dist(rng);
        float theta = 2.0f * PI * u;
        float phi = std::acos(2.0f * v - 1.0f);
        float radius = 45.0f + dist(rng) * 45.0f;

        float x = radius * std::sin(phi) * std::cos(theta);
        float y = radius * std::sin(phi) * std::sin(theta);
        float z = radius * std::cos(phi);

        glm::vec3 col = palette[palDist(rng)];
        float brightness = 0.28f + std::pow(dist(rng), 2.4f) * 0.72f;

        data.push_back(x);
        data.push_back(y);
        data.push_back(z);
        data.push_back(col.r * brightness);
        data.push_back(col.g * brightness);
        data.push_back(col.b * brightness);
    }

    Mesh mesh;
    mesh.indexCount = starCount;

    glGenVertexArrays(1, &mesh.vao);
    glGenBuffers(1, &mesh.vbo);

    glBindVertexArray(mesh.vao);
    glBindBuffer(GL_ARRAY_BUFFER, mesh.vbo);
    glBufferData(GL_ARRAY_BUFFER, data.size() * sizeof(float), data.data(), GL_STATIC_DRAW);

    glVertexAttribPointer(0, 3, GL_FLOAT, GL_FALSE, 6 * sizeof(float), reinterpret_cast<void*>(0));
    glEnableVertexAttribArray(0);
    glVertexAttribPointer(1, 3, GL_FLOAT, GL_FALSE, 6 * sizeof(float), reinterpret_cast<void*>(3 * sizeof(float)));
    glEnableVertexAttribArray(1);

    glBindVertexArray(0);
    return mesh;
}

// ---------------------------------------------------------------------------
// GLSL Shader Sources
// ---------------------------------------------------------------------------

static const char* kJupiterVS = R"GLSL(
#version 330 core
layout (location = 0) in vec3 aPos;
layout (location = 1) in vec3 aNormal;

uniform mat4 uModel;
uniform mat4 uView;
uniform mat4 uProjection;

out vec3 vNormalWorld;
out vec3 vPositionWorld;
out vec3 vLocalPos;

void main() {
    vLocalPos = normalize(aPos);
    vec4 worldPos = uModel * vec4(aPos, 1.0);
    vPositionWorld = worldPos.xyz;
    vNormalWorld = normalize(mat3(uModel) * aNormal);
    gl_Position = uProjection * uView * worldPos;
}
)GLSL";

static const char* kJupiterFS = R"GLSL(
#version 330 core
precision highp float;

uniform float uTime;
uniform vec3 uSunDir;
uniform vec3 uCameraPos;
uniform float uAtmosphereStrength;

in vec3 vNormalWorld;
in vec3 vPositionWorld;
in vec3 vLocalPos;

out vec4 FragColor;

float hash(vec3 p) {
    p = fract(p * 0.3183099 + 0.1);
    p *= 17.0;
    return fract(p.x * p.y * p.z * (p.x + p.y + p.z));
}

float noise3D(vec3 x) {
    vec3 i = floor(x);
    vec3 f = fract(x);
    f = f * f * (3.0 - 2.0 * f);

    return mix(
        mix(
            mix(hash(i + vec3(0, 0, 0)), hash(i + vec3(1, 0, 0)), f.x),
            mix(hash(i + vec3(0, 1, 0)), hash(i + vec3(1, 1, 0)), f.x),
            f.y
        ),
        mix(
            mix(hash(i + vec3(0, 0, 1)), hash(i + vec3(1, 0, 1)), f.x),
            mix(hash(i + vec3(0, 1, 1)), hash(i + vec3(1, 1, 1)), f.x),
            f.y
        ),
        f.z
    );
}

float fbm(vec3 p) {
    float v = 0.0;
    float a = 0.5;
    for (int i = 0; i < 5; i++) {
        v += a * noise3D(p);
        p = p * 2.03 + vec3(13.1, 7.7, 5.3);
        a *= 0.5;
    }
    return v;
}

void main() {
    vec3 p = normalize(vLocalPos);
    float lat = asin(clamp(p.y, -1.0, 1.0));
    float lon = atan(p.x, p.z);

    float jetSpeed = cos(lat * 7.5) * 0.028 + sin(lat * 14.0) * 0.015;
    float advLon = lon - uTime * jetSpeed;

    vec3 streakCoord = vec3(cos(advLon) * 2.6, p.y * 13.5, sin(advLon) * 2.6);
    float n1 = fbm(streakCoord);
    float n2 = fbm(streakCoord * 2.3 + vec3(4.2, -1.9, 2.8));

    float latWarp = (n1 - 0.5) * 0.085 + (n2 - 0.5) * 0.032;
    float wLat = lat + latWarp;

    vec3 colCreamZone   = vec3(0.95, 0.91, 0.84);
    vec3 colBrightWhite = vec3(0.98, 0.96, 0.92);
    vec3 colPaleBlue    = vec3(0.75, 0.81, 0.84);
    vec3 colOchreBelt   = vec3(0.77, 0.51, 0.31);
    vec3 colRustBelt    = vec3(0.66, 0.36, 0.20);
    vec3 colTanPolar    = vec3(0.73, 0.63, 0.48);
    vec3 colDarkPolar   = vec3(0.55, 0.47, 0.36);

    vec3 baseCol = mix(colTanPolar, colDarkPolar, smoothstep(0.68, 1.38, abs(wLat)));

    float nTrZ = exp(-pow((wLat - 0.42) / 0.085, 2.0));
    baseCol = mix(baseCol, colCreamZone, nTrZ * 0.88);

    float neb = exp(-pow((wLat - 0.23) / 0.095, 2.0));
    vec3 nebCol = mix(colOchreBelt, colRustBelt, smoothstep(0.32, 0.72, n1 + (n2 - 0.5) * 0.4));
    baseCol = mix(baseCol, nebCol, neb * 0.95);

    float ez = exp(-pow((wLat - 0.01) / 0.125, 2.0));
    vec3 ezCol = mix(colBrightWhite, colPaleBlue, smoothstep(0.45, 0.78, n2) * 0.48);
    baseCol = mix(baseCol, ezCol, ez * 0.96);

    float sebNorth = exp(-pow((wLat + 0.19) / 0.055, 2.0));
    float sebZone  = exp(-pow((wLat + 0.26) / 0.036, 2.0));
    float sebSouth = exp(-pow((wLat + 0.33) / 0.062, 2.0));
    baseCol = mix(baseCol, colRustBelt, sebNorth * 0.92);
    baseCol = mix(baseCol, colCreamZone, sebZone * 0.78);
    baseCol = mix(baseCol, mix(colOchreBelt, colRustBelt, n1), sebSouth * 0.92);

    float sTrZ = exp(-pow((wLat + 0.46) / 0.068, 2.0));
    baseCol = mix(baseCol, colBrightWhite, sTrZ * 0.92);

    float stb = exp(-pow((wLat + 0.59) / 0.055, 2.0));
    baseCol = mix(baseCol, colOchreBelt * 0.92, stb * 0.85);

    float sTempZone = exp(-pow((wLat + 0.70) / 0.055, 2.0));
    baseCol = mix(baseCol, colCreamZone * 0.95, sTempZone * 0.72);

    float fineSwirl = fbm(vec3(cos(advLon) * 7.5 + n1 * 2.2, p.y * 28.0, sin(advLon) * 7.5 + n2 * 2.2));
    baseCol *= 0.91 + 0.18 * fineSwirl;

    // Great Red Spot
    float grsLon = 0.34;
    float grsLat = -0.38;
    float dLon = atan(sin(lon - grsLon), cos(lon - grsLon));
    float dLat = lat - grsLat;
    vec2 grsUV = vec2(dLon / 0.23, dLat / 0.125);
    float grsR = length(grsUV);

    if (grsR < 1.65) {
        float angle = atan(grsUV.y, grsUV.x) + grsR * 4.2 - uTime * 0.18;
        float spiral = 0.5 + 0.5 * sin(angle * 2.0 + n2 * 3.5);

        float collarMask = smoothstep(1.48, 1.05, grsR) * smoothstep(0.68, 0.98, grsR);
        baseCol = mix(baseCol, colBrightWhite, collarMask * 0.82);

        float bodyMask = smoothstep(1.02, 0.62, grsR);
        float coreMask = smoothstep(0.55, 0.08, grsR);

        vec3 grsOuterCol = vec3(0.87, 0.49, 0.24);
        vec3 grsCoreCol  = vec3(0.79, 0.34, 0.14);
        vec3 grsCol = mix(grsOuterCol, grsCoreCol, coreMask * 0.7 + spiral * 0.3);

        baseCol = mix(baseCol, grsCol, bodyMask * 0.94);
    }

    // Trailing turbulent salmon wake
    float wakeLon = atan(sin(lon - 0.78), cos(lon - 0.78));
    float wakeEnv = exp(-pow(wakeLon / 0.38, 2.0)) * exp(-pow((lat + 0.34) / 0.075, 2.0));
    vec3 wakeCol = vec3(0.84, 0.48, 0.30);
    baseCol = mix(baseCol, wakeCol, wakeEnv * (0.45 + 0.4 * n2));

    // Southern white ovals
    float oval1 = exp(-(pow(atan(sin(lon + 0.42), cos(lon + 0.42)) / 0.055, 2.0) + pow((lat + 0.68) / 0.036, 2.0)));
    float oval2 = exp(-(pow(atan(sin(lon + 0.08), cos(lon + 0.08)) / 0.050, 2.0) + pow((lat + 0.69) / 0.034, 2.0)));
    float oval3 = exp(-(pow(atan(sin(lon - 0.55), cos(lon - 0.55)) / 0.048, 2.0) + pow((lat + 0.66) / 0.032, 2.0)));
    float ovals = clamp(oval1 + oval2 + oval3, 0.0, 1.0);
    baseCol = mix(baseCol, colBrightWhite, ovals * 0.85);

    // Solar lighting & limb darkening
    vec3 N = normalize(vNormalWorld);
    vec3 V = normalize(uCameraPos - vPositionWorld);
    vec3 L = normalize(uSunDir);

    float NdotL = dot(N, L);
    float dayFactor = smoothstep(-0.14, 0.24, NdotL);
    float lambert = max(NdotL, 0.0);
    float diffuse = mix(pow(max(NdotL + 0.14, 0.0) / 1.14, 0.85), lambert, 0.45) * dayFactor;

    float NdotV = max(dot(N, V), 0.0);
    float limbDarkening = pow(NdotV, 0.36);

    vec3 sunTint = vec3(1.03, 0.99, 0.94);
    vec3 litColor = baseCol * sunTint * (diffuse * 1.18 + 0.012) * mix(0.42, 1.05, limbDarkening);

    float fresnel = pow(1.0 - NdotV, 3.4);
    float sunlitRim = smoothstep(-0.2, 0.45, NdotL);
    vec3 rimColor = vec3(0.86, 0.78, 0.68) * fresnel * sunlitRim * 0.34 * uAtmosphereStrength;

    vec3 finalColor = litColor + rimColor;
    finalColor = (finalColor * (2.51 * finalColor + 0.03)) / (finalColor * (2.43 * finalColor + 0.59) + 0.14);
    FragColor = vec4(clamp(finalColor, 0.0, 1.0), 1.0);
}
)GLSL";

static const char* kAtmoVS = R"GLSL(
#version 330 core
layout (location = 0) in vec3 aPos;
layout (location = 1) in vec3 aNormal;

uniform mat4 uModel;
uniform mat4 uView;
uniform mat4 uProjection;

out vec3 vNormalWorld;
out vec3 vPositionWorld;

void main() {
    vec4 worldPos = uModel * vec4(aPos, 1.0);
    vPositionWorld = worldPos.xyz;
    vNormalWorld = normalize(mat3(uModel) * aNormal);
    gl_Position = uProjection * uView * worldPos;
}
)GLSL";

static const char* kAtmoFS = R"GLSL(
#version 330 core
precision highp float;

uniform vec3 uSunDir;
uniform vec3 uCameraPos;

in vec3 vNormalWorld;
in vec3 vPositionWorld;

out vec4 FragColor;

void main() {
    vec3 N = normalize(vNormalWorld);
    vec3 V = normalize(uCameraPos - vPositionWorld);
    vec3 L = normalize(uSunDir);

    float viewDot = dot(N, V);
    float halo = pow(clamp(1.0 + viewDot, 0.0, 1.0), 4.2) * smoothstep(-0.65, -0.02, viewDot);
    float sunSide = smoothstep(-0.25, 0.55, dot(-N, L));

    vec3 hazeCol = vec3(0.84, 0.76, 0.66);
    float alpha = halo * sunSide * 0.36;
    FragColor = vec4(hazeCol, alpha);
}
)GLSL";

static const char* kStarVS = R"GLSL(
#version 330 core
layout (location = 0) in vec3 aPos;
layout (location = 1) in vec3 aColor;

uniform mat4 uView;
uniform mat4 uProjection;

out vec3 vColor;

void main() {
    vColor = aColor;
    gl_Position = uProjection * uView * vec4(aPos, 1.0);
    gl_PointSize = 2.5;
}
)GLSL";

static const char* kStarFS = R"GLSL(
#version 330 core
in vec3 vColor;
out vec4 FragColor;

void main() {
    vec2 coord = gl_PointCoord - vec2(0.5);
    float dist = length(coord) * 2.0;
    if (dist > 1.0) discard;
    float alpha = pow(1.0 - dist, 2.0) * 0.92;
    FragColor = vec4(vColor, alpha);
}
)GLSL";

// ---------------------------------------------------------------------------
// Main Entry Point
// ---------------------------------------------------------------------------

int main() {
    if (!glfwInit()) {
        std::cerr << "Failed to initialize GLFW" << std::endl;
        return -1;
    }

    glfwWindowHint(GLFW_CONTEXT_VERSION_MAJOR, 3);
    glfwWindowHint(GLFW_CONTEXT_VERSION_MINOR, 3);
    glfwWindowHint(GLFW_OPENGL_PROFILE, GLFW_OPENGL_CORE_PROFILE);
    glfwWindowHint(GLFW_SAMPLES, 4);
#ifdef __APPLE__
    glfwWindowHint(GLFW_OPENGL_FORWARD_COMPAT, GL_TRUE);
#endif

    GLFWwindow* window = glfwCreateWindow(gState.width, gState.height, "JUPITER 3D", nullptr, nullptr);
    if (!window) {
        std::cerr << "Failed to create GLFW window" << std::endl;
        glfwTerminate();
        return -1;
    }

    glfwMakeContextCurrent(window);
    glfwSetFramebufferSizeCallback(window, framebufferSizeCallback);
    glfwSetMouseButtonCallback(window, mouseButtonCallback);
    glfwSetCursorPosCallback(window, cursorPosCallback);
    glfwSetScrollCallback(window, scrollCallback);
    glfwSetKeyCallback(window, keyCallback);

    updateWindowTitle(window);

    glEnable(GL_DEPTH_TEST);
    glEnable(GL_PROGRAM_POINT_SIZE);

    GLuint jupiterProg = createShaderProgram(kJupiterVS, kJupiterFS);
    GLuint atmoProg = createShaderProgram(kAtmoVS, kAtmoFS);
    GLuint starProg = createShaderProgram(kStarVS, kStarFS);

    Mesh jupiterMesh = createSphereMesh(1.0f, 128, 96);
    Mesh atmoMesh = createSphereMesh(1.035f, 96, 64);
    Mesh starMesh = createStarfield(2600);

    double lastTime = glfwGetTime();

    while (!glfwWindowShouldClose(window)) {
        double now = glfwGetTime();
        float dt = std::min(static_cast<float>(now - lastTime), 0.1f);
        lastTime = now;

        gState.time += dt;
        if (gState.autoRotate) {
            gState.planetSpin += dt * 0.14f * gState.rotationSpeed;
        }

        // Smooth camera damping
        gState.radius += (gState.desiredRadius - gState.radius) * 0.12f;
        gState.phi += (gState.desiredPhi - gState.phi) * 0.12f;
        gState.theta += (gState.desiredTheta - gState.theta) * 0.12f;
        gState.lookAt = glm::mix(gState.lookAt, gState.desiredLookAt, 0.12f);

        glm::vec3 camPos = gState.lookAt + sphericalToCartesian(gState.radius, gState.phi, gState.theta);
        glm::mat4 proj = glm::perspective(
            glm::radians(40.0f),
            static_cast<float>(gState.width) / static_cast<float>(std::max(gState.height, 1)),
            0.1f,
            140.0f
        );
        glm::mat4 view = glm::lookAt(camPos, gState.lookAt, glm::vec3(0.0f, 1.0f, 0.0f));

        // Axial tilt (-2.5 deg Z) -> spin (Y) -> oblateness (1.0, 0.935, 1.0)
        glm::mat4 model(1.0f);
        model = glm::rotate(model, glm::radians(-2.5f), glm::vec3(0.0f, 0.0f, 1.0f));
        model = glm::rotate(model, gState.planetSpin, glm::vec3(0.0f, 1.0f, 0.0f));
        model = glm::scale(model, glm::vec3(1.0f, 0.935f, 1.0f));

        glm::vec3 sunDir = computeSunDirection();

        glClearColor(0.004f, 0.008f, 0.020f, 1.0f);
        glClear(GL_COLOR_BUFFER_BIT | GL_DEPTH_BUFFER_BIT);

        // 1. Starfield
        glEnable(GL_BLEND);
        glBlendFunc(GL_SRC_ALPHA, GL_ONE);
        glDepthMask(GL_FALSE);
        glUseProgram(starProg);
        glUniformMatrix4fv(glGetUniformLocation(starProg, "uView"), 1, GL_FALSE, glm::value_ptr(view));
        glUniformMatrix4fv(glGetUniformLocation(starProg, "uProjection"), 1, GL_FALSE, glm::value_ptr(proj));
        glBindVertexArray(starMesh.vao);
        glDrawArrays(GL_POINTS, 0, starMesh.indexCount);
        glDepthMask(GL_TRUE);
        glDisable(GL_BLEND);

        // 2. Jupiter surface
        glEnable(GL_CULL_FACE);
        glCullFace(GL_BACK);
        glUseProgram(jupiterProg);
        glUniformMatrix4fv(glGetUniformLocation(jupiterProg, "uModel"), 1, GL_FALSE, glm::value_ptr(model));
        glUniformMatrix4fv(glGetUniformLocation(jupiterProg, "uView"), 1, GL_FALSE, glm::value_ptr(view));
        glUniformMatrix4fv(glGetUniformLocation(jupiterProg, "uProjection"), 1, GL_FALSE, glm::value_ptr(proj));
        glUniform1f(glGetUniformLocation(jupiterProg, "uTime"), gState.time);
        glUniform3fv(glGetUniformLocation(jupiterProg, "uSunDir"), 1, glm::value_ptr(sunDir));
        glUniform3fv(glGetUniformLocation(jupiterProg, "uCameraPos"), 1, glm::value_ptr(camPos));
        glUniform1f(glGetUniformLocation(jupiterProg, "uAtmosphereStrength"), gState.showAtmosphere ? 1.0f : 0.0f);
        glBindVertexArray(jupiterMesh.vao);
        glDrawElements(GL_TRIANGLES, jupiterMesh.indexCount, GL_UNSIGNED_INT, nullptr);

        // 3. Atmospheric limb glow
        if (gState.showAtmosphere) {
            glEnable(GL_BLEND);
            glBlendFunc(GL_SRC_ALPHA, GL_ONE);
            glDepthMask(GL_FALSE);
            glCullFace(GL_FRONT);
            glUseProgram(atmoProg);
            glUniformMatrix4fv(glGetUniformLocation(atmoProg, "uModel"), 1, GL_FALSE, glm::value_ptr(model));
            glUniformMatrix4fv(glGetUniformLocation(atmoProg, "uView"), 1, GL_FALSE, glm::value_ptr(view));
            glUniformMatrix4fv(glGetUniformLocation(atmoProg, "uProjection"), 1, GL_FALSE, glm::value_ptr(proj));
            glUniform3fv(glGetUniformLocation(atmoProg, "uSunDir"), 1, glm::value_ptr(sunDir));
            glUniform3fv(glGetUniformLocation(atmoProg, "uCameraPos"), 1, glm::value_ptr(camPos));
            glBindVertexArray(atmoMesh.vao);
            glDrawElements(GL_TRIANGLES, atmoMesh.indexCount, GL_UNSIGNED_INT, nullptr);
            glCullFace(GL_BACK);
            glDepthMask(GL_TRUE);
            glDisable(GL_BLEND);
        }

        glDisable(GL_CULL_FACE);

        glfwSwapBuffers(window);
        glfwPollEvents();
    }

    glfwTerminate();
    return 0;
}

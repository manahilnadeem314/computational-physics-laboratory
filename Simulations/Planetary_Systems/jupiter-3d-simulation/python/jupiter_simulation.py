#!/usr/bin/env python3
"""
Jupiter 3D Planet Simulation (Python / PyGame / PyOpenGL)
Direct port of the WebGL procedural GLSL Jupiter shader, atmospheric halo,
deep-space starfield, smooth spherical camera, and interactive controls.
"""

import math
import random
import sys
import numpy as np
import pygame
from pygame.locals import (
    DOUBLEBUF,
    OPENGL,
    RESIZABLE,
    QUIT,
    KEYDOWN,
    MOUSEBUTTONDOWN,
    MOUSEBUTTONUP,
    MOUSEMOTION,
    MOUSEWHEEL,
    K_ESCAPE,
    K_SPACE,
    K_UP,
    K_DOWN,
    K_LEFT,
    K_RIGHT,
    K_w,
    K_s,
    K_a,
    K_h,
    K_1,
    K_2,
    K_3,
    K_4,
)
from OpenGL.GL import *
from OpenGL.GL.shaders import compileProgram, compileShader


# ---------------------------------------------------------------------------
# Matrix & Vector Math Helpers
# ---------------------------------------------------------------------------

def normalize(v: np.ndarray) -> np.ndarray:
    norm = np.linalg.norm(v)
    return v / norm if norm > 1e-8 else v


def perspective(fov_deg: float, aspect: float, near: float, far: float) -> np.ndarray:
    f = 1.0 / math.tan(math.radians(fov_deg) * 0.5)
    m = np.zeros((4, 4), dtype=np.float32)
    m[0, 0] = f / max(aspect, 1e-5)
    m[1, 1] = f
    m[2, 2] = (far + near) / (near - far)
    m[2, 3] = (2.0 * far * near) / (near - far)
    m[3, 2] = -1.0
    return m


def look_at(eye: np.ndarray, target: np.ndarray, up: np.ndarray) -> np.ndarray:
    f = normalize(target - eye)
    s = normalize(np.cross(f, up))
    u = np.cross(s, f)
    m = np.eye(4, dtype=np.float32)
    m[0, :3] = s
    m[1, :3] = u
    m[2, :3] = -f
    m[0, 3] = -np.dot(s, eye)
    m[1, 3] = -np.dot(u, eye)
    m[2, 3] = np.dot(f, eye)
    return m


def mat4_rotate_y(angle_rad: float) -> np.ndarray:
    c, s = math.cos(angle_rad), math.sin(angle_rad)
    m = np.eye(4, dtype=np.float32)
    m[0, 0] = c
    m[0, 2] = s
    m[2, 0] = -s
    m[2, 2] = c
    return m


def mat4_rotate_z(angle_rad: float) -> np.ndarray:
    c, s = math.cos(angle_rad), math.sin(angle_rad)
    m = np.eye(4, dtype=np.float32)
    m[0, 0] = c
    m[0, 1] = -s
    m[1, 0] = s
    m[1, 1] = c
    return m


def mat4_scale(sx: float, sy: float, sz: float) -> np.ndarray:
    m = np.eye(4, dtype=np.float32)
    m[0, 0] = sx
    m[1, 1] = sy
    m[2, 2] = sz
    return m


def spherical_to_cartesian(radius: float, phi: float, theta: float) -> np.ndarray:
    sin_phi = math.sin(phi)
    return np.array([
        radius * sin_phi * math.sin(theta),
        radius * math.cos(phi),
        radius * sin_phi * math.cos(theta),
    ], dtype=np.float32)


# ---------------------------------------------------------------------------
# Procedural Geometry Generators
# ---------------------------------------------------------------------------

def create_sphere_mesh(radius: float = 1.0, width_segments: int = 128, height_segments: int = 96):
    vertices = []
    indices = []

    for iy in range(height_segments + 1):
        v = iy / height_segments
        phi = v * math.pi
        for ix in range(width_segments + 1):
            u = ix / width_segments
            theta = u * 2.0 * math.pi

            nx = -math.cos(theta) * math.sin(phi)
            ny = math.cos(phi)
            nz = math.sin(theta) * math.sin(phi)

            px = radius * nx
            py = radius * ny
            pz = radius * nz

            vertices.extend([px, py, pz, nx, ny, nz])

    stride = width_segments + 1
    for iy in range(height_segments):
        for ix in range(width_segments):
            a = iy * stride + ix
            b = a + 1
            c = (iy + 1) * stride + ix
            d = c + 1

            if iy != 0:
                indices.extend([a, c, b])
            if iy != height_segments - 1:
                indices.extend([b, c, d])

    vertices_np = np.array(vertices, dtype=np.float32)
    indices_np = np.array(indices, dtype=np.uint32)

    vao = glGenVertexArrays(1)
    vbo = glGenBuffers(1)
    ebo = glGenBuffers(1)

    glBindVertexArray(vao)

    glBindBuffer(GL_ARRAY_BUFFER, vbo)
    glBufferData(GL_ARRAY_BUFFER, vertices_np.nbytes, vertices_np, GL_STATIC_DRAW)

    glBindBuffer(GL_ELEMENT_ARRAY_BUFFER, ebo)
    glBufferData(GL_ELEMENT_ARRAY_BUFFER, indices_np.nbytes, indices_np, GL_STATIC_DRAW)

    # position (location = 0)
    glVertexAttribPointer(0, 3, GL_FLOAT, GL_FALSE, 6 * 4, ctypes.c_void_p(0))
    glEnableVertexAttribArray(0)
    # normal (location = 1)
    glVertexAttribPointer(1, 3, GL_FLOAT, GL_FALSE, 6 * 4, ctypes.c_void_p(3 * 4))
    glEnableVertexAttribArray(1)

    glBindVertexArray(0)
    return vao, len(indices_np)


def create_starfield_buffers(star_count: int = 2600):
    palette = [
        (0.792, 0.847, 1.000),
        (0.933, 0.953, 1.000),
        (1.000, 1.000, 1.000),
        (1.000, 0.957, 0.878),
        (1.000, 0.875, 0.722),
    ]
    data = []
    rng = random.Random(42)
    for _ in range(star_count):
        u = rng.random()
        v = rng.random()
        theta = 2.0 * math.pi * u
        phi = math.acos(2.0 * v - 1.0)
        radius = 45.0 + rng.random() * 45.0

        x = radius * math.sin(phi) * math.cos(theta)
        y = radius * math.sin(phi) * math.sin(theta)
        z = radius * math.cos(phi)

        col = rng.choice(palette)
        brightness = 0.28 + (rng.random() ** 2.4) * 0.72
        data.extend([x, y, z, col[0] * brightness, col[1] * brightness, col[2] * brightness])

    arr = np.array(data, dtype=np.float32)
    vao = glGenVertexArrays(1)
    vbo = glGenBuffers(1)

    glBindVertexArray(vao)
    glBindBuffer(GL_ARRAY_BUFFER, vbo)
    glBufferData(GL_ARRAY_BUFFER, arr.nbytes, arr, GL_STATIC_DRAW)

    glVertexAttribPointer(0, 3, GL_FLOAT, GL_FALSE, 6 * 4, ctypes.c_void_p(0))
    glEnableVertexAttribArray(0)
    glVertexAttribPointer(1, 3, GL_FLOAT, GL_FALSE, 6 * 4, ctypes.c_void_p(3 * 4))
    glEnableVertexAttribArray(1)

    glBindVertexArray(0)
    return vao, star_count


# ---------------------------------------------------------------------------
# GLSL Shaders (Matched to the WebGL Implementation)
# ---------------------------------------------------------------------------

JUPITER_VERTEX_SHADER = """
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
"""

JUPITER_FRAGMENT_SHADER = """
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

    // Southern white anticyclonic ovals
    float oval1 = exp(-(pow(atan(sin(lon + 0.42), cos(lon + 0.42)) / 0.055, 2.0) + pow((lat + 0.68) / 0.036, 2.0)));
    float oval2 = exp(-(pow(atan(sin(lon + 0.08), cos(lon + 0.08)) / 0.050, 2.0) + pow((lat + 0.69) / 0.034, 2.0)));
    float oval3 = exp(-(pow(atan(sin(lon - 0.55), cos(lon - 0.55)) / 0.048, 2.0) + pow((lat + 0.66) / 0.032, 2.0)));
    float ovals = clamp(oval1 + oval2 + oval3, 0.0, 1.0);
    baseCol = mix(baseCol, colBrightWhite, ovals * 0.85);

    // Solar illumination & limb darkening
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
    // ACES-like filmic tone mapping approximation
    finalColor = (finalColor * (2.51 * finalColor + 0.03)) / (finalColor * (2.43 * finalColor + 0.59) + 0.14);
    FragColor = vec4(clamp(finalColor, 0.0, 1.0), 1.0);
}
"""

ATMO_VERTEX_SHADER = """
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
"""

ATMO_FRAGMENT_SHADER = """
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
"""

STAR_VERTEX_SHADER = """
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
"""

STAR_FRAGMENT_SHADER = """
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
"""


# ---------------------------------------------------------------------------
# Simulation State & Main Loop
# ---------------------------------------------------------------------------

class JupiterSimulation:
    def __init__(self, width: int = 1280, height: int = 800):
        self.width = width
        self.height = height
        self.auto_rotate = True
        self.rotation_speed = 1.0
        self.sun_azimuth_deg = -46.0
        self.sun_elevation_deg = 28.0
        self.show_atmosphere = True
        self.hud_visible = True

        self.time = 0.0
        self.planet_spin = 0.0

        # Spherical camera state (radius, phi, theta)
        self.radius = 3.15
        self.phi = math.pi * 0.5
        self.theta = 0.0

        self.desired_radius = 3.15
        self.desired_phi = math.pi * 0.5
        self.desired_theta = 0.0

        self.look_at = np.array([0.0, 0.0, 0.0], dtype=np.float32)
        self.desired_look_at = np.array([0.0, 0.0, 0.0], dtype=np.float32)

        self.is_dragging = False
        self.last_mouse = (0, 0)

    def compute_sun_dir(self) -> np.ndarray:
        az = math.radians(self.sun_azimuth_deg)
        el = math.radians(self.sun_elevation_deg)
        cos_el = math.cos(el)
        return normalize(np.array([
            math.sin(az) * cos_el,
            math.sin(el),
            math.cos(az) * cos_el,
        ], dtype=np.float32))

    def apply_preset(self, preset: str):
        if preset == "reset":
            self.desired_look_at = np.array([0.0, 0.0, 0.0], dtype=np.float32)
            self.desired_radius = 3.15
            self.desired_phi = math.pi * 0.5
            self.desired_theta = 0.0
        elif preset == "storm":
            self.desired_look_at = np.array([0.16, -0.24, 0.0], dtype=np.float32)
            self.desired_radius = 2.05
            self.desired_phi = math.pi * 0.58
            self.desired_theta = 0.36 - self.planet_spin
        elif preset == "bands":
            self.desired_look_at = np.array([0.0, 0.22, 0.0], dtype=np.float32)
            self.desired_radius = 2.65
            self.desired_phi = math.pi * 0.22
            self.desired_theta = 0.0
        elif preset == "pole":
            self.auto_rotate = True
            self.desired_look_at = np.array([0.0, 0.0, 0.0], dtype=np.float32)
            self.desired_radius = 3.35
            self.desired_phi = math.pi * 0.48
            self.desired_theta = 0.25

    def update_window_title(self):
        if not self.hud_visible:
            pygame.display.set_caption("JUPITER 3D | Press [H] for Controls")
            return
        rot_str = "ON" if self.auto_rotate else "OFF"
        atmo_str = "ON" if self.show_atmosphere else "OFF"
        pygame.display.set_caption(
            f"JUPITER 3D | Rot: {rot_str} ({self.rotation_speed:.2f}x) | "
            f"Sun Az: {self.sun_azimuth_deg:.0f}° El: {self.sun_elevation_deg:+.0f}° | "
            f"Atmo: {atmo_str} | [1-4] Presets [Space] Pause [H] Hide"
        )


def main():
    pygame.init()
    pygame.display.gl_set_attribute(pygame.GL_CONTEXT_MAJOR_VERSION, 3)
    pygame.display.gl_set_attribute(pygame.GL_CONTEXT_MINOR_VERSION, 3)
    pygame.display.gl_set_attribute(pygame.GL_CONTEXT_PROFILE_MASK, pygame.GL_CONTEXT_PROFILE_CORE)
    pygame.display.gl_set_attribute(pygame.GL_MULTISAMPLEBUFFERS, 1)
    pygame.display.gl_set_attribute(pygame.GL_MULTISAMPLESAMPLES, 4)

    sim = JupiterSimulation()
    pygame.display.set_mode((sim.width, sim.height), DOUBLEBUF | OPENGL | RESIZABLE)
    sim.update_window_title()

    glEnable(GL_DEPTH_TEST)
    glEnable(GL_PROGRAM_POINT_SIZE)

    jupiter_prog = compileProgram(
        compileShader(JUPITER_VERTEX_SHADER, GL_VERTEX_SHADER),
        compileShader(JUPITER_FRAGMENT_SHADER, GL_FRAGMENT_SHADER),
    )
    atmo_prog = compileProgram(
        compileShader(ATMO_VERTEX_SHADER, GL_VERTEX_SHADER),
        compileShader(ATMO_FRAGMENT_SHADER, GL_FRAGMENT_SHADER),
    )
    star_prog = compileProgram(
        compileShader(STAR_VERTEX_SHADER, GL_VERTEX_SHADER),
        compileShader(STAR_FRAGMENT_SHADER, GL_FRAGMENT_SHADER),
    )

    jupiter_vao, jupiter_count = create_sphere_mesh(1.0, 128, 96)
    atmo_vao, atmo_count = create_sphere_mesh(1.035, 96, 64)
    star_vao, star_count = create_starfield_buffers(2600)

    clock = pygame.time.Clock()
    running = True

    while running:
        dt = min(clock.tick(60) * 0.001, 0.1)

        for event in pygame.event.get():
            if event.type == QUIT:
                running = False
            elif event.type == pygame.VIDEORESIZE:
                sim.width, sim.height = max(event.w, 1), max(event.h, 1)
                glViewport(0, 0, sim.width, sim.height)
            elif event.type == KEYDOWN:
                if event.key == K_ESCAPE:
                    running = False
                elif event.key == K_SPACE:
                    sim.auto_rotate = not sim.auto_rotate
                elif event.key == K_UP:
                    sim.rotation_speed = min(4.0, sim.rotation_speed + 0.1)
                elif event.key == K_DOWN:
                    sim.rotation_speed = max(0.0, sim.rotation_speed - 0.1)
                elif event.key == K_LEFT:
                    sim.sun_azimuth_deg = max(-165.0, sim.sun_azimuth_deg - 5.0)
                elif event.key == K_RIGHT:
                    sim.sun_azimuth_deg = min(165.0, sim.sun_azimuth_deg + 5.0)
                elif event.key == K_w:
                    sim.sun_elevation_deg = min(75.0, sim.sun_elevation_deg + 5.0)
                elif event.key == K_s:
                    sim.sun_elevation_deg = max(-45.0, sim.sun_elevation_deg - 5.0)
                elif event.key == K_a:
                    sim.show_atmosphere = not sim.show_atmosphere
                elif event.key == K_h:
                    sim.hud_visible = not sim.hud_visible
                elif event.key == K_1:
                    sim.apply_preset("reset")
                elif event.key == K_2:
                    sim.apply_preset("storm")
                elif event.key == K_3:
                    sim.apply_preset("bands")
                elif event.key == K_4:
                    sim.apply_preset("pole")
                sim.update_window_title()
            elif event.type == MOUSEBUTTONDOWN and event.button == 1:
                sim.is_dragging = True
                sim.last_mouse = event.pos
            elif event.type == MOUSEBUTTONUP and event.button == 1:
                sim.is_dragging = False
            elif event.type == MOUSEMOTION and sim.is_dragging:
                dx = event.pos[0] - sim.last_mouse[0]
                dy = event.pos[1] - sim.last_mouse[1]
                sim.last_mouse = event.pos
                sim.desired_theta -= dx * 0.0065
                sim.desired_phi = max(0.12, min(math.pi - 0.12, sim.desired_phi - dy * 0.0065))
            elif event.type == MOUSEWHEEL:
                zoom_factor = 1.0 - event.y * 0.08
                sim.desired_radius = max(1.45, min(8.0, sim.desired_radius * zoom_factor))

        # Update simulation time and rotation
        sim.time += dt
        if sim.auto_rotate:
            sim.planet_spin += dt * 0.14 * sim.rotation_speed

        # Smooth camera damping
        sim.radius += (sim.desired_radius - sim.radius) * 0.12
        sim.phi += (sim.desired_phi - sim.phi) * 0.12
        sim.theta += (sim.desired_theta - sim.theta) * 0.12
        sim.look_at += (sim.desired_look_at - sim.look_at) * 0.12

        cam_offset = spherical_to_cartesian(sim.radius, sim.phi, sim.theta)
        cam_pos = sim.look_at + cam_offset

        proj = perspective(40.0, sim.width / max(sim.height, 1), 0.1, 140.0)
        view = look_at(cam_pos, sim.look_at, np.array([0.0, 1.0, 0.0], dtype=np.float32))

        # Planet transform: axial tilt (-2.5 deg Z) -> spin (Y) -> oblateness (1.0, 0.935, 1.0)
        tilt_mat = mat4_rotate_z(math.radians(-2.5))
        spin_mat = mat4_rotate_y(sim.planet_spin)
        oblate_mat = mat4_scale(1.0, 0.935, 1.0)
        model = tilt_mat @ spin_mat @ oblate_mat

        sun_dir = sim.compute_sun_dir()

        glClearColor(0.004, 0.008, 0.020, 1.0)
        glClear(GL_COLOR_BUFFER_BIT | GL_DEPTH_BUFFER_BIT)

        # 1. Render deep-space starfield
        glEnable(GL_BLEND)
        glBlendFunc(GL_SRC_ALPHA, GL_ONE)
        glDepthMask(GL_FALSE)
        glUseProgram(star_prog)
        glUniformMatrix4fv(glGetUniformLocation(star_prog, "uView"), 1, GL_TRUE, view)
        glUniformMatrix4fv(glGetUniformLocation(star_prog, "uProjection"), 1, GL_TRUE, proj)
        glBindVertexArray(star_vao)
        glDrawArrays(GL_POINTS, 0, star_count)
        glDepthMask(GL_TRUE)
        glDisable(GL_BLEND)

        # 2. Render Jupiter surface & procedural cloud shaders
        glEnable(GL_CULL_FACE)
        glCullFace(GL_BACK)
        glUseProgram(jupiter_prog)
        glUniformMatrix4fv(glGetUniformLocation(jupiter_prog, "uModel"), 1, GL_TRUE, model)
        glUniformMatrix4fv(glGetUniformLocation(jupiter_prog, "uView"), 1, GL_TRUE, view)
        glUniformMatrix4fv(glGetUniformLocation(jupiter_prog, "uProjection"), 1, GL_TRUE, proj)
        glUniform1f(glGetUniformLocation(jupiter_prog, "uTime"), sim.time)
        glUniform3fv(glGetUniformLocation(jupiter_prog, "uSunDir"), 1, sun_dir)
        glUniform3fv(glGetUniformLocation(jupiter_prog, "uCameraPos"), 1, cam_pos)
        glUniform1f(
            glGetUniformLocation(jupiter_prog, "uAtmosphereStrength"),
            1.0 if sim.show_atmosphere else 0.0,
        )
        glBindVertexArray(jupiter_vao)
        glDrawElements(GL_TRIANGLES, jupiter_count, GL_UNSIGNED_INT, None)

        # 3. Render outer atmospheric limb halo (back-face additive shell)
        if sim.show_atmosphere:
            glEnable(GL_BLEND)
            glBlendFunc(GL_SRC_ALPHA, GL_ONE)
            glDepthMask(GL_FALSE)
            glCullFace(GL_FRONT)
            glUseProgram(atmo_prog)
            glUniformMatrix4fv(glGetUniformLocation(atmo_prog, "uModel"), 1, GL_TRUE, model)
            glUniformMatrix4fv(glGetUniformLocation(atmo_prog, "uView"), 1, GL_TRUE, view)
            glUniformMatrix4fv(glGetUniformLocation(atmo_prog, "uProjection"), 1, GL_TRUE, proj)
            glUniform3fv(glGetUniformLocation(atmo_prog, "uSunDir"), 1, sun_dir)
            glUniform3fv(glGetUniformLocation(atmo_prog, "uCameraPos"), 1, cam_pos)
            glBindVertexArray(atmo_vao)
            glDrawElements(GL_TRIANGLES, atmo_count, GL_UNSIGNED_INT, None)
            glCullFace(GL_BACK)
            glDepthMask(GL_TRUE)
            glDisable(GL_BLEND)

        glDisable(GL_CULL_FACE)
        pygame.display.flip()

    pygame.quit()
    sys.exit(0)


if __name__ == "__main__":
    main()

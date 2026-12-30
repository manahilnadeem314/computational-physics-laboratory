"""
Binary Black Hole Inspiral & Merger Simulation (Python / ModernGL + Pygame)
---------------------------------------------------------------------------
Real-time GPU gravitational raymarching, quadrupole-inspired radiation reaction,
relativistic Doppler beaming, and live gravitational-wave strain trace h+(t).

Controls:
  - Left-drag: Orbit camera
  - Mouse wheel: Zoom in/out
  - Space: Play / Pause
  - R: Reset simulation
  - H: Toggle rectangular HUD panel
  - T / W / L: Toggle Trails / Ripples / Labels
  - 1 / 2 / 3 / 4: Speed (0.5x, 1x, 2x, 4x)
  - Q / A: Increase / Decrease Black Hole 1 Mass
  - E / D: Increase / Decrease Black Hole 2 Mass
  - Z / X: Decrease / Increase Initial Separation
"""

import math
import sys
from collections import deque
import numpy as np
import pygame
import moderngl

VERTEX_SHADER = """
#version 330
in vec2 in_vert;
out vec2 vUv;
void main() {
    vUv = in_vert * 0.5 + 0.5;
    gl_Position = vec4(in_vert, 0.0, 1.0);
}
"""

FRAGMENT_SHADER = """
#version 330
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

const float PI = 3.14159265359;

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
"""

OVERLAY_VS = """
#version 330
in vec2 in_vert;
in vec2 in_uv;
out vec2 vUv;
void main() {
    vUv = in_uv;
    gl_Position = vec4(in_vert, 0.0, 1.0);
}
"""

OVERLAY_FS = """
#version 330
in vec2 vUv;
out vec4 fragColor;
uniform sampler2D uOverlayTex;
void main() {
    fragColor = texture(uOverlayTex, vUv);
}
"""


class BinaryBlackHoleSim:
    def __init__(self, width=1280, height=800):
        pygame.init()
        pygame.display.set_caption("Binary Black Hole Merger (Python / ModernGL)")
        pygame.display.gl_set_attribute(pygame.GL_CONTEXT_MAJOR_VERSION, 3)
        pygame.display.gl_set_attribute(pygame.GL_CONTEXT_MINOR_VERSION, 3)
        pygame.display.gl_set_attribute(pygame.GL_CONTEXT_PROFILE_MASK, pygame.GL_CONTEXT_PROFILE_CORE)

        self.width = width
        self.height = height
        self.screen = pygame.display.set_mode((width, height), pygame.OPENGL | pygame.DOUBLEBUF | pygame.RESIZABLE)
        self.ctx = moderngl.create_context()
        self.ctx.enable(moderngl.BLEND)
        self.ctx.blend_func = moderngl.SRC_ALPHA, moderngl.ONE_MINUS_SRC_ALPHA

        # Main raymarch quad
        self.prog = self.ctx.program(vertex_shader=VERTEX_SHADER, fragment_shader=FRAGMENT_SHADER)
        quad = np.array([-1.0, -1.0, 1.0, -1.0, -1.0, 1.0, -1.0, 1.0, 1.0, -1.0, 1.0, 1.0], dtype="f4")
        self.vbo = self.ctx.buffer(quad.tobytes())
        self.vao = self.ctx.vertex_array(self.prog, [(self.vbo, "2f", "in_vert")])

        # 2D HUD overlay quad
        self.hud_prog = self.ctx.program(vertex_shader=OVERLAY_VS, fragment_shader=OVERLAY_FS)
        hud_quad = np.array([
            -1.0, -1.0, 0.0, 1.0,
             1.0, -1.0, 1.0, 1.0,
            -1.0,  1.0, 0.0, 0.0,
            -1.0,  1.0, 0.0, 0.0,
             1.0, -1.0, 1.0, 1.0,
             1.0,  1.0, 1.0, 0.0,
        ], dtype="f4")
        self.hud_vbo = self.ctx.buffer(hud_quad.tobytes())
        self.hud_vao = self.ctx.vertex_array(self.hud_prog, [(self.hud_vbo, "2f 2f", "in_vert", "in_uv")])
        self.hud_surface = pygame.Surface((width, height), pygame.SRCALPHA)
        self.hud_tex = self.ctx.texture((width, height), 4)
        self.hud_tex.filter = (moderngl.LINEAR, moderngl.LINEAR)

        self.font_title = pygame.font.SysFont("sans", 15, bold=True)
        self.font_body = pygame.font.SysFont("sans", 13)
        self.font_mono = pygame.font.SysFont("monospace", 12)

        # Simulation parameters
        self.mass_a = 36.0
        self.mass_b = 29.0
        self.sep_factor = 1.00
        self.running = True
        self.speed = 1.0
        self.show_trails = True
        self.show_waves = True
        self.show_labels = True
        self.panel_visible = True

        # Camera state
        self.yaw = 0.28
        self.pitch = 0.56
        self.distance = 12.2
        self.target_yaw = self.yaw
        self.target_pitch = self.pitch
        self.target_distance = self.distance
        self.fov = 0.68
        self.dragging = False
        self.last_mouse = (0, 0)

        self.reset()

    def params(self):
        total = self.mass_a + self.mass_b
        eta = (self.mass_a * self.mass_b) / (total * total)
        rs_a = 0.46 * (self.mass_a / 36.0)
        rs_b = 0.46 * (self.mass_b / 36.0)
        chirp = ((self.mass_a * self.mass_b) ** 0.6) / (total ** 0.2)
        return total, eta, rs_a, rs_b, chirp

    def reset(self):
        self.sim_time = 0.0
        self.phase = 0.0
        self.separation = 4.6 * self.sep_factor
        self.merged = False
        self.ringdown_time = 0.0
        self.burst_radius = 0.0
        self.burst_strength = 0.0
        self.trail_a = deque(maxlen=140)
        self.trail_b = deque(maxlen=140)
        self.strain = deque([0.0] * 240, maxlen=240)

    def camera_pos(self):
        return np.array([
            self.distance * math.cos(self.pitch) * math.sin(self.yaw),
            self.distance * math.sin(self.pitch),
            self.distance * math.cos(self.pitch) * math.cos(self.yaw),
        ], dtype="f4")

    def project(self, point, cam):
        target = np.array([0.0, 0.0, 0.0], dtype="f4")
        fwd = target - cam
        fwd /= np.linalg.norm(fwd) or 1.0
        right = np.cross(fwd, np.array([0.0, 1.0, 0.0], dtype="f4"))
        right /= np.linalg.norm(right) or 1.0
        up = np.cross(right, fwd)
        rel = point - cam
        z = float(np.dot(rel, fwd))
        if z <= 0.05:
            return None
        aspect = self.width / max(self.height, 1)
        nx = float(np.dot(rel, right)) / (z * self.fov * aspect)
        ny = float(np.dot(rel, up)) / (z * self.fov)
        return ((nx * 0.5 + 0.5) * self.width, (1.0 - (ny * 0.5 + 0.5)) * self.height, z)

    def step(self, dt):
        total, eta, rs_a, rs_b, _ = self.params()
        alpha = min(1.0, dt * 8.0)
        self.yaw += (self.target_yaw - self.yaw) * alpha
        self.pitch += (self.target_pitch - self.pitch) * alpha
        self.distance += (self.target_distance - self.distance) * alpha

        if not self.running:
            return

        t = dt * self.speed
        self.sim_time += t
        contact = (rs_a + rs_b) * 1.15

        if not self.merged:
            safe = max(self.separation, contact * 0.92)
            mass_norm = total / 65.0
            k = 6.2 * (eta / 0.247) * (mass_norm ** 1.35)
            self.separation -= (k / (safe ** 3)) * t
            omega = 15.5 * math.sqrt(mass_norm) / (safe ** 1.5) * (1.0 + 0.45 * (rs_a + rs_b) / safe)
            self.phase += omega * t
            amp = min(0.95, 0.14 * ((eta / 0.247) ** 0.7) * (4.6 / max(safe, 0.4)))
            self.strain.append(amp * math.cos(2.0 * self.phase))
            if self.separation <= contact:
                self.separation = 0.0
                self.merged = True
                self.ringdown_time = 0.0
                self.burst_radius = (rs_a + rs_b) * 1.2
                self.burst_strength = 1.0
        else:
            self.ringdown_time += t
            qnm = 18.0 * math.sqrt(total / 65.0)
            self.phase += qnm * 0.5 * t
            damp = math.exp(-self.ringdown_time * 1.55)
            self.strain.append(0.96 * damp * math.cos(qnm * self.ringdown_time))
            self.burst_radius += t * 7.5
            self.burst_strength = max(0.0, self.burst_strength - t * 0.55)

    def draw_hud(self, cam, pos_a, pos_b):
        self.hud_surface.fill((0, 0, 0, 0))
        total, eta, rs_a, rs_b, chirp = self.params()

        # Trails
        if self.show_trails:
            for pts, rgb in [(self.trail_a, (116, 184, 255)), (self.trail_b, (255, 190, 116))]:
                pts_list = list(pts)
                for i in range(1, len(pts_list)):
                    p0 = self.project(pts_list[i - 1], cam)
                    p1 = self.project(pts_list[i], cam)
                    if p0 and p1:
                        alpha = int((i / len(pts_list)) * 140)
                        pygame.draw.line(self.hud_surface, (*rgb, alpha), (p0[0], p0[1]), (p1[0], p1[1]), 2)

        # Labels
        if self.show_labels:
            def draw_tag(pos, rs, text, color):
                q = self.project(pos, cam)
                if not q:
                    return
                px = (rs / (q[2] * self.fov)) * (self.height * 0.5)
                y = q[1] + max(22.0, px * 1.35 + 10.0)
                surf = self.font_body.render(text, True, color)
                rect = surf.get_rect(center=(int(q[0]), int(y)))
                bg = rect.inflate(12, 6)
                pygame.draw.rect(self.hud_surface, (3, 5, 10, 175), bg)
                self.hud_surface.blit(surf, rect)

            if self.merged:
                rem = total * 0.95
                rr = math.sqrt(rs_a * rs_a + rs_b * rs_b) * 1.12
                draw_tag(np.zeros(3, dtype="f4"), rr, f"Remnant ({rem:.1f} M_sun)", (255, 240, 216))
            else:
                draw_tag(pos_a, rs_a, f"1 ({self.mass_a:.0f} M_sun)", (198, 228, 255))
                draw_tag(pos_b, rs_b, f"2 ({self.mass_b:.0f} M_sun)", (255, 224, 180))

        # Rectangular Right Control Panel (or collapsed toggle badge)
        if self.panel_visible:
            pw, ph = 300, 340
            px, py = self.width - pw - 16, 16
            pygame.draw.rect(self.hud_surface, (3, 5, 10, 165), (px, py, pw, ph))
            pygame.draw.rect(self.hud_surface, (255, 255, 255, 70), (px, py, pw, ph), 1)

            ratio = min(self.mass_a, self.mass_b) / max(self.mass_a, self.mass_b)
            radiated = total * 0.048 * (eta / 0.25)
            lines = [
                ("MERGING BLACK HOLES  [H: Hide]", self.font_title, (255, 255, 255)),
                ("", self.font_body, (200, 200, 200)),
                (f"BH 1 Mass [Q/A]: {self.mass_a:.0f} M_sun", self.font_body, (220, 235, 255)),
                (f"BH 2 Mass [E/D]: {self.mass_b:.0f} M_sun", self.font_body, (255, 230, 200)),
                (f"Initial Sep [Z/X]: {self.sep_factor:.2f}x", self.font_body, (235, 235, 235)),
                (f"Speed [1-4]: {self.speed:.1f}x ({'RUN' if self.running else 'PAUSE'})", self.font_body, (235, 235, 235)),
                ("", self.font_body, (200, 200, 200)),
                (f"Trails [T]: {'ON' if self.show_trails else 'OFF'} | Ripples [W]: {'ON' if self.show_waves else 'OFF'}", self.font_mono, (200, 215, 240)),
                (f"Labels [L]: {'ON' if self.show_labels else 'OFF'} | Reset [R]", self.font_mono, (200, 215, 240)),
                ("", self.font_body, (200, 200, 200)),
                (f"Total Mass:       {total:.0f} M_sun", self.font_mono, (255, 255, 255)),
                (f"Chirp Mass:       {chirp:.1f} M_sun", self.font_mono, (255, 255, 255)),
                (f"Mass Ratio:       {ratio:.2f}", self.font_mono, (255, 255, 255)),
                (f"Radiated Energy:  ~{radiated:.2f} M_sun c^2", self.font_mono, (255, 255, 255)),
                (f"Phase:            {'RINGDOWN' if self.merged else 'INSPIRAL'}", self.font_mono, (255, 211, 155)),
            ]
            cy = py + 14
            for text, font, col in lines:
                if text:
                    surf = font.render(text, True, col)
                    self.hud_surface.blit(surf, (px + 14, cy))
                cy += 20
        else:
            bw, bh = 136, 30
            bx, by = self.width - bw - 16, 16
            pygame.draw.rect(self.hud_surface, (3, 5, 10, 175), (bx, by, bw, bh))
            pygame.draw.rect(self.hud_surface, (255, 255, 255, 80), (bx, by, bw, bh), 1)
            surf = self.font_mono.render("CONTROLS [H]", True, (255, 255, 255))
            self.hud_surface.blit(surf, (bx + 14, by + 8))

        # Bottom GW Strain Trace
        sw = min(760, self.width - 32)
        sh = 54
        sx = (self.width - sw) // 2
        sy = self.height - sh - 14
        pygame.draw.rect(self.hud_surface, (6, 10, 19, 215), (sx, sy, sw, sh))
        pygame.draw.rect(self.hud_surface, (146, 174, 221, 70), (sx, sy, sw, sh), 1)
        pygame.draw.line(self.hud_surface, (194, 211, 238, 60), (sx, sy + sh // 2), (sx + sw, sy + sh // 2), 1)

        pts = []
        s_list = list(self.strain)
        for i, val in enumerate(s_list):
            x = sx + (i / max(1, len(s_list) - 1)) * sw
            y = sy + sh * 0.5 - val * (sh * 0.38)
            pts.append((x, y))
        if len(pts) > 1:
            pygame.draw.lines(self.hud_surface, (137, 190, 255, 240), False, pts, 2)

        gw_freq = (
            round(240.0 * (65.0 / total))
            if self.merged
            else min(260, max(28, round(32.0 * ((4.6 / max(self.separation, 0.9)) ** 1.5) * math.sqrt(65.0 / total))))
        )
        lbl = self.font_mono.render("MODEL GW STRAIN h+(t)", True, (191, 217, 255))
        freq_lbl = self.font_mono.render(f"f_gw: {gw_freq} Hz", True, (255, 211, 155))
        self.hud_surface.blit(lbl, (sx + 8, sy + 5))
        self.hud_surface.blit(freq_lbl, (sx + sw - freq_lbl.get_width() - 8, sy + sh - 18))

        raw = pygame.image.tostring(self.hud_surface, "RGBA", False)
        self.hud_tex.write(raw)

    def run(self):
        clock = pygame.time.Clock()
        while True:
            dt = min(clock.tick(60) / 1000.0, 0.05)
            for event in pygame.event.get():
                if event.type == pygame.QUIT:
                    pygame.quit()
                    sys.exit()
                elif event.type == pygame.VIDEORESIZE:
                    self.width, self.height = max(1, event.w), max(1, event.h)
                    self.ctx.viewport = (0, 0, self.width, self.height)
                    self.hud_surface = pygame.Surface((self.width, self.height), pygame.SRCALPHA)
                    self.hud_tex.release()
                    self.hud_tex = self.ctx.texture((self.width, self.height), 4)
                    self.hud_tex.filter = (moderngl.LINEAR, moderngl.LINEAR)
                elif event.type == pygame.MOUSEBUTTONDOWN and event.button == 1:
                    self.dragging = True
                    self.last_mouse = event.pos
                elif event.type == pygame.MOUSEBUTTONUP and event.button == 1:
                    self.dragging = False
                elif event.type == pygame.MOUSEMOTION and self.dragging:
                    dx = event.pos[0] - self.last_mouse[0]
                    dy = event.pos[1] - self.last_mouse[1]
                    self.last_mouse = event.pos
                    self.target_yaw -= dx * 0.006
                    self.target_pitch = max(0.04, min(1.48, self.target_pitch + dy * 0.0055))
                elif event.type == pygame.MOUSEWHEEL:
                    factor = 1.07 if event.y < 0 else 0.93
                    self.target_distance = max(4.6, min(22.0, self.target_distance * factor))
                elif event.type == pygame.KEYDOWN:
                    if event.key == pygame.K_SPACE:
                        self.running = not self.running
                    elif event.key == pygame.K_r:
                        self.reset()
                    elif event.key == pygame.K_h:
                        self.panel_visible = not self.panel_visible
                    elif event.key == pygame.K_t:
                        self.show_trails = not self.show_trails
                    elif event.key == pygame.K_w:
                        self.show_waves = not self.show_waves
                    elif event.key == pygame.K_l:
                        self.show_labels = not self.show_labels
                    elif event.key == pygame.K_1:
                        self.speed = 0.5
                    elif event.key == pygame.K_2:
                        self.speed = 1.0
                    elif event.key == pygame.K_3:
                        self.speed = 2.0
                    elif event.key == pygame.K_4:
                        self.speed = 4.0
                    elif event.key == pygame.K_q:
                        self.mass_a = min(80.0, self.mass_a + 1.0)
                        self.reset()
                    elif event.key == pygame.K_a:
                        self.mass_a = max(10.0, self.mass_a - 1.0)
                        self.reset()
                    elif event.key == pygame.K_e:
                        self.mass_b = min(80.0, self.mass_b + 1.0)
                        self.reset()
                    elif event.key == pygame.K_d:
                        self.mass_b = max(10.0, self.mass_b - 1.0)
                        self.reset()
                    elif event.key == pygame.K_z:
                        self.sep_factor = max(0.55, round(self.sep_factor - 0.05, 2))
                        self.reset()
                    elif event.key == pygame.K_x:
                        self.sep_factor = min(1.35, round(self.sep_factor + 0.05, 2))
                        self.reset()

            self.step(dt)
            total, _, rs_a_base, rs_b_base, _ = self.params()
            cam = self.camera_pos()
            pos_a = np.zeros(3, dtype="f4")
            pos_b = np.zeros(3, dtype="f4")
            rs_a, rs_b, blend, ring_amp = rs_a_base, rs_b_base, 0.0, 0.0

            if self.merged:
                rs_a = math.sqrt(rs_a_base ** 2 + rs_b_base ** 2) * 1.10
                rs_b = 0.001
                blend = 1.0
                ring_amp = 0.13 * math.exp(-self.ringdown_time * 1.55)
                if self.running and self.trail_a:
                    self.trail_a.popleft()
                    self.trail_b.popleft()
            else:
                ra = self.separation * (self.mass_b / total)
                rb = self.separation * (self.mass_a / total)
                pos_a[:] = [math.cos(self.phase) * ra, 0.0, math.sin(self.phase) * ra]
                pos_b[:] = [-math.cos(self.phase) * rb, 0.0, -math.sin(self.phase) * rb]
                threshold = 2.45 * (rs_a_base + rs_b_base)
                if self.separation < threshold:
                    blend = max(0.0, min(1.0, 1.0 - (self.separation - (rs_a_base + rs_b_base) * 1.15) / (threshold - (rs_a_base + rs_b_base) * 1.15)))
                if self.running:
                    self.trail_a.append(pos_a.copy())
                    self.trail_b.append(pos_b.copy())

            self.prog["uResolution"].value = (float(self.width), float(self.height))
            self.prog["uTime"].value = self.sim_time
            self.prog["uPhase"].value = self.phase
            self.prog["uCamPos"].value = tuple(cam)
            self.prog["uCamTarget"].value = (0.0, 0.0, 0.0)
            self.prog["uFov"].value = self.fov
            self.prog["uPosA"].value = tuple(pos_a)
            self.prog["uPosB"].value = tuple(pos_b)
            self.prog["uRsA"].value = rs_a
            self.prog["uRsB"].value = rs_b
            self.prog["uMerged"].value = 1.0 if self.merged else 0.0
            self.prog["uMergerBlend"].value = blend
            self.prog["uRingdownAmp"].value = ring_amp
            self.prog["uBurstRadius"].value = self.burst_radius
            self.prog["uBurstStrength"].value = self.burst_strength
            self.prog["uShowWaves"].value = 1.0 if self.show_waves else 0.0

            self.ctx.clear(0.01, 0.02, 0.04)
            self.vao.render(moderngl.TRIANGLES)

            self.draw_hud(cam, pos_a, pos_b)
            self.hud_tex.use(0)
            self.hud_prog["uOverlayTex"].value = 0
            self.hud_vao.render(moderngl.TRIANGLES)

            pygame.display.flip()


if __name__ == "__main__":
    BinaryBlackHoleSim().run()

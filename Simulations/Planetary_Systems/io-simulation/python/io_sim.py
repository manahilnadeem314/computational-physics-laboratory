"""Core physics and state model for the Io volcanic plume simulation."""

from dataclasses import dataclass, field
import math
from typing import Dict, List, Optional, Tuple

IO_RADIUS_KM: float = 1821.6
IO_ORBIT_PERIOD_DAYS: float = 1.77
IO_UNIT_RADIUS: float = 1.0


@dataclass(frozen=True)
class Volcano:
    id: str
    name: str
    volcano_type: str
    lat_deg: float
    lon_deg: float
    plume_height: float
    plume_height_km: str
    fallout: str
    color_hex: int
    description: str


VOLCANOES: Tuple[Volcano, ...] = (
    Volcano(
        id="loki",
        name="Loki Patera",
        volcano_type="Magma lake",
        lat_deg=13.0,
        lon_deg=-51.0,
        plume_height=0.24,
        plume_height_km="~220 km",
        fallout="Sulfur and SO2",
        color_hex=0xFF9D2E,
        description="Wide volcanic pit about 202 km across with a slow magma cycle and sulfur and SO2 vents.",
    ),
    Volcano(
        id="pele",
        name="Pele",
        volcano_type="Plume",
        lat_deg=-18.7,
        lon_deg=-102.5,
        plume_height=0.34,
        plume_height_km="~300 - 400 km",
        fallout="Red sulfur ring",
        color_hex=0xFF5A1F,
        description="High arching plume that leaves a reddish-orange ring of sulfur around the vent.",
    ),
    Volcano(
        id="tvashtar",
        name="Tvashtar Paterae",
        volcano_type="Fissure",
        lat_deg=62.8,
        lon_deg=28.0,
        plume_height=0.31,
        plume_height_km="~330 km",
        fallout="Ash and sulfur",
        color_hex=0xFFB732,
        description="North polar calderas known for lava curtains and tall eruptive plumes.",
    ),
    Volcano(
        id="prometheus",
        name="Prometheus",
        volcano_type="Plume",
        lat_deg=-1.5,
        lon_deg=-26.0,
        plume_height=0.17,
        plume_height_km="~75 - 100 km",
        fallout="SO2 frost ring",
        color_hex=0xFFC847,
        description="Long-lived plume formed where moving lava heats SO2 frost.",
    ),
    Volcano(
        id="pillan",
        name="Pillan Patera",
        volcano_type="Caldera",
        lat_deg=-12.3,
        lon_deg=-88.0,
        plume_height=0.21,
        plume_height_km="~140 km",
        fallout="Dark ash",
        color_hex=0xFF7024,
        description="Caldera near Pele that coats bright sulfurous ground with dark fallout.",
    ),
    Volcano(
        id="amirani",
        name="Amirani",
        volcano_type="Lava flow",
        lat_deg=24.5,
        lon_deg=-115.0,
        plume_height=0.16,
        plume_height_km="~80 km",
        fallout="Sulfur mist",
        color_hex=0xFFAA2B,
        description="Source of long active lava flows stretching over 300 km.",
    ),
    Volcano(
        id="zamama",
        name="Zamama",
        volcano_type="Caldera",
        lat_deg=18.4,
        lon_deg=-12.0,
        plume_height=0.18,
        plume_height_km="~110 km",
        fallout="SO2 and sulfur",
        color_hex=0xFFB838,
        description="Active vent set among bright yellow plains and dark volcanic spots.",
    ),
)

VOLCANO_BY_ID: Dict[str, Volcano] = {v.id: v for v in VOLCANOES}


def hash_2d(x: float, y: float, seed: float = 1337.0) -> float:
    h = math.sin(x * 127.1 + y * 311.7 + seed * 74.7) * 43758.5453123
    return h - math.floor(h)


def smooth_noise(x: float, y: float, seed: float = 1337.0) -> float:
    ix = math.floor(x)
    iy = math.floor(y)
    fx = x - ix
    fy = y - iy
    ux = fx * fx * (3.0 - 2.0 * fx)
    uy = fy * fy * (3.0 - 2.0 * fy)

    a = hash_2d(ix, iy, seed)
    b = hash_2d(ix + 1.0, iy, seed)
    c = hash_2d(ix, iy + 1.0, seed)
    d = hash_2d(ix + 1.0, iy + 1.0, seed)

    return a + (b - a) * ux + (c - a) * uy + (a - b - c + d) * ux * uy


def fbm(x: float, y: float, octaves: int = 5, seed: float = 1337.0) -> float:
    value = 0.0
    amp = 0.5
    freq = 1.0
    for i in range(octaves):
        value += amp * smooth_noise(x * freq, y * freq, seed + i * 31.0)
        freq *= 2.02
        amp *= 0.5
    return value


def _lerp(a: float, b: float, t: float) -> float:
    return a + (b - a) * t


def _normalize(v: Tuple[float, float, float]) -> Tuple[float, float, float]:
    norm = math.sqrt(v[0] * v[0] + v[1] * v[1] + v[2] * v[2])
    if norm <= 1e-12:
        return (0.0, 1.0, 0.0)
    return (v[0] / norm, v[1] / norm, v[2] / norm)


def _cross(
    a: Tuple[float, float, float], b: Tuple[float, float, float]
) -> Tuple[float, float, float]:
    return (
        a[1] * b[2] - a[2] * b[1],
        a[2] * b[0] - a[0] * b[2],
        a[0] * b[1] - a[1] * b[0],
    )


def _dot(a: Tuple[float, float, float], b: Tuple[float, float, float]) -> float:
    return a[0] * b[0] + a[1] * b[1] + a[2] * b[2]


def lat_lon_to_vec3(
    lat_deg: float, lon_deg: float, radius: float = IO_UNIT_RADIUS
) -> Tuple[float, float, float]:
    lat = math.radians(lat_deg)
    lon = math.radians(lon_deg)
    x = -radius * math.cos(lat) * math.cos(lon)
    y = radius * math.sin(lat)
    z = radius * math.cos(lat) * math.sin(lon)
    return (x, y, z)


@dataclass
class PlumeParticle:
    volcano_index: int
    particle_index: int
    phase: float
    cycle_speed: float
    arc_reach: float
    radial_dir: Tuple[float, float, float]
    position: Tuple[float, float, float] = (0.0, 0.0, 0.0)


@dataclass
class SimState:
    sim_speed: float = 1.0
    saved_speed: float = 1.0
    paused: bool = False
    plume_intensity: float = 1.0
    surge_boost: float = 0.0
    auto_rotate: bool = True
    show_markers: bool = True
    selected_volcano_id: str = "loki"
    target_rot_x: float = 0.14
    target_rot_y: float = 0.55
    current_rot_x: float = 0.14
    current_rot_y: float = 0.55
    camera_distance: float = 3.35
    target_camera_distance: float = 3.35
    elapsed_sim_time: float = 0.0
    particles: List[PlumeParticle] = field(default_factory=list)


class IoSimulation:
    def __init__(self, particles_per_volcano: int = 130) -> None:
        self.particles_per_volcano = max(1, particles_per_volcano)
        self.state = SimState()
        self._init_particles()
        self._update_plumes(0.0)

    def _init_particles(self) -> None:
        particles: List[PlumeParticle] = []
        for v_idx, v in enumerate(VOLCANOES):
            surface_pos = lat_lon_to_vec3(v.lat_deg, v.lon_deg, IO_UNIT_RADIUS * 1.003)
            normal = _normalize(surface_pos)
            ref_vec = (0.0, 1.0, 0.0) if abs(normal[1]) < 0.9 else (1.0, 0.0, 0.0)
            tangent1 = _normalize(_cross(ref_vec, normal))
            tangent2 = _normalize(_cross(normal, tangent1))

            for p in range(self.particles_per_volcano):
                pd = float(p)
                vd = float(v_idx)
                phase = hash_2d(pd, vd * 13.0 + 1.7, 777.0)
                azimuth = hash_2d(pd, vd * 17.0 + 2.9, 777.0) * 2.0 * math.pi
                spread_angle = 0.08 + hash_2d(pd, vd * 19.0 + 4.1, 777.0) * 0.34
                speed_scale = 0.72 + hash_2d(pd, vd * 23.0 + 6.3, 777.0) * 0.45

                dir_x = math.cos(azimuth) * math.sin(spread_angle)
                dir_z = math.sin(azimuth) * math.sin(spread_angle)
                dir_y = math.cos(spread_angle)

                radial_dir = _normalize(
                    (
                        tangent1[0] * dir_x + tangent2[0] * dir_z + normal[0] * dir_y,
                        tangent1[1] * dir_x + tangent2[1] * dir_z + normal[1] * dir_y,
                        tangent1[2] * dir_x + tangent2[2] * dir_z + normal[2] * dir_y,
                    )
                )
                cycle_speed = (0.28 + hash_2d(pd, vd * 29.0 + 8.5, 777.0) * 0.24) * speed_scale
                arc_reach = (0.14 + hash_2d(pd, vd * 31.0 + 9.7, 777.0) * 0.16) * (
                    v.plume_height / 0.22
                )

                particles.append(
                    PlumeParticle(
                        volcano_index=v_idx,
                        particle_index=p,
                        phase=phase,
                        cycle_speed=cycle_speed,
                        arc_reach=arc_reach,
                        radial_dir=radial_dir,
                        position=surface_pos,
                    )
                )
        self.state.particles = particles

    def focus_on_volcano(self, volcano_id: str) -> Optional[Volcano]:
        v = VOLCANO_BY_ID.get(volcano_id)
        if v is None:
            return None
        self.state.selected_volcano_id = v.id
        surface_dir = _normalize(lat_lon_to_vec3(v.lat_deg, v.lon_deg, 1.0))
        self.state.target_rot_y = math.atan2(-surface_dir[0], surface_dir[2])
        clamped_y = max(-0.95, min(0.95, surface_dir[1]))
        self.state.target_rot_x = math.asin(clamped_y)
        self.state.target_camera_distance = min(self.state.target_camera_distance, 2.75)
        return v

    def trigger_burst(self) -> None:
        self.state.surge_boost = 1.0

    def toggle_pause(self) -> None:
        if not self.state.paused:
            self.state.saved_speed = self.state.sim_speed if self.state.sim_speed > 0.0 else 1.0
            self.state.paused = True
        else:
            restore = self.state.saved_speed if self.state.saved_speed > 0.0 else 1.0
            self.state.sim_speed = restore
            self.state.paused = False

    def reset_view(self) -> None:
        self.state.target_rot_x = 0.14
        self.state.target_rot_y = 0.55
        self.state.target_camera_distance = 3.35

    def _update_plumes(self, dt: float) -> None:
        effective_intensity = min(
            3.0, self.state.plume_intensity + self.state.surge_boost * 1.15
        )
        height_multiplier = min(
            1.85,
            0.65 + effective_intensity * 0.55 + self.state.surge_boost * 0.45,
        )

        for pt in self.state.particles:
            v = VOLCANOES[pt.volcano_index]
            surface_pos = lat_lon_to_vec3(v.lat_deg, v.lon_deg, IO_UNIT_RADIUS * 1.003)
            normal = _normalize(surface_pos)

            pt.phase += dt * pt.cycle_speed * (0.65 + 0.45 * effective_intensity)
            while pt.phase >= 1.0:
                pt.phase -= 1.0
            while pt.phase < 0.0:
                pt.phase += 1.0

            t = pt.phase
            altitude = 4.0 * t * (1.0 - t) * v.plume_height * height_multiplier
            lateral_spread = (t ** 1.15) * pt.arc_reach * height_multiplier

            n_dot_r = _dot(pt.radial_dir, normal)
            lat_vec = (
                pt.radial_dir[0] - normal[0] * n_dot_r,
                pt.radial_dir[1] - normal[1] * n_dot_r,
                pt.radial_dir[2] - normal[2] * n_dot_r,
            )
            lat_len = math.sqrt(_dot(lat_vec, lat_vec))
            if lat_len > 1e-6:
                lat_vec = (lat_vec[0] / lat_len, lat_vec[1] / lat_len, lat_vec[2] / lat_len)
            else:
                lat_vec = (0.0, 0.0, 0.0)

            pos = (
                surface_pos[0] + lat_vec[0] * lateral_spread + normal[0] * altitude,
                surface_pos[1] + lat_vec[1] * lateral_spread + normal[1] * altitude,
                surface_pos[2] + lat_vec[2] * lateral_spread + normal[2] * altitude,
            )
            r_len = math.sqrt(_dot(pos, pos))
            min_r = IO_UNIT_RADIUS * 1.002
            if r_len < min_r and r_len > 1e-12:
                scale = min_r / r_len
                pos = (pos[0] * scale, pos[1] * scale, pos[2] * scale)

            pt.position = pos

    def step(self, raw_dt: float) -> None:
        clamped_dt = max(0.0, min(0.05, raw_dt))
        active_speed = 0.0 if self.state.paused else self.state.sim_speed
        dt = clamped_dt * active_speed

        self.state.elapsed_sim_time += dt

        if self.state.surge_boost > 0.0:
            self.state.surge_boost = max(0.0, self.state.surge_boost - clamped_dt * 0.35)

        if self.state.auto_rotate and not self.state.paused and dt > 0.0:
            self.state.target_rot_y += dt * 0.14

        rot_lerp = min(1.0, clamped_dt * 8.5)
        self.state.current_rot_x = _lerp(
            self.state.current_rot_x, self.state.target_rot_x, rot_lerp
        )
        self.state.current_rot_y = _lerp(
            self.state.current_rot_y, self.state.target_rot_y, rot_lerp
        )

        cam_lerp = min(1.0, clamped_dt * 9.0)
        self.state.camera_distance = _lerp(
            self.state.camera_distance, self.state.target_camera_distance, cam_lerp
        )

        self._update_plumes(dt)

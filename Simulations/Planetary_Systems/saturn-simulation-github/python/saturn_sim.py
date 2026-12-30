import math
import numpy as np
import matplotlib.pyplot as plt
from matplotlib.widgets import Slider, Button


class SaturnSimulation:
    def __init__(self, num_particles: int = 4500, num_stars: int = 350):
        rng = np.random.default_rng(42)

        # Default parameters: Bloom and Sparkle start at lowest setting (0.0)
        self.ring_velocity = 1.0
        self.planet_spin = 1.0
        self.bloom_intensity = 0.0
        self.sparkle_intensity = 0.0
        self.starfield_intensity = 1.0
        self.paused = False
        self.sim_time = 0.0

        self.tilt_rad = math.radians(26.73)
        self.foreshorten_y = 0.34
        self.planet_radius = 1.0

        # Starfield
        self.star_x = rng.uniform(-6.5, 6.5, size=num_stars)
        self.star_y = rng.uniform(-4.5, 4.5, size=num_stars)
        self.star_sizes = rng.uniform(1.5, 14.0, size=num_stars)
        self.star_phases = rng.uniform(0.0, 2.0 * math.pi, size=num_stars)

        # Keplerian ring particles
        radii = rng.uniform(1.55, 3.85, size=num_particles)
        # Thin out Cassini division band around r = 2.65..2.85
        keep_mask = ~((radii > 2.64) & (radii < 2.86) & (rng.random(size=num_particles) < 0.82))
        self.radii = radii[keep_mask]
        self.angles = rng.uniform(0.0, 2.0 * math.pi, size=self.radii.shape[0])
        self.speeds = 1.25 / (self.radii ** 1.35)
        self.phases = rng.uniform(0.0, 2.0 * math.pi, size=self.radii.shape[0])
        self.particle_sizes = rng.uniform(0.4, 2.6, size=self.radii.shape[0])

        # Color gradient across rings
        norm_r = (self.radii - 1.55) / (3.85 - 1.55)
        self.ring_colors = np.zeros((self.radii.shape[0], 3))
        self.ring_colors[:, 0] = np.clip(0.96 - 0.18 * norm_r, 0.0, 1.0)
        self.ring_colors[:, 1] = np.clip(0.74 - 0.14 * norm_r + 0.06 * np.sin(norm_r * 25.0), 0.0, 1.0)
        self.ring_colors[:, 2] = np.clip(0.42 + 0.42 * (norm_r ** 1.6), 0.0, 1.0)

        self._build_ui()

    def _project_ring(self):
        lx = np.cos(self.angles) * self.radii
        ly = np.sin(self.angles) * self.radii * self.foreshorten_y
        cos_t = math.cos(self.tilt_rad)
        sin_t = math.sin(self.tilt_rad)
        rx = lx * cos_t - ly * sin_t
        ry = lx * sin_t + ly * cos_t
        is_back = ly < 0.0

        # Shadow cast by Saturn
        in_shadow = (rx < 0.0) & (np.abs(ry) < self.planet_radius * 0.88) & (np.abs(rx) < self.planet_radius * 2.0)
        shade = np.where(in_shadow, 0.30, 1.0)

        glint = np.zeros_like(self.angles)
        if self.sparkle_intensity > 0.0:
            w = 0.5 + 0.5 * np.sin(self.sim_time * 3.8 + self.phases * 5.0)
            glint = (w ** 8.0) * self.sparkle_intensity

        cols = np.clip(self.ring_colors * shade[:, None] * (1.0 + glint[:, None] * 0.65), 0.0, 1.0)
        sizes = self.particle_sizes * (1.0 + glint * 0.85)
        return rx, ry, is_back, cols, sizes

    def _build_ui(self):
        plt.style.use("dark_background")
        self.fig = plt.figure(figsize=(11.5, 7.2))
        self.fig.patch.set_facecolor("#05070a")

        self.ax = self.fig.add_axes([0.04, 0.08, 0.68, 0.86])
        self.ax.set_facecolor("#05070a")
        self.ax.set_aspect("equal")
        self.ax.set_xlim(-4.6, 4.6)
        self.ax.set_ylim(-3.6, 3.6)
        self.ax.axis("off")

        self.star_scatter = self.ax.scatter(
            self.star_x, self.star_y, s=self.star_sizes, c="#dce8f8", alpha=0.7, edgecolors="none"
        )
        self.back_scatter = self.ax.scatter([], [], s=[], c=[], alpha=0.85, edgecolors="none")

        # Saturn sphere & banded atmosphere
        theta = np.linspace(0, 2 * np.pi, 120)
        phi = np.linspace(-np.pi / 2, np.pi / 2, 60)
        th, ph = np.meshgrid(theta, phi)
        sx = self.planet_radius * np.cos(ph) * np.cos(th)
        sy = self.planet_radius * 0.902 * np.sin(ph)
        cos_t = math.cos(self.tilt_rad)
        sin_t = math.sin(self.tilt_rad)
        px = sx * cos_t - sy * sin_t
        py = sx * sin_t + sy * cos_t
        self.planet_surface = self.ax.contourf(px, py, np.sin(ph * 14.0), levels=24, cmap="YlOrBr", alpha=0.95)

        self.front_scatter = self.ax.scatter([], [], s=[], c=[], alpha=0.9, edgecolors="none")

        # Sliders on right
        slider_specs = [
            ("Ring Velocity", 0.0, 3.0, self.ring_velocity, 0.78),
            ("Planet Spin", 0.0, 4.0, self.planet_spin, 0.70),
            ("Bloom Intensity", 0.0, 1.8, self.bloom_intensity, 0.62),
            ("Sparkle", 0.0, 2.5, self.sparkle_intensity, 0.54),
            ("Starfield & Cosmos", 0.0, 2.2, self.starfield_intensity, 0.46),
        ]

        self.sliders = {}
        for label, vmin, vmax, vinit, y_pos in slider_specs:
            ax_s = self.fig.add_axes([0.76, y_pos, 0.20, 0.025], facecolor="#121418")
            s = Slider(ax_s, label, vmin, vmax, valinit=vinit, color="#ffffff")
            s.label.set_fontsize(8.5)
            s.valtext.set_fontsize(8.0)
            self.sliders[label] = s

        self.sliders["Ring Velocity"].on_changed(lambda v: setattr(self, "ring_velocity", float(v)))
        self.sliders["Planet Spin"].on_changed(lambda v: setattr(self, "planet_spin", float(v)))
        self.sliders["Bloom Intensity"].on_changed(lambda v: setattr(self, "bloom_intensity", float(v)))
        self.sliders["Sparkle"].on_changed(lambda v: setattr(self, "sparkle_intensity", float(v)))
        self.sliders["Starfield & Cosmos"].on_changed(lambda v: setattr(self, "starfield_intensity", float(v)))

        ax_pause = self.fig.add_axes([0.76, 0.34, 0.09, 0.045])
        self.btn_pause = Button(ax_pause, "Pause", color="#111111", hovercolor="#262626")
        self.btn_pause.on_clicked(self._toggle_pause)

        ax_reset = self.fig.add_axes([0.87, 0.34, 0.09, 0.045])
        self.btn_reset = Button(ax_reset, "Reset", color="#111111", hovercolor="#262626")
        self.btn_reset.on_clicked(self._reset)

        self.timer = self.fig.canvas.new_timer(interval=33)
        self.timer.add_callback(self._update_frame)
        self.timer.start()
        self._update_frame()

    def _toggle_pause(self, _event):
        self.paused = not self.paused
        self.btn_pause.label.set_text("Resume" if self.paused else "Pause")

    def _reset(self, _event):
        self.paused = False
        self.btn_pause.label.set_text("Pause")
        self.sliders["Ring Velocity"].set_val(1.0)
        self.sliders["Planet Spin"].set_val(1.0)
        self.sliders["Bloom Intensity"].set_val(0.0)
        self.sliders["Sparkle"].set_val(0.0)
        self.sliders["Starfield & Cosmos"].set_val(1.0)

    def _update_frame(self):
        dt = 0.033
        if not self.paused:
            self.sim_time += dt
            self.angles += self.speeds * dt * 0.45 * self.ring_velocity

        twinkle = 0.7 + 0.3 * np.sin(self.sim_time * 2.0 + self.star_phases)
        star_alpha = np.clip(0.75 * twinkle * self.starfield_intensity, 0.0, 1.0)
        self.star_scatter.set_alpha(float(np.mean(star_alpha)) if self.starfield_intensity > 0 else 0.0)
        self.star_scatter.set_visible(self.starfield_intensity > 0.001)

        rx, ry, is_back, cols, sizes = self._project_ring()

        self.back_scatter.set_offsets(np.column_stack([rx[is_back], ry[is_back]]))
        self.back_scatter.set_sizes(sizes[is_back])
        self.back_scatter.set_facecolors(cols[is_back])

        self.front_scatter.set_offsets(np.column_stack([rx[~is_back], ry[~is_back]]))
        self.front_scatter.set_sizes(sizes[~is_back])
        self.front_scatter.set_facecolors(cols[~is_back])

        self.fig.canvas.draw_idle()


if __name__ == "__main__":
    SaturnSimulation()
    plt.show()

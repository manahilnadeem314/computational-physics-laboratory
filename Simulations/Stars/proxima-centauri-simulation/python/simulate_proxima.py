from dataclasses import dataclass
import math


@dataclass
class StarParameters:
    name: str = "Proxima Centauri"
    spectral_class: str = "M5.5Ve"
    distance_ly: float = 4.2465
    effective_temp_k: float = 2900.0
    mass_solar: float = 0.122
    radius_solar: float = 0.154
    luminosity_solar: float = 0.0017


class ProximaCentauriModel:
    def __init__(self, params: StarParameters | None = None) -> None:
        self.params = params or StarParameters()
        self.time_s: float = 0.0
        self.convection: float = 1.0
        self.corona_glow: float = 1.0
        self.rotation_rate: float = 1.0
        self.flare_boost: float = 0.0

    def trigger_flare(self, intensity: float = 1.0) -> None:
        self.flare_boost = min(1.5, self.flare_boost + intensity)

    def advance(self, dt: float) -> dict[str, float]:
        self.time_s += dt
        self.flare_boost = max(0.0, self.flare_boost - dt * 0.45)

        convection_pulse = 0.5 + 0.25 * math.sin(self.time_s * 0.4 * self.convection) + 0.25 * math.cos(
            self.time_s * 0.27 * self.rotation_rate
        )
        effective_activity = max(0.0, convection_pulse * self.convection + self.flare_boost * 0.35)
        limb_corona = self.corona_glow * (1.0 + 0.5 * self.flare_boost)

        return {
            "time_s": round(self.time_s, 3),
            "effective_activity": round(effective_activity, 4),
            "corona_intensity": round(limb_corona, 4),
            "flare_boost": round(self.flare_boost, 4),
        }


if __name__ == "__main__":
    model = ProximaCentauriModel()
    model.trigger_flare(1.0)
    for _ in range(5):
        state = model.advance(0.5)
        print(state)
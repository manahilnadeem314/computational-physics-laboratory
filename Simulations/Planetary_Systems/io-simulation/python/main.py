"""CLI runner for the Python Io volcanic plume simulation."""

from io_sim import IO_ORBIT_PERIOD_DAYS, IO_RADIUS_KM, VOLCANOES, IoSimulation


def main() -> None:
    sim = IoSimulation(particles_per_volcano=130)
    print("=== Io Volcanic Plume Simulation (Python) ===")
    print(
        f"Radius: {IO_RADIUS_KM} km | Orbit: {IO_ORBIT_PERIOD_DAYS} d | Volcanoes: {len(VOLCANOES)}"
    )

    sim.focus_on_volcano("pele")
    sim.trigger_burst()

    dt = 0.05
    for step_idx in range(1, 11):
        sim.step(dt)
        if step_idx in (2, 6, 10):
            st = sim.state
            pele_pt = st.particles[130].position
            print(
                f"Step {step_idx:2d} | sim_t={st.elapsed_sim_time:.2f}s "
                f"| surge={st.surge_boost:.2f} | rotY={st.current_rot_y:.3f} "
                f"| sample_pele_pt=({pele_pt[0]:.3f}, {pele_pt[1]:.3f}, {pele_pt[2]:.3f})"
            )


if __name__ == "__main__":
    main()

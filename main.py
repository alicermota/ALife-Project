from core import Environment
from statistics import Statistics


# Sensible, viable defaults for a stable demonstration run.
DEFAULTS = {
    "starting_energy": 55,
    "predators": 8,
    "preys": 40,
    "food": 60,
    "energy_gain": 30,
    "movement_cost": 1,
    "hunger_limit": 0,
    "reproduction_probability": 0.5,
    "reproduction_cost": 12,
    "mutation_rate": 0.08,
    "max_zizoids": 120,
    "children": 1,
}


def run(steps=600, params=None, verbose=True):
    """Run the same simulation rules without opening the Pygame interface."""
    env = Environment(params or DEFAULTS)
    stats = Statistics()

    for i in range(steps):
        env.step()
        stats.update(env.preys, env.time)

        if not env.preys:
            print(f"Population went extinct at generation {env.time}.")
            break
        if env.good_results_achieved():
            print(f"Good results achieved at generation {env.time}.")
            break

        if verbose and env.time % 50 == 0:
            print(f"gen {env.time:4d} | preys {stats.population:3d} | "
                  f"oldest {stats.best:4d} | avg age {stats.average:6.1f} | "
                  f"youngest {stats.worst:3d} | food {len(env.food):3d}")

    print()
    print("Oldest age:", stats.best)
    print("Average age:", round(stats.average, 1))
    print("Youngest age:", stats.worst)
    print("Population:", stats.population)

    return env, stats


if __name__ == "__main__":
    run()

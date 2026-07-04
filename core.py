import random
from dataclasses import dataclass

from ga import crossover, mutate
from neural_network import NeuralNetwork, new_chromosome


GRID_WIDTH = 20
GRID_HEIGHT = 15
GRID_CELLS = GRID_WIDTH * GRID_HEIGHT
SUCCESS_MIN_GENERATIONS = 50

PARAMETERS = {
    # Keeping every parameter definition here lets the simulation and settings
    # screen share the same defaults, types, labels, minimums, and maximums.
    "starting_energy": {"label": "Starting energy", "type": int, "default": 55, "min": 1, "max": 300},
    "predators": {"label": "No. Wsiloids (predators)", "type": int, "default": 8, "min": 0, "max": 50},
    "preys": {"label": "No. Zizoids (preys)", "type": int, "default": 40, "min": 0, "max": 150},
    "food": {"label": "Food amount", "type": int, "default": 60, "min": 0, "max": 200},
    "energy_gain": {"label": "Energy gained eating", "type": int, "default": 30, "min": 0, "max": 200},
    "movement_cost": {"label": "Energy cost of moving", "type": int, "default": 1, "min": 0, "max": 20},
    "hunger_limit": {"label": "Death energy limit", "type": int, "default": 0, "min": 0, "max": 50},
    "reproduction_probability": {"label": "Reproduction probability", "type": float, "default": 0.5, "min": 0.0, "max": 1.0},
    "reproduction_cost": {"label": "Energy spent reproducing", "type": int, "default": 12, "min": 0, "max": 100},
    "mutation_rate": {"label": "Mutation rate", "type": float, "default": 0.08, "min": 0.0, "max": 1.0},
    "max_zizoids": {"label": "Max. Zizoids", "type": int, "default": 120, "min": 1, "max": GRID_CELLS},
    "children": {"label": "Children per reproduction", "type": int, "default": 1, "min": 1, "max": 2},
}

DIRECTIONS = [(0, -1), (1, 0), (0, 1), (-1, 0)]
ACTION_FRONT_RIGHT, ACTION_FRONT_LEFT = 0, 1
ACTION_FORWARD, ACTION_BACKWARD = 2, 3
ACTION_ROTATE, ACTION_STAY = 4, 5

# Eight visible squares relative to a north-facing Zizoid: the cells directly
# beside it and two three-cell rows ahead. No cell behind the Zizoid is visible.
# Encodings: empty=0, food=1, Zizoid=2, predator=3.
VISION_SQUARES = [
    (-1, -2), (0, -2), (1, -2),
    (-1, -1), (0, -1), (1, -1),
    (-1, 0), (1, 0),
]


def rotate(dx, dy, facing):
    """Turn a north-relative offset so it matches the Zizoid's direction."""
    for _ in range(facing):
        dx, dy = -dy, dx
    return dx, dy


def hunger_for_energy(energy):
    if energy > 100:
        return 0
    if energy >= 50:
        return 1
    return 2


def desire_for_age(age):
    if age < 10:
        return 0
    if age <= 100:
        return 2
    if age <= 200:
        return 1.5
    return 2


@dataclass(eq=False)
class Entity:
    kind: str
    x: int
    y: int
    energy: float = 0
    age: int = 0
    facing: int = 0
    inactivity: int = 0

    def __post_init__(self):
        if self.kind == "prey":
            self.facing = random.randint(0, 3)


class Environment:
    """Owns the world and applies all rules for one simulation run."""

    def __init__(self, params=None, randomize=False):
        self.params = build_parameters(params, randomize)
        self.width = GRID_WIDTH
        self.height = GRID_HEIGHT
        self.time = 0
        self.predators = []
        self.preys = []
        self.food = set()
        # These three lists always use matching indexes. For example, index 4
        # refers to the same Zizoid, its inherited brain, and its current state.
        self.brain_matrix = []
        self.state_matrix = []
        self.metrics = {
            "initial_population": self.params["preys"],
            "peak_population": self.params["preys"],
            "births": 0,
            "reproduction_events": 0,
            "predator_deaths": 0,
            "starvation_deaths": 0,
            "food_eaten": 0,
            "movement_attempts": 0,
            "successful_movements": 0,
            "action_counts": [0] * 6,
        }
        self._populate()

    def _populate(self):
        requested = self.params["predators"] + self.params["preys"] + self.params["food"]
        if requested > GRID_CELLS:
            raise ValueError(f"Predators, preys, and food must fit in {GRID_CELLS} cells.")

        for _ in range(self.params["predators"]):
            x, y = self.random_empty_cell()
            self.predators.append(Entity("predator", x, y))
        for _ in range(self.params["preys"]):
            x, y = self.random_empty_cell()
            self.add_prey(Entity("prey", x, y, self.params["starting_energy"]))
        for _ in range(self.params["food"]):
            self.food.add(self.random_empty_cell())

    def add_prey(self, prey, chromosome=None, birth=False):
        self.preys.append(prey)
        self.brain_matrix.append(chromosome if chromosome is not None else new_chromosome())
        self.state_matrix.append(self.state_row(prey))
        if birth:
            self.metrics["births"] += 1
            self.metrics["peak_population"] = max(
                self.metrics["peak_population"], len(self.preys)
            )

    @staticmethod
    def state_row(prey):
        # One non-hereditary row: age, energy, hunger, desire, inactivity.
        return [
            prey.age,
            prey.energy,
            hunger_for_energy(prey.energy),
            desire_for_age(prey.age),
            prey.inactivity,
        ]

    def sync_state_matrix(self):
        self.state_matrix = [self.state_row(prey) for prey in self.preys]

    def remove_prey(self, prey):
        if prey not in self.preys:
            return
        index = self.preys.index(prey)
        self.preys.pop(index)
        self.brain_matrix.pop(index)
        self.state_matrix.pop(index)

    def occupied_cells(self):
        return (set(self.food)
                | {(p.x, p.y) for p in self.predators}
                | {(p.x, p.y) for p in self.preys})

    def random_empty_cell(self):
        occupied = self.occupied_cells()
        available = [(x, y) for y in range(self.height) for x in range(self.width)
                     if (x, y) not in occupied]
        return random.choice(available) if available else None

    def in_bounds(self, x, y):
        return 0 <= x < self.width and 0 <= y < self.height

    def wrap_cell(self, x, y):
        """Wrap coordinates so opposite edges of the round world touch."""
        return x % self.width, y % self.height

    def prey_at(self, x, y):
        return next((prey for prey in self.preys if (prey.x, prey.y) == (x, y)), None)

    def predator_at(self, x, y):
        return next((pred for pred in self.predators if (pred.x, pred.y) == (x, y)), None)

    def vision(self, prey):
        # The offsets are written as if the Zizoid faces north, then rotated.
        # This means input 0 always describes the same relative visual position.
        values = []
        for dx, dy in VISION_SQUARES:
            rdx, rdy = rotate(dx, dy, prey.facing)
            cell = self.wrap_cell(prey.x + rdx, prey.y + rdy)
            if self.predator_at(*cell):
                values.append(3)
            elif self.prey_at(*cell):
                values.append(2)
            elif cell in self.food:
                values.append(1)
            else:
                values.append(0)
        return values

    def get_inputs(self, prey):
        return self.vision(prey)

    def intended_action(self, prey):
        return self.ranked_actions(prey)[0]

    def ranked_actions(self, prey):
        index = self.preys.index(prey)
        state = self.state_matrix[index]
        # Hunger and desire are changing signals. Their reactions are inherited
        # because the chromosome contains the weights connected to them.
        return NeuralNetwork.ranked_actions(
            self.brain_matrix[index], self.vision(prey), state[2], state[3], state[4]
        )

    def target_for_action(self, prey, action):
        if action in (ACTION_ROTATE, ACTION_STAY):
            return prey.x, prey.y
        delta = {
            ACTION_FRONT_RIGHT: (1, -1),
            ACTION_FRONT_LEFT: (-1, -1),
            ACTION_FORWARD: (0, -1),
            ACTION_BACKWARD: (0, 1),
        }[action]
        dx, dy = rotate(*delta, prey.facing)
        return self.wrap_cell(prey.x + dx, prey.y + dy)

    def movement_candidates(self, intentions, excluded=None):
        """Find moves that can happen together without two final occupants."""
        excluded = excluded or set()
        target_counts = {}
        for prey, (_, target, _) in intentions.items():
            if prey in excluded or target == (prey.x, prey.y):
                continue
            target_counts[target] = target_counts.get(target, 0) + 1

        candidates = {
            prey for prey, (_, target, _) in intentions.items()
            if prey not in excluded
            and target != (prey.x, prey.y)
            and target_counts[target] == 1
        }
        changed = True
        # Recheck until every remaining mover enters an empty cell or a cell
        # vacated by another remaining mover. This permits chains and swaps.
        while changed:
            changed = False
            for prey in list(candidates):
                target = intentions[prey][1]
                occupant = self.prey_at(*target)
                if occupant is not None and occupant not in candidates:
                    candidates.remove(prey)
                    changed = True
        return candidates

    def fallback_intention(self, prey, ranked):
        for action in ranked[1:]:
            if action in (ACTION_ROTATE, ACTION_STAY):
                continue
            target = self.target_for_action(prey, action)
            if target != (prey.x, prey.y):
                self.metrics["movement_attempts"] += 1
                return action, target, ranked
        return None

    def resolve_reproduction_attempts(self, intentions, attempted_pairs):
        """Handle movers that target a cell currently occupied by a Zizoid."""
        blocked_movers = set()
        successful_parents = set()
        for mover, (_, target, _) in intentions.items():
            if target == (mover.x, mover.y):
                continue
            occupant = self.prey_at(*target)
            # Only Zizoids that made decisions at the start of this generation
            # can be parents. A newborn cannot reproduce immediately.
            if occupant is None or occupant is mover or occupant not in intentions:
                continue

            blocked_movers.add(mover)
            pair = frozenset((mover, occupant))
            if pair in attempted_pairs:
                continue
            attempted_pairs.add(pair)
            if self.reproduce(mover, occupant):
                self.metrics["reproduction_events"] += 1
                successful_parents.update(pair)
        return blocked_movers, successful_parents

    def step_preys(self):
        # Decisions are collected before positions change. This prevents an
        # early Zizoid in the list from receiving an unfair movement advantage.
        for prey in self.preys:
            prey.age += 1
            prey.energy -= 1
        # Starving Zizoids die before they can think, move, eat, or reproduce.
        self.remove_hungry_entities()
        self.sync_state_matrix()

        intentions = {}
        for prey in list(self.preys):
            ranked = self.ranked_actions(prey)
            action = ranked[0]
            target = self.target_for_action(prey, action)
            intentions[prey] = (action, target, ranked)
            self.metrics["action_counts"][action] += 1
            if target != (prey.x, prey.y):
                self.metrics["movement_attempts"] += 1

        # Reproduction follows the assignment rule: a moving Zizoid attempts
        # to enter another Zizoid's currently occupied cell.
        attempted_pairs = set()
        occupied_movers, successful_parents = self.resolve_reproduction_attempts(
            intentions, attempted_pairs
        )
        movable = self.movement_candidates(
            intentions, occupied_movers | successful_parents
        )
        # A blocked Zizoid gets one chance to use its next-best movement action.
        for prey in list(intentions):
            action, target, ranked = intentions[prey]
            if prey in successful_parents or target == (prey.x, prey.y) or prey in movable:
                continue
            fallback = self.fallback_intention(prey, ranked)
            if fallback is not None:
                intentions[prey] = fallback

        # A fallback action can also attempt to enter an occupied Zizoid cell.
        fallback_occupied, fallback_parents = self.resolve_reproduction_attempts(
            intentions, attempted_pairs
        )
        successful_parents.update(fallback_parents)
        movable = self.movement_candidates(
            intentions, fallback_occupied | successful_parents
        )

        for prey in movable:
            target = intentions[prey][1]
            if self.predator_at(*target):
                continue
            prey.x, prey.y = target

        for prey in list(movable):
            target = intentions[prey][1]
            self.metrics["successful_movements"] += 1
            prey.inactivity = 0
            prey.energy -= self.params["movement_cost"]
            if self.predator_at(*target):
                self.metrics["predator_deaths"] += 1
                self.remove_prey(prey)
            else:
                if target in self.food:
                    self.food.discard(target)
                    prey.energy += self.params["energy_gain"]
                    self.metrics["food_eaten"] += 1

        for prey in self.preys:
            if prey not in intentions:
                continue
            if prey not in movable:
                action = intentions.get(prey, (ACTION_STAY, None, None))[0]
                if action == ACTION_ROTATE:
                    prey.facing = (prey.facing + 1) % 4
                prey.inactivity += 1
        self.sync_state_matrix()

    def reproduce(self, parent, partner):
        """Try to create children from two parents and place them in free cells."""
        if random.random() > self.params["reproduction_probability"]:
            return False
        if len(self.preys) >= self.params["max_zizoids"]:
            return False
        cost = self.params["reproduction_cost"]
        if parent.energy < cost or partner.energy < cost:
            return False
        first_free_cell = self.random_empty_cell()
        if first_free_cell is None:
            return False

        parent_index = self.preys.index(parent)
        partner_index = self.preys.index(partner)
        parent_chromosome = self.brain_matrix[parent_index]
        partner_chromosome = self.brain_matrix[partner_index]
        parent.energy -= cost
        partner.energy -= cost

        created = 0
        for _ in range(self.params["children"]):
            if len(self.preys) >= self.params["max_zizoids"]:
                break
            cell = first_free_cell if created == 0 else self.random_empty_cell()
            if cell is None:
                break
            # The child inherits a mixture of both brains, then a few weights
            # may change. Age, energy, hunger, and desire are not inherited.
            chromosome = mutate(
                crossover(parent_chromosome, partner_chromosome),
                self.params["mutation_rate"],
            )
            self.add_prey(
                Entity("prey", *cell, self.params["starting_energy"]),
                chromosome,
                birth=True,
            )
            created += 1
        return created > 0

    def step_predator(self, predator):
        dx, dy = random.choice(DIRECTIONS + [(0, 0)])
        target = self.wrap_cell(predator.x + dx, predator.y + dy)
        if target in self.food:
            return
        if target != (predator.x, predator.y) and self.predator_at(*target):
            return
        victim = self.prey_at(*target)
        if victim:
            self.metrics["predator_deaths"] += 1
            self.remove_prey(victim)
        predator.x, predator.y = target

    def remove_hungry_entities(self):
        for prey in list(self.preys):
            if prey.energy <= self.params["hunger_limit"]:
                self.metrics["starvation_deaths"] += 1
                self.remove_prey(prey)

    def refill_food(self):
        while len(self.food) < self.params["food"]:
            cell = self.random_empty_cell()
            if cell is None:
                break
            self.food.add(cell)

    def step(self):
        """Advance the complete world by one generation."""
        self.time += 1
        self.step_preys()
        for predator in list(self.predators):
            self.step_predator(predator)
        self.remove_hungry_entities()
        self.refill_food()
        self.sync_state_matrix()

    def ranked_preys(self):
        return sorted(self.preys, key=lambda prey: prey.age, reverse=True)

    def best_median_worst(self):
        ranked = self.ranked_preys()
        if not ranked:
            return None, None, None
        return ranked[0], ranked[len(ranked) // 2], ranked[-1]

    def genome_preview(self, weight_count=4):
        """Return a small final-genome sample for the results screen."""
        previews = []
        for label, prey in zip(("Best", "Median", "Worst"), self.best_median_worst()):
            if prey is None:
                continue
            index = self.preys.index(prey)
            previews.append({
                "label": label,
                "age": prey.age,
                "weights": self.brain_matrix[index][:weight_count],
            })
        return previews

    def movement_rate(self):
        attempts = self.metrics["movement_attempts"]
        return self.metrics["successful_movements"] / attempts if attempts else 0.0

    def result_metrics(self):
        return {
            **self.metrics,
            "final_population": len(self.preys),
            "generations": self.time,
            "movement_rate": self.movement_rate(),
            "parameters": dict(self.params),
            "genome_preview": self.genome_preview(),
        }

    def good_results_achieved(self):
        """Success means reaching the configured population cap after evolution."""
        return (
            self.time >= SUCCESS_MIN_GENERATIONS
            and len(self.preys) >= self.params["max_zizoids"]
        )

    def __repr__(self):
        return (f"Environment(time={self.time}, predators={len(self.predators)}, "
                f"preys={len(self.preys)}, food={len(self.food)})")


def random_parameter(spec):
    low, high = spec["min"], spec["max"]
    return random.randint(low, high) if spec["type"] is int else round(random.uniform(low, high), 2)


def build_parameters(user_params=None, randomize=False):
    params = {}
    user_params = user_params or {}
    for name, spec in PARAMETERS.items():
        value = user_params.get(name)
        if value is None:
            value = random_parameter(spec) if randomize else spec["default"]
        value = spec["type"](value)
        value = max(spec["min"], min(spec["max"], value))
        params[name] = round(value, 2) if spec["type"] is float else value
    total = params["predators"] + params["preys"] + params["food"]
    if randomize and total > GRID_CELLS:
        params["food"] = max(0, GRID_CELLS - params["predators"] - params["preys"])
        total = params["predators"] + params["preys"] + params["food"]
    if total > GRID_CELLS:
        raise ValueError(f"The board has {GRID_CELLS} cells, but {total} objects were requested.")
    return params

import math
import random


VISION_INPUTS = 8
BIOLOGICAL_INPUTS = 2
OUTPUTS = 6
CHROMOSOME_LENGTH = (VISION_INPUTS + BIOLOGICAL_INPUTS) * OUTPUTS
# Every input connects directly to every output, so one brain needs
# 10 inputs x 6 outputs = 60 hereditary weights.


def new_chromosome():
    """Return one complete, hereditary Zizoid brain chromosome."""
    return [random.uniform(-1, 1) for _ in range(CHROMOSOME_LENGTH)]


class NeuralNetwork:
    """Stateless neural controller operating on a chromosome matrix row."""

    @staticmethod
    def forward(chromosome, vision, hunger, desire):
        inputs = list(vision) + [hunger, desire]
        outputs = [0.0] * OUTPUTS

        # Each input influences all six possible actions through six weights.
        # Positive weights encourage an action; negative weights discourage it.
        for input_index, value in enumerate(inputs):
            offset = input_index * OUTPUTS
            for output_index in range(OUTPUTS):
                outputs[output_index] += value * chromosome[offset + output_index]

        # tanh keeps every action signal in the manageable range -1 to +1.
        return [math.tanh(output) for output in outputs]

    @classmethod
    def decide(cls, chromosome, vision, hunger, desire):
        return cls.ranked_actions(chromosome, vision, hunger, desire)[0]

    @classmethod
    def ranked_actions(cls, chromosome, vision, hunger, desire, inactivity=0):
        outputs = cls.forward(chromosome, vision, hunger, desire)
        # Repeated inactivity gently lowers Stay without removing brain autonomy.
        outputs[5] -= min(0.75, inactivity * 0.08)
        return sorted(range(OUTPUTS), key=lambda action: outputs[action], reverse=True)

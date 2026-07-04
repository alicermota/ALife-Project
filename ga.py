import random

def crossover(w1, w2):
    """Uniform crossover between two chromosome rows."""
    # Each child's weight independently comes from either parent.
    return [gene1 if random.random() < 0.5 else gene2
            for gene1, gene2 in zip(w1, w2)]


def mutate(weights, rate):
    """Mutate one chromosome row."""
    # Mutation introduces small new variations that selection can later keep
    # or remove. Clamping prevents unusably large neural weights.
    for index in range(len(weights)):
        if random.random() < rate:
            weights[index] += random.uniform(-0.3, 0.3)
            weights[index] = max(-1.0, min(1.0, weights[index]))
    return weights

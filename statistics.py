class Statistics:
    """Keeps display history and end-of-run values separate from world rules."""

    def __init__(self):
        self.best = 0
        self.average = 0
        self.worst = 0
        self.population = 0
        self.generation = 0
        self.history = []          # (generation, best, average, population)
        self.best_ever = 0
        self.peak_population = 0

    def update(self, preys, generation=None):
        # Age is the assignment's measure of adequacy: older means more fit.
        if generation is not None:
            self.generation = generation
        self.population = len(preys)

        if not preys:
            self.best = self.average = self.worst = 0
        else:
            ages = [p.age for p in preys]
            self.best = max(ages)
            self.average = sum(ages) / len(ages)
            self.worst = min(ages)
            self.best_ever = max(self.best_ever, self.best)
        self.peak_population = max(self.peak_population, self.population)

        self.history.append(
            (self.generation, self.best, self.average, self.population)
        )

    def result_summary(self, env, reason):
        metrics = env.result_metrics()
        metrics.update({
            "stop_reason": reason,
            "best_ever_age": self.best_ever,
            "final_best_age": self.best,
            "final_average_age": self.average,
            "final_worst_age": self.worst,
            "peak_population": max(metrics["peak_population"], self.peak_population),
        })
        return metrics

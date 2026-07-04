# Simulation Analysis

This analysis was generated with `python analysis.py` using 12 deterministic seeds and a maximum of 600 generations per trial. The runs use the same default parameters as the interactive simulation.

![Evolution chart](../assets/evolution_summary.svg)

![Outcome chart](../assets/outcome_summary.svg)

## Summary

| Metric | Result |
| --- | ---: |
| Trials | 12 |
| Successful runs | 12 |
| Extinctions | 0 |
| Reached generation limit | 0 |
| Median final population | 120.0 |
| Mean final population | 120.0 |
| Mean peak population | 120.0 |
| Mean best-ever age | 89.8 generations |
| Median generations survived | 81.5 |
| Mean births | 426.4 |
| Mean predator deaths | 289.6 |
| Mean starvation deaths | 56.8 |

## Interpretation

Across the seeded trials, every run reached the configured population cap. The population curve shows how quickly the agents expand, while the oldest and average age curves show whether individual neural-network controllers are surviving long enough for inherited behaviour to matter.

The strongest run was seed `9`, which reached a best-ever age of 158 generations and a peak population of 120. The death counters still expose pressure inside successful runs: predator deaths track spatial avoidance failures, while starvation deaths indicate insufficient food acquisition or overly costly movement.

## Data Files

- [`trial_summary.csv`](../analysis/trial_summary.csv): one row per seeded run.
- [`history_summary.csv`](../analysis/history_summary.csv): generation-by-generation averages used for the evolution chart.

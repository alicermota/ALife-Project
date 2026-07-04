"""Generate reproducible simulation analysis artifacts.

The visual interface already shows live graphs. This script runs the same
simulation rules headlessly across multiple random seeds and saves a small
results pack for the README and project report.
"""

import argparse
import csv
import html
from pathlib import Path
import random

from core import Environment
from main import DEFAULTS
from statistics import Statistics


ANALYSIS_DIR = Path("analysis")
DOCS_DIR = Path("docs")
ASSETS_DIR = Path("assets")


def run_trial(seed, steps, params):
    random.seed(seed)
    env = Environment(params)
    stats = Statistics()
    reason = "step_limit"

    for _ in range(steps):
        env.step()
        stats.update(env.preys, env.time)
        if not env.preys:
            reason = "extinction"
            break
        if env.good_results_achieved():
            reason = "success"
            break

    if not stats.history or stats.history[-1][0] != env.time:
        stats.update(env.preys, env.time)

    return {
        "seed": seed,
        "reason": reason,
        "summary": stats.result_summary(env, reason),
        "history": stats.history,
    }


def mean(values):
    values = list(values)
    return sum(values) / len(values) if values else 0


def median(values):
    values = sorted(values)
    if not values:
        return 0
    midpoint = len(values) // 2
    if len(values) % 2:
        return values[midpoint]
    return (values[midpoint - 1] + values[midpoint]) / 2


def aggregate_history(trials):
    max_generation = max((trial["summary"]["generations"] for trial in trials), default=0)
    rows = []
    for generation in range(1, max_generation + 1):
        populations = []
        oldest_ages = []
        average_ages = []
        for trial in trials:
            history = trial["history"]
            if generation <= len(history):
                _, oldest, average_age, population = history[generation - 1]
            else:
                oldest = average_age = population = 0
            populations.append(population)
            oldest_ages.append(oldest)
            average_ages.append(average_age)
        rows.append({
            "generation": generation,
            "mean_population": mean(populations),
            "mean_oldest_age": mean(oldest_ages),
            "mean_average_age": mean(average_ages),
        })
    return rows


def write_trial_csv(trials, path):
    fields = [
        "seed", "stop_reason", "generations", "initial_population",
        "final_population", "peak_population", "births", "predator_deaths",
        "starvation_deaths", "food_eaten", "movement_rate", "best_ever_age",
        "final_best_age", "final_average_age",
    ]
    with path.open("w", newline="") as file:
        writer = csv.DictWriter(file, fieldnames=fields)
        writer.writeheader()
        for trial in trials:
            summary = trial["summary"]
            writer.writerow({
                "seed": trial["seed"],
                "stop_reason": trial["reason"],
                "generations": summary["generations"],
                "initial_population": summary["initial_population"],
                "final_population": summary["final_population"],
                "peak_population": summary["peak_population"],
                "births": summary["births"],
                "predator_deaths": summary["predator_deaths"],
                "starvation_deaths": summary["starvation_deaths"],
                "food_eaten": summary["food_eaten"],
                "movement_rate": f"{summary['movement_rate']:.3f}",
                "best_ever_age": summary["best_ever_age"],
                "final_best_age": summary["final_best_age"],
                "final_average_age": f"{summary['final_average_age']:.1f}",
            })


def write_history_csv(rows, path):
    fields = ["generation", "mean_population", "mean_oldest_age", "mean_average_age"]
    with path.open("w", newline="") as file:
        writer = csv.DictWriter(file, fieldnames=fields)
        writer.writeheader()
        for row in rows:
            writer.writerow({
                "generation": row["generation"],
                "mean_population": f"{row['mean_population']:.2f}",
                "mean_oldest_age": f"{row['mean_oldest_age']:.2f}",
                "mean_average_age": f"{row['mean_average_age']:.2f}",
            })


def polyline(points):
    return " ".join(f"{x:.1f},{y:.1f}" for x, y in points)


def scaled_points(rows, key, width, height, padding, max_value):
    if not rows:
        return []
    max_generation = max(row["generation"] for row in rows)
    chart_width = width - padding * 2
    chart_height = height - padding * 2
    points = []
    for row in rows:
        x = padding + ((row["generation"] - 1) / max(1, max_generation - 1)) * chart_width
        y = padding + chart_height - (row[key] / max_value) * chart_height
        points.append((x, y))
    return points


def write_evolution_svg(rows, path):
    width, height, padding = 900, 380, 52
    max_value = max(
        1,
        max((row["mean_population"] for row in rows), default=0),
        max((row["mean_oldest_age"] for row in rows), default=0),
        max((row["mean_average_age"] for row in rows), default=0),
    )
    population = polyline(scaled_points(rows, "mean_population", width, height, padding, max_value))
    oldest = polyline(scaled_points(rows, "mean_oldest_age", width, height, padding, max_value))
    average = polyline(scaled_points(rows, "mean_average_age", width, height, padding, max_value))
    max_generation = rows[-1]["generation"] if rows else 0

    svg = f"""<svg xmlns="http://www.w3.org/2000/svg" viewBox="0 0 {width} {height}" role="img" aria-labelledby="title desc">
  <title id="title">Average ALife evolution across seeded trials</title>
  <desc id="desc">Line chart of mean population, mean oldest age, and mean average age over {max_generation} generations.</desc>
  <rect width="{width}" height="{height}" fill="#f8fafc"/>
  <line x1="{padding}" y1="{height - padding}" x2="{width - padding}" y2="{height - padding}" stroke="#475569" stroke-width="1.5"/>
  <line x1="{padding}" y1="{padding}" x2="{padding}" y2="{height - padding}" stroke="#475569" stroke-width="1.5"/>
  <text x="{padding}" y="30" font-family="Arial, sans-serif" font-size="20" font-weight="700" fill="#0f172a">Evolution across seeded simulation runs</text>
  <text x="{padding}" y="{height - 16}" font-family="Arial, sans-serif" font-size="13" fill="#475569">Generation 1 to {max_generation}</text>
  <text x="{padding + 6}" y="{padding - 10}" font-family="Arial, sans-serif" font-size="13" fill="#475569">Population / age</text>
  <text x="{width - padding - 52}" y="{height - padding + 22}" font-family="Arial, sans-serif" font-size="12" fill="#475569">{max_generation}</text>
  <text x="14" y="{padding + 4}" font-family="Arial, sans-serif" font-size="12" fill="#475569">{max_value:.0f}</text>
  <polyline points="{population}" fill="none" stroke="#2563eb" stroke-width="3"/>
  <polyline points="{oldest}" fill="none" stroke="#dc2626" stroke-width="3"/>
  <polyline points="{average}" fill="none" stroke="#16a34a" stroke-width="3"/>
  <g font-family="Arial, sans-serif" font-size="13" fill="#0f172a">
    <rect x="{width - 260}" y="26" width="190" height="82" rx="6" fill="#ffffff" stroke="#cbd5e1"/>
    <line x1="{width - 244}" y1="50" x2="{width - 210}" y2="50" stroke="#2563eb" stroke-width="3"/><text x="{width - 202}" y="54">Mean population</text>
    <line x1="{width - 244}" y1="74" x2="{width - 210}" y2="74" stroke="#dc2626" stroke-width="3"/><text x="{width - 202}" y="78">Mean oldest age</text>
    <line x1="{width - 244}" y1="98" x2="{width - 210}" y2="98" stroke="#16a34a" stroke-width="3"/><text x="{width - 202}" y="102">Mean average age</text>
  </g>
</svg>
"""
    path.write_text(svg)


def write_outcome_svg(trials, path):
    width, height = 720, 260
    counts = {}
    for trial in trials:
        counts[trial["reason"]] = counts.get(trial["reason"], 0) + 1
    labels = ["success", "extinction", "step_limit"]
    colors = {"success": "#16a34a", "extinction": "#dc2626", "step_limit": "#f59e0b"}
    max_count = max(counts.values(), default=1)
    bars = []
    for index, label in enumerate(labels):
        value = counts.get(label, 0)
        bar_width = (value / max_count) * 430 if max_count else 0
        y = 72 + index * 48
        bars.append(
            f'<text x="52" y="{y + 19}" font-family="Arial, sans-serif" font-size="14" fill="#0f172a">{html.escape(label.replace("_", " ").title())}</text>'
            f'<rect x="170" y="{y}" width="{bar_width:.1f}" height="28" rx="4" fill="{colors[label]}"/>'
            f'<text x="{180 + bar_width:.1f}" y="{y + 19}" font-family="Arial, sans-serif" font-size="14" fill="#0f172a">{value}</text>'
        )

    svg = f"""<svg xmlns="http://www.w3.org/2000/svg" viewBox="0 0 {width} {height}" role="img" aria-labelledby="title desc">
  <title id="title">Simulation outcomes by trial</title>
  <desc id="desc">Bar chart showing how many seeded simulation trials ended in success, extinction, or the generation limit.</desc>
  <rect width="{width}" height="{height}" fill="#f8fafc"/>
  <text x="52" y="36" font-family="Arial, sans-serif" font-size="20" font-weight="700" fill="#0f172a">Run outcomes</text>
  {''.join(bars)}
</svg>
"""
    path.write_text(svg)


def write_markdown(trials, rows, path, steps):
    final_populations = [trial["summary"]["final_population"] for trial in trials]
    peak_populations = [trial["summary"]["peak_population"] for trial in trials]
    best_ages = [trial["summary"]["best_ever_age"] for trial in trials]
    generations = [trial["summary"]["generations"] for trial in trials]
    births = [trial["summary"]["births"] for trial in trials]
    predator_deaths = [trial["summary"]["predator_deaths"] for trial in trials]
    starvation_deaths = [trial["summary"]["starvation_deaths"] for trial in trials]
    success_count = sum(1 for trial in trials if trial["reason"] == "success")
    extinction_count = sum(1 for trial in trials if trial["reason"] == "extinction")
    limit_count = sum(1 for trial in trials if trial["reason"] == "step_limit")

    best_seed = max(trials, key=lambda trial: (
        trial["summary"]["best_ever_age"],
        trial["summary"]["peak_population"],
    ))

    if success_count == len(trials):
        outcome_note = (
            "Across the seeded trials, every run reached the configured "
            "population cap. The population curve shows how quickly the "
            "agents expand, while the oldest and average age curves show "
            "whether individual neural-network controllers are surviving "
            "long enough for inherited behaviour to matter."
        )
    else:
        outcome_note = (
            "Across the seeded trials, the Zizoid population usually avoids "
            "immediate collapse but does not always reach the configured "
            "population cap. The population curve and age curves are useful "
            "together: population measures short-term survival, while oldest "
            "and average age show whether individual neural-network "
            "controllers are producing longer-lived agents over time."
        )

    markdown = f"""# Simulation Analysis

This analysis was generated with `python analysis.py` using {len(trials)} deterministic seeds and a maximum of {steps} generations per trial. The runs use the same default parameters as the interactive simulation.

![Evolution chart](../assets/evolution_summary.svg)

![Outcome chart](../assets/outcome_summary.svg)

## Summary

| Metric | Result |
| --- | ---: |
| Trials | {len(trials)} |
| Successful runs | {success_count} |
| Extinctions | {extinction_count} |
| Reached generation limit | {limit_count} |
| Median final population | {median(final_populations):.1f} |
| Mean final population | {mean(final_populations):.1f} |
| Mean peak population | {mean(peak_populations):.1f} |
| Mean best-ever age | {mean(best_ages):.1f} generations |
| Median generations survived | {median(generations):.1f} |
| Mean births | {mean(births):.1f} |
| Mean predator deaths | {mean(predator_deaths):.1f} |
| Mean starvation deaths | {mean(starvation_deaths):.1f} |

## Interpretation

{outcome_note}

The strongest run was seed `{best_seed['seed']}`, which reached a best-ever age of {best_seed['summary']['best_ever_age']} generations and a peak population of {best_seed['summary']['peak_population']}. The death counters still expose pressure inside successful runs: predator deaths track spatial avoidance failures, while starvation deaths indicate insufficient food acquisition or overly costly movement.

## Data Files

- [`trial_summary.csv`](../analysis/trial_summary.csv): one row per seeded run.
- [`history_summary.csv`](../analysis/history_summary.csv): generation-by-generation averages used for the evolution chart.
"""
    path.write_text(markdown)


def main():
    parser = argparse.ArgumentParser(description="Run ALife analysis and write charts.")
    parser.add_argument("--trials", type=int, default=12, help="number of seeded runs")
    parser.add_argument("--steps", type=int, default=600, help="maximum generations per run")
    parser.add_argument("--seed-start", type=int, default=1, help="first deterministic seed")
    args = parser.parse_args()

    ANALYSIS_DIR.mkdir(exist_ok=True)
    DOCS_DIR.mkdir(exist_ok=True)
    ASSETS_DIR.mkdir(exist_ok=True)

    trials = [
        run_trial(seed, args.steps, DEFAULTS)
        for seed in range(args.seed_start, args.seed_start + args.trials)
    ]
    rows = aggregate_history(trials)

    write_trial_csv(trials, ANALYSIS_DIR / "trial_summary.csv")
    write_history_csv(rows, ANALYSIS_DIR / "history_summary.csv")
    write_evolution_svg(rows, ASSETS_DIR / "evolution_summary.svg")
    write_outcome_svg(trials, ASSETS_DIR / "outcome_summary.svg")
    write_markdown(trials, rows, DOCS_DIR / "analysis.md", args.steps)

    print(f"Wrote analysis for {len(trials)} trials.")
    print(f"Results: {DOCS_DIR / 'analysis.md'}")


if __name__ == "__main__":
    main()

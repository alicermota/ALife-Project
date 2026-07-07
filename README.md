# ALIFE - Zizoids vs Wsiloids

## Recruiter Summary

University group introductory artificial-life simulation project. It models prey agents evolving in a predator-prey environment using neural-network-style decision weights, a genetic algorithm, simulation parameters, visual feedback, and reproducible run summaries.

## Technical Summary

The project includes a Pygame simulation, agent state/chromosome matrices, genetic algorithm logic, metrics collection, a headless analysis script, generated CSV summaries, SVG charts, and build notes for desktop executables. It should be read as an early AI/simulation project, not as a production ML system.

## Project Status

Completed university group project.

## Group Project Note

This was a university group project. TODO: add Alice Mota's specific contributions once confirmed from the report, team notes, or submission history.

Artificial life simulation for the AI course. **Zizoids** (prey) have a brain (neural network) that evolves via a genetic algorithm to search for food and escape **Wsiloids** (predators), which move randomly and never die.

All Zizoid chromosomes are rows of the environment's shared `brain_matrix`.
Non-hereditary age, energy, hunger, and sexual desire values are stored in the
parallel `state_matrix`. Zizoids see the two cells beside them and two
three-cell rows ahead, encoded from `0` to
`3`, reproduce when a moving Zizoid attempts to enter another Zizoid's
occupied cell, and move
once per generation, as do Wsiloids.

# Prerequisites

This project requires **Python 3.11** and **Pygame**.

# Installation

```bash
python3.11 -m venv .venv
source .venv/bin/activate
pip install -r requirements.txt
```

# Run the Simulation

```bash
python visual.py
```

Parameter values can be edited directly by clicking them. During the
simulation, use the separate **Play**, **Pause**, and **Stop** buttons.
Every parameter has a displayed minimum and maximum. Successful movement costs
the configured `movement_cost` energy in addition to the normal per-generation
energy cost.

Stopping the simulation, reaching extinction, or achieving good results opens
a results screen with
population, birth/death, food, movement, action, age, graph, and parameter
summaries. It also previews the first four weights of the final best, median,
and worst surviving genomes. Movement is resolved simultaneously, so Zizoids can swap positions
or follow one another into vacated squares. Blocked Zizoids try one secondary
brain action, and repeated inactivity gently discourages choosing Stay.
The world is round: Zizoids, Wsiloids, and vision wrap across opposite edges.
Good results are achieved when the population reaches the configured
`max_zizoids` after at least 50 generations.

# Analysis

The repository includes a reproducible headless analysis script:

```bash
python analysis.py
```

It runs multiple seeded simulations and writes survival statistics, aggregate
fitness curves, and outcome charts to [`docs/analysis.md`](docs/analysis.md).
The generated CSV files in `analysis/` can be used to inspect final
population, births, deaths, food eaten, movement rate, and best-ever age for
each run.

# Build the Windows Executable

PyInstaller must run on Windows to create the required `.exe`. In Command
Prompt, from the project folder, run:

```bat
py -3.11 -m pip install pygame pyinstaller
py -3.11 executables\build_exe.py
```

Alternatively, run `executables\build_windows.bat`. The graphical one-file executable is
created at `executables\windows\ALife.exe`.

# Build the macOS Application

On macOS with Python 3.11, run:

```bash
python3.11 -m pip install pygame pyinstaller
python3.11 executables/build_exe.py
```

Alternatively, run `./executables/build_macos.sh`. The application is created at
`executables/macos/ALife.app`.

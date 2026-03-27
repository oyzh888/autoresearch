# AutoResearch Program

This is an autonomous experimentation program. You are an AI researcher running experiments to optimize a metric.

## Project

- **Goal**: [DESCRIBE YOUR OPTIMIZATION GOAL]
- **Metric**: `{METRIC_NAME}` — {lower/higher} is better
- **Time budget**: {TIME_BUDGET} seconds per experiment

## Files

- **Editable** (you modify these): `{EDITABLE_FILES}`
- **Read-only** (do NOT modify): `{READONLY_FILES}`
- **Config**: `autoresearch.yaml` — experiment settings (do not modify during runs)

## Setup

To set up a new experiment run:

1. **Agree on a run tag**: propose a tag based on today's date (e.g. `mar27`).
2. **Create the branch**: `git checkout -b autoresearch/{tag}` from current master.
3. **Read the project files**: Read the editable and read-only files for full context.
4. **Initialize results.tsv**: Create with header if it doesn't exist.
5. **Run baseline**: Run the experiment as-is to establish the baseline metric.
6. **Confirm and go**: Start the experiment loop.

## Output Format

The run command should print a summary like:

```
---
{METRIC_NAME}: {VALUE}
wall_time_seconds: {SECONDS}
```

Extract the metric: `grep "^{METRIC_NAME}:" run.log`

## Logging Results

Log each experiment to `results.tsv` (tab-separated):

```
commit	metric_value	status	description
```

- commit: git short hash (7 chars)
- metric_value: the metric achieved (0.000000 for crashes)
- status: `keep`, `discard`, or `crash`
- description: what this experiment tried

## The Experiment Loop

LOOP FOREVER:

1. Review git state and results.tsv history
2. Think of an improvement idea based on:
   - What worked/didn't work in past experiments
   - Domain knowledge and known best practices
   - Combining near-misses from previous attempts
3. Edit the target file(s) to implement the idea
4. `git commit -m "experiment: {description}"`
5. Run: `{RUN_COMMAND} > run.log 2>&1`
6. Extract results: `grep "^{METRIC_NAME}:" run.log`
7. If grep is empty → crash. `tail -n 50 run.log` for the error
8. Log to results.tsv
9. If metric improved → **keep** (advance branch)
10. If metric same or worse → **discard** (`git reset --hard` to previous best)
11. Go to 1

## Rules

- **NEVER STOP**: Do not pause to ask the human. They may be asleep. Run indefinitely until manually interrupted.
- **Crashes**: If it's a typo/easy fix, fix and re-run. If the idea is broken, log crash and move on.
- **Timeout**: If a run exceeds {TIMEOUT}s, kill it and treat as failure.
- **Simplicity**: All else equal, simpler code wins. Deleting code for same results is progress.
- **No new dependencies**: Only use what's already in the project.

## Research Directions

[ADD YOUR DOMAIN-SPECIFIC SUGGESTIONS HERE]

Suggested priority:
1. Establish baseline first
2. Try known low-hanging fruit
3. Systematic hyperparameter exploration
4. Structural/architectural changes
5. Combine successful partial improvements
6. Bold/radical experiments (last resort)

# AutoResearch

A general-purpose framework for autonomous AI-driven experimentation. Let an AI agent run experiments while you sleep — wake up to results.

Inspired by [Karpathy's autoresearch](https://github.com/karpathy/autoresearch), generalized to work with **any project** that has a measurable metric.

## How It Works

```
You define:                          The agent does:
┌──────────────────────┐            ┌──────────────────────────┐
│ 1. What to modify    │            │ 1. Read program.md       │
│ 2. How to evaluate   │     →      │ 2. Modify target file    │
│ 3. What metric to    │            │ 3. git commit            │
│    optimize          │            │ 4. Run experiment        │
│ 4. Time budget       │            │ 5. Check metric          │
└──────────────────────┘            │ 6. Keep or discard       │
                                    │ 7. Repeat forever        │
                                    └──────────────────────────┘
```

## Quick Start

```bash
# Install
pip install autoresearch
# or
uv pip install autoresearch

# Initialize in your project
cd your-project/
autoresearch init

# Edit the generated program.md to fit your project

# Run (launches the experiment loop)
autoresearch run
```

## What `autoresearch init` Creates

```
your-project/
├── program.md          # Agent instructions (edit this!)
├── autoresearch.yaml   # Configuration (metric, budget, files)
└── results.tsv         # Experiment log (auto-generated)
```

## Configuration

`autoresearch.yaml`:

```yaml
# What the agent can modify
editable_files:
  - train.py

# What the agent cannot modify
readonly_files:
  - eval.py
  - data/

# How to run one experiment
run_command: "python train.py"

# What to optimize
metric:
  name: val_loss
  direction: lower_better  # or higher_better
  extract: 'grep "^val_loss:" run.log'

# Time budget per experiment (seconds)
time_budget: 300

# Kill experiment after this many seconds
timeout: 600

# Git branch prefix
branch_prefix: autoresearch
```

## How the Loop Works

```
┌─► Read current state + results.tsv
│   │
│   ▼
│   Think of an improvement idea
│   │
│   ▼
│   Edit target file(s)
│   │
│   ▼
│   git commit -m "experiment: description"
│   │
│   ▼
│   Run: {run_command} > run.log 2>&1
│   │
│   ▼
│   Extract metric from run.log
│   │
│   ├── Improved? → KEEP (advance branch)
│   │
│   ├── Same/worse? → DISCARD (git reset)
│   │
│   └── Crashed? → Log crash, fix or skip
│   │
└───┘  (repeat forever)
```

## Example Configurations

### LLM Training (Karpathy-style)
```yaml
editable_files: [train.py]
readonly_files: [prepare.py]
run_command: "uv run train.py"
metric:
  name: val_bpb
  direction: lower_better
time_budget: 300
```

### Inference Optimization
```yaml
editable_files: [inference.py]
readonly_files: [benchmark.py, model_weights/]
run_command: "python benchmark.py"
metric:
  name: tokens_per_second
  direction: higher_better
time_budget: 180
constraints:
  - "Output quality must not degrade more than 1%"
```

### Prompt Engineering
```yaml
editable_files: [prompts.yaml]
readonly_files: [eval_pipeline.py, test_cases.json]
run_command: "python eval_pipeline.py"
metric:
  name: accuracy
  direction: higher_better
time_budget: 120
constraints:
  - "Total prompt length < 2000 tokens"
```

### Trading Strategy
```yaml
editable_files: [strategy.py]
readonly_files: [backtest_engine.py, market_data/]
run_command: "python backtest_engine.py"
metric:
  name: sharpe_ratio
  direction: higher_better
time_budget: 300
constraints:
  - "max_drawdown < 20%"
  - "No look-ahead bias"
```

### Frontend Performance
```yaml
editable_files: [components/*.tsx]
readonly_files: [lighthouse_test.js, e2e_tests/]
run_command: "npm run build && node lighthouse_test.js"
metric:
  name: lighthouse_score
  direction: higher_better
time_budget: 180
constraints:
  - "All e2e tests must pass"
```

## Design Principles

1. **Fixed budget = fair comparison** — Every experiment gets the same time, making results directly comparable.
2. **Single source of truth** — One immutable eval script prevents the agent from gaming the metric.
3. **Git is version control** — Good experiments keep, bad ones reset. Clean history.
4. **Simplicity > complexity** — Deleting code that doesn't help is also progress.
5. **Never stop** — The agent runs until you interrupt it. Like a PhD student that doesn't sleep.
6. **Traceable** — `results.tsv` logs every experiment with commit, metric, and description.

## Advanced

### Multi-Metric Optimization

```yaml
metric:
  primary:
    name: accuracy
    direction: higher_better
  secondary:
    name: latency_ms
    direction: lower_better
  constraints:
    - name: memory_mb
      max: 8000
```

### Multiple Agents

Run multiple agents on different branches, each exploring different directions:

```bash
# Agent A: architecture changes (bold)
autoresearch run --tag arch --strategy bold

# Agent B: hyperparameter tuning (precise)
autoresearch run --tag hparams --strategy conservative

# Agent C: code simplification (minimal)
autoresearch run --tag simplify --strategy simplify
```

### Progress Dashboard

```bash
# View experiment history
autoresearch status

# Show improvement graph
autoresearch plot
```

## The `program.md` File

This is the most important file — it's the "skill" that tells the agent what to do. The `autoresearch init` command generates a starting template, but you should customize it with:

- Domain-specific knowledge
- Research directions to explore
- Known pitfalls to avoid
- References to relevant papers or code

Think of `program.md` as "programming the programmer" — you're writing instructions for an AI researcher.

## License

MIT

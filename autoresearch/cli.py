#!/usr/bin/env python3
"""AutoResearch CLI — init and run autonomous experiments."""

import argparse
import os
import sys
import subprocess
import shutil
import time
import datetime
from pathlib import Path

import yaml

TEMPLATES_DIR = Path(__file__).parent / "templates"


def cmd_init(args):
    """Initialize autoresearch in the current project."""
    project_dir = Path(args.dir or ".")

    # Create autoresearch.yaml
    config_path = project_dir / "autoresearch.yaml"
    if config_path.exists() and not args.force:
        print(f"⚠️  {config_path} already exists. Use --force to overwrite.")
        return 1

    template_config = TEMPLATES_DIR / "autoresearch.yaml"
    shutil.copy(template_config, config_path)
    print(f"✅ Created {config_path}")

    # Create program.md
    program_path = project_dir / "program.md"
    if not program_path.exists() or args.force:
        template_program = TEMPLATES_DIR / "program.md"
        shutil.copy(template_program, program_path)
        print(f"✅ Created {program_path}")
    else:
        print(f"⏭️  {program_path} already exists, skipping")

    # Create results.tsv with header
    results_path = project_dir / "results.tsv"
    if not results_path.exists() or args.force:
        results_path.write_text("commit\tmetric_value\tstatus\tdescription\n")
        print(f"✅ Created {results_path}")

    # Add results.tsv to .gitignore if not already there
    gitignore = project_dir / ".gitignore"
    if gitignore.exists():
        content = gitignore.read_text()
        if "results.tsv" not in content:
            with open(gitignore, "a") as f:
                f.write("\n# AutoResearch\nresults.tsv\nrun.log\n")
            print("✅ Updated .gitignore")
    else:
        gitignore.write_text("# AutoResearch\nresults.tsv\nrun.log\n")
        print(f"✅ Created {gitignore}")

    print("\n🎉 AutoResearch initialized!")
    print("   1. Edit autoresearch.yaml with your project settings")
    print("   2. Edit program.md with domain-specific instructions")
    print("   3. Run: autoresearch run")
    return 0


def load_config(project_dir="."):
    """Load autoresearch.yaml configuration."""
    config_path = Path(project_dir) / "autoresearch.yaml"
    if not config_path.exists():
        print("❌ No autoresearch.yaml found. Run `autoresearch init` first.")
        sys.exit(1)
    with open(config_path) as f:
        return yaml.safe_load(f)


def run_experiment(config, project_dir="."):
    """Run a single experiment and return (metric_value, success, log_tail)."""
    run_cmd = config["run_command"]
    timeout = config.get("timeout", config.get("time_budget", 300) * 2)
    log_path = Path(project_dir) / "run.log"

    start = time.time()
    try:
        result = subprocess.run(
            run_cmd,
            shell=True,
            cwd=project_dir,
            stdout=open(log_path, "w"),
            stderr=subprocess.STDOUT,
            timeout=timeout,
        )
    except subprocess.TimeoutExpired:
        return None, False, f"TIMEOUT after {timeout}s"

    elapsed = time.time() - start

    # Extract metric
    metric_name = config["metric"]["name"]
    extract_cmd = config["metric"].get(
        "extract", f'grep "^{metric_name}:" run.log'
    )
    try:
        extract_result = subprocess.run(
            extract_cmd, shell=True, cwd=project_dir,
            capture_output=True, text=True
        )
        output = extract_result.stdout.strip()
    except Exception:
        output = ""

    if not output:
        # Crash — read last 50 lines
        tail = subprocess.run(
            f"tail -n 50 {log_path}", shell=True,
            capture_output=True, text=True
        ).stdout
        return None, False, tail

    # Parse metric value
    try:
        value_str = output.split(":")[-1].strip()
        metric_value = float(value_str)
    except (ValueError, IndexError):
        return None, False, f"Could not parse metric from: {output}"

    return metric_value, True, f"elapsed={elapsed:.1f}s"


def is_improvement(new_val, best_val, direction):
    """Check if new value is better than best."""
    if best_val is None:
        return True
    if direction == "lower_better":
        return new_val < best_val
    else:
        return new_val > best_val


def git_short_hash(project_dir="."):
    """Get current short git hash."""
    result = subprocess.run(
        "git rev-parse --short HEAD",
        shell=True, cwd=project_dir,
        capture_output=True, text=True
    )
    return result.stdout.strip()


def git_reset_hard(commit, project_dir="."):
    """Reset to a specific commit."""
    subprocess.run(
        f"git reset --hard {commit}",
        shell=True, cwd=project_dir,
        capture_output=True
    )


def log_result(project_dir, commit, metric_value, status, description):
    """Append a result to results.tsv."""
    results_path = Path(project_dir) / "results.tsv"
    val_str = f"{metric_value:.6f}" if metric_value is not None else "0.000000"
    with open(results_path, "a") as f:
        f.write(f"{commit}\t{val_str}\t{status}\t{description}\n")


def cmd_run(args):
    """Run the experiment loop (intended to be called by an AI agent)."""
    config = load_config(args.dir)
    project_dir = args.dir or "."
    tag = args.tag or datetime.datetime.now().strftime("%b%d").lower()

    branch = f"{config.get('branch_prefix', 'autoresearch')}/{tag}"

    print(f"🔬 AutoResearch — starting experiment loop")
    print(f"   Branch: {branch}")
    print(f"   Metric: {config['metric']['name']} ({config['metric']['direction']})")
    print(f"   Budget: {config.get('time_budget', 300)}s per experiment")
    print(f"   Target: {config.get('editable_files', ['(not specified)'])}")
    print()

    # Create branch if not exists
    result = subprocess.run(
        f"git rev-parse --verify {branch}",
        shell=True, cwd=project_dir,
        capture_output=True
    )
    if result.returncode != 0:
        subprocess.run(
            f"git checkout -b {branch}",
            shell=True, cwd=project_dir
        )
    else:
        subprocess.run(
            f"git checkout {branch}",
            shell=True, cwd=project_dir
        )

    print(f"📊 Running baseline experiment...")
    metric_value, success, info = run_experiment(config, project_dir)

    if not success:
        print(f"❌ Baseline failed: {info}")
        return 1

    best_value = metric_value
    commit = git_short_hash(project_dir)
    log_result(project_dir, commit, metric_value, "keep", "baseline")
    print(f"📊 Baseline: {config['metric']['name']} = {metric_value:.6f}")
    print(f"   Commit: {commit}")
    print()

    experiment_count = 1
    improvements = 0

    # The agent takes over from here — this loop is for non-agent CLI usage
    print("=" * 60)
    print("🤖 Baseline established. The experiment loop is ready.")
    print("   Point your AI agent at program.md to start iterating.")
    print("=" * 60)

    return 0


def cmd_status(args):
    """Show experiment results summary."""
    project_dir = args.dir or "."
    results_path = Path(project_dir) / "results.tsv"

    if not results_path.exists():
        print("❌ No results.tsv found.")
        return 1

    lines = results_path.read_text().strip().split("\n")
    if len(lines) <= 1:
        print("📊 No experiments recorded yet.")
        return 0

    config = load_config(project_dir)
    metric_name = config["metric"]["name"]
    direction = config["metric"]["direction"]

    print(f"📊 AutoResearch Status — {metric_name} ({direction})")
    print("=" * 70)
    print(f"{'#':>3}  {'Commit':7}  {'Value':>12}  {'Status':8}  Description")
    print("-" * 70)

    best_val = None
    kept = 0
    discarded = 0
    crashed = 0

    for i, line in enumerate(lines[1:], 1):
        parts = line.split("\t")
        if len(parts) < 4:
            continue
        commit, val_str, status, desc = parts[0], parts[1], parts[2], parts[3]
        val = float(val_str)

        marker = ""
        if status == "keep":
            kept += 1
            if best_val is None or is_improvement(val, best_val, direction):
                best_val = val
                marker = " ⭐"
        elif status == "discard":
            discarded += 1
        elif status == "crash":
            crashed += 1

        print(f"{i:3}  {commit:7}  {val_str:>12}  {status:8}  {desc}{marker}")

    print("-" * 70)
    total = kept + discarded + crashed
    print(f"Total: {total} experiments | ✅ {kept} kept | ❌ {discarded} discarded | 💥 {crashed} crashed")
    if best_val is not None:
        print(f"Best: {metric_name} = {best_val:.6f}")

    return 0


def main():
    parser = argparse.ArgumentParser(
        prog="autoresearch",
        description="Autonomous AI-driven experimentation framework"
    )
    parser.add_argument("--version", action="version", version=f"%(prog)s 0.1.0")

    sub = parser.add_subparsers(dest="command")

    # init
    p_init = sub.add_parser("init", help="Initialize autoresearch in current project")
    p_init.add_argument("--dir", help="Project directory (default: current)")
    p_init.add_argument("--force", action="store_true", help="Overwrite existing files")

    # run
    p_run = sub.add_parser("run", help="Run the experiment loop")
    p_run.add_argument("--dir", help="Project directory (default: current)")
    p_run.add_argument("--tag", help="Experiment tag (default: date)")

    # status
    p_status = sub.add_parser("status", help="Show experiment results")
    p_status.add_argument("--dir", help="Project directory (default: current)")

    args = parser.parse_args()
    if args.command == "init":
        sys.exit(cmd_init(args))
    elif args.command == "run":
        sys.exit(cmd_run(args))
    elif args.command == "status":
        sys.exit(cmd_status(args))
    else:
        parser.print_help()
        sys.exit(0)


if __name__ == "__main__":
    main()

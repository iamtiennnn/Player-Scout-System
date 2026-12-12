"""Reproducible matcher-only latency check, excluding artifact load and UI render."""

import argparse
import json
import sys
from pathlib import Path
from time import perf_counter

import numpy as np

sys.path.insert(0, str(Path(__file__).resolve().parents[1]))

from system_app.matcher import PlayerMatcher  # noqa: E402
from system_app.repository import PlayerRepository  # noqa: E402


def main() -> None:
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--root", type=Path, default=Path(".demo"))
    parser.add_argument("--iterations", type=int, default=100)
    parser.add_argument("--max-p95-ms", type=float, default=100)
    parser.add_argument("--output", type=Path, default=Path("reports/benchmark.json"))
    args = parser.parse_args()
    if args.iterations < 10:
        parser.error("--iterations must be at least 10")
    started = perf_counter()
    repo = PlayerRepository.load(args.root)
    load_ms = (perf_counter() - started) * 1000
    matcher = PlayerMatcher(repo)
    players = repo.search(limit=min(50, len(repo)))
    scenarios = ("same_cluster", "all_clusters", "age_overall_position", "metadata")
    measurements = {scenario: [] for scenario in scenarios}
    # Warm-up is deliberately excluded, as startup is cached by the UI.
    matcher.match(players[0]["player_id"])
    for index in range(args.iterations):
        player_id = players[index % len(players)]["player_id"]
        player = repo.get_player(player_id)
        for scenario in scenarios:
            filters = {"same_cluster_only": scenario == "same_cluster"}
            if scenario == "age_overall_position":
                filters.update(
                    {
                        "min_age": 18,
                        "max_age": 35,
                        "min_overall": 60,
                        "max_overall": 90,
                        "positions": player["positions"].split(),
                    }
                )
            elif scenario == "metadata":
                filters.update(
                    {
                        "genders": [player["gender"]],
                        "leagues": [player["league"]],
                        "nationalities": [player["nationality"]],
                    }
                )
            started = perf_counter()
            matcher.match(player_id, top_n=10, filters=filters)
            measurements[scenario].append((perf_counter() - started) * 1000)
    report = {
        "scope": "matcher only; excludes startup, browser/network and UI rendering",
        "players": len(repo),
        "features": 29,
        "demo": repo.is_demo,
        "load_ms": round(load_ms, 3),
        "iterations_per_scenario": args.iterations,
        "scenarios": {
            scenario: {
                "median_ms": round(float(np.median(values)), 3),
                "p95_ms": round(float(np.percentile(values, 95)), 3),
                "max_ms": round(max(values), 3),
            }
            for scenario, values in measurements.items()
        },
    }
    report["passed"] = all(
        result["p95_ms"] < args.max_p95_ms for result in report["scenarios"].values()
    )
    args.output.parent.mkdir(parents=True, exist_ok=True)
    args.output.write_text(json.dumps(report, indent=2), encoding="utf-8")
    print(json.dumps(report, indent=2))
    if not report["passed"]:
        raise SystemExit(1)


if __name__ == "__main__":
    main()

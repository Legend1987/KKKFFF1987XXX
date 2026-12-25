#!/usr/bin/env python3
"""Offline analysis of tail-discovery telemetry; no console control."""
from __future__ import annotations
import argparse, collections, json
from pathlib import Path

def load(path):
    rows = []
    for line in Path(path).read_text(encoding="utf-8", errors="replace").splitlines():
        try:
            item = json.loads(line)
        except json.JSONDecodeError:
            continue
        if item.get("probe_data"):
            rows.append(item)
    return rows

def group(rows, name, predicate):
    selected = [r for r in rows if predicate(r.get("tail_metrics") or {})]
    counts = collections.Counter(r.get("outcome", "unknown") for r in selected)
    resolved = sum(counts[k] for k in ("hit", "tail_miss", "fd_miss", "other"))
    return {"group": name, "attempts": len(selected), "hits": counts["hit"],
            "tail_misses": counts["tail_miss"], "resolved": resolved,
            "hit_rate": round(100 * counts["hit"] / resolved, 2) if resolved else 0.0}

def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("history", nargs="?", default="probe_history.jsonl")
    args = ap.parse_args()
    rows = load(args.history)
    groups = [
        group(rows, "c2tails_present", lambda m: bool(m.get("c2tails"))),
        group(rows, "c2tails_absent", lambda m: not bool(m.get("c2tails"))),
        group(rows, "p756f_ready", lambda m: m.get("ready") == "1"),
        group(rows, "p756f_not_ready", lambda m: m.get("ready") != "1"),
    ]
    print(json.dumps({"attempts": len(rows), "groups": groups}, indent=2))

if __name__ == "__main__":
    main()

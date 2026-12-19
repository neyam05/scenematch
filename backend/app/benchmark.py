"""Run from backend with python -m app.benchmark. Resume after Ctrl+C."""
import json
import random
import statistics
import time
from pathlib import Path
import httpx

QUERIES = [
    "Psychological thriller with unexpected plot twists",
    "Romantic comedy about falling in love",
    "Science fiction movie about space exploration",
    "A horror movie involving supernatural creatures",
    "An animated adventure suitable for families",
    "A movie about fashion and ambition",
    "A crime movie involving organized criminals",
    "An emotional story about friendship and loss",
    "An action movie involving secret agents",
    "A survival movie set in a dangerous environment",
]
MODES = ["semantic", "keyword", "hybrid"]
OUT = Path("search_benchmark.json")


def save(data):
    tmp = OUT.with_suffix(".tmp")
    tmp.write_text(json.dumps(data, indent=2), encoding="utf8")
    tmp.replace(OUT)


def fetch(client, q, mode):
    start = time.perf_counter()
    response = client.get("/movies/hybrid-search", params={"query": q, "mode": mode, "limit": 5})
    ms = (time.perf_counter() - start) * 1000
    response.raise_for_status()
    return response.json(), ms


def collect():
    data = {"results": {}, "labels": {}, "ms": {m: [] for m in MODES}}
    with httpx.Client(base_url="http://127.0.0.1:8000", timeout=90, trust_env=False) as client:
        for m in MODES:
            fetch(client, "warm up", m)
        for i, q in enumerate(QUERIES):
            print(f"Query {i+1}/{len(QUERIES)}", flush=True)
            results = data["results"][q] = {}
            for trial in range(3):
                offset = (i + trial) % 3
                for m in MODES[offset:] + MODES[:offset]:
                    rows, ms = fetch(client, q, m)
                    data["ms"][m].append(ms)
                    if trial and rows != results[m]:
                        raise RuntimeError("Results changed. Freeze the catalog and retry.")
                    results[m] = rows
    save(data)
    return data


def metrics(hits):
    return sum(hits)/5, next((1/i for i, ok in enumerate(hits, 1) if ok), 0)


def run():
    if OUT.exists():
        print("Resuming saved run. Rename search_benchmark.json for a fresh benchmark.")
        data = json.loads(OUT.read_text(encoding="utf8"))
    else:
        data = collect()
    for m, times in data["ms"].items():
        print(f"{m}: warm median {statistics.median(times):.1f} ms across {len(times)} calls")
    print("Judge all explicit requirements. Use the same standard for every movie. Ctrl+C pauses.")
    for q, results in data["results"].items():
        labels = data["labels"].setdefault(q, {})
        pool = {str(row["id"]): row for rows in results.values() for row in rows}
        ids = sorted(pool)
        random.Random(q).shuffle(ids)
        for key in ids:
            if key in labels:
                continue
            row = pool[key]
            print(f"\n{q}\n{row['title']} — {row['description'] or 'No description'}")
            answer = ""
            while answer not in ("y", "n"):
                answer = input("Relevant? [y/n] ").strip().lower()
            labels[key] = answer == "y"
            save(data)
    print("\nMode       Precision@5   MRR@5   Queries with keyword matches")
    for m in MODES:
        scores = []
        matches = 0
        for q, results in data["results"].items():
            hits = [data["labels"][q][str(r["id"])] for r in results[m]]
            scores.append(metrics(hits))
            matches += any(r["keyword_rank"] is not None for r in results[m])
        p, rr = map(statistics.mean, zip(*scores))
        print(f"{m:10} {p:10.1%}    {rr:.3f}   {matches if m != 'semantic' else '-'}")


if __name__ == "__main__":
    run()

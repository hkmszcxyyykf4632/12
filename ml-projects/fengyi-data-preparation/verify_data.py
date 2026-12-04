"""Validate traceability, temporal separation, counts and handicap settlement labels."""
import argparse
import csv
import gzip
import hashlib
import json
from collections import Counter
from datetime import datetime, timezone
from pathlib import Path

from prepare_data import SPLITS, FORBIDDEN_FEATURES, phase_profit


def rows(path):
    with gzip.open(path, "rt", encoding="utf-8") as f:
        yield from (json.loads(line) for line in f)


def verify(folder):
    checks = []
    manifest = json.loads((folder/"artifact-manifest.json").read_text(encoding="utf-8"))
    for artifact in manifest["files"]:
        path = (folder/artifact["path"]).resolve()
        assert path.is_relative_to(folder.resolve()), artifact["path"]
        assert path.stat().st_size == artifact["bytes"], artifact["path"]
        assert hashlib.sha256(path.read_bytes()).hexdigest() == artifact["sha256"], artifact["path"]
    checks.append({"check": "artifact_checksums", "files": len(manifest["files"]), "ok": True})
    sources = list(rows(folder/"source-manifest.jsonl.gz"))
    source_ids = {s["sourceId"] for s in sources}
    assert len(source_ids) == len(sources)
    forbidden = {"admin", "accounts", "sessions", "admin.sqlite3", "admin-seed.json"}
    for source in sources:
        assert source["sourceId"] == "sha256:" + source["sha256"]
        for loc in source["locations"]:
            assert not forbidden.intersection(Path(loc["path"]).parts), loc
            assert not Path(loc["path"]).is_absolute(), loc
    checks.append({"check": "source_index_unique_and_private_namespaces_excluded", "sources": len(sources), "ok": True})
    with (folder/"football/historical_features.csv").open(encoding="utf-8-sig", newline="") as f:
        reader = csv.DictReader(f)
        assert not FORBIDDEN_FEATURES.intersection(reader.fieldnames)
        features = list(reader)
    with (folder/"football/historical_labels.csv").open(encoding="utf-8-sig", newline="") as f:
        labels = list(csv.DictReader(f))
    assert len(features) == len(labels) == 4338
    assert [r["match_id"] for r in features] == [r["match_id"] for r in labels]
    assert len({r["match_id"] for r in features}) == len(features)
    for feature, label in zip(features, labels):
        assert feature["source_id"] in source_ids
        assert feature["split"] == SPLITS[feature["season"]]
        assert feature["feature_cutoff"] == "historical_closing_market_only"
        assert feature["quoted_at"] == ""
        hg, ag = int(label["home_goals"]), int(label["away_goals"])
        assert int(label["goal_difference"]) == hg-ag
        assert int(label["total_goals"]) == hg+ag
        assert label["result_1x2"] == ("H" if hg > ag else "A" if hg < ag else "D")
        if label["home_asian_settlement"]:
            assert float(label["home_asian_settlement"]) in {-1, -.5, 0, .5, 1}
    expected = {"epl": 380, "laliga": 380, "seriea": 380, "bundesliga": 306}
    counts = Counter((r["season"], r["league"]) for r in features)
    assert len(counts) == 12
    assert all(count == expected[league] for (_, league), count in counts.items())
    checks.append({"check": "historical_source_coverage_and_feature_label_separation", "matches": len(features), "ok": True})
    known = [(0, -.5, -1), (0, -.25, -.5), (0, 0, 0), (0, .25, .5),
             (0, .5, 1), (1, -1, 0), (1, -.75, .5), (1, -1.25, -.5), (-1, 1.25, .5)]
    assert all(phase_profit(margin, line) == expected for margin, line, expected in known)
    checks.append({"check": "whole_half_and_quarter_handicap_known_results", "cases": len(known), "ok": True})
    record_count = 0
    price_symbols = set()
    forecast_timing = Counter()
    for path in (folder/"records").rglob("*.jsonl.gz"):
        seen = set()
        for record in rows(path):
            assert record["recordId"] not in seen
            seen.add(record["recordId"])
            assert record["sourceIds"] and set(record["sourceIds"]).issubset(source_ids)
            assert record["usage"] and record["timing"]
            if path.name == "price_bars.jsonl.gz":
                data = record["data"]; price_symbols.add((data["market"], data["code"]))
            if path.name == "prediction_receipts.jsonl.gz":
                data = record["data"]
                assert "review" not in data["report"]
                assert record["usage"] == "generated_output_not_ground_truth"
                try:
                    issued = datetime.fromisoformat(data["report"]["issuedAt"].replace("Z", "+00:00"))
                    kickoff = datetime.fromisoformat(data["kickoff"].replace("Z", "+00:00"))
                    assert issued.tzinfo and kickoff.tzinfo
                    forecast_timing["pre_kickoff" if issued < kickoff else "late_or_at_kickoff"] += 1
                except (KeyError, TypeError, ValueError, AssertionError):
                    forecast_timing["unverified"] += 1
            record_count += 1
    checks.append({"check": "reference_record_deduplication_traceability_and_usage_flags", "records": record_count, "ok": True})
    checks.append({"check": "prediction_and_review_separation", "timing": dict(forecast_timing), "ok": True})
    summary = json.loads((folder/"summary.json").read_text(encoding="utf-8"))
    assert summary["trainingStarted"] is False
    assert summary["parseErrors"] == []
    assert summary["historicalFootball"]["untouchedTestSet"] is False
    return {"verifiedAt": datetime.now(timezone.utc).isoformat(), "status": "passed_preparation_checks_not_model_validation",
            "checks": checks, "priceSeriesCount": len(price_symbols),
            "scope": "Integrity and preparation checks only; no model trained, no accuracy claim, source facts not independently re-audited."}


if __name__ == "__main__":
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("folder", type=Path)
    parser.add_argument("--output", type=Path)
    args = parser.parse_args()
    result = verify(args.folder)
    content = json.dumps(result, ensure_ascii=False, indent=2) + "\n"
    if args.output:
        args.output.write_text(content, encoding="utf-8")
    print(content)

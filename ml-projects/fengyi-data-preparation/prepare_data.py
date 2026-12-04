"""Read-only preparation of existing public sports/market data; no training or uploads."""
from __future__ import annotations

import argparse
import csv
import gzip
import hashlib
import json
import math
from collections import Counter, defaultdict
from datetime import datetime, timezone
from pathlib import Path

VERSION = "fengyi-data-preparation-1"
LEAGUES = {"epl": "E0", "laliga": "SP1", "seriea": "I1", "bundesliga": "D1"}
SPLITS = {"2023-24": "historical_train", "2024-25": "historical_validation", "2025-26": "retrospective_test"}
ODDS_COLUMNS = [
    "AHh", "AHCh", "B365AHH", "B365AHA", "B365CAHH", "B365CAHA",
    "PAHH", "PAHA", "PCAHH", "PCAHA", "AvgAHH", "AvgAHA", "AvgCAHH", "AvgCAHA",
    "B365H", "B365D", "B365A", "B365CH", "B365CD", "B365CA",
    "AvgH", "AvgD", "AvgA", "AvgCH", "AvgCD", "AvgCA",
    "B365>2.5", "B365<2.5", "B365C>2.5", "B365C<2.5",
    "Avg>2.5", "Avg<2.5", "AvgC>2.5", "AvgC<2.5",
]
FORBIDDEN_FEATURES = {"FTHG", "FTAG", "FTR", "HTHG", "HTAG", "HTR", "HS", "AS", "HST", "AST", "HF", "AF", "HC", "AC", "HY", "AY", "HR", "AR"}


def canonical(value):
    return json.dumps(value, ensure_ascii=False, sort_keys=True, separators=(",", ":"), allow_nan=False).encode("utf-8")


def digest(value):
    return hashlib.sha256(canonical(value)).hexdigest()


def number(value):
    try:
        n = float(value)
        return n if math.isfinite(n) else None
    except (TypeError, ValueError):
        return None


def write_json(path, value):
    path.parent.mkdir(parents=True, exist_ok=True)
    path.write_text(json.dumps(value, ensure_ascii=False, indent=2, allow_nan=False) + "\n", encoding="utf-8")


def gzip_lines(path, rows):
    path.parent.mkdir(parents=True, exist_ok=True)
    with path.open("wb") as raw, gzip.GzipFile(filename="", fileobj=raw, mode="wb", mtime=0) as zipped:
        for row in rows:
            zipped.write(canonical(row) + b"\n")


def domain(rel):
    if rel.startswith("racing/") or rel.startswith("racing-"):
        return "racing"
    if rel.startswith("finance/") or rel.startswith("finance-"):
        return "markets"
    if rel.startswith("media/") or rel.startswith("recommendation"):
        return "media_or_recommendations"
    if rel in {"sync-status.json", "retrieval-manifest.json"}:
        return "operations"
    return "football"


def phase_profit(margin, line):
    """Unit settlement outcome excluding price; quarter lines split equally."""
    if line is None:
        return None
    quarters = line * 4
    if abs(quarters - round(quarters)) > 1e-8:
        return None
    legs = [line] if round(quarters) % 2 == 0 else [line - .25, line + .25]
    return sum(1 if margin + leg > 0 else -1 if margin + leg < 0 else 0 for leg in legs) / len(legs)


class RecordStore:
    def __init__(self):
        self.buckets = defaultdict(dict)
        self.logical = defaultdict(set)

    def add(self, bucket, data, source_id, logical_id=None, usage="reference_only", timing="availability_unverified"):
        key = digest({"data": data, "usage": usage, "timing": timing})
        rows = self.buckets[bucket]
        if key not in rows:
            rows[key] = {"recordId": key, "data": data, "sourceIds": [], "usage": usage, "timing": timing}
        if source_id not in rows[key]["sourceIds"]:
            rows[key]["sourceIds"].append(source_id)
        if logical_id is not None:
            self.logical[bucket].add(str(logical_id))


def extract(data, rel, source_id, records):
    if not isinstance(data, dict):
        return
    league = rel.split("/")[0] if rel.split("/")[0] in {*LEAGUES, "ucl"} else data.get("league", "epl")
    if rel.endswith("data.json") or rel in {"daily-football.json", "daily.json"}:
        for key in ("matches", "teams", "players"):
            values = data.get(key, [])
            if isinstance(values, list):
                for value in values:
                    if isinstance(value, dict):
                        records.add("football/" + key, {"league": league, **value}, source_id,
                                    str(value.get("league", league)) + ":" + str(value.get("id")),
                                    timing="snapshot_not_historical_availability")
    if rel.endswith("history.json") and not rel.startswith("finance/"):
        for key in ("transfers", "managers"):
            for value in data.get(key, []):
                records.add("football/" + key, {"league": league, **value}, source_id)
    if rel.endswith("market-odds.json"):
        for match_id, quotes in data.get("matches", {}).items():
            if not isinstance(quotes, list):
                continue
            for q in quotes:
                if isinstance(q, dict):
                    records.add("football/quotes", {"league": league, "matchId": match_id, **q}, source_id,
                                timing="quote_timestamp_requires_validation")
    if "/match-details/" in "/" + rel:
        records.add("football/postmatch_details", data, source_id,
                    str(league) + ":" + str(data.get("eventId", data.get("matchId"))),
                    usage="postmatch_evidence_only", timing="do_not_feed_to_same_match_prediction")
    if rel.startswith("racing/horses/"):
        horse_id = data.get("id", Path(rel).stem)
        records.add("racing/horse_profiles", {k: v for k, v in data.items() if k != "records"}, source_id, horse_id,
                    timing="current_profile_not_historical_rating")
        for value in data.get("records", []):
            if not isinstance(value, dict):
                continue
            rid = f"{horse_id}:{value.get('raceId') or value.get('date')}:{value.get('raceNo')}"
            records.add("racing/starts", {"horseId": horse_id, **value}, source_id, rid,
                        usage="historical_outcome_candidate", timing="separate_result_from_prematch_features")
    if rel.startswith("racing/races/"):
        records.add("racing/races", data, source_id, data.get("id"),
                    usage="mixed_racecard_result_requires_split")
    if rel in {"racing/meetings.json", "racing-meetings.json"}:
        for value in data.get("races", []):
            records.add("racing/meetings", value, source_id, value.get("id"))
    if rel in {"racing/directory.json", "racing-directory.json"}:
        for value in data.get("horses", []):
            records.add("racing/directory", value, source_id, value.get("id"), timing="current_active_universe_only")
    if rel.startswith("finance/") and "/companies/" in rel:
        records.add("markets/company_profiles", data, source_id, data.get("code", Path(rel).stem),
                    timing="report_period_is_not_publication_time")
    if rel.startswith("finance/") and isinstance(data.get("bars"), list):
        market = "us" if "/us-history/" in rel else "cn" if "/cn-history/" in rel else "hk"
        code = data.get("code") or data.get("symbol") or Path(rel).stem
        for value in data["bars"]:
            records.add("markets/price_bars", {"market": market, "code": code, "symbol": data.get("symbol"),
                        "currency": data.get("currency"), **value}, source_id,
                        f"{market}:{code}:{value.get('timestamp', value.get('date'))}",
                        usage="historical_price_candidate", timing="bar_close_and_adjustments_require_cutoff")
    if isinstance(data.get("stocks"), list) and (rel.startswith("finance/") or rel.startswith("finance-")):
        market = "cn" if "cn-stocks" in rel else "hk"
        for value in data["stocks"]:
            records.add("markets/security_directory", {"market": market, **value}, source_id,
                        f"{market}:{value.get('code')}", timing="current_universe_survivorship_bias")
    if rel == "football-forecasts.json":
        for event_id, item in data.get("matches", {}).items():
            for stage, slot in item.get("stages", {}).items():
                if slot.get("report"):
                    report = slot["report"]
                    pre = {k: v for k, v in report.items() if k != "review"}
                    records.add("reviews/prediction_receipts", {"eventId": event_id, "kickoff": item.get("kickoff"),
                                "stage": stage, "report": pre}, source_id,
                                f"{event_id}:{stage}", usage="generated_output_not_ground_truth",
                                timing="issued_at_must_precede_kickoff")
                    if report.get("review"):
                        records.add("reviews/outcome_status", {"eventId": event_id, "stage": stage,
                                    "review": report["review"]}, source_id, f"{event_id}:{stage}",
                                    usage="evaluation_status_not_verified_review",
                                    timing="pending_or_postmatch_never_prediction_input")


def historical(study, sources_by_path, out):
    features, labels, exclusions = [], [], []
    counts = Counter()
    identities = set()
    for path in sorted(study.glob("source/*/*.csv")):
        league, season = path.stem, path.parent.name
        if league not in LEAGUES or season not in SPLITS:
            continue
        source_id = sources_by_path[str(path.resolve())]
        with path.open(encoding="utf-8-sig", newline="") as f:
            for row_no, row in enumerate(csv.DictReader(f), 2):
                try:
                    date = datetime.strptime(row["Date"], "%d/%m/%Y").date().isoformat()
                    hg, ag = int(row["FTHG"]), int(row["FTAG"])
                    assert hg >= 0 and ag >= 0 and row["HomeTeam"] and row["AwayTeam"]
                except (ValueError, KeyError, AssertionError):
                    exclusions.append({"sourceId": source_id, "row": row_no, "reason": "invalid_date_teams_or_final_score"})
                    continue
                event_id = "|".join((league, season, date, row["HomeTeam"], row["AwayTeam"]))
                if event_id in identities:
                    raise ValueError("Duplicate historical match: " + event_id)
                identities.add(event_id)
                opened, closed = number(row.get("AHh")), number(row.get("AHCh"))
                if closed is not None and abs(closed * 4 - round(closed * 4)) > 1e-8:
                    exclusions.append({"sourceId": source_id, "row": row_no, "reason": "unsupported_handicap_increment"})
                    closed = None
                values = {key: number(row.get(key)) for key in ODDS_COLUMNS}
                values["AHCh"] = closed
                prices_valid = all(values[key] is None or key in {"AHh", "AHCh"} or values[key] > 1 for key in ODDS_COLUMNS)
                if not prices_valid:
                    exclusions.append({"sourceId": source_id, "row": row_no, "reason": "invalid_decimal_odds"})
                shallow = closed is not None and abs(closed) <= .5
                feature = {"match_id": event_id, "league": league, "season": season, "date": date,
                           "source_time": row.get("Time", ""), "time_zone": "unverified_source_local",
                           "home": row["HomeTeam"], "away": row["AwayTeam"], "split": SPLITS[season],
                           "feature_cutoff": "historical_closing_market_only", "quoted_at": "",
                           "source_id": source_id, "source_row": row_no,
                           "shallow_closing": int(shallow), "closing_minus_preclosing": closed - opened if closed is not None and opened is not None else None,
                           "valid_prices": int(prices_valid), **values}
                features.append(feature)
                labels.append({"match_id": event_id, "home_goals": hg, "away_goals": ag,
                               "goal_difference": hg-ag, "total_goals": hg+ag,
                               "result_1x2": "H" if hg > ag else "A" if hg < ag else "D",
                               "home_asian_settlement": phase_profit(hg-ag, closed),
                               "source_id": source_id, "source_row": row_no})
                counts[f"{season}/{league}/all"] += 1
                counts[f"{season}/{league}/shallow"] += int(shallow)
    if not features:
        raise ValueError("No historical source CSVs; refusing to create an empty training candidate dataset")
    for name, rows in (("features", features), ("labels", labels)):
        path = out/"football"/("historical_" + name + ".csv")
        path.parent.mkdir(parents=True, exist_ok=True)
        with path.open("w", encoding="utf-8-sig", newline="") as f:
            writer = csv.DictWriter(f, fieldnames=list(rows[0]))
            writer.writeheader(); writer.writerows(rows)
    assert not (set(features[0]) & FORBIDDEN_FEATURES)
    assert [x["match_id"] for x in features] == [x["match_id"] for x in labels]
    write_json(out/"football/historical_exclusions.json", exclusions)
    return {"matches": len(features), "shallowClosingMatches": sum(r["shallow_closing"] for r in features),
            "splitCounts": dict(Counter(r["split"] for r in features)), "bySeasonLeague": dict(counts),
            "validationFlags": len(exclusions), "untouchedTestSet": False,
            "quoteTimestampKnown": 0, "macauQuoteRows": 0,
            "reasonNotUntouched": "All three seasons were previously examined in the shallow-handicap research; a new prospective test is required."}


def build(args):
    out = args.out.resolve()
    out.mkdir(parents=True, exist_ok=True)
    roots = [("repository_public", args.repo/"footballknow/public", False),
             ("working_public", args.companion/"public", False),
             ("historical_study", args.study, False),
             ("live_public_capture", args.live, False),
             ("archived_public_capture", args.audit, False),
             ("match_summary_cache", args.companion/"state/match-summaries", True),
             ("match_event_index", args.companion/"state/event-index", True)]
    grouped, paths = {}, {}
    errors, excluded = [], Counter()
    records = RecordStore()
    for alias, root, index_only in roots:
        if not root.exists():
            errors.append({"root": alias, "reason": "root_missing"}); continue
        for path in sorted(root.rglob("*")):
            if not path.is_file() or path.suffix.lower() not in {".json", ".csv"}:
                continue
            rel = path.relative_to(root).as_posix()
            if alias == "historical_study" and not rel.startswith("source/"):
                continue
            if "jingzang" in path.parts or any(part in {"admin", "accounts", "sessions"} for part in path.parts):
                excluded["unrelated_or_private_namespace"] += 1; continue
            raw = path.read_bytes()
            sha = hashlib.sha256(raw).hexdigest()
            source_id = "sha256:" + sha
            paths[str(path.resolve())] = source_id
            item = grouped.setdefault(sha, {"sourceId": source_id, "sha256": sha, "bytes": len(raw),
                "format": path.suffix[1:], "locations": [], "domain": domain(rel),
                "role": "raw_reference_index_only" if index_only else "candidate_source",
                "trainingPermission": "source_terms_require_review"})
            item["locations"].append({"root": alias, "path": rel})
            if path.suffix == ".csv" or index_only:
                continue
            try:
                data = json.loads(raw.decode("utf-8-sig"))
                if isinstance(data, dict):
                    item.setdefault("declaredUpdatedAt", data.get("updatedAt") or data.get("checkedAt") or data.get("generatedAt"))
                    item.setdefault("sourceUrl", data.get("source") or data.get("sourceUrl"))
                extract(data, rel, source_id, records)
            except (ValueError, TypeError, AttributeError) as e:
                errors.append({"sourceId": source_id, "root": alias, "path": rel, "error": type(e).__name__ + ": " + str(e)[:180]})
    source_rows = sorted(grouped.values(), key=lambda r: r["sourceId"])
    gzip_lines(out/"source-manifest.jsonl.gz", source_rows)
    buckets = {}
    for bucket, entries in sorted(records.buckets.items()):
        gzip_lines(out/"records"/(bucket + ".jsonl.gz"), [entries[k] for k in sorted(entries)])
        buckets[bucket] = {"recordVariants": len(entries), "logicalEntities": len(records.logical[bucket])}
    history = historical(args.study, paths, out)
    retrieval = []
    if (args.live/"retrieval-manifest.json").exists():
        retrieval = json.loads((args.live/"retrieval-manifest.json").read_text(encoding="utf-8"))
    summary = {"version": VERSION, "preparedAt": datetime.now(timezone.utc).isoformat(), "trainingStarted": False,
               "uniqueSourceFiles": len(grouped), "sourceLocations": sum(len(s["locations"]) for s in source_rows),
               "uniqueSourceBytes": sum(s["bytes"] for s in source_rows),
               "sourceDomains": dict(Counter(s["domain"] for s in source_rows)),
               "records": buckets, "historicalFootball": history, "excluded": dict(excluded),
               "parseErrors": errors, "liveRetrieval": retrieval,
               "constraints": ["Local snapshots are not a complete mirror of production databases.",
                 "Source collection timestamps do not establish historical availability.",
                 "Current active horses/security lists may contain survivorship bias.",
                 "Generated predictions and reviews are not verified training answers.",
                 "No Colab session, GPU allocation, training, or production change was performed.",
                 "No credentials, user accounts, private chats or watchlists are read or exported."]}
    write_json(out/"summary.json", summary)
    write_json(out/"data-contract.json", {
        "version": VERSION, "status": "prepared_candidates_not_certified_training_set",
        "prediction": {"features": "football/historical_features.csv", "labels": "football/historical_labels.csv",
                       "join": "match_id", "decisionTime": "historical_closing_market_only",
                       "preclosingIsOpening": False, "quoteTimestamp": "unknown",
                       "testStatus": "retrospective_not_untouched", "promoteOnlyAfterProspectiveEvaluation": True},
        "sourceTrace": "source_id -> source-manifest.jsonl.gz -> SHA256 and local source locations",
        "referenceRecords": "records/**/*.jsonl.gz: preserve variants, sources and explicit usage/timing flags",
        "mustValidateBeforeTraining": ["source terms", "feature available before decision time", "entity and market alignment",
           "provider/channel/phase consistency", "report publication date, not period end", "selection and survivorship bias"],
        "modelUpdates": "Evaluate a frozen candidate against held-out/prospective events; do not self-train on unchecked AI outputs.",
        "generation": "Self-hosted inference can avoid per-image API charges but still needs finite GPU time, storage and model license compliance."})
    artifacts = []
    for p in sorted(out.rglob("*")):
        if p.is_file() and p.name != "artifact-manifest.json":
            artifacts.append({"path": p.relative_to(out).as_posix(), "bytes": p.stat().st_size,
                              "sha256": hashlib.sha256(p.read_bytes()).hexdigest()})
    write_json(out/"artifact-manifest.json", {"version": VERSION, "files": artifacts})
    print(json.dumps({"out": str(out), "sourceFiles": len(grouped), "records": buckets,
                      "historicalFootball": history, "parseErrors": errors}, ensure_ascii=False, indent=2))


def main():
    repo = Path(__file__).resolve().parents[2]
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--repo", type=Path, default=repo)
    parser.add_argument("--companion", type=Path, default=repo.parent/"football-site")
    parser.add_argument("--study", type=Path, default=repo.parent/"handicap-study-20261126")
    parser.add_argument("--live", type=Path, default=repo.parent/"fengyi-training-data-20261204/live")
    parser.add_argument("--audit", type=Path, default=repo.parent/"recommendation-check-20261203")
    parser.add_argument("--out", type=Path, default=repo.parent/"fengyi-training-data-20261204/prepared")
    build(parser.parse_args())


if __name__ == "__main__":
    main()

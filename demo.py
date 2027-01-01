"""Offline demonstration using fictional AIS observations."""
import argparse
from datetime import datetime, timezone
import json
from pathlib import Path

if __package__:
    from .core.ais_quality import _evaluate_ais_gap
else:
    from core.ais_quality import _evaluate_ais_gap


AS_OF = datetime(2026, 1, 15, 12, tzinfo=timezone.utc)
THRESHOLD = 24
FLEET = {
    "MV Example Alpha": ["2026-01-14T08:00:00Z", "2026-01-15T10:00:00Z"],
    "MV Example Bravo": ["2026-01-12T12:00:00Z", "2026-01-11T12:00:00Z"],
    "MV Example Charlie": [],
    "MV Example Delta": ["invalid"],
    "MV Example Echo": ["2026-01-15T13:00:00Z"],
    "MV Example Foxtrot": ["2026-01-14T12:00:00Z"],
}
LABELS = {
    "no_gap_detected_sample": "Within threshold",
    "gap_detected_sample": "Stale",
    "unknown_missing_history": "Missing history",
    "unknown_unparseable_last_signal_time": "Invalid timestamp",
    "unknown_future_timestamp": "Future timestamp",
}


def build_report():
    rows = []
    for vessel, times in FLEET.items():
        history = [{"timestamp": t} for t in times]
        result = _evaluate_ais_gap(history, THRESHOLD, is_sample=True, as_of=AS_OF)
        rows.append({
            "vessel": vessel,
            "timestamps": times,
            "age_hours": result.get("age_hours"),
            "assessment": LABELS[result["ais_gap_status"]],
        })
    return {
        "dataset": "synthetic-fleet-v1",
        "as_of": AS_OF.isoformat(),
        "stale_at_hours": THRESHOLD,
        "observations": rows,
        "limitation": "Observation age alone cannot explain why reports are missing.",
    }


def reference_command(args, parser):
    if __package__:
        from .providers.wikidata import lookup_reference, ReferenceError
    else:
        from providers.wikidata import lookup_reference, ReferenceError

    path = args.output
    if path and (path.suffix.lower() != ".json" or path.drive.startswith("\\\\") or str(path).startswith("//")):
        parser.error("Choose a local .json file.")
    if path and path.exists():
        parser.error("Report already exists. Choose a new --output filename.")
    try:
        record = lookup_reference(args.qid)
    except ReferenceError as exc:
        parser.exit(1, f"Reference lookup failed: {exc}\n")
    if not path:
        stamp = record["retrieved_utc"][:19].replace(":", "")
        path = Path("reports") / f"{record['wikidata_id']}-{stamp}Z.json"
    try:
        if not args.output:
            path.parent.mkdir(exist_ok=True)
        with path.open("x", encoding="utf-8") as stream:
            json.dump(record, stream, indent=2)
            stream.write("\n")
    except OSError as exc:
        parser.exit(1, f"Cannot save {path}: {exc.strerror}\n")
    print("PYRAT | Public reference")
    for key, value in record.items():
        print(f"{key.replace('_', ' '):<16} {value or 'Unavailable'}")
    print(f"JSON             {path}")


def main():
    parser = argparse.ArgumentParser(prog="pyrat", description="PYRAT maritime intelligence")
    commands = parser.add_subparsers(required=True)
    demo = commands.add_parser("demo", help="Assess fictional AIS observations and export JSON")
    demo.add_argument("--output", type=Path, help="New local JSON file (parent must exist)")
    reference = commands.add_parser("reference", help="Read one public Wikidata item online")
    reference.add_argument("qid", help="Exact item ID, e.g. Q3964")
    reference.add_argument("--output", type=Path, help="New local JSON file")
    args = parser.parse_args()
    if hasattr(args, "qid"):
        return reference_command(args, parser)
    report = build_report()
    payload = json.dumps(report, indent=2) + "\n"
    path = args.output or Path("pyrat-demo/report.json")
    if path.suffix.lower() != ".json" or path.drive.startswith("\\\\") or str(path).startswith("//"):
        parser.error("Choose a local .json file.")
    try:
        if args.output is None:
            path.parent.mkdir(exist_ok=True)
        if args.output is None and path.is_file():
            with path.open("rb") as stream:
                if stream.read(len(payload) + 1) != payload.encode():
                    parser.error("Report differs. Choose a new --output filename.")
        else:
            with path.open("x", encoding="utf-8", newline="\n") as stream:
                stream.write(payload)
    except FileExistsError:
        parser.error("Report already exists. Choose a new --output filename.")
    except OSError as exc:
        parser.error(f"Cannot export {path}: {exc.strerror}")

    print("PYRAT | Offline AIS freshness | Synthetic data")
    print(f"As of {report['as_of']}   Stale at {THRESHOLD} hours or older\n")
    print(f"{'Vessel':<22}{'Records':>7}{'Age':>9}   Assessment")
    print("-" * 60)
    for row in report["observations"]:
        age = "-" if row["age_hours"] is None else f"{row['age_hours']:g}h"
        print(f"{row['vessel']:<22}{len(row['timestamps']):>7}{age:>9}   {row['assessment']}")
    print("\n" + report["limitation"])
    print(f"JSON: {path}")

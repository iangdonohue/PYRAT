"""Shared AIS freshness calculation, independent of providers and case storage."""
from datetime import datetime, timezone


def _parse_iso8601(value: str | None):
    if not value:
        return None
    try:
        normalized = value.replace("Z", "+00:00")
        parsed = datetime.fromisoformat(normalized)
        if parsed.tzinfo is None:
            return parsed.replace(tzinfo=timezone.utc)
        return parsed
    except Exception:
        return None


def _evaluate_ais_gap(history: list[dict] | None, gap_threshold_hours: int = 24, is_sample: bool = False, *, as_of: datetime | None = None) -> dict:
    threshold_seconds = gap_threshold_hours * 3600
    if not history:
        return {
            "ais_gap_status": "unknown_missing_history",
            "gap_threshold": f"{gap_threshold_hours}h",
            "data_availability": "missing_ais_timeline_history",
            "last_signal_time": None,
            "timeline_source": "sample_local" if is_sample else "live_provider_missing",
            "analysis_notes": [
                "No AIS timeline/history is available for this vessel in anomaly v1.",
                "AIS-gap evaluation is provider-ready but skipped until timeline/history data is supplied.",
            ],
        }

    sorted_history = sorted(
        history,
        key=lambda item: _parse_iso8601(item.get("timestamp")) or datetime.min.replace(tzinfo=timezone.utc),
        reverse=True,
    )
    last_signal_time = sorted_history[0].get("timestamp")
    parsed_last_signal = _parse_iso8601(last_signal_time)
    if not parsed_last_signal:
        return {
            "ais_gap_status": "unknown_unparseable_last_signal_time",
            "gap_threshold": f"{gap_threshold_hours}h",
            "data_availability": "history_present_invalid_timestamp",
            "last_signal_time": last_signal_time,
            "timeline_source": "sample_local" if is_sample else "live_provider",
            "analysis_notes": [
                "AIS history was provided but last signal time could not be parsed.",
                "Provide valid ISO-8601 timestamps to enable conservative gap evaluation.",
            ],
        }

    now = as_of or datetime.now(timezone.utc)
    gap_seconds = (now - parsed_last_signal).total_seconds()
    if gap_seconds < 0:
        return {
            "ais_gap_status": "unknown_future_timestamp",
            "gap_threshold": f"{gap_threshold_hours}h",
            "data_availability": "history_present_invalid_timestamp",
            "last_signal_time": last_signal_time,
            "timeline_source": "sample_local" if is_sample else "live_provider",
            "analysis_notes": ["Latest observation is after the reference time."],
        }
    gap_hours = round(gap_seconds / 3600.0, 2)
    if gap_seconds >= threshold_seconds:
        ais_gap_status = "gap_detected_sample" if is_sample else "gap_detected_threshold_exceeded"
        note = f"Last AIS signal is {gap_hours}h old, at or above threshold {gap_threshold_hours}h."
    else:
        ais_gap_status = "no_gap_detected_sample" if is_sample else "no_gap_detected_within_threshold"
        note = f"Last AIS signal is {gap_hours}h old, within threshold {gap_threshold_hours}h."

    return {
        "ais_gap_status": ais_gap_status,
        "gap_threshold": f"{gap_threshold_hours}h",
        "age_hours": gap_hours,
        "data_availability": "history_available",
        "last_signal_time": last_signal_time,
        "timeline_source": "sample_local" if is_sample else "live_provider",
        "analysis_notes": [
            (
                "AIS-gap evaluation executed using local/static sample timeline/history records."
                if is_sample
                else "AIS-gap evaluation executed using supplied timeline/history records."
            ),
            note,
        ],
    }

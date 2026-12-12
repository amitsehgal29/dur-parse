#!/usr/bin/env python3
"""dur-parse: parse human duration strings into seconds.

Standard library only. Each non-empty, non-comment line is a duration
such as 45s, 1m30s, 2h15m, 1d, 250ms, or 1.5h. A bare number is treated
as seconds. Parsed rows are printed as a table. A JSON summary is
printed to stderr. The process exits 1 when any line cannot be parsed.
"""
import argparse
import json
import re
import sys


UNIT_SECONDS = {
    "ms": 0.001,
    "s": 1.0,
    "m": 60.0,
    "h": 3600.0,
    "d": 86400.0,
}

TOKEN_RE = re.compile(
    r"(?P<num>\d+(?:\.\d+)?)(?P<unit>ms|s|m|h|d)",
    re.IGNORECASE,
)
BARE_RE = re.compile(r"^\d+(?:\.\d+)?$")


def parse_duration(text):
    raw = text.strip()
    if not raw:
        raise ValueError("empty duration")
    if BARE_RE.match(raw):
        return float(raw)
    pos = 0
    total = 0.0
    matched = False
    seen_units = set()
    while pos < len(raw):
        if raw[pos].isspace():
            pos += 1
            continue
        match = TOKEN_RE.match(raw, pos)
        if not match:
            raise ValueError("unrecognized duration: %s" % raw)
        unit = match.group("unit").lower()
        if unit in seen_units:
            raise ValueError("repeated unit %s in: %s" % (unit, raw))
        seen_units.add(unit)
        total += float(match.group("num")) * UNIT_SECONDS[unit]
        matched = True
        pos = match.end()
    if not matched:
        raise ValueError("unrecognized duration: %s" % raw)
    return total


def format_seconds(value):
    if abs(value - round(value)) < 1e-9:
        return str(int(round(value)))
    return ("%.6f" % value).rstrip("0").rstrip(".")


def format_hms(seconds):
    sign = "-" if seconds < 0 else ""
    seconds = abs(seconds)
    days = int(seconds // 86400)
    seconds -= days * 86400
    hours = int(seconds // 3600)
    seconds -= hours * 3600
    minutes = int(seconds // 60)
    seconds -= minutes * 60
    parts = []
    if days:
        parts.append("%dd" % days)
    if hours or days:
        parts.append("%dh" % hours)
    if minutes or hours or days:
        parts.append("%dm" % minutes)
    parts.append("%ss" % format_seconds(seconds))
    return sign + "".join(parts)


def load_lines(path):
    rows = []
    with open(path, encoding="utf-8") as handle:
        for index, raw in enumerate(handle, start=1):
            text = raw.strip()
            if not text or text.startswith("#"):
                continue
            rows.append((index, text))
    return rows


def render_table(rows, columns):
    if not rows:
        return ""
    labels = [col[0] for col in columns]
    getters = [col[1] for col in columns]
    str_rows = []
    widths = [len(label) for label in labels]
    for row in rows:
        values = [str(getter(row)) for getter in getters]
        str_rows.append(values)
        for index, value in enumerate(values):
            if len(value) > widths[index]:
                widths[index] = len(value)
    header = "  ".join(label.ljust(widths[i]) for i, label in enumerate(labels))
    lines = [header]
    for values in str_rows:
        lines.append("  ".join(value.ljust(widths[i]) for i, value in enumerate(values)))
    return "\n".join(lines)


def table_columns():
    return [
        ("line", lambda r: str(r["line"])),
        ("input", lambda r: r["input"]),
        ("seconds", lambda r: r["seconds"]),
        ("normalized", lambda r: r["normalized"]),
        ("parsed", lambda r: r["parsed"]),
    ]


def build_parser():
    parser = argparse.ArgumentParser(
        description="Parse human duration strings into seconds."
    )
    parser.add_argument("durations", help="text file with one duration per line")
    return parser


def main(argv=None):
    args = build_parser().parse_args(argv)
    try:
        lines = load_lines(args.durations)
    except OSError as exc:
        sys.stderr.write("error: %s\n" % exc)
        return 2

    rows = []
    parsed_count = 0
    total_seconds = 0.0
    for line_no, text in lines:
        row = {
            "line": line_no,
            "input": text,
            "seconds": "",
            "normalized": "",
            "parsed": "no",
        }
        try:
            seconds = parse_duration(text)
        except ValueError:
            rows.append(row)
            continue
        row["seconds"] = format_seconds(seconds)
        row["normalized"] = format_hms(seconds)
        row["parsed"] = "yes"
        parsed_count += 1
        total_seconds += seconds
        rows.append(row)

    unparsed = len(rows) - parsed_count
    summary = {
        "durations": args.durations,
        "lines": len(rows),
        "parsed": parsed_count,
        "unparsed": unparsed,
        "total_seconds": float(format_seconds(total_seconds)),
        "ok": unparsed == 0,
    }
    sys.stderr.write(json.dumps(summary, indent=2) + "\n")
    table = render_table(rows, table_columns())
    if table:
        sys.stdout.write(table + "\n")
    else:
        sys.stdout.write("no durations found\n")
    return 0 if summary["ok"] else 1


if __name__ == "__main__":
    sys.exit(main())

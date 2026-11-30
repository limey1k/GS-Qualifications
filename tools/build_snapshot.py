#!/usr/bin/env python3
"""Merge Google Form exports and build the public, anonymized snapshot.

Inputs (CSV exports of the two form response sheets, kept in private/):
  responses.csv  main form: one row per person
  followups.csv  follow-up form: username + the outcome (optional file)

Outputs:
  results/data.csv        anonymized rows for the public results page
  results/meta.json       "last updated" stamp
  private/master.csv      merged rows WITH usernames (never published)
  private/exceptions.txt  things to check by hand

Usage:
  python3 tools/build_snapshot.py --responses private/responses.csv \
      --followups private/followups.csv

Only the Python standard library is used. If a form question is renamed,
edit the COLS dictionaries below, not the data.
"""
import argparse, csv, json, os, re, sys
from collections import Counter
from datetime import datetime

# Form question title (exact text in the CSV header) -> internal field name.
MAIN_COLS = {
    "Timestamp": "timestamp",
    "FlyerTalk username": "username",
    "Status you held in 2026": "prior_status",
    "Status you received for 2027": "outcome",
    "2026 PQP, United flights only": "metal_pqp",
    "2026 PQP, total": "total_pqp",
    "2026 PQF (flights)": "pqf",
    "Revenue per mile flown, in dollars": "cpm",
    "BIS miles flown in 2026": "bis_miles",
    "Home airport": "home_airport",
    "How you found out": "found_how",
    "When you found out": "found_month",
    "Day of the month you found out": "found_day",
    "Corporate contract in 2026?": "corporate",
    "Requalified through a challenge?": "challenge",
}
FOLLOW_COLS = {
    "Timestamp": "timestamp",
    "FlyerTalk username": "username",
    "Status you received for 2027": "outcome",
    "How you found out": "found_how",
    "When you found out": "found_month",
    "Day of the month you found out": "found_day",
}
FOLLOW_FIELDS = ["outcome", "found_how", "found_month", "found_day"]

# Allowed answers, matched case-insensitively. Anything else is blanked and reported.
CHOICES = {
    "prior_status": ["No status", "Silver", "Gold", "Platinum", "1K", "Global Services"],
    "outcome": ["Global Services", "1K", "Platinum or lower", "Not notified yet"],
    "found_how": ["Email", "Appeared in app or website", "Not yet"],
    "found_month": ["December", "January", "Other"],
    "corporate": ["Yes", "No"],
    "challenge": ["Yes", "No"],
}
NUMERIC = {  # field: (min, max)
    "metal_pqp": (0, 500000), "total_pqp": (0, 500000), "pqf": (0, 400),
    "cpm": (0.1, 3), "bis_miles": (0, 500000), "found_day": (1, 31),
}
MIN_AIRPORT = 5  # airports with fewer people than this are published as "Other"

PUBLIC_FIELDS = ["prior_status", "outcome", "metal_pqp", "total_pqp", "pqf", "cpm",
                 "bis_miles", "home_airport", "found_how", "found_month", "corporate", "challenge"]
MASTER_FIELDS = ["username", "timestamp"] + PUBLIC_FIELDS + ["found_day"]


def read_csv(path, cols, problems, label):
    with open(path, newline="", encoding="utf-8-sig") as f:
        reader = csv.DictReader(f)
        missing = [c for c in cols if c not in (reader.fieldnames or [])]
        if missing:
            sys.exit(f"{label}: these columns are missing from {path}: {missing}\n"
                     f"Found: {reader.fieldnames}\nEdit the COLS dictionaries at the top of this script.")
        rows = []
        for i, raw in enumerate(reader, start=2):
            row = {cols[c]: (raw.get(c) or "").strip() for c in cols}
            row["_line"] = f"{label} line {i}"
            rows.append(row)
    return rows


def parse_time(s):
    for fmt in ("%m/%d/%Y %H:%M:%S", "%Y-%m-%d %H:%M:%S", "%m/%d/%Y %I:%M:%S %p"):
        try:
            return datetime.strptime(s, fmt)
        except ValueError:
            pass
    return datetime.min


def key(u):
    return re.sub(r"\s+", " ", u.strip().lower())


def clean(row, problems):
    """Validate one row in place; blank anything invalid and say so."""
    who = f"{row['_line']} ({row.get('username', '')})"
    for field, allowed in CHOICES.items():
        if field in row and row[field]:
            hit = next((a for a in allowed if a.lower() == row[field].lower()), None)
            if hit is None:
                problems.append(f"{who}: unrecognized {field} '{row[field]}' - blanked")
            row[field] = hit or ""
    for field, (lo, hi) in NUMERIC.items():
        if field in row and row[field]:
            try:
                v = float(row[field].replace(",", "").replace("$", ""))
                if not (lo <= v <= hi):
                    raise ValueError
                row[field] = v
            except ValueError:
                problems.append(f"{who}: {field} '{row[field]}' outside {lo}-{hi} or not a number - blanked")
                row[field] = ""
    if "home_airport" in row:
        a = row["home_airport"].upper()
        if a and not re.fullmatch(r"[A-Z]{3}", a):
            problems.append(f"{who}: home_airport '{row['home_airport']}' is not 3 letters - blanked")
            a = ""
        row["home_airport"] = a
    if row.get("metal_pqp") != "" and row.get("total_pqp") != "" and \
       isinstance(row.get("metal_pqp"), float) and isinstance(row.get("total_pqp"), float) \
       and row["metal_pqp"] > row["total_pqp"]:
        problems.append(f"{who}: metal PQP is higher than total PQP - check")


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("--responses", required=True)
    ap.add_argument("--followups")
    ap.add_argument("--results-dir", default="results")
    ap.add_argument("--private-dir", default="private")
    a = ap.parse_args()
    problems = []
    os.makedirs(a.private_dir, exist_ok=True)

    main_rows = read_csv(a.responses, MAIN_COLS, problems, "responses")
    main_rows.sort(key=lambda r: parse_time(r["timestamp"]))
    people = {}
    for r in main_rows:
        if not r["username"]:
            problems.append(f"{r['_line']}: no username - skipped")
            continue
        k = key(r["username"])
        if k in people:
            problems.append(f"{r['_line']}: '{r['username']}' submitted more than once - kept the latest")
        clean(r, problems)
        people[k] = r

    if a.followups:
        fol = read_csv(a.followups, FOLLOW_COLS, problems, "followups")
        fol.sort(key=lambda r: parse_time(r["timestamp"]))
        for f in fol:
            k = key(f["username"])
            if k not in people:
                problems.append(f"{f['_line']}: username '{f['username']}' is not in the main responses - check spelling")
                continue
            clean(f, problems)
            for field in FOLLOW_FIELDS:
                if f.get(field) not in ("", None):
                    people[k][field] = f[field]

    rows = list(people.values())
    airports = Counter(r["home_airport"] for r in rows if r["home_airport"])

    with open(os.path.join(a.private_dir, "master.csv"), "w", newline="", encoding="utf-8") as fh:
        w = csv.DictWriter(fh, MASTER_FIELDS, extrasaction="ignore"); w.writeheader(); w.writerows(rows)

    def rnd(v, step):
        return "" if v == "" else int(round(v / step) * step)

    os.makedirs(a.results_dir, exist_ok=True)
    with open(os.path.join(a.results_dir, "data.csv"), "w", newline="", encoding="utf-8") as fh:
        w = csv.DictWriter(fh, PUBLIC_FIELDS); w.writeheader()
        for r in rows:
            apt = r["home_airport"]
            w.writerow({
                "prior_status": r["prior_status"], "outcome": r["outcome"],
                "metal_pqp": rnd(r["metal_pqp"], 500), "total_pqp": rnd(r["total_pqp"], 500),
                "pqf": "" if r["pqf"] == "" else int(r["pqf"]),
                "cpm": "" if r["cpm"] == "" else round(r["cpm"], 2),
                "bis_miles": rnd(r["bis_miles"], 1000),
                "home_airport": apt if airports[apt] >= MIN_AIRPORT else ("Other" if apt else ""),
                "found_how": r["found_how"], "found_month": r["found_month"],
                "corporate": r["corporate"], "challenge": r["challenge"],
            })
    with open(os.path.join(a.results_dir, "meta.json"), "w", encoding="utf-8") as fh:
        json.dump({"updated": datetime.now().strftime("%B %-d, %Y"), "responses": len(rows)}, fh)

    with open(os.path.join(a.private_dir, "exceptions.txt"), "w", encoding="utf-8") as fh:
        fh.write("\n".join(problems) + ("\n" if problems else ""))
    pending = sum(1 for r in rows if r["outcome"] in ("", "Not notified yet"))
    print(f"{len(rows)} people, {pending} without a final outcome, {len(problems)} items to check.")
    print(f"Public:  {a.results_dir}/data.csv, {a.results_dir}/meta.json")
    print(f"Private: {a.private_dir}/master.csv, {a.private_dir}/exceptions.txt")


if __name__ == "__main__":
    main()

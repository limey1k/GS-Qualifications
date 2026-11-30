#!/usr/bin/env python3
"""Merge Google Form exports and build the public, anonymized snapshot.

Inputs (CSV exports of the two form response sheets, kept in private/):
  responses.csv  main form: one row per person (2026 activity only)
  followups.csv  January 2027 update form: name + the 2027 outcome (optional file;
                 anyone without an update shows as 'Not notified yet')

Outputs:
  results/data.csv          anonymized rows for the public results page
  results/meta.json         "last updated" stamp
  private/master.csv        merged rows WITH usernames and comments (never published)
  private/sheet_rows.csv    rows in the master spreadsheet's column order for the new
                            2026 block, ready to paste or look up by Name
  private/exceptions.txt    things to check by hand

Usage:
  python3 tools/build_snapshot.py --responses private/responses.csv \
      --followups private/followups.csv

Only the Python standard library is used. If a form question is renamed,
edit the COLS dictionaries below, not the data.
"""
import argparse, csv, json, os, re, sys
from collections import Counter
from datetime import datetime

# Some questions have been reworded. The key below is the current title; the list holds
# earlier spellings, so exports made before a rename still load.
NAME_Q = "FlyerTalk username or name of your choosing that you can remember for a follow-up after 2027 notifications"
ALIASES = {
    NAME_Q: ["FlyerTalk username or name of your choosing that you can remember for a follow-up after notifications",
             "FlyerTalk username or a name you make up", "FlyerTalk username"],
    "2026 PQF, UA metal only": ["2026 PQF (flights), UA metal only", "2026 PQF (flights)"],
}

# Form question title (exact text in the CSV header) -> internal field name.
MAIN_COLS = {
    "Timestamp": "timestamp",
    NAME_Q: "username",
    "Current MillionMiler status": "mm_status",
    "Home airport": "home_airport",
    "Status you held in 2026": "prior_status",
    "2026 PQF, UA metal only": "pqf",
    "2026 PQP, total": "total_pqp",
    "2026 Adjusted PQP, United metal only": "metal_pqp",
    "2026 United BIS miles": "bis_miles",
    "PlusPoints at year-end": "pluspoints",
    "2026 corporate contract?": "corporate",
    "Comments": "comments",
}
FOLLOW_COLS = {
    "Timestamp": "timestamp",
    NAME_Q: "username",
    "Status you received for 2027": "outcome",
    "Month you found out": "found_month",
    "Day of the month you found out": "found_day",
    "Did you reach GS for 2027 via a challenge?": "challenge",
    "Comments": "comments",
}
FOLLOW_FIELDS = ["outcome", "found_month", "found_day", "challenge", "comments"]

# Allowed answers, matched case-insensitively. Anything else is blanked and reported.
CHOICES = {
    "mm_status": ["<1MM", "1MM", "2MM", "3MM", "4MM"],
    "prior_status": ["No Status", "Silver", "Gold", "Platinum", "1K", "GS", "LT GS"],
    "outcome": ["GS", "LT GS", "1K", "Platinum", "Gold", "Silver", "No Status", "Not notified yet"],
    "found_month": ["December 2026", "January 2027", "Other"],
    "corporate": ["Yes", "No"],
    "challenge": ["Yes", "No"],
}
NUMERIC = {  # field: (min, max)
    "metal_pqp": (0, 500000), "total_pqp": (0, 500000), "pqf": (0, 400),
    "bis_miles": (0, 500000), "pluspoints": (0, 20000), "found_day": (1, 31),
}
MIN_AIRPORT = 5  # airports with fewer people than this are published as "Other"

# Names used on the public results page.
PUBLIC_OUTCOME = {"GS": "Global Services", "LT GS": "LT GS", "1K": "1K", "Platinum": "Platinum or lower",
                  "Gold": "Platinum or lower", "Silver": "Platinum or lower", "No Status": "Platinum or lower",
                  "Not notified yet": "Not notified yet"}
PUBLIC_PRIOR = {"GS": "Global Services", "LT GS": "Global Services", "1K": "1K", "Platinum": "Platinum",
                "Gold": "Gold", "Silver": "Silver", "No Status": "No status"}
PUBLIC_MONTH = {"December 2026": "December", "January 2027": "January", "Other": "Other"}
SHEET_OUTCOME = {"Not notified yet": "TBD!"}
SHEET_MONTH = {"December 2026": "2026-12-01", "January 2027": "2027-01-01"}

PUBLIC_FIELDS = ["prior_status", "outcome", "metal_pqp", "total_pqp", "pqf", "cpm", "bis_miles",
                 "home_airport", "found_month", "corporate", "challenge"]
MASTER_FIELDS = ["username", "timestamp", "mm_status", "home_airport", "prior_status", "pqf", "total_pqp",
                 "metal_pqp", "bis_miles", "cpm", "pluspoints", "corporate",
                 "outcome", "found_month", "found_day", "challenge", "comments"]
# Column order of the new 2026 block in the master spreadsheet (after Name / MM status / airport).
SHEET_HEADER = ["Name", "Current MM Status", "Home Airport", "2026 STATUS", "2026 PQF", "2026 PQP Total",
                "Adjusted PQP - UA Metal Only (subtract Award, Starter & CC PQP)", "United BIS", "United CPM",
                "PlusPoints at year-end", "2026 Corp Contract?",
                "2027 STATUS", "Notification Month", "NotIfication Day", "Comments?"]


def read_csv(path, cols, label):
    with open(path, newline="", encoding="utf-8-sig") as f:
        reader = csv.DictReader(f)
        fields = reader.fieldnames or []

        def actual(title):
            """The header this file really uses for `title`, allowing earlier spellings."""
            if title in fields:
                return title
            return next((o for o in ALIASES.get(title, []) if o in fields), title)

        cols = {actual(c): v for c, v in cols.items()}
        missing = [c for c in cols if c not in fields]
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
    m, t = row.get("metal_pqp"), row.get("total_pqp")
    if isinstance(m, float) and isinstance(t, float) and m > t:
        problems.append(f"{who}: adjusted (metal) PQP is higher than total PQP - check")


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("--responses", required=True)
    ap.add_argument("--followups")
    ap.add_argument("--results-dir", default="results")
    ap.add_argument("--private-dir", default="private")
    a = ap.parse_args()
    problems = []
    os.makedirs(a.private_dir, exist_ok=True)

    main_rows = read_csv(a.responses, MAIN_COLS, "responses")
    main_rows.sort(key=lambda r: parse_time(r["timestamp"]))
    people = {}
    for r in main_rows:
        if not r["username"]:
            problems.append(f"{r['_line']}: no username - skipped")
            continue
        k = key(r["username"])
        if k in people:
            problems.append(f"{r['_line']}: '{r['username']}' submitted more than once - kept the latest")
        for fld in FOLLOW_FIELDS:
            r.setdefault(fld, "")
        clean(r, problems)
        people[k] = r

    if a.followups:
        fol = read_csv(a.followups, FOLLOW_COLS, "followups")
        fol.sort(key=lambda r: parse_time(r["timestamp"]))
        for f in fol:
            k = key(f["username"])
            if k not in people:
                problems.append(f"{f['_line']}: username '{f['username']}' is not in the main responses - check spelling")
                continue
            clean(f, problems)
            for field in FOLLOW_FIELDS:
                if f.get(field) in ("", None):
                    continue
                if field == "comments" and people[k].get("comments"):
                    people[k]["comments"] += " | " + f["comments"]
                else:
                    people[k][field] = f[field]

    rows = list(people.values())
    for r in rows:
        if not r["outcome"]:
            r["outcome"] = "Not notified yet"
    for r in rows:  # revenue per mile = adjusted (metal) PQP / BIS miles, as in the master sheet
        m, b = r.get("metal_pqp"), r.get("bis_miles")
        r["cpm"] = round(m / b, 4) if isinstance(m, float) and isinstance(b, float) and b > 0 else ""
    airports = Counter(r["home_airport"] for r in rows if r["home_airport"])

    with open(os.path.join(a.private_dir, "master.csv"), "w", newline="", encoding="utf-8") as fh:
        w = csv.DictWriter(fh, MASTER_FIELDS, extrasaction="ignore"); w.writeheader(); w.writerows(rows)

    def sheet_num(v):
        return "" if v == "" else (int(v) if float(v).is_integer() else v)

    with open(os.path.join(a.private_dir, "sheet_rows.csv"), "w", newline="", encoding="utf-8") as fh:
        w = csv.writer(fh); w.writerow(SHEET_HEADER)
        for r in rows:
            w.writerow([r["username"], r["mm_status"], r["home_airport"], r["prior_status"],
                        sheet_num(r["pqf"]), sheet_num(r["total_pqp"]), sheet_num(r["metal_pqp"]),
                        sheet_num(r["bis_miles"]), r["cpm"], sheet_num(r["pluspoints"]), r["corporate"],
                        SHEET_OUTCOME.get(r["outcome"], r["outcome"]), SHEET_MONTH.get(r["found_month"], ""),
                        sheet_num(r["found_day"]), r["comments"]])

    def rnd(v, step):
        return "" if v == "" else int(round(v / step) * step)

    os.makedirs(a.results_dir, exist_ok=True)
    with open(os.path.join(a.results_dir, "data.csv"), "w", newline="", encoding="utf-8") as fh:
        w = csv.DictWriter(fh, PUBLIC_FIELDS); w.writeheader()
        for r in rows:
            apt = r["home_airport"]
            m, b = r["metal_pqp"], r["bis_miles"]
            w.writerow({
                "prior_status": PUBLIC_PRIOR.get(r["prior_status"], ""),
                "outcome": PUBLIC_OUTCOME.get(r["outcome"], ""),
                "metal_pqp": rnd(m, 500), "total_pqp": rnd(r["total_pqp"], 500),
                "pqf": "" if r["pqf"] == "" else int(r["pqf"]),
                "cpm": round(r["cpm"], 2) if r["cpm"] != "" else "",
                "bis_miles": rnd(b, 1000),
                "home_airport": apt if airports[apt] >= MIN_AIRPORT else ("Other" if apt else ""),
                "found_month": PUBLIC_MONTH.get(r["found_month"], ""),
                "corporate": r["corporate"], "challenge": r["challenge"],
            })
    with open(os.path.join(a.results_dir, "meta.json"), "w", encoding="utf-8") as fh:
        json.dump({"updated": datetime.now().strftime("%B %-d, %Y"), "responses": len(rows)}, fh)

    with open(os.path.join(a.private_dir, "exceptions.txt"), "w", encoding="utf-8") as fh:
        fh.write("\n".join(problems) + ("\n" if problems else ""))
    pending = sum(1 for r in rows if r["outcome"] in ("", "Not notified yet"))
    print(f"{len(rows)} people, {pending} without a final outcome, {len(problems)} items to check.")
    print(f"Public:  {a.results_dir}/data.csv, {a.results_dir}/meta.json")
    print(f"Private: {a.private_dir}/master.csv, {a.private_dir}/sheet_rows.csv, {a.private_dir}/exceptions.txt")


if __name__ == "__main__":
    main()

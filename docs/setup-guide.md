## Links

**Share these** (short links on your own site, so you can repoint them later without reposting)
- Submit 2026 data, post this now: https://limey1k.github.io/GS-Qualifications/submit/
- Update your 2027 status, post this in January 2027: https://limey1k.github.io/GS-Qualifications/update/
- Full responses sheet, read-only: https://limey1k.github.io/GS-Qualifications/data/
- Results page: https://limey1k.github.io/GS-Qualifications/results/
- BIS miles calculator: https://limey1k.github.io/GS-Qualifications/

The short links forward to these Google URLs:
- Main form: https://docs.google.com/forms/d/e/1FAIpQLSfudPysKUQKbdTNIsBsVhPTMn4O01-wevZJ-RvsrkCkVsFvxQ/viewform
- Update form: https://docs.google.com/forms/d/e/1FAIpQLSeR6wegIxGz3Ae0k3HSUlR_cOpi1K4gpHF7P2AfodNkNE7UsA/viewform
- Public data sheet: https://docs.google.com/spreadsheets/d/13lnX8Ab_YrIqqF6dxATk9tUfv65OJzbQX66mFTdfkws/edit

To repoint a short link, edit the URL in `submit/index.html`, `update/index.html` or `data/index.html` (it appears in the canonical tag, both links and the script).

**Keep these to yourself**
- Main responses sheet: https://docs.google.com/spreadsheets/d/1HU7shN-4ZMmhMKRAeQWXZcYigk8xFI5AGQr62mtFsjA/edit
- Update responses sheet: https://docs.google.com/spreadsheets/d/1m3PPGgbccfhhfMhvVeltq8-60ScZDYbXZ0k40WIkfQE/edit
- Master sheet "2026 GS Qualification for Claude": https://docs.google.com/spreadsheets/d/1p2kHddOuAi_lSPqj8puDJXA-biaovJn8lCVlQfyUkII/edit
- Apps Script "GS 2027 tracker scripts": https://script.google.com/home/projects/1F1ktHGiRpIwwni6EFjjePQTtYc5gb5A_t_jYK6XVGILO161yrDcxVUtq/edit
- Edit the main form: https://docs.google.com/forms/d/18UxMo161fiKQntcesP2KWsiJs92jtsf3pGkAKk2IyLY/edit
- Edit the update form: https://docs.google.com/forms/d/1GQUqY4OfYlyfwvfbweK55DjKiZouix_QTVEnw_eW1H8/edit
- Repository: https://github.com/limey1k/GS-Qualifications

# GS 2027 tracker: Google Forms (built and live; matches your master sheet columns)

Two forms and one private response sheet. Nobody but you ever opens the response sheet.

## Settings for both forms
- Responses tab: link to a new Google Sheet. Do not share that sheet with anyone.
- Settings > Responses: leave "Collect email addresses" off, "Limit to 1 response" off (it forces a Google sign-in), "Allow response editing" off.
- Keep the question titles EXACTLY as written below. The snapshot script matches on these titles, and also accepts the earlier wordings of the name question.

## Form 1: "2027 GS Qualifications (2026 earning year)"

Each question maps to a column in your master sheet ("2026 GS Qualification for Claude"), so the answers line up with the columns you already use.

| # | Question title (exact) | Sheet column it fills | Type | Required | Validation / options |
|---|---|---|---|---|---|
| 1 | FlyerTalk username or name of your choosing that you can remember for a follow-up after 2027 notifications | Name | Short answer | Yes | none. Description: "Never published. Used only to match your update later. Write it down - you will need the same one for the follow-up form." |
| 2 | Current MillionMiler status | Current MM Status | Dropdown | No | <1MM, 1MM, 2MM, 3MM, 4MM |
| 3 | Home airport | Home Airport | Short answer | No | Text > Regular expression > Matches > `^[A-Za-z]{3}$`, message "Use the 3-letter code, e.g. SFO" |
| 4 | Status you held in 2026 | 2026 STATUS | Dropdown | Yes | No Status, Silver, Gold, Platinum, 1K, GS, LT GS |
| 5 | 2026 PQF, UA metal only | 2026 PQF | Short answer | No | Number, between 0 and 400 |
| 6 | 2026 PQP, total | 2026 PQP Total | Short answer | No | Number, between 0 and 500000 |
| 7 | 2026 Adjusted PQP, United metal only | Adjusted PQP - UA Metal Only | Short answer | No | Number, between 0 and 500000. Description: "Subtract Partner, Award, Starter and credit card PQP." |
| 8 | 2026 United BIS miles | United BIS | Short answer | No | Number, between 0 and 500000. Description: "Calculate it at https://limey1k.github.io/GS-Qualifications/" |
| 10 | 2026 corporate contract? | 2026 Corp Contract? | Dropdown | No | Yes, No |
| 11 | Comments | Comments? | Paragraph | No | none. Description: "Never published." |

Pass Plus is not asked. Almost nobody answered Yes last cycle, so those two columns were dropped.

United CPM is not asked. The sheet works it out, with the same formula your other CPM columns use: `=iferror(<Adjusted PQP>/<United BIS>,"")`. Correct a PQP or BIS figure later and the CPM follows. The "3 Year Total Adj Spend" column stays your own calculation.

Intro text:
"Anonymous data for fliers hoping for Global Services in 2027. This form collects your 2026 activity only. The name you enter is used only to match your update later and is never published. Results are published as combined numbers only, and comments are never published. A separate short form in January 2027 will ask whether you were invited."

## Form 2: "2027 GS Outcome Update" (share it in January 2027)

| # | Question title (exact) | Type | Required | Options |
|---|---|---|---|---|
| 1 | FlyerTalk username or name of your choosing that you can remember for a follow-up after 2027 notifications | Short answer | Yes | none (must match Form 1) |
| 2 | Status you received for 2027 | Dropdown | Yes | GS, LT GS, 1K, Platinum, Gold, Silver, No Status, Not notified yet |
| 3 | Month you found out | Dropdown | No | December 2026, January 2027, Other |
| 4 | Day of the month you found out | Short answer | No | Number, between 1 and 31 |
| 5 | Did you reach GS for 2027 via a challenge? | Dropdown | No | Yes, No |
| 6 | Comments | Paragraph | No | none |

Intro: "Update your 2027 status. Use the same name you used on the 2026 data form."

## Updating your master sheet (Apps Script)

The Apps Script project **"GS 2027 tracker scripts"** (in your Google account, under script.google.com) reads both response sheets and writes into "2026 GS Qualification for Claude".

1. Open the project and run **`pushToMaster`**.
2. It starts in report-only mode (`DRY_RUN = true` on line 6). Open View > Execution log to see what it would do: how many rows it would update, which people it would add, any conflicts, and anything to check by hand.
3. When the report looks right, change line 6 to `var DRY_RUN = false;`, save, and run `pushToMaster` again. Set it back to `true` afterwards if you want the safety net.

What it does:
- Matches each response to column A by name, ignoring capitals and extra spaces.
- Existing person: fills the new 2026 block (columns AQ to BA) and leaves their history alone.
- New person: uses the next row that has a blank name, and only adds rows at the bottom when those run out.
- Writes the new block into columns AQ to BA (11 columns).
- Fills Current MM Status, Home Airport and 2026 STATUS only when the cell is empty or says TBD!. If the sheet and the form disagree, it leaves the sheet as it is and reports the disagreement.
- Puts a live formula in United CPM (AU), matching your other CPM columns, so it updates if you edit the figures.
- Writes "TBD!" in 2027 STATUS for anyone who hasn't submitted the January update.
- Puts "Challenge: Yes" and both forms' comments into the Comments column.

`selfTest` runs the whole thing against throwaway copies of your sheets and then deletes them. Use it if you ever change the script.

## Refreshing the public results page
1. In each response sheet: File > Download > Comma-separated values. Save as `private/responses.csv` and `private/followups.csv` in the repo folder (the `private/` folder is ignored by git, so names never get published).
2. Run: `python3 tools/build_snapshot.py --responses private/responses.csv --followups private/followups.csv`
3. Open `private/exceptions.txt`. It lists misspelled names in the update form, duplicate submissions, and out-of-range values.
4. Commit `results/data.csv` and `results/meta.json` (never anything in `private/`). The page at /results/ updates after GitHub Pages rebuilds.

`private/sheet_rows.csv` holds the same rows in your master sheet's column order, if you ever want to paste them by hand instead of using the Apps Script.

## What gets published
Removed: the name, timestamp, day of the month, comments and MillionMiler status. Rounded: PQP to the nearest 500, BIS miles to the nearest 1,000, revenue per mile to 2 decimals. Airports with fewer than 5 people become "Other". Every chart hides groups with fewer than 5 people. LT GS (lifetime) members are left out of the percentages because their status doesn't depend on the year.
`private/master.csv` is your full merged copy with usernames and comments. Keep it local.

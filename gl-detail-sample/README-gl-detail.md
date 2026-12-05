# GL detail drill-down: data prep (Dec 4, 2026, HST)

Source: `Account Transaction Detail Report.xlsx` (Northstar "GL Account Transaction Details", 12/01/2025–11/30/2026, pulled 12/04/2026).

## Files
- `parse_gl.py` streams the sheet XML (dimension is declared A1) -> `gl_flat.csv` (235,400 transactions, 16 columns) + `gl_accounts_opening.csv` (1,014 account blocks with opening/closing/transaction totals). No pyarrow on the box, so CSV instead of parquet.
- `recon2.py` -> `reconciliation_by_line.csv` (one row per planner GL line: planner vs Northstar, sign, accounts, tie flags).
- `payload.py` -> `payload_plain.json` (the unencrypted drill-down payload, KEEP ON BOX ONLY), `payload_rows_flat.csv`.
- `sample/` = the local working copy of the sample (build + tests). `x/` (unzipped xlsx XML) can be deleted.

## Parse check
235,400 transaction rows. Every one of the 1,014 account blocks: sum of parsed rows = the report's own "Transaction Total" (0 mismatches).

## Reconciliation vs planner rolling 12 months
Planner R12 = Nov 2025–Oct 2026. Detail = Dec 2025–Nov 2026. So the tie is on the 11 shared months (Dec 25–Oct 26); Nov 2025 is not in the detail, Nov 2026 is not in the planner.
- Date basis: Trans Date (not Posted Date). Trans Date ties 345 of 371 lines before mapping fixes, Posted Date only 107.
- Result: **371 of 371 planner GL lines tie** on the Dec 25–Oct 26 total (within $1). 287 of them have activity; 84 are $0 on both sides. 364 also tie month by month.
- What it took to tie (all verified against the numbers, not assumed):
  1. Roll-up lines: planner 10-4100 Bar Sales = Northstar 10-4100+4102+4104+4106+4108; 10-4250 Private Parties = 4252..4258; 10-4270 Special Events = 4272..4278; 10-5200 In-House Usage = 5200+5202+5204+5206+5208 (the $1,130.64 gap was exactly the four cost sub-accounts).
  2. Sign: 15 lines are income-signed in the planner and opposite in the GL (depreciation 9049s, 20-9035/40-9035 surcharge, 30-9000 initiation, 30-9010 fines, 30-9040, 30-9050). The payload applies the planner sign so amounts match the planner.
  3. 7 lines (30-6810, 30-7502, 45-8950, 60-8950, 65-5700, 65-5750, 65-5860) tie on total but not month by month, because the planner holds Jan–Sep 2026 as one lump (`xu`, no monthly split). The detail supplies the monthly split. 
- Not in the planner, so not in the payload: 113,512 balance-sheet (00-) rows (cash, AR, etc.), and a few $0 or tiny accounts (10-4950, 20-6050, 70-6900) plus 65-6860 Outside Services ($1,400) and 65-1650 Furniture/Equipment ($7,015.70), which have no planner line.

## Payload design
- Only accounts mapped to planner lines: 300 accounts -> 290 planner lines with activity, 121,872 raw rows.
- Member-keyed Sales (115,7xx) and Receipts (703) are rolled up to **one row per account per day per type** (6,620 rows from 116,435 raw). No member names, numbers, or check numbers.
- Everything else stays per-transaction (5,437 rows): Purchases (vendor + invoice, batch), Manual/Accrual/Adjustment/Recurring/Reversing. Vendor name kept only on Purchases. 4 free-text comments (non-Purchases) that contained a person name ("Last, First" or "C. Surname") are redacted; Purchases comments are vendor + invoice and are left as posted. Staff first names in a couple of payroll-reclass notes ("Reclass Jason Payroll") are left as posted.
- Total 12,057 rows. Largest line: 10-4100, 1,235 rows. Nothing needs paging.
- Size: 510 KB JSON -> **106 KB gzip** -> 141 KB base64. Embedded in the page before the existing staticrypt step, so it sits behind the same passcode. Measured encrypted page: +318 KB (1.78 MB -> 2.10 MB hex; GitHub Pages serves it gzip-compressed, so roughly +150 KB over the wire).
- Opens lazily on the first Details click (DecompressionStream), so nothing is parsed until it is used.

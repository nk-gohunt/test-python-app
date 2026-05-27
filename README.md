# Casino Transaction Audit

Python script that validates online casino gaming transaction logs and produces a per-player, per-day audit summary for review.

## Requirements

- Python 3.8+
- No third-party packages (stdlib only)

## Quick start

```powershell
python audit.py
```

The script reads `transactions.json` from the same directory and writes:

| File | Description |
|------|-------------|
| `audit_summary.csv` | Aggregated audit report |
| `invalid_records.log` | Rejected records with reasons |

Close `audit_summary.csv` in Excel or another editor before re-running, or you may get `PermissionError: [Errno 13] Permission denied`.

## Input format

`transactions.json` must be a JSON array of transaction objects:

```json
{
  "TRANSACTION_ID": "TXN001",
  "PLAYER_ID": 2101,
  "GAME": "SLOTS",
  "BET_AMOUNT": "100",
  "WIN_AMOUNT": "0",
  "TIMESTAMP": "2026-02-25T10:12:30Z"
}
```

| Field | Required | Notes |
|-------|----------|-------|
| `TRANSACTION_ID` | No | Used in invalid-record logs |
| `PLAYER_ID` | Yes | Grouping key for the summary |
| `GAME` | No | Informational only |
| `BET_AMOUNT` | Yes | String or number; must be numeric and > 0 |
| `WIN_AMOUNT` | Yes | String or number; must be numeric |
| `TIMESTAMP` | Yes | ISO 8601 datetime (e.g. `2026-02-25T10:12:30Z`) |

## Validation rules

Invalid records are discarded and logged to `invalid_records.log` (and echoed as warnings on the console):

1. **BET_AMOUNT** must be numeric and greater than 0.
2. **WIN_AMOUNT** must be numeric (zero is allowed).
3. **TIMESTAMP** must be a valid ISO datetime string.

## Output

### `audit_summary.csv`

One row per `(date, player_id)`:

| Column | Description |
|--------|-------------|
| `date` | Calendar date from the transaction timestamp (UTC) |
| `player_id` | Player identifier |
| `total_bets` | Count of valid transactions that day |
| `total_bet_amount` | Sum of bet amounts |
| `total_win_amount` | Sum of win amounts |
| `net_result` | `total_win_amount - total_bet_amount` |

Example:

```csv
date,player_id,total_bets,total_bet_amount,total_win_amount,net_result
2026-02-25,2101,2,150.0,200.0,50.0
```

### `invalid_records.log`

Timestamped warnings for each rejected transaction, including transaction ID and reason.

## Configuration

Edit the constants at the top of `audit.py`:

```python
INPUT_FILE  = "transactions.json"
OUTPUT_CSV  = "audit_summary.csv"
INVALID_LOG = "invalid_records.log"
```

## Project layout

```
python/
├── audit.py              # Main script
├── transactions.json     # Sample input
├── audit_summary.csv     # Generated summary (after run)
├── invalid_records.log   # Generated rejection log (after run)
└── README.md
```

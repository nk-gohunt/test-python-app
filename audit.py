"""
Casino Transaction Audit Script
Validates gaming transaction logs and produces a per-player per-day summary CSV.
"""

import json
import csv
import logging
from datetime import datetime, timezone
from collections import defaultdict
from pathlib import Path

# ── Configuration ──────────────────────────────────────────────────────────────
INPUT_FILE  = "transactions.json"
OUTPUT_CSV  = "audit_summary.csv"
INVALID_LOG = "invalid_records.log"

# ── Logging setup ──────────────────────────────────────────────────────────────
logging.basicConfig(
    filename=INVALID_LOG,
    filemode="w",
    level=logging.WARNING,
    format="%(asctime)s  %(levelname)s  %(message)s",
    datefmt="%Y-%m-%dT%H:%M:%S",
)
logger = logging.getLogger(__name__)

# Also echo validation warnings to the console
console = logging.StreamHandler()
console.setLevel(logging.WARNING)
console.setFormatter(logging.Formatter("%(levelname)s  %(message)s"))
logger.addHandler(console)


# ── Helpers ────────────────────────────────────────────────────────────────────

def to_number(value, field_name: str, txn_id: str):
    """Convert *value* to float; return None and log on failure."""
    try:
        return float(value)
    except (TypeError, ValueError):
        logger.warning(
            "TXN %s  –  '%s' is not numeric (got: %r)", txn_id, field_name, value
        )
        return None


def parse_timestamp(value: str, txn_id: str):
    """Parse an ISO-8601 datetime string; return None and log on failure."""
    if not isinstance(value, str):
        logger.warning("TXN %s  –  TIMESTAMP is missing or not a string", txn_id)
        return None
    # Remove trailing 'Z' so fromisoformat works on Python < 3.11 too
    normalised = value.rstrip("Z")
    try:
        return datetime.fromisoformat(normalised).replace(tzinfo=timezone.utc)
    except ValueError:
        logger.warning(
            "TXN %s  –  TIMESTAMP is not a valid ISO datetime (got: %r)", txn_id, value
        )
        return None


# ── Step 1 – Load ──────────────────────────────────────────────────────────────

def load_transactions(path: str) -> list:
    with open(path, encoding="utf-8") as fh:
        data = json.load(fh)
    if not isinstance(data, list):
        raise ValueError(f"Expected a JSON array at the top level of {path!r}")
    print(f"Loaded {len(data)} raw records from '{path}'")
    return data


# ── Step 2 & 3 – Validate and filter ──────────────────────────────────────────

def validate(records: list) -> list:
    valid = []
    invalid_count = 0

    for rec in records:
        txn_id = rec.get("TRANSACTION_ID", "<unknown>")
        failed = False

        # --- bet_amount -------------------------------------------------------
        bet = to_number(rec.get("BET_AMOUNT"), "BET_AMOUNT", txn_id)
        if bet is None:
            failed = True
        elif bet <= 0:
            logger.warning(
                "TXN %s  –  BET_AMOUNT must be > 0 (got: %s)", txn_id, bet
            )
            failed = True

        # --- win_amount -------------------------------------------------------
        win = to_number(rec.get("WIN_AMOUNT"), "WIN_AMOUNT", txn_id)
        if win is None:
            failed = True

        # --- timestamp --------------------------------------------------------
        ts = parse_timestamp(rec.get("TIMESTAMP"), txn_id)
        if ts is None:
            failed = True

        if failed:
            invalid_count += 1
            continue

        valid.append({
            "transaction_id": txn_id,
            "player_id":      rec["PLAYER_ID"],
            "game":           rec.get("GAME", ""),
            "bet_amount":     bet,
            "win_amount":     win,
            "timestamp":      ts,
            "date":           ts.date(),
        })

    print(f"Valid records  : {len(valid)}")
    print(f"Invalid records: {invalid_count}  (see '{INVALID_LOG}')")
    return valid


# ── Step 4 – Summarise ─────────────────────────────────────────────────────────

def summarise(valid_records: list) -> list:
    """Aggregate per (date, player_id)."""
    agg: dict = defaultdict(lambda: {"total_bets": 0, "total_bet_amount": 0.0, "total_win_amount": 0.0})

    for rec in valid_records:
        key = (rec["date"], rec["player_id"])
        agg[key]["total_bets"]       += 1
        agg[key]["total_bet_amount"] += rec["bet_amount"]
        agg[key]["total_win_amount"] += rec["win_amount"]

    rows = []
    for (date, player_id), totals in sorted(agg.items()):
        rows.append({
            "date":             str(date),
            "player_id":        player_id,
            "total_bets":       totals["total_bets"],
            "total_bet_amount": round(totals["total_bet_amount"], 2),
            "total_win_amount": round(totals["total_win_amount"], 2),
            "net_result":       round(totals["total_win_amount"] - totals["total_bet_amount"], 2),
        })
    return rows


# ── Step 5 – Write CSV ─────────────────────────────────────────────────────────

FIELDNAMES = ["date", "player_id", "total_bets", "total_bet_amount", "total_win_amount", "net_result"]

def write_csv(rows: list, path: str) -> None:
    with open(path, "w", newline="", encoding="utf-8") as fh:
        writer = csv.DictWriter(fh, fieldnames=FIELDNAMES)
        writer.writeheader()
        writer.writerows(rows)
    print(f"\nAudit summary written to '{path}'")


# ── Main ───────────────────────────────────────────────────────────────────────

def main() -> None:
    base = Path(__file__).parent

    raw     = load_transactions(base / INPUT_FILE)
    valid   = validate(raw)
    summary = summarise(valid)
    write_csv(summary, base / OUTPUT_CSV)

    # Pretty-print the summary to the console
    print()
    header = f"{'date':<12} {'player_id':>10} {'total_bets':>11} {'total_bet_amount':>17} {'total_win_amount':>17} {'net_result':>11}"
    print(header)
    print("-" * len(header))
    for row in summary:
        print(
            f"{row['date']:<12} {row['player_id']:>10} {row['total_bets']:>11} "
            f"{row['total_bet_amount']:>17.2f} {row['total_win_amount']:>17.2f} "
            f"{row['net_result']:>11.2f}"
        )


if __name__ == "__main__":
    main()

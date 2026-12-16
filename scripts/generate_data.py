"""CLI script to regenerate the SYNTHETIC Paytm Merchant Mix dataset."""

from __future__ import annotations

import argparse
import sys
from pathlib import Path

ROOT = Path(__file__).resolve().parent.parent
if str(ROOT) not in sys.path:
    sys.path.insert(0, str(ROOT))

from backend.data.database import DatabaseManager
from backend.data.generator import seed_database


def main() -> None:
    parser = argparse.ArgumentParser(
        description="Regenerate the SYNTHETIC transaction dataset for Paytm Merchant Mix Experiment Engine."
    )
    parser.add_argument("--seed", type=int, default=20261215, help="Deterministic random seed")
    parser.add_argument("--force", action="store_true", help="Overwrite existing database contents")
    args = parser.parse_args()

    db = DatabaseManager()
    inserted = seed_database(db, seed=args.seed, force=args.force or True)
    print(f"Generated {inserted} SYNTHETIC checkout attempts in {db.db_path}")


if __name__ == "__main__":
    main()

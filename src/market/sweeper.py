"""Command-line interface (CLI) for Phase 3 Astrological Parameter Sweeper."""

import argparse
import sys
from pathlib import Path
import duckdb

from scripts.run_stage_d_discovery import run_stage_d_discovery
from src.market.reporter import generate_markdown_scorecard

DB_PATH = Path("data/market/market.duckdb")


def main():
    parser = argparse.ArgumentParser(description="Phase 3 Astrological Hypothesis Parameter Sweeper")
    parser.add_argument(
        "--family",
        type=str,
        default="fast_factors",
        choices=["fast_factors"],
        help="Pre-registered factor family to evaluate",
    )
    parser.add_argument(
        "--split",
        type=str,
        default="discovery",
        choices=["discovery", "holdout_final"],
        help="Dataset split to evaluate ('discovery' or 'holdout_final')",
    )
    parser.add_argument(
        "--report",
        action="store_true",
        default=True,
        help="Generate markdown scorecard report",
    )

    args = parser.parse_args()

    print(f"=== LAUNCHING PHASE 3 SWEEPER: {args.family.upper()} ({args.split.upper()} SPLIT) ===")
    
    if args.split == "holdout_final":
        print("WARNING: Evaluating on locked hold-out dataset. Ensure pre-registration is committed.")

    # Run discovery evaluation
    all_res, surviving = run_stage_d_discovery()

    if args.report:
        conn = duckdb.connect("data/market/market.duckdb")
        report_path = generate_markdown_scorecard(conn, run_label=f"{args.family}_{args.split}")
        conn.close()
        print(f"\n[OK] Markdown Scorecard generated at: {report_path}")

    return 0 if not surviving else 1


if __name__ == "__main__":
    sys.exit(main())

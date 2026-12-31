"""``python -m transit_analytics [fetch|build|all]``"""

from __future__ import annotations

import argparse
from pathlib import Path

from . import build, fetch


def main() -> None:
    parser = argparse.ArgumentParser(prog="transit_analytics", description=__doc__)
    parser.add_argument("step", choices=("fetch", "build", "all"))
    parser.add_argument("--raw", type=Path, default=Path("data/raw"))
    parser.add_argument("--out", type=Path, default=Path("web/data/site.json"))
    args = parser.parse_args()
    if args.step in ("fetch", "all"):
        fetch.fetch_all(args.raw)
    if args.step in ("build", "all"):
        meta = build.write(args.raw, args.out)["meta"]
        print(f"Wrote {args.out} from {meta['rows']:,} rows, "
              f"through {meta['year']}-{meta['through_month']:02d}")


if __name__ == "__main__":
    main()

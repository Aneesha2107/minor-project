"""Standalone job-refresh entry point: ``python -m app.tasks.refresh``."""
from __future__ import annotations

import logging

from app.db.bootstrap import create_tables

logging.basicConfig(level=logging.INFO, format="%(asctime)s %(levelname)s %(name)s %(message)s")


def main() -> None:
    create_tables()
    from app.tasks.scheduler import refresh_all_sources

    results = refresh_all_sources()
    for r in results:
        print(f"[{r['source']}] {r['status']} - {r['imported']} imported")


if __name__ == "__main__":
    main()

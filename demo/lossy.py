"""A deliberately lossy importer, used to show what coverage does not catch.

This is not part of the tool. It exists so `demo/run_demo.py` can show a module
with 100% line and branch coverage that still loses a row.
"""

from __future__ import annotations


def import_rows(rows):
    kept = []
    for row in rows:
        if not row.get("description"):
            continue
        kept.append(row)
    return kept

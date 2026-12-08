"""CLI: build an art-magazine .pptx from a JSON spec.

    python make_deck.py --spec deck.json --out deck.pptx
    python make_deck.py --spec deck.json --print-plan
"""

from __future__ import annotations

import argparse
import json
import os
import sys

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))

from artdeck.build import build, normalize_spec, plan  # noqa: E402


def main() -> int:
    parser = argparse.ArgumentParser(description="Build an art-magazine PowerPoint deck.")
    parser.add_argument("--spec", required=True, help="path to a UTF-8 JSON spec")
    parser.add_argument("--out", required=True, help="destination .pptx path")
    parser.add_argument("--print-plan", action="store_true", help="print the resolved page list")
    args = parser.parse_args()

    if args.print_plan:
        with open(args.spec, "r", encoding="utf-8") as fh:
            raw = json.load(fh)
        spec = normalize_spec(raw, os.path.dirname(os.path.abspath(args.spec)))
        print(json.dumps([p["kind"] for p in plan(spec)], ensure_ascii=False))
        return 0

    try:
        result = build(args.spec, args.out)
    except Exception as exc:  # noqa: BLE001
        print(json.dumps({"ok": False, "error": str(exc)}, ensure_ascii=False))
        return 1
    print(json.dumps({"ok": True, **result}, ensure_ascii=False))
    return 0


if __name__ == "__main__":
    raise SystemExit(main())

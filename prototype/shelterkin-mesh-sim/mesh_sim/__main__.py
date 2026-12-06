"""Command-line entry: python -m mesh_sim"""

from __future__ import annotations

import argparse
import sys

from mesh_sim.demo import run_demo


def main(argv: list[str] | None = None) -> int:
    parser = argparse.ArgumentParser(
        prog="python -m mesh_sim",
        description=(
            "Run the Shelterkin mesh demo. "
            "Software only: no LoRa hardware is used."
        ),
    )
    parser.parse_args(argv)
    report = run_demo()
    sys.stdout.write(report.text)
    if not report.text.endswith("\n"):
        sys.stdout.write("\n")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())

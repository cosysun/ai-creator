#!/usr/bin/env python3
"""v0.20 production engine CLI. Offline smoke by default; cloud TTS needs explicit flags."""

from production.cli import main

if __name__ == "__main__":
    raise SystemExit(main())

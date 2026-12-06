#!/bin/sh
cd "$(dirname "$0")"
python3 -m venv .venv && . .venv/bin/activate
python -m pip install -r requirements.txt
python -m scripts.verify_dataset && python -m pytest -q

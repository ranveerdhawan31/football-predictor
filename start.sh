#!/bin/bash
# Starts everything on your own computer. Run it with: bash start.sh      Stop it with Ctrl + C.
cd "$(dirname "$0")" || exit 1
[ -d .venv ] || python3 -m venv .venv || exit 1
source .venv/bin/activate
pip install -q --disable-pip-version-check -r requirements.txt || exit 1
git pull --quiet --ff-only || echo "Couldn't get the newest data from GitHub, so using what is already here."
python run.py build && python run.py serve

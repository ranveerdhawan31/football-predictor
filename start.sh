#!/bin/bash
# Starts everything on your own computer. Run it with: bash start.sh      Stop it with Ctrl + C.
cd "$(dirname "$0")" || exit 1
python3 -m pip install -q --disable-pip-version-check -r requirements.txt || exit 1
git pull --quiet --ff-only || echo "Couldn't get the newest data from GitHub, so using what is already here."
python3 run.py build || exit 1
(sleep 4; open http://127.0.0.1:8000) &
python3 run.py serve

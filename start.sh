#!/bin/bash
# Starts everything. Run it with:  bash start.sh      Stop it with Ctrl + C.
cd "$(dirname "$0")" || exit 1
python3 -m pip install -q --disable-pip-version-check -r requirements.txt || exit 1
python3 build_db.py && python3 train.py && python3 score.py || exit 1
(sleep 3; open http://127.0.0.1:8000) &
python3 -m uvicorn api:app

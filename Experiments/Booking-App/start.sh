#!/usr/bin/env bash
set -e
cd "$(dirname "$0")"
source /Users/paragjain/dev-works/myenv/bin/activate
pip install -r requirements.txt -q
uvicorn backend.main:app --host 127.0.0.1 --port 8000 --reload

#!/bin/sh
# Run only with an already authorized Sprites 2 machine and confirmed no-card credit.
set -eu
: "${FLY_ORG:?Select your personal organization}"
: "${SPRITE:?Select an existing private Sprite}"
test "${CONFIRM_FREE_CREDIT:-}" = yes || { echo 'Verify unused no-card credit first.'; exit 1; }
cd "$(dirname "$0")/.."
dest="rewind-$(date +%s)"
# Ship an allowlist. Keep the stable job journal in the Sprite user's home.
tar -cf - agent.py app.py connector.py live_check.py restart_check.py rewind.py samples.py verify.py static/app.css static/app.js static/drive.svg static/index.html fixtures/memories/0.zip fixtures/memories/1.zip fixtures/memories/reference.json fixtures/documents fixtures/loss fixtures/clean fixtures/unsupported scripts/install.sh requirements.txt |
 fly sprites exec -o "$FLY_ORG" -s "$SPRITE" --stdin -- sh -ec "mkdir '$dest' && cd '$dest' && tar -xf - && sh scripts/install.sh && .venv/bin/python connector.py"
fly sprites exec -o "$FLY_ORG" -s "$SPRITE" -- sh -ec "cd '$dest' && exec .venv/bin/python app.py"

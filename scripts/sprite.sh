#!/bin/sh
# Run only with an already authorized Sprites 2 machine and confirmed no-card credit.
set -eu
: "${FLY_ORG:?Select your personal organization}"
: "${SPRITE:?Select an existing private Sprite}"
test "${CONFIRM_FREE_CREDIT:-}" = yes || { echo 'Verify unused no-card credit first.'; exit 1; }
cd "$(dirname "$0")/.."
dest="rewind-$(date +%s)"
# Ship an allowlist. Keep the stable job journal in the Sprite user's home.
tar -cf - *.py static fixtures scripts requirements.txt requirements-dev.txt |
 fly sprites exec -o "$FLY_ORG" -s "$SPRITE" --stdin -- sh -ec "mkdir '$dest' && cd '$dest' && tar -xf - && sh scripts/install.sh && .venv/bin/python connector.py"
fly sprites exec -o "$FLY_ORG" -s "$SPRITE" -- sh -ec "cd '$dest' && exec .venv/bin/python app.py"

#!/bin/bash
# Run once on a fresh server to install vidcreate dependencies.
set -e

apt-get install -y python3-full python3-venv 2>/dev/null || true

python3 -m venv /opt/vidcreate/venv
/opt/vidcreate/venv/bin/pip install openai requests

echo ""
echo "Done. Run vidcreate with:"
echo "  /opt/vidcreate/venv/bin/python3 /opt/vidcreate/vidcreate.py ..."

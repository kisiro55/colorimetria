#!/bin/bash
# Double-click to start ColorTool. Keep this window open while using the app.
cd "$(dirname "$0")"
echo "Starting ColorTool..."
echo "Open your browser at:  http://localhost:8000"
echo "(Press Ctrl+C in this window to stop.)"
echo ""
python3 -m uvicorn server:app --host 0.0.0.0 --port 8000

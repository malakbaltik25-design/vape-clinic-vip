"""Run the production server with Waitress."""
import logging
import os
import sys

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))

from app import create_app

app = create_app()

if __name__ == "__main__":
    logging.basicConfig(level=logging.INFO, format="%(asctime)s %(levelname)s %(name)s: %(message)s")
    from waitress import serve

    # Bind: local-only 127.0.0.1 by default; Render needs HOST=0.0.0.0 + platform PORT.
    host = os.environ.get("HOST", "127.0.0.1")
    port = int(os.environ.get("PORT", 5000))
    app.logger.info(f"Starting on http://{host}:{port}")
    serve(app, host=host, port=port, threads=8)

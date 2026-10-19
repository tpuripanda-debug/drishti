"""AppSail entrypoint: reads the Catalyst listen port from env (documented contract)
and serves the FastAPI app with vendored uvicorn."""
import os
import sys

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))

import uvicorn  # noqa: E402

if __name__ == "__main__":
    port = int(os.getenv("X_ZOHO_CATALYST_LISTEN_PORT", 9000))
    uvicorn.run("app.main:app", host="0.0.0.0", port=port, workers=1)

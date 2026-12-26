"""Start project-pinned registry discovery; no project media is sent."""
import os
import subprocess
from pathlib import Path

if __name__ == "__main__":
    engine=Path(__file__).resolve().parents[1]/"motion"
    server=engine/"node_modules/remotion-ui-mcp/dist/index.js"
    if not server.is_file():
        raise SystemExit("Run npm --prefix motion ci first")
    env=dict(os.environ,REMOTION_UI_TELEMETRY="0",DO_NOT_TRACK="1")
    raise SystemExit(subprocess.call(["node",str(server)],cwd=engine,env=env))

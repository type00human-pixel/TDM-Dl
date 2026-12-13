"""Launch the actual packaged GUI and verify the WebEngine main screen."""

import json
import os
import subprocess
import sys
import tempfile
from pathlib import Path


def check(executable: str) -> None:
    with tempfile.TemporaryDirectory(prefix="tdm-gui-check-") as directory:
        report = Path(directory) / "startup.json"
        env = dict(os.environ, XDG_CONFIG_HOME=directory, TDM_SMOKE_REPORT=str(report), QT_QPA_PLATFORM="offscreen")
        env["QTWEBENGINE_CHROMIUM_FLAGS"] = "--disable-gpu"
        # Only build tools or the explicitly supplied test binary run here, without a shell.
        result = subprocess.run([executable, "--smoke-test"], env=env, capture_output=True, timeout=60)  # noqa: S603
        if result.returncode or not report.is_file():
            message = f"GUI startup failed ({result.returncode}): {result.stderr.decode(errors='replace')}"
            raise RuntimeError(message)
        data = json.loads(report.read_text())
        if not data.get("ui_ready") or data.get("qt") != "6.10.0":
            message = f"Unexpected GUI runtime: {data}"
            raise RuntimeError(message)
        print(f"Packaged GUI startup + WebEngine screen: PASS ({data})")


if __name__ == "__main__":
    check(sys.argv[1])

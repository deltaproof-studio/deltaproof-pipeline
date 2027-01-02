"""Windows scheduled entry point. No OAuth prompts, no content generation."""

import datetime
import os
import subprocess
import sys
from pathlib import Path

folder = Path(__file__).resolve().parent
log = folder / "worker.log"
if log.exists() and log.stat().st_size > 1_000_000:
    log.replace(folder / "previous.log")
with log.open("ab") as out:
    out.write(f"\n{datetime.datetime.now().isoformat()} daily cycle\n".encode())
    out.flush()
    env = dict(os.environ, PYTHONIOENCODING="utf-8")
    result = subprocess.run(
        [
            str(Path(sys.executable).with_name("python.exe")),
            str(folder / "youtube_scheduler.py"),
            "cycle",
        ],
        cwd=folder.parent,
        env=env,
        stdout=out,
        stderr=subprocess.DEVNULL,
        creationflags=subprocess.CREATE_NO_WINDOW,
        timeout=3600,
        check=False,
    )
    out.write(f"Exit code {result.returncode}\n".encode())
    out.flush()
    try:
        feedback = subprocess.run(
            [
                str(Path(sys.executable).with_name("python.exe")),
                str(folder / "cloud_feedback.py"),
                "pull",
            ],
            cwd=folder.parent,
            env=env,
            stdout=out,
            stderr=subprocess.DEVNULL,
            creationflags=subprocess.CREATE_NO_WINDOW,
            timeout=240,
            check=False,
        )
        out.write(f"Feedback exit code {feedback.returncode}\n".encode())
    except subprocess.TimeoutExpired:
        out.write(b"Feedback timed out\n")
# Testing-mode refresh tokens expire after seven days. No automatic OAuth.
for marker in (folder / "secrets").glob("*.consent"):
    issued = datetime.date.fromisoformat(marker.read_text().strip())
    if (datetime.date.today() - issued).days >= 6:
        import ctypes

        ctypes.windll.user32.MessageBoxW(
            None,
            "Google Testing consent is due. Open Reconnect DeltaProof on your desktop and select @DeltaProof for both prompts.",
            "DeltaProof weekly reminder",
            0x40,
        )
        break
sys.exit(result.returncode)

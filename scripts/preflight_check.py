import os
import platform
import shutil
import subprocess
import sys

from dotenv import load_dotenv


def check_cmd(name, version_flag="--version"):
    path = shutil.which(name)
    if not path:
        return False, "MISSING"
    try:
        out = subprocess.check_output([path, version_flag], stderr=subprocess.STDOUT, text=True).splitlines()[0]
        return True, out.strip()
    except Exception:
        return True, path


def main():
    load_dotenv()
    print("=== DeltaProof Preflight Check ===")
    print(f"OS: {platform.system()} {platform.release()} ({platform.machine()})")
    print(f"Python: {sys.version.split()[0]}")

    for cmd, flag in [("node", "-v"), ("npm", "-v"), ("ffmpeg", "-version"), ("ffprobe", "-version"), ("gh", "--version"), ("git", "--version")]:
        ok, info = check_cmd(cmd, flag)
        status = "OK" if ok else "MISSING"
        print(f"  [{status}] {cmd}: {info}")

    required_env = ["GEMINI_API_KEY", "R2_ACCOUNT_ID", "R2_ACCESS_KEY_ID", "R2_SECRET_ACCESS_KEY", "R2_BUCKET_NAME"]
    print("\nEnvironment Secrets (.env):")
    missing_env = []
    for key in required_env:
        present = bool(os.getenv(key))
        print(f"  [{'SET' if present else 'EMPTY'}] {key}")
        if not present:
            missing_env.append(key)

    if missing_env:
        print("\nAction needed: Populate missing keys in .env during Phase 2 setup.")
    else:
        print("\nAll required secrets are configured.")


if __name__ == "__main__":
    main()

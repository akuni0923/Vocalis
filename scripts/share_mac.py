"""Authenticated, temporary Mac deployment. The original 8000 service is untouched."""

import os
import re
import secrets
import shutil
import signal
import subprocess
import sys
import time
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
SHARE = ROOT / ".tools" / "share"
PORT = 8001


def stop_process(proc):
    if proc and proc.poll() is None:
        proc.terminate()
        try:
            proc.wait(10)
        except subprocess.TimeoutExpired:
            proc.kill()
            proc.wait()


def deploy():
    if sys.argv[1:] == ["--stop"]:
        if (SHARE / "active").exists():
            (SHARE / "stop").touch()
        return
    if sys.argv[1:] != ["--approved"]:
        raise SystemExit("Network administrator and owner approval required.")
    os.chdir(ROOT)
    os.umask(0o077)
    SHARE.mkdir(mode=0o700, parents=True, exist_ok=True)
    binary = shutil.which("cloudflared") or str(ROOT / ".tools/cloudflared")
    if not Path(binary).is_file():
        raise SystemExit("Missing cloudflared.")
    if not (ROOT / ".tools/studio/dist/index.html").is_file():
        raise SystemExit("Build the isolated studio frontend first.")
    active = SHARE / "active"
    active.touch(exist_ok=False)
    api = tunnel = None
    key = SHARE / "access-key.txt"
    address = SHARE / "address.txt"
    stop = SHARE / "stop"

    def shutdown(*_):
        stop.touch()

    signal.signal(signal.SIGTERM, shutdown)
    signal.signal(signal.SIGINT, shutdown)
    try:
        env = dict(
            os.environ,
            VOCALIS_DEVICE="cpu",
            VOCALIS_LLM="4b",
            VOCALIS_STUDIO="1",
            VOCALIS_TOKEN=secrets.token_urlsafe(32),
            VOCALIS_CHECK_PORT=str(PORT),
        )
        api = subprocess.Popen(
            [
                sys.executable,
                "-m",
                "uvicorn",
                "backend.main:app",
                "--host",
                "127.0.0.1",
                "--port",
                str(PORT),
                "--ws",
                "websockets",
                "--ws-max-size",
                "960000",
                "--ws-max-queue",
                "2",
                "--no-access-log",
                "--no-proxy-headers",
            ],
            env=env,
        )
        time.sleep(3)
        if api.poll() is not None or stop.exists():
            raise SystemExit("Share origin did not start.")
        subprocess.run([sys.executable, "scripts/check_auth.py"], env=env, check=True)
        if api.poll() is not None or stop.exists():
            raise SystemExit("Origin stopped.")
        with key.open("x") as f:
            f.write(env.pop("VOCALIS_TOKEN") + "\n")
        with (SHARE / "tunnel.log").open("w+") as log:
            tunnel = subprocess.Popen(
                [
                    binary,
                    "tunnel",
                    "--no-autoupdate",
                    "--url",
                    f"http://127.0.0.1:{PORT}",
                ],
                stdout=log,
                stderr=log,
                env={k: v for k, v in os.environ.items() if k != "VOCALIS_TOKEN"},
            )
            start = time.monotonic()
            while not stop.exists():
                if tunnel.poll() is not None or api.poll() is not None:
                    raise SystemExit(
                        "Origin or tunnel stopped. Inspect .tools/share/tunnel.log"
                    )
                if not address.exists():
                    status = (SHARE / "tunnel.log").read_text(errors="replace")
                    url = re.search(r"https://[a-z0-9-]+\.trycloudflare\.com", status)
                    if url and "Registered tunnel connection" in status:
                        address.write_text(url.group() + "\n")
                        print(
                            "Tunnel ready. See .tools/share/address.txt and access-key.txt.",
                            flush=True,
                        )
                    elif time.monotonic() - start > 90:
                        raise SystemExit("Tunnel startup timeout.")
                time.sleep(0.5)
    finally:
        stop_process(tunnel)
        stop_process(api)
        for path in (key, address, stop, active):
            path.unlink(missing_ok=True)


if __name__ == "__main__":
    deploy()

from pathlib import Path
import http.client
import socket
import subprocess
import sys
import tempfile
import time
import webbrowser

ROOT = Path(__file__).resolve().parent
PORT = 8765
URL = f"http://127.0.0.1:{PORT}/index.html"
LOG_DIR = Path(tempfile.gettempdir()) / "review-report-preview"
LOG_DIR.mkdir(parents=True, exist_ok=True)


def ready() -> bool:
    try:
        connection = http.client.HTTPConnection("127.0.0.1", PORT, timeout=2)
        connection.request("GET", "/index.html")
        response = connection.getresponse()
        content = response.read().decode("utf-8-sig", errors="replace")
        connection.close()
        return response.status == 200 and "ReView RePort" in content
    except OSError:
        return False


if not ready():
    with socket.socket() as probe:
        occupied = probe.connect_ex(("127.0.0.1", PORT)) == 0
    if occupied:
        raise SystemExit(f"Port {PORT} is in use by another service. Check the port before restarting.")
    with (LOG_DIR / "preview.log").open("ab") as log:
        subprocess.Popen(
            [
                sys.executable, "-u", "-m", "http.server", str(PORT),
                "--bind", "127.0.0.1", "--directory", str(ROOT),
            ],
            cwd=ROOT, stdin=subprocess.DEVNULL, stdout=log, stderr=log,
            creationflags=subprocess.DETACHED_PROCESS | subprocess.CREATE_NEW_PROCESS_GROUP,
            close_fds=True,
        )
    for _ in range(25):
        if ready():
            break
        time.sleep(0.2)
    else:
        raise SystemExit(f"Preview did not start. See {LOG_DIR / 'preview.log'}")

print(URL)
if "--no-browser" not in sys.argv:
    webbrowser.open(URL)

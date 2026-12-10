"""Run the local Echo server and verify its newline-delimited protocol."""

import argparse
import os
from pathlib import Path
import signal
import socket
import subprocess
import tempfile
import time


def connect(server):
    deadline = time.monotonic() + 5
    while time.monotonic() < deadline:
        if server.poll() is not None:
            raise RuntimeError("the server exited before accepting a connection")
        try:
            return socket.create_connection(("127.0.0.1", 8080), timeout=1)
        except OSError:
            time.sleep(0.05)
    raise TimeoutError("the server did not accept a connection on port 8080")


def wait_for_log(server, log, prefix):
    deadline = time.monotonic() + 5
    while time.monotonic() < deadline:
        for line in log.read_text(encoding="utf-8").splitlines():
            if line.startswith(prefix):
                return line[len(prefix):]
        if server.poll() is not None:
            raise RuntimeError(f"server exited before logging {prefix!r}")
        time.sleep(0.05)
    raise TimeoutError(f"server did not log {prefix!r}")


def verify_shutdown_during_restart(binary):
    with tempfile.TemporaryDirectory(prefix="epoll-watchdog-") as directory:
        log = Path(directory) / "watchdog.log"
        with log.open("w", encoding="utf-8") as stdout:
            server = subprocess.Popen([str(binary)], cwd=directory, stdout=stdout, start_new_session=True)
        try:
            child = int(wait_for_log(server, log, "[Watchdog] started child pid="))
            os.kill(child, signal.SIGKILL)
            wait_for_log(server, log, "[Watchdog] restarting in 2 seconds")
            server.terminate()
            if server.wait(timeout=5) != 0:
                raise RuntimeError(f"watchdog exited with status {server.returncode}")
        finally:
            if server.poll() is None:
                os.killpg(server.pid, signal.SIGKILL)
                server.wait()


def run(binary):
    with tempfile.TemporaryDirectory(prefix="epoll-smoke-") as directory:
        server = subprocess.Popen([str(binary)], cwd=directory)
        try:
            with connect(server) as client, client.makefile("rb") as reader:
                client.sendall(b"first")
                client.sendall(b" line\nsecond line\n")
                for expected in (b"first line\n", b"second line\n"):
                    actual = reader.readline()
                    if actual != expected:
                        raise RuntimeError(f"expected {expected!r}, got {actual!r}")
        finally:
            server.terminate()
            try:
                server.wait(timeout=10)
            except subprocess.TimeoutExpired:
                server.kill()
                server.wait()
                raise
        if server.returncode != 0:
            raise RuntimeError(f"server exited with status {server.returncode}")
    print("TCP echo smoke test passed")
    verify_shutdown_during_restart(binary)
    print("Watchdog shutdown during restart passed")


if __name__ == "__main__":
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("binary", type=Path)
    run(parser.parse_args().binary.resolve(strict=True))

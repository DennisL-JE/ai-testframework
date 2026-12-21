"""Playwright-Codegen ausschließlich im netzlosen, kurzlebigen Prüfsystem."""

import ctypes as ct
import os
import subprocess
import time
from pathlib import Path


def run():
    os.environ["DISPLAY"] = ":95"
    with subprocess.Popen(
        ["Xvfb", ":95", "-screen", "0", "1600x900x24", "-nolisten", "tcp"]
    ) as display:
        try:
            time.sleep(0.35)
            path = Path("/tmp/probe.html")
            path.write_text(
                "<title>Lokale Probe</title><button id='ok' style='position:fixed;inset:0' onclick='this.textContent=42'>Bestätigen</button>"
            )
            output = Path("/tmp/probe.py")
            with subprocess.Popen(
                [
                    "playwright",
                    "codegen",
                    "--target",
                    "python",
                    "--output",
                    str(output),
                    path.as_uri(),
                ],
                start_new_session=True,
            ) as recorder:
                try:
                    lib = ct.CDLL("libX11.so.6")
                    lib.XOpenDisplay.restype = ct.c_void_p
                    screen = ct.c_void_p(lib.XOpenDisplay(None))
                    assert screen.value
                    test = ct.CDLL("libXtst.so.6")
                    for _ in range(45):
                        time.sleep(0.3)
                        if output.is_file() and "goto(" in output.read_text():
                            break
                    assert output.is_file()
                    for x in (250, 700, 1050):
                        test.XTestFakeMotionEvent(screen, 0, x, 420, 0)
                        for state in (1, 0):
                            test.XTestFakeButtonEvent(screen, 1, state, 0)
                        lib.XFlush(screen)
                        time.sleep(0.6)
                        if ".click(" in output.read_text():
                            break
                    lines = [
                        line.strip()
                        for line in output.read_text().splitlines()
                        if "page." in line
                    ]
                    print(lines, flush=True)
                    assert any(".click(" in line for line in lines)
                finally:
                    if recorder.poll() is None:
                        os.killpg(recorder.pid, 15)
        finally:
            display.terminate()


if __name__ == "__main__":
    run()

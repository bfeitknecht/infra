# /// script
# requires-python = ">=3.12"
# dependencies = ["pyserial==3.5"]
# ///
"""Send the missing settings to a new key server board over USB.

uv run setup.py PORT [name=value] [name=@file]

It asks for each missing setting that is not on the command line. It shows no input.
"""

import sys
import time
from getpass import getpass
from pathlib import Path

import serial

given = dict(arg.split("=", 1) for arg in sys.argv[2:])
asked = set()

with serial.Serial(sys.argv[1], 115200, timeout=3) as board:
    board.write(b"\n")
    deadline = time.monotonic() + 15
    while time.monotonic() < deadline:
        line = board.readline().decode(errors="replace").strip()
        if line.startswith("setup:"):
            print(line)
        if line == "setup: complete":
            sys.exit()
        if not line.startswith("setup: missing"):
            continue
        name = line.split()[2]
        if name in asked:
            sys.exit(f"the board refused {name}")
        asked.add(name)
        value = given.get(name) or getpass(f"{name}: ")
        if value.startswith("@") and name in given:
            value = Path(value[1:]).read_text().strip()
        board.write(f"{name} ".encode() + value.replace("\n", "\\n").encode() + b"\n")
        deadline = time.monotonic() + 15
sys.exit("no answer: the board is complete, or this is the wrong port")

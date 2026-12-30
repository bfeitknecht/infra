# /// script
# requires-python = ">=3.12"
# dependencies = ["cryptography==46.0.3", "pyserial==3.5"]
# ///
"""Make the keys of the disk key server, or set up a board with them.

uv run setup.py new    Make new keys. They go to the clipboard: save them in Proton Pass.
uv run setup.py PORT   Send the keys from the clipboard to an erased board over USB.

Copy the keys from Proton Pass for the second step. That proves that the saved copy works.
"""

import re
import secrets
import subprocess
import sys
import time
from datetime import UTC, datetime
from getpass import getpass
from ipaddress import ip_address
from pathlib import Path

import serial
from cryptography import x509
from cryptography.hazmat.primitives import hashes, serialization
from cryptography.hazmat.primitives.asymmetric import ec

# Public. The nodes trust this certificate.
CERT = Path(__file__).with_name("cert.pem")
ADDRESS = "10.10.20.12"
NODES = {
    "34303639-6433-3938-6437-333032356100": "10.10.20.10",  # rbpi
    "35366463-6632-3031-3535-643834646430": "10.10.20.11",  # rzbl
}


def new() -> None:
    if CERT.exists():
        sys.exit(f"{CERT} exists: new keys cannot open disks that use the old ones")
    key = ec.generate_private_key(ec.SECP384R1())
    name = x509.Name([x509.NameAttribute(x509.NameOID.COMMON_NAME, "disk key server")])
    cert = (
        x509.CertificateBuilder()
        .subject_name(name)
        .issuer_name(name)
        .public_key(key.public_key())
        .serial_number(x509.random_serial_number())
        # A node without internet can start with a clock at 1970.
        .not_valid_before(datetime(1970, 1, 1, tzinfo=UTC))
        .not_valid_after(datetime(2056, 1, 1, tzinfo=UTC))
        .add_extension(
            x509.SubjectAlternativeName([x509.IPAddress(ip_address(ADDRESS))]),
            critical=False,
        )
        .add_extension(x509.BasicConstraints(ca=True, path_length=0), critical=True)
        .sign(key, hashes.SHA384())
        .public_bytes(serialization.Encoding.PEM)
        .decode()
    )
    key_pem = key.private_bytes(
        serialization.Encoding.PEM,
        serialization.PrivateFormat.PKCS8,
        serialization.NoEncryption(),
    ).decode()
    subprocess.run(
        ["pbcopy"],
        input=f"{secrets.token_hex(32)}\n{key_pem}{cert}",
        text=True,
        check=True,
    )
    CERT.write_text(cert)
    print("The keys are in the clipboard. Save them now as a note in Proton Pass.")


def read_keys() -> dict[str, str]:
    text = subprocess.run(
        ["pbpaste"], capture_output=True, text=True, check=True
    ).stdout
    found = re.fullmatch(
        r"\s*([0-9a-f]{64})\s+(-----BEGIN PRIVATE KEY-----.+-----END PRIVATE KEY-----)"
        r"\s+(-----BEGIN CERTIFICATE-----.+-----END CERTIFICATE-----)\s*",
        text.replace("\r", ""),
        re.DOTALL,
    )
    if not found:
        sys.exit(
            "the clipboard does not hold the complete keys: copy the note from Proton Pass"
        )
    if found[3] != CERT.read_text().strip():
        sys.exit(f"these keys do not belong to {CERT}")
    return {"master": found[1], "key": found[2], "cert": found[3]}


def setup(port: str) -> None:
    values = read_keys() | {
        "nodes": ",".join(f"{uuid}={ip}" for uuid, ip in NODES.items())
    }
    asked = set()
    with serial.Serial(port, 115200, timeout=3) as board:
        board.write(b"\n")
        deadline = time.monotonic() + 15
        while time.monotonic() < deadline:
            line = board.readline().decode(errors="replace").strip()
            if line.startswith("setup:"):
                print(line)
            if line == "setup: complete":
                subprocess.run(["pbcopy"], input="", text=True, check=True)
                print("The clipboard is empty again.")
                return
            if not line.startswith("setup: missing"):
                continue
            name = line.split()[2]
            if name in asked:
                sys.exit(f"the board refused {name}")
            asked.add(name)
            value = values.get(name) or getpass(f"{name}: ")
            board.write(
                f"{name} ".encode() + value.replace("\n", "\\n").encode() + b"\n"
            )
            deadline = time.monotonic() + 15
    sys.exit("no answer: the board is not erased, or this is the wrong port")


if len(sys.argv) != 2:
    sys.exit(__doc__)
if sys.argv[1] == "new":
    new()
else:
    setup(sys.argv[1])

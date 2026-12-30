# /// script
# requires-python = ">=3.12"
# dependencies = ["cryptography==51.0.1", "esptool==5.7.0", "pyserial==3.5"]
# ///
"""Set up a disk key server board, or recover without one.

uv run setup.py PORT        Erase the settings of the board and set it up over USB.
uv run setup.py files DIR   Write the files for images/kms, when no board works.

The master key is the only secret. The first run makes it and shows it once: save it in
Proton Pass. Later runs ask for it. The TLS key comes from the master key.
"""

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
from cryptography.hazmat.primitives.kdf.hkdf import HKDF

# Public. The nodes trust this certificate.
CERT = Path(__file__).with_name("cert.pem")
ADDRESS = "10.10.20.12"
NODES = {
    "34303639-6433-3938-6437-333032356100": "10.10.20.10",  # rbpi
    "35366463-6632-3031-3535-643834646430": "10.10.20.11",  # rzbl
}
P384_ORDER = int(
    "ffffffffffffffffffffffffffffffffffffffffffffffffc7634d81f4372ddf"
    "581a0db248b0a77aecec196accc52973",
    16,
)


def tls_key(master: str) -> ec.EllipticCurvePrivateKey:
    """Derive the TLS key. This must never change: it belongs to cert.pem."""
    seed = HKDF(hashes.SHA384(), 64, None, b"infra-kms/tls/v1").derive(
        bytes.fromhex(master)
    )
    return ec.derive_private_key(
        int.from_bytes(seed) % (P384_ORDER - 1) + 1, ec.SECP384R1()
    )


def make_cert(key: ec.EllipticCurvePrivateKey) -> str:
    name = x509.Name([x509.NameAttribute(x509.NameOID.COMMON_NAME, "disk key server")])
    address = x509.SubjectAlternativeName([x509.IPAddress(ip_address(ADDRESS))])
    return (
        x509.CertificateBuilder()
        .subject_name(name)
        .issuer_name(name)
        .public_key(key.public_key())
        .serial_number(x509.random_serial_number())
        # A node without internet can start with a clock at 1970.
        .not_valid_before(datetime(1970, 1, 1, tzinfo=UTC))
        .not_valid_after(datetime(2056, 1, 1, tzinfo=UTC))
        .add_extension(address, critical=False)
        .add_extension(x509.BasicConstraints(ca=True, path_length=0), critical=True)
        .sign(key, hashes.SHA384())
        .public_bytes(serialization.Encoding.PEM)
        .decode()
    )


def get_master() -> str:
    if CERT.exists():
        master = getpass("master key from Proton Pass (hidden): ").strip().lower()
        try:
            key = tls_key(master)
        except ValueError:
            sys.exit("the master key must be 64 hexadecimal characters")
        if (
            key.public_key()
            != x509.load_pem_x509_certificate(CERT.read_bytes()).public_key()
        ):
            sys.exit(f"this master key does not belong to {CERT}")
        return master
    master = secrets.token_hex(32)
    print(f"New master key. Save it in Proton Pass now:\n\n{master}\n")
    if input("Type 'saved' when it is there: ").strip() != "saved":
        sys.exit("stopped: nothing changed")
    # Remove the key from the screen and the scrollback.
    print("\033[H\033[2J\033[3J", end="", flush=True)
    CERT.write_text(make_cert(tls_key(master)))
    return master


def write_files(values: dict[str, str], directory: Path) -> None:
    directory.mkdir(mode=0o700)
    for name in ("master", "key", "cert"):
        (directory / name).write_text(values[name])
    print(f"Wrote {directory}. Delete it after the recovery.")


def set_up_board(values: dict[str, str], port: str) -> None:
    # The nvs partition holds only the settings.
    erase = ["-m", "esptool", "--port", port, "erase-region", "0x9000", "0x6000"]
    subprocess.run([sys.executable, *erase], check=True, stdout=subprocess.DEVNULL)
    time.sleep(4)
    asked = set()
    with serial.Serial(port, 115200, timeout=3) as board:
        board.write(b"\n")
        deadline = time.monotonic() + 15
        while time.monotonic() < deadline:
            line = board.readline().decode(errors="replace").strip()
            if line.startswith("setup:"):
                print(line)
            if line == "setup: complete":
                return
            if not line.startswith("setup: missing"):
                continue
            name = line.split()[2]
            if name in asked:
                sys.exit(f"the board refused {name}")
            asked.add(name)
            board.write(
                f"{name} ".encode() + values[name].replace("\n", "\\n").encode() + b"\n"
            )
            deadline = time.monotonic() + 15
    sys.exit("no answer: flash the firmware first, or check the port")


def main() -> None:
    files = len(sys.argv) == 3 and sys.argv[1] == "files"
    if not files and (len(sys.argv) != 2 or not sys.argv[1].startswith("/dev/")):
        sys.exit(__doc__)
    if not files and not Path(sys.argv[1]).exists():
        sys.exit(f"{sys.argv[1]} does not exist: connect the board")
    master = get_master()
    values = {
        "master": master,
        "key": tls_key(master)
        .private_bytes(
            serialization.Encoding.PEM,
            serialization.PrivateFormat.PKCS8,
            serialization.NoEncryption(),
        )
        .decode(),
        "cert": CERT.read_text(),
        "nodes": ",".join(f"{uuid}={ip}" for uuid, ip in NODES.items()),
    }
    if files:
        write_files(values, Path(sys.argv[2]))
        return
    values["ssid"] = input("Wi-Fi name: ")
    values["password"] = getpass("Wi-Fi password (hidden): ")
    set_up_board(values, sys.argv[1])


main()

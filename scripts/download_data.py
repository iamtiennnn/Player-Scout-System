"""Download the provided team's public CSV snapshot and verify its SHA-256."""

import argparse
import hashlib
from pathlib import Path
from urllib.request import urlopen

COMMIT = "8164aa7f2a1536d3435051cb2dca5921892bbe61"
BASE_URL = f"https://raw.githubusercontent.com/ngnt496/Player-Scout-Cluster/{COMMIT}/data/"
# Filled from the actual repository snapshot; download happens only on explicit CLI use.
SHA256 = {
    "players_29_attributes.csv": "722dbbc4b238a7c6de61cee06dd476437757915e43bc8f386da241401ebd54d9",
    "players_raw.csv": "9f24e3558b072fe32a5223a823f4f0bee358042a0b0ad674ee498baaed24f0d3",
}


def main() -> None:
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--include-raw", action="store_true")
    parser.add_argument("--output-dir", type=Path, default=Path("data"))
    args = parser.parse_args()
    names = ["players_29_attributes.csv"]
    if args.include_raw:
        names.append("players_raw.csv")
    args.output_dir.mkdir(parents=True, exist_ok=True)
    for name in names:
        path = args.output_dir / name
        if path.exists():
            if hashlib.sha256(path.read_bytes()).hexdigest() != SHA256[name]:
                parser.exit(1, f"Refusing to overwrite different local file: {path}\n")
            print(f"Already verified: {path}")
            continue
        with urlopen(BASE_URL + name, timeout=60) as response:
            data = response.read()
        if hashlib.sha256(data).hexdigest() != SHA256[name]:
            parser.exit(1, f"Checksum mismatch: {name}\n")
        temporary = path.with_suffix(".csv.partial")
        temporary.write_bytes(data)
        temporary.replace(path)
        print(f"Downloaded and verified: {path}")


if __name__ == "__main__":
    main()

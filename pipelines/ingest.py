"""Fetch the public UCI snapshot or reuse an identical local copy."""

from hashlib import sha256
from io import BytesIO
from pathlib import Path
from urllib.request import urlopen
from zipfile import ZipFile

URL = "https://archive.ics.uci.edu/static/public/179/secom.zip"
DIGEST = "eea568baf3c2229096d7d294cf0b096b5502bd96d92c0b80a65b84714059be8e"
ROOT = Path("data")


def fetch():
    bronze = ROOT / "bronze"
    bronze.mkdir(parents=True, exist_ok=True)
    archive = bronze / "secom.zip"
    raw = archive.read_bytes() if archive.exists() else urlopen(URL, timeout=60).read()
    if sha256(raw).hexdigest() != DIGEST:
        raise ValueError("SECOM snapshot changed. Review source before publishing.")
    archive.write_bytes(raw)
    with ZipFile(BytesIO(raw)) as z:
        for name in ("secom.data", "secom_labels.data"):
            (bronze / name).write_bytes(z.read(name))
    return bronze


if __name__ == "__main__":
    print(fetch())

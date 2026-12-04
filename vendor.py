import base64
import hashlib
import io
import shutil
import sys
import tarfile
import urllib.request
from pathlib import Path

ROOT = Path(__file__).resolve().parent
TARGET = ROOT / "src" / "assets" / "vendor" / "pglite"
VERSION = "0.6.1"
TARBALL = f"https://registry.npmjs.org/@electric-sql/pglite/-/pglite-{VERSION}.tgz"
INTEGRITY = "sha512-vdKk6mgzw8uqouCyPa20eNhPafF1OI5LXTvdWBj2plJhDHT2j5ohDdVdZUClJrWwU5MZZB018z68qZec/JmjRw=="
KEEP = (".js", ".wasm", ".data")


def wanted(name):
    folder, _, file = name.rpartition("/")
    return name == "package/LICENSE" or (folder == "package/dist" and file.endswith(KEEP))


def main():
    stamp = TARGET / "VERSION"
    if stamp.is_file() and stamp.read_text().strip() == VERSION:
        print(f"pglite {VERSION} already in {TARGET.relative_to(ROOT).as_posix()}")
        return
    with urllib.request.urlopen(TARBALL) as response:
        data = response.read()
    digest = "sha512-" + base64.b64encode(hashlib.sha512(data).digest()).decode()
    if digest != INTEGRITY:
        sys.exit(f"error: pglite {VERSION} checksum mismatch")
    if TARGET.exists():
        shutil.rmtree(TARGET)
    TARGET.mkdir(parents=True)
    with tarfile.open(fileobj=io.BytesIO(data), mode="r:gz") as archive:
        for member in archive.getmembers():
            if member.isfile() and wanted(member.name):
                (TARGET / Path(member.name).name).write_bytes(archive.extractfile(member).read())
    stamp.write_text(VERSION)
    size = sum(path.stat().st_size for path in TARGET.iterdir())
    print(f"pglite {VERSION} -> {TARGET.relative_to(ROOT).as_posix()} ({size / 1024 / 1024:.1f} MB)")


if __name__ == "__main__":
    main()

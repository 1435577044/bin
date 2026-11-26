#!/usr/bin/env python3
"""Generate a static APT repo index for 文武源 (bin jailbreak source)."""
from __future__ import annotations

import argparse
import gzip
import hashlib
import io
import lzma
import os
import tarfile
from datetime import datetime, timezone
from pathlib import Path

ARCHITECTURES = ["iphoneos-arm64e", "iphoneos-arm64", "iphoneos-arm"]


def read_control(deb_path: Path) -> str:
    with deb_path.open("rb") as f:
        if f.read(8) != b"!<arch>\n":
            raise ValueError(f"not an ar archive: {deb_path}")
        while True:
            header = f.read(60)
            if len(header) < 60:
                break
            name = header[:16].decode("ascii", "replace").strip()
            try:
                size = int(header[48:58].decode("ascii", "replace").strip())
            except ValueError:
                break
            data = f.read(size)
            if size % 2:
                f.read(1)
            if name.startswith("control.tar"):
                if name.endswith(".gz"):
                    data = gzip.decompress(data)
                elif name.endswith(".xz"):
                    data = lzma.decompress(data)
                with tarfile.open(fileobj=io.BytesIO(data), mode="r:*") as tf:
                    member = None
                    for candidate in ("./control", "control"):
                        try:
                            member = tf.getmember(candidate)
                            break
                        except KeyError:
                            pass
                    if member is None:
                        for item in tf.getmembers():
                            if os.path.basename(item.name) == "control":
                                member = item
                                break
                    if member is None:
                        raise ValueError("control file not found in deb")
                    handle = tf.extractfile(member)
                    if handle is None:
                        raise ValueError("cannot read control file")
                    return handle.read().decode("utf-8", "replace")
    raise ValueError("control.tar not found in deb")


def parse_control(text: str) -> list[str]:
    lines: list[str] = []
    for raw in text.splitlines():
        if not raw.strip():
            continue
        if raw.startswith((" ", "\t")) and lines:
            lines[-1] += "\n" + raw.rstrip()
        else:
            lines.append(raw.rstrip())
    return lines


def main() -> None:
    parser = argparse.ArgumentParser()
    parser.add_argument("--dir", default=".", help="repository root")
    parser.add_argument("--origin", default="文武源")
    parser.add_argument("--label", default="文武源")
    parser.add_argument("--description", default="文武源 - iOS 越狱软件源")
    args = parser.parse_args()

    root = Path(args.dir).resolve()
    deb_dir = root / "debs"
    stanzas: list[str] = []

    for deb in sorted(deb_dir.glob("*.deb")):
        payload = deb.read_bytes()
        lines = parse_control(read_control(deb))
        lines = [
            line for line in lines
            if not line.lower().startswith(
                ("size:", "md5sum:", "sha1:", "sha256:", "filename:")
            )
        ]
        lines.extend([
            f"Filename: debs/{deb.name}",
            f"Size: {len(payload)}",
            f"MD5sum: {hashlib.md5(payload).hexdigest()}",
            f"SHA256: {hashlib.sha256(payload).hexdigest()}",
        ])
        stanzas.append("\n".join(lines))

    packages = ("\n\n".join(stanzas) + "\n") if stanzas else ""
    package_bytes = packages.encode("utf-8")
    (root / "Packages").write_bytes(package_bytes)
    with gzip.open(root / "Packages.gz", "wb", compresslevel=9) as handle:
        handle.write(package_bytes)
    with lzma.open(root / "Packages.xz", "wb", preset=9) as handle:
        handle.write(package_bytes)

    date = datetime.now(timezone.utc).strftime("%a, %d %b %Y %H:%M:%S UTC")
    release = [
        f"Origin: {args.origin}",
        f"Label: {args.label}",
        "Suite: stable",
        "Codename: stable",
        "Architectures: " + " ".join(ARCHITECTURES),
        "Components: main",
        f"Description: {args.description}",
        f"Date: {date}",
    ]
    for section, algorithm in (("MD5Sum", "md5"), ("SHA256", "sha256")):
        release.append(section + ":")
        for name in ("Packages", "Packages.gz", "Packages.xz"):
            blob = (root / name).read_bytes()
            digest = hashlib.new(algorithm, blob).hexdigest()
            release.append(f" {digest} {len(blob):16d} {name}")
    (root / "Release").write_text(
        "\n".join(release) + "\n", encoding="utf-8", newline="\n"
    )
    print(f"文武源 indexed: {len(stanzas)} package(s)")


if __name__ == "__main__":
    main()

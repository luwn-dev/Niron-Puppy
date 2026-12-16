"""Deterministic, allowlisted binary release archives. Packaging only, not a compiler."""
import argparse
import gzip
import hashlib
import io
import json
from pathlib import Path, PurePosixPath
import re
import subprocess as sp
import tarfile
import tempfile

ROOT = Path(__file__).resolve().parents[1]
CONFIG = json.loads((ROOT / "release/components.json").read_text())


def digest(data):
    return hashlib.sha256(data).hexdigest()


def safe_path(path):
    p = PurePosixPath(path)
    if p.is_absolute() or ".." in p.parts or not p.parts:
        raise ValueError(f"unsafe package path: {path}")
    return str(p)


def add(files, path, data, mode=0o644):
    path = safe_path(path)
    if path in files:
        raise ValueError(f"duplicate package path: {path}")
    files[path] = (data, mode)


def package(out, revision, version, require_license):
    assert re.fullmatch(r"[a-f0-9]{40}", revision)
    assert re.fullmatch(r"v[0-9]+\.[0-9]+\.[0-9]+-alpha\.[0-9]+|preview", version)
    out.mkdir(parents=True, exist_ok=False)
    groups = {}
    with tempfile.TemporaryDirectory() as temp:
        seed = Path(temp) / "g0"
        seed.write_bytes(bytes.fromhex((ROOT / CONFIG["seed"]).read_text()))
        seed.chmod(0o700)
        for host, name, source in CONFIG["components"]:
            if "/archive/" in "/" + source or "/research/" in "/" + source:
                raise ValueError(f"non-release component: {source}")
            text = (ROOT / source).read_bytes()
            binary = sp.run([seed], input=text, stdout=sp.PIPE, check=True, timeout=30).stdout
            assert binary == bytes.fromhex(text.decode("ascii")), source
            if host.startswith("linux-"):
                assert binary[:4] == b"\x7fELF", source
                assert int.from_bytes(binary[18:20], "little") == (183 if host.endswith("aarch64") else 62), source
            elif host == "windows-x86_64":
                pe = int.from_bytes(binary[60:64], "little")
                assert binary[:2] == b"MZ" and binary[pe:pe+4] == b"PE\0\0"
                assert int.from_bytes(binary[pe+4:pe+6], "little") == 0x8664
            else:
                raise ValueError(host)
            files, entries = groups.setdefault(host, ({}, []))
            add(files, "bin/" + name, binary, 0o755)
            entries.append((name, source, len(binary)))
    for host, (files, entries) in sorted(groups.items()):
        for source in CONFIG["licenses"]:
            p = ROOT / source
            if require_license and not p.is_file():
                raise FileNotFoundError(f"required license missing: {source}")
            if p.is_file():
                add(files, source, p.read_bytes())
        for source in ("NOTICE", "THIRD-PARTY.md", "genesis/NOTICE", "vendor/genesis/NOTICE"):
            p = ROOT / source
            if p.is_file():
                add(files, source, p.read_bytes())
        if host == "linux-x86_64":
            for source in CONFIG["extras"]:
                p = ROOT / source
                add(files, source, p.read_bytes(), 0o755 if source.endswith(".sh") else 0o644)
        link = "https://github.com/" + CONFIG["repository"] + "/tree/" + revision
        lines = [CONFIG["repository"] + " " + version, "Host: " + host,
                 "Source: " + link, "Experimental tools; see component contracts before use.",
                 "Verify files with sha256sum -c SHA256SUMS.", "", "Native binaries:"]
        for name, source, size in entries:
            lines.append(f"bin/{name} ({size} bytes) — {link}/{source.rsplit('/',1)[0]}/README.md")
        lines.extend(["", "Source revision: " + revision, ""])
        add(files, "README.txt", "\n".join(lines).encode())
        add(files, "SOURCE_REVISION", (revision + "\n").encode())
        checksums = "".join(f"{digest(data)}  {path}\n" for path, (data, _) in sorted(files.items()))
        add(files, "SHA256SUMS", checksums.encode())
        filename = f"{CONFIG['repository'].split('/')[-1].lower()}-{version}-{host}.tar.gz"
        with (out / filename).open("wb") as raw, gzip.GzipFile(filename="", mode="wb", fileobj=raw, mtime=0) as zipped:
            with tarfile.open(fileobj=zipped, mode="w", format=tarfile.USTAR_FORMAT) as tar:
                for path, (data, mode) in sorted(files.items()):
                    info = tarfile.TarInfo(path)
                    info.mode, info.size, info.mtime = mode, len(data), 0
                    tar.addfile(info, io.BytesIO(data))
    (out / "SHA256SUMS").write_text("".join(
        f"{digest(p.read_bytes())}  {p.name}\n" for p in sorted(out.glob("*.tar.gz"))))
    for p in sorted(out.glob("*.tar.gz")):
        print(p.name, digest(p.read_bytes()))


if __name__ == "__main__":
    parser = argparse.ArgumentParser()
    parser.add_argument("--out", type=Path, required=True)
    parser.add_argument("--revision", required=True)
    parser.add_argument("--version", default="preview")
    parser.add_argument("--require-license", action="store_true")
    args = parser.parse_args()
    package(args.out, args.revision, args.version, args.require_license)

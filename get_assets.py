"""Fetch the v1.0.0 art and scene files. Existing work is never overwritten.

Use Python 3.12. Pass the already downloaded release ZIP to work offline.
"""
from __future__ import annotations

import argparse
import hashlib
import os
import subprocess
import shutil
import tempfile
import urllib.request
import zipfile
from pathlib import Path

ROOT = Path(__file__).resolve().parent
ARCHIVE = 'MOSS-Space-Elevator-v1.0.0.zip'
URL = 'https://github.com/MkMilk233/MOSS-Space-Elevator/releases/download/v1.0.0/' + ARCHIVE
SHA256 = '23a01790e213f1806220628fb5960352dd171e38f7c4e957b182ade3a7783b29'
LENGTH = 276118479
DIRECTORIES = {'assets', 'design', 'scenes', 'type'}


def digest(path: Path) -> str:
    with path.open('rb') as stream:
        return hashlib.file_digest(stream, 'sha256').hexdigest()


def missing_files() -> list[tuple[str, Path]]:
    missing = []
    for line in (ROOT / 'CHECKSUMS.sha256').read_text(encoding='utf-8').splitlines():
        expected, name = line.split('  ', 1)
        relative = Path(name)
        if relative.parts[0] not in DIRECTORIES:
            continue
        target = ROOT / relative
        if target.resolve() != target or '..' in relative.parts or not target.is_relative_to(ROOT):
            raise ValueError(f'Check the destination of {name}')
        if target.exists():
            if digest(target) != expected:
                print(f'Keeping local edits to {name}')
        else:
            missing.append((expected, target))
    return missing


def install(archive: Path, files: list[tuple[str, Path]]) -> None:
    if archive.stat().st_size != LENGTH or digest(archive) != SHA256:
        raise ValueError('Expected the complete v1.0.0 project ZIP, not a source-only archive.')
    with zipfile.ZipFile(archive) as z:
        for expected, target in files:
            name = target.relative_to(ROOT).as_posix()
            target.parent.mkdir(parents=True, exist_ok=True)
            # Copy selected data only. No extraction of paths taken from the archive.
            with z.open('MOSS-Space-Elevator/' + name) as src:
                with tempfile.TemporaryDirectory(dir=target.parent) as directory:
                    partial = Path(directory) / 'verified'
                    with partial.open('xb') as output:
                        shutil.copyfileobj(src, output, length=1024 * 1024)
                    if digest(partial) != expected:
                        raise ValueError('Checksum mismatch for ' + name)
                    with partial.open('rb') as data, target.open('xb') as destination:
                        shutil.copyfileobj(data, destination, length=1024 * 1024)
    print(f'Installed {len(files)} files. To verify the full tree, run python verify16.py')


def fetch(archive: Path) -> None:
    # Windows validates HTTPS with its native certificate store. Some embedded
    # Python distributions do not include the same intermediate certificates.
    if os.name == 'nt' and 'SystemRoot' in os.environ:
        curl = Path(os.environ['SystemRoot']) / 'System32' / 'curl.exe'
        if curl.is_file():
            subprocess.run([
                str(curl), '-q', '--fail', '--location', '--max-redirs', '5',
                '--proto', '=https', '--proto-redir', '=https', '--connect-timeout', '30',
                '--max-time', '1800', '--max-filesize', str(LENGTH), '--progress-bar',
                '--output', str(archive), URL,
            ], check=True)
            return
    with urllib.request.urlopen(URL, timeout=120) as stream, archive.open('xb') as output:
        if not stream.geturl().startswith('https://'):
            raise ValueError('An HTTPS download is required')
        for chunk in iter(lambda: stream.read(1024 * 1024), b''):
            if output.tell() + len(chunk) > LENGTH:
                raise ValueError('The archive is larger than expected')
            output.write(chunk)


def main() -> None:
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument('archive', nargs='?', type=Path, help='Local release ZIP, for offline use')
    args = parser.parse_args()
    files = missing_files()
    if not files:
        print('All assets are present. To verify them, run python verify16.py')
        return
    if args.archive is not None:
        install(args.archive, files)
        return
    print(f'Downloading {ARCHIVE} (263 MiB) from GitHub Releases')
    with tempfile.TemporaryDirectory() as tmp:
        archive = Path(tmp) / ARCHIVE
        try:
            fetch(archive)
        except (OSError, subprocess.CalledProcessError, ValueError) as exc:
            raise SystemExit(
                f'Could not download {ARCHIVE}: {exc}\n'
                f'Download the ZIP from {URL} and run python get_assets.py <path-to-ZIP>.'
            ) from exc
        install(archive, files)


if __name__ == '__main__':
    main()


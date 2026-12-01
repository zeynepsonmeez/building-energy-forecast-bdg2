"""Downloads the BDG2 electricity, metadata and weather files into data/raw.

Usage: python -m src.data.download [--force]
"""
import argparse
import urllib.request

from src.config import load_config


def download(force: bool = False) -> None:
    cfg = load_config()
    raw_dir = cfg["paths"]["raw"]
    raw_dir.mkdir(parents=True, exist_ok=True)

    for name, remote in cfg["source"]["files"].items():
        target = raw_dir / name
        if target.exists() and not force:
            print(f"skip  {name} (already exists)")
            continue
        url = f"{cfg['source']['base_url']}/{remote}"
        print(f"get   {name} <- {url}")
        urllib.request.urlretrieve(url, target)
        print(f"done  {name} ({target.stat().st_size / 1e6:.1f} MB)")


def main() -> None:
    download()


if __name__ == "__main__":
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--force", action="store_true", help="re-download existing files")
    download(parser.parse_args().force)

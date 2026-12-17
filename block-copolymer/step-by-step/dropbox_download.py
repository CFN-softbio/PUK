import argparse
import json
import os
import requests
from requests.adapters import HTTPAdapter
from urllib3.util.retry import Retry


def make_session(token):
    session = requests.Session()
    session.headers.update({"Authorization": f"Bearer {token}"})
    retry = Retry(total=5, backoff_factor=2, status_forcelist=[429, 500, 502, 503, 504])
    session.mount("https://", HTTPAdapter(max_retries=retry))
    return session


def download_file(session, path, shared_link_url, output_dir="."):
    """Download a file from a shared Dropbox link."""
    api_arg = json.dumps({"url": shared_link_url, "path": path})
    headers = {
        "Dropbox-API-Arg": api_arg,
    }
    resp = session.post(
        "https://content.dropboxapi.com/2/sharing/get_shared_link_file",
        headers=headers,
        timeout=120,
    )
    resp.raise_for_status()

    rel_path = path.lstrip("/")
    output_path = os.path.join(output_dir, rel_path)
    os.makedirs(os.path.dirname(output_path) or ".", exist_ok=True)
    with open(output_path, "wb") as f:
        f.write(resp.content)

    print(f"Downloaded: {path} -> {output_path} ({len(resp.content)} bytes)")
    return output_path


def main():
    parser = argparse.ArgumentParser(description="Download files from a shared Dropbox link")
    parser.add_argument("link", help="Shared Dropbox folder link")
    parser.add_argument("--token", required=True, help="Dropbox access token")
    parser.add_argument("--path", required=True, action="append", help="File path(s) to download (can specify multiple)")
    parser.add_argument("--output-dir", "-o", default=".", help="Output directory")
    args = parser.parse_args()

    os.makedirs(args.output_dir, exist_ok=True)
    session = make_session(args.token)

    for path in args.path:
        try:
            download_file(session, path, args.link, args.output_dir)
        except Exception as e:
            print(f"ERROR downloading {path}: {e}")


if __name__ == "__main__":
    main()

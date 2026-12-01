"""Verified official tunnel-client installer for Windows and Linux.

Downloads only public release assets from the OpenAI GitHub repository.
Checks release SHA256SUMS before unpacking; never starts a remote connection.
"""
from __future__ import annotations

import argparse
import hashlib
import io
import json
import os
import pathlib
import platform
import shutil
import stat
import sys
import urllib.request
import zipfile

from core import APP

API = "https://api.github.com/repos/openai/tunnel-client/releases/latest"
REPO = "openai/tunnel-client"
MAX_ZIP = 120 * 1024 * 1024


def fetch(url):
    req=urllib.request.Request(url,headers={"User-Agent":"FreeRemoteDesktop/0.4.0"})
    with urllib.request.urlopen(req, timeout=35) as response:
        return response.read()


def select_release(release, os_name=None, machine=None):
    system = (os_name or platform.system()).lower()
    arch = (machine or platform.machine()).lower()
    arch = "amd64" if arch in ("amd64","x86_64","x64") else ("arm64" if arch in ("arm64","aarch64") else arch)
    if system not in ("windows","linux") or arch not in ("amd64","arm64"):
        raise RuntimeError("For macOS use 'brew install openai/tools/tunnel-client'; unsupported OS/architecture")
    tag=release["tag_name"]
    filename=f"tunnel-client-{tag}-{system}-{arch}.zip"
    by_name={a["name"]:a for a in release["assets"]}
    if filename not in by_name or "SHA256SUMS.txt" not in by_name:
        raise RuntimeError("Official release missing expected archive/checksum")
    return by_name[filename], by_name["SHA256SUMS.txt"]


def expected_hash(checksums, filename):
    for line in checksums.splitlines():
        parts=line.strip().split()
        if len(parts)>=2 and parts[-1].lstrip("*./") == filename:
            digest=parts[0]
            if len(digest)!=64 or not all(c in "0123456789abcdefABCDEF" for c in digest):
                raise ValueError("Malformed official checksum")
            return digest.lower()
    raise ValueError("Missing checksum entry for "+filename)


def install(release, *, fetcher=fetch, destination=None):
    archive, sums=select_release(release)
    if archive.get("size", 0) > MAX_ZIP:
        raise ValueError("Release archive exceeds size ceiling")
    blob=fetcher(archive["browser_download_url"])
    if len(blob)>MAX_ZIP:
        raise ValueError("Downloaded archive exceeds size ceiling")
    got=hashlib.sha256(blob).hexdigest()
    want=expected_hash(fetcher(sums["browser_download_url"]).decode("utf-8"),archive["name"])
    if got!=want:
        raise ValueError("Official SHA256 checksum mismatch")
    target=pathlib.Path(destination) if destination else APP/"bin"
    target.mkdir(parents=True,exist_ok=True)
    executable="tunnel-client.exe" if platform.system()=="Windows" else "tunnel-client"
    with zipfile.ZipFile(io.BytesIO(blob)) as z:
        candidates=[item for item in z.infolist() if
                    pathlib.PurePosixPath(item.filename.replace("\\","/")).name==executable
                    and not item.is_dir()]
        if len(candidates)!=1:
            raise ValueError("Cannot safely identify expected binary in archive")
        item=candidates[0]
        if item.file_size>MAX_ZIP:
            raise ValueError("Executable size exceeds limit")
        output=target/executable
        temporary=target/(executable+".part")
        try:
            with z.open(item) as reader, temporary.open("wb") as writer:
                shutil.copyfileobj(reader,writer,1024*1024)
            if os.name!="nt":
                temporary.chmod(temporary.stat().st_mode | stat.S_IXUSR)
            temporary.replace(output)
        finally:
            temporary.unlink(missing_ok=True)
    return {"binary":str(output),"sha256":got,"release":release["tag_name"]}


def main():
    parser=argparse.ArgumentParser()
    parser.add_argument("action",choices=["plan","install"],default="plan",nargs="?")
    args=parser.parse_args()
    info=json.loads(fetch(API).decode("utf-8"))
    asset,sums=select_release(info)
    if args.action=="plan":
        print(json.dumps({"release":info["tag_name"],"asset":asset["name"],
                          "publisher":REPO,"install_dir":str(APP/"bin"),
                          "action":"no changes made"},indent=2))
    else:
        print(json.dumps(install(info),indent=2))
        print("Installed official binary. Tunnel initialization still requires your own tunnel ID and runtime key.")
if __name__=="__main__":
    try: main()
    except (OSError,ValueError,RuntimeError) as err:
        print("Tunnel installer error:",err,file=sys.stderr)
        sys.exit(1)

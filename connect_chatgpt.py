"""OpenAI official private MCP tunnel onboarding.

No credentials are written by this helper. User must create a tunnel in their own
Platform organization and supply runtime key in local process environment.
"""
from __future__ import annotations
import argparse, os, pathlib, shutil, subprocess, sys
from core import APP

ROOT=pathlib.Path(__file__).resolve().parent
PROFILE="freeremotedesktop-local"
DOCS="https://github.com/openai/tunnel-client"
PLATFORM="https://platform.openai.com/settings/organization/tunnels"


def binary():
    custom=os.environ.get("FRD_TUNNEL_CLIENT")
    options=[custom,shutil.which("tunnel-client"),
             str(APP/"bin"/("tunnel-client.exe" if os.name=="nt" else "tunnel-client"))]
    for item in options:
        if item and pathlib.Path(item).is_file():
            return str(pathlib.Path(item).resolve())
    return None


def main(argv=None):
    parser=argparse.ArgumentParser(description="Private outbound-only MCP connection for eligible ChatGPT workspaces")
    parser.add_argument("action",choices=["plan","install","init","doctor","run"],default="plan",nargs="?")
    args=parser.parse_args(argv)
    command=binary()
    tunnel_id=os.environ.get("CONTROL_PLANE_TUNNEL_ID","")
    key=os.environ.get("CONTROL_PLANE_API_KEY","")
    server=f'"{sys.executable}" "{ROOT/"server.py"}"'
    if args.action=="install":
        from tunnel_install import main as install_main
        original=sys.argv[:]
        try:
            sys.argv=[sys.argv[0],"install"]
            install_main()
        finally:
            sys.argv=original
        return 0
    if args.action=="plan":
        print("FreeRemoteDesktop private ChatGPT connection")
        print("Official tunnel-client source:",DOCS)
        print("Platform tunnel settings:",PLATFORM)
        print("Runtime key and tunnel ID are entered on your computer, never through chat.")
        print("Install: python connect_chatgpt.py install")
        print("Then: python connect_chatgpt.py init")
        print("Then: python connect_chatgpt.py doctor")
        print("Then: python connect_chatgpt.py run")
        print("Finally add the tunnel in ChatGPT Plugins, if your workspace is eligible.")
        print("Client installed:",bool(command))
        print("Tunnel ID present:",bool(tunnel_id))
        print("Runtime key present:",bool(key))
        print("No user keys, profile data, firewall or remote endpoint changed.")
        return 0
    if not command:
        raise RuntimeError("Install the official tunnel-client with 'python connect_chatgpt.py install'")
    if not tunnel_id.startswith("tunnel_") or not key:
        raise RuntimeError("Set CONTROL_PLANE_TUNNEL_ID and CONTROL_PLANE_API_KEY in your local terminal; do not paste keys into chat")
    if args.action=="init":
        argv=[command,"init","--sample","sample_mcp_stdio_local",
              "--profile",PROFILE,"--tunnel-id",tunnel_id,"--mcp-command",server]
    elif args.action=="doctor":
        argv=[command,"doctor","--profile",PROFILE,"--explain"]
    else:
        argv=[command,"run","--profile",PROFILE]
    return subprocess.call(argv)


if __name__=="__main__":
    try:sys.exit(main())
    except (RuntimeError,OSError) as err:
        print("ERROR:",err,file=sys.stderr);sys.exit(1)

"""Start the local-only FreeRemoteDesktop Studio without a terminal window.

No login autostart, public listener, or remote tunnel is created. Studio must
be started intentionally; only the local user can visit its UI.
"""
from __future__ import annotations
import argparse, json, os, pathlib, subprocess, sys, time, urllib.request, webbrowser
from core import APP

ROOT=pathlib.Path(__file__).resolve().parent
URL="http://127.0.0.1:8899/api/bootstrap"

def running():
    try:
        with urllib.request.urlopen(URL,timeout=1) as reply:
            data=json.load(reply)
            return isinstance(data.get("models"),list) and isinstance(data.get("recipes"),list)
    except (OSError,ValueError,KeyError):
        return False

def start(open_browser=False):
    if running():
        print("Studio already running: http://127.0.0.1:8899")
        if open_browser:webbrowser.open("http://127.0.0.1:8899")
        return
    logs=APP/"logs"
    logs.mkdir(parents=True,exist_ok=True)
    environ={k:v for k,v in os.environ.items() if not any(
        key in k.lower() for key in ("password","api_key","token","secret"))}
    kwargs={}
    if os.name=="nt":
        kwargs["creationflags"]=subprocess.DETACHED_PROCESS | subprocess.CREATE_NEW_PROCESS_GROUP | subprocess.CREATE_NO_WINDOW
    with (logs/"studio.stdout.log").open("a",encoding="utf-8") as out, \
         (logs/"studio.stderr.log").open("a",encoding="utf-8") as err:
        child=subprocess.Popen([sys.executable,str(ROOT/"local_studio.py")],
                               cwd=str(ROOT),stdin=subprocess.DEVNULL,stdout=out,stderr=err,
                               env=environ,close_fds=True,**kwargs)
    for _ in range(20):
        if running():
            print("Studio running at http://127.0.0.1:8899 (pid "+str(child.pid)+")")
            if open_browser:webbrowser.open("http://127.0.0.1:8899")
            return
        if child.poll() is not None:
            raise RuntimeError("Studio exited on launch; see "+str(logs))
        time.sleep(.35)
    print("Studio started but readiness not confirmed. See "+str(logs))

if __name__=="__main__":
    parser=argparse.ArgumentParser()
    parser.add_argument("command",nargs="?",choices=["start","status"],default="start")
    parser.add_argument("--open",action="store_true")
    a=parser.parse_args()
    if a.command=="status":
        print("running" if running() else "not running")
    else:
        start(a.open)

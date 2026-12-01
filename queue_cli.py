"""FreeRemoteDesktop durable task CLI. All mutation decisions occur on this computer."""
from __future__ import annotations
import argparse
import json
import sys
import time

from task_queue import (approve, cancel, fetch, list_tasks, run_loop, run_one,
                        submit, task_events)


def visible(task):
    data = {key: task.get(key) for key in (
        "id", "kind", "state", "workspace", "recipe", "model", "attempts",
        "model_calls", "created_at", "updated_at", "output", "error")}
    if task.get("pending"):
        pending = json.loads(task["pending"])
        data["pending"] = {k: pending.get(k) for k in ("name", "arguments", "decision")}
    return data


def execute(argv=None):
    p = argparse.ArgumentParser(prog="frd-queue", description="Local, resumable model/recipe task queue")
    sub = p.add_subparsers(dest="command", required=True)
    sub.add_parser("list")
    r = sub.add_parser("submit-recipe")
    r.add_argument("recipe")
    r.add_argument("--workspace", required=True)
    r.add_argument("--key", help="Optional idempotency key")
    a = sub.add_parser("submit-agent")
    a.add_argument("prompt")
    a.add_argument("--workspace", required=True)
    a.add_argument("--model", default="qwen2.5-coder:1.5b")
    a.add_argument("--key", help="Optional idempotency key")
    for name in ("show", "approve", "deny", "cancel", "events"):
        sub.add_parser(name).add_argument("id")
    sub.add_parser("run-once")
    worker = sub.add_parser("worker")
    worker.add_argument("--poll", type=float, default=2.0)
    worker.add_argument("--count", type=int, default=0)
    args = p.parse_args(argv)
    if args.command == "list":
        value = [visible(t) for t in list_tasks()]
    elif args.command == "submit-recipe":
        value = visible(submit("recipe", args.workspace, recipe=args.recipe, key=args.key))
    elif args.command == "submit-agent":
        value = visible(submit("agent", args.workspace, prompt=args.prompt,
                               model=args.model, key=args.key))
    elif args.command == "show":
        value = visible(fetch(args.id))
    elif args.command == "events":
        value = task_events(args.id)
    elif args.command in ("approve", "deny"):
        before = visible(fetch(args.id))
        if not before.get("pending"):
            raise ValueError("Task has no pending action")
        print("Local approval request:\n"+json.dumps(before["pending"],indent=2), flush=True)
        if args.command == "approve":
            answer = input("Approve this exact tool action? Type APPROVE: ")
            if answer != "APPROVE":
                raise PermissionError("Approval was not confirmed")
        value = visible(approve(args.id, args.command == "approve"))
    elif args.command == "cancel":
        value = visible(cancel(args.id))
    elif args.command == "run-once":
        row = run_one()
        value = visible(row) if row else {"status":"empty"}
    elif args.command == "worker":
        if args.count < 0:
            raise ValueError("count cannot be negative")
        print("Worker started on this computer. Ctrl+C to stop; jobs remain persisted.", flush=True)
        value = {"processed":run_loop(args.poll,args.count)}
    print(json.dumps(value,indent=2,ensure_ascii=False))
    return 0


if __name__ == "__main__":
    try:
        sys.exit(execute())
    except (ValueError, PermissionError, OSError) as e:
        print(json.dumps({"error": str(e)}), file=sys.stderr)
        sys.exit(1)

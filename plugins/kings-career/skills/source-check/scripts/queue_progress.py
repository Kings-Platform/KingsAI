#!/usr/bin/env python3
"""Progress of a source-queue run: a file next to the queue and one log line per lead.

  start  <queue>                      count the lead files, reset the progress
  begin  <queue> <name>               a validator started on this lead
  finish <queue> <name> <verdict> [detail...]
                                      the lead is done (verdict: api, page-ok, browser-only, login,
                                      not-tech, no-listing, dead, error)
  status <queue>                      print the numbers

The file is `<queue>/.progress.json` (a dot file, so it is never taken for a lead). Everything goes
through the standard library; a second call at the same time is safe because each write replaces
the file whole.
"""
import json, os, sys, time

SKIP = {"results.json"}


def path(queue):
    return os.path.join(queue, ".progress.json")


def load(queue):
    try:
        with open(path(queue), encoding="utf-8") as f:
            return json.load(f)
    except (OSError, ValueError):
        return {"started": time.time(), "total": 0, "running": {}, "done": []}


def save(queue, data):
    tmp = path(queue) + ".tmp%d" % os.getpid()
    with open(tmp, "w", encoding="utf-8") as f:
        json.dump(data, f, ensure_ascii=False, indent=1)
    os.replace(tmp, path(queue))


def leads(queue):
    return [n for n in os.listdir(queue) if n.endswith(".json") and not n.startswith(".") and n not in SKIP]


def summary(data):
    done, total = len(data["done"]), data["total"]
    spent = time.time() - data["started"]
    left = total - done
    eta = " · ~%d min left" % round(spent / done * left / 60) if done and left else ""
    kinds = {}
    for d in data["done"]:
        kinds[d["verdict"]] = kinds.get(d["verdict"], 0) + 1
    by = ", ".join("%d %s" % (n, k) for k, n in sorted(kinds.items()))
    now = ", ".join(sorted(data["running"])) or "-"
    return "[%d/%d] %d min%s · now: %s%s" % (done, total, round(spent / 60), eta, now, " · " + by if by else "")


def main(argv):
    if len(argv) < 3 or argv[1] not in ("start", "begin", "finish", "status"):
        sys.exit(__doc__)
    cmd, queue = argv[1], argv[2]
    data = load(queue)
    if cmd == "start":
        data = {"started": time.time(), "total": len(leads(queue)), "running": {}, "done": []}
    elif cmd == "begin":
        data["running"][argv[3]] = time.time()
    elif cmd == "finish":
        began = data["running"].pop(argv[3], None)
        data["done"] = [d for d in data["done"] if d["name"] != argv[3]]
        data["done"].append({"name": argv[3], "verdict": argv[4], "detail": " ".join(argv[5:]),
                             "seconds": round(time.time() - began) if began else None})
    if cmd != "status":
        save(queue, data)
    if cmd == "finish":
        print("[%d/%d] %s — %s %s" % (len(data["done"]), data["total"], argv[3], argv[4], " ".join(argv[5:])))
    else:
        print(summary(data))


main(sys.argv)

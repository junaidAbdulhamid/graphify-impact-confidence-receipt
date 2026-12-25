"""Standalone synthetic graph impact evidence receipt."""
import json
import sys
from collections import defaultdict, deque

def check(condition, message):
    if not condition:
        raise ValueError(message)

def token(value):
    return isinstance(value, str) and bool(value.strip()) and value.strip() == value

def shape(value, keys):
    return isinstance(value, dict) and set(value) == set(keys)

def paths(reverse, changed, extracted_only):
    # Reverse BFS; each node's stored path is caller -> changed callee.
    found = {changed: None}
    queue = deque([changed])
    while queue:
        callee = queue.popleft()
        for edge in reverse[callee]:
            caller = edge["caller"]
            if caller in found or (extracted_only and edge["confidence"] != "EXTRACTED"):
                continue
            found[caller] = edge
            queue.append(caller)
    return found

def evidence(found, start):
    result = []
    while found[start] is not None:
        edge = found[start]
        result.append(edge)
        start = edge["callee"]
    return result

def audit(data):
    check(shape(data, ["graph_revision","review_revision","nodes","edges","changed"]), "invalid input schema")
    for key in ("graph_revision","review_revision","changed"):
        check(token(data[key]), "invalid revision or changed node")
    nodes = data["nodes"]
    check(isinstance(nodes,list) and nodes and all(token(n) for n in nodes), "invalid nodes")
    check(len(set(nodes)) == len(nodes), "duplicate node")
    known = set(nodes)
    changed = data["changed"]
    check(changed in known, "changed node absent")
    check(isinstance(data["edges"], list), "edges must be array")
    reverse, seen = defaultdict(list), set()
    for e in data["edges"]:
        check(shape(e, ["caller","callee","confidence","source"]), "invalid edge")
        check(all(token(e[k]) for k in e), "invalid edge value")
        check(e["caller"] in known and e["callee"] in known, "unknown edge endpoint")
        check(e["confidence"] in ("EXTRACTED","INFERRED"),"invalid confidence")
        pair = (e["caller"],e["callee"],e["confidence"],e["source"])
        check(pair not in seen, "duplicate edge")
        seen.add(pair)
        reverse[e["callee"]].append(e)
    for edges in reverse.values():
        edges.sort(key=lambda e:(e["caller"],e["confidence"],e["source"]))
    matching = data["graph_revision"] == data["review_revision"]
    all_paths = paths(reverse,changed,False)
    direct_paths = paths(reverse,changed,True)
    rows = []
    for node in sorted(known - {changed}):
        path = None
        if node in direct_paths:
            category = "EXTRACTED_PATH"
            path = evidence(direct_paths,node)
        elif node in all_paths:
            category = "INFERRED_PATH"
            path = evidence(all_paths,node)
        else:
            category = "NO_RECORDED_PATH"
        rows.append({"node":node,"classification":category if matching else "STALE_GRAPH",
                     "snapshot_classification":category,"path":path})
    counts = {k:sum(r["snapshot_classification"] == k for r in rows)
              for k in ("EXTRACTED_PATH","INFERRED_PATH","NO_RECORDED_PATH")}
    status = "READY_FOR_REVIEW" if matching and not counts["INFERRED_PATH"] else "HOLD"
    return {"status":status,"revision_matches":matching,"changed":changed,"snapshot_counts":counts,"rows":rows}

def no_duplicate_keys(pairs):
    result = {}
    for k,v in pairs:
        check(k not in result,"duplicate JSON key")
        result[k] = v
    return result

def main():
    if len(sys.argv)!=2:
        print("Usage: python main.py fixture.json",file=sys.stderr)
        return 2
    try:
        with open(sys.argv[1],encoding="utf-8") as f:
            out=audit(json.load(f,object_pairs_hook=no_duplicate_keys))
    except (ValueError, OSError, RecursionError) as exc:
        print(f"Invalid input: {exc}",file=sys.stderr)
        return 2
    print(json.dumps(out,indent=2))
    return 0 if out["status"]=="READY_FOR_REVIEW" else 1

if __name__=="__main__":
    sys.exit(main())

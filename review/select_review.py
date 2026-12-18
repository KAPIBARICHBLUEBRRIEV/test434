"""Pure selector for Analytics v2. Input/output JSON; no I/O except CLI."""
import json
import sys


def changed(before, after):
    # Only known values for the same relevant input may prove a change.
    unknown = (None, "", "unknown", "UNKNOWN")
    return any(before[k] not in unknown and after[k] not in unknown
               and before[k] != after[k] for k in before.keys() & after.keys())


def select(data):
    components = [c if isinstance(c, str) else c[0] for c in data["components"]]
    slots, slot = data["slots"], data["slot"]
    if not 1 <= slot <= slots or len(set(components)) != len(components):
        raise ValueError("Invalid slot or duplicate component IDs")
    retired = set(data.get("retired", []))
    owned = [c for i, c in enumerate(components) if i % slots == slot-1 and c not in retired]
    if data.get("next") in owned:
        i = owned.index(data["next"])
        owned = owned[i:] + owned[:i]
    order = {c: i for i, c in enumerate(owned)}
    eligible = []
    for c in data["candidates"]:
        if c["component"] not in order or c.get("ready") is not True:
            continue
        kind = c["kind"]
        if kind not in ("pending", "discover", "regression", "followup"):
            raise ValueError("Unknown candidate kind")
        if kind == "regression" and not (
            c.get("trigger") is True or changed(c.get("previous_inputs", {}), c.get("current_inputs", {}))
        ):
            continue
        if c.get("priority", "P3") not in ("P0", "P1", "P2", "P3"):
            raise ValueError("Invalid priority")
        eligible.append(c)
    def rank(c):
        return (c.get("priority", "P3"), order[c["component"]], c["key"])
    pending = [c for c in eligible if c["kind"] == "pending"]
    if pending:
        return min(pending, key=rank)
    urgent = [c for c in eligible if c.get("priority") == "P0" and c.get("immediate_data_loss") is True]
    if urgent:
        return min(urgent, key=rank)
    discovery = [c for c in eligible if c["kind"] == "discover"]
    repeats = [c for c in eligible if c["kind"] in ("regression", "followup")]
    if discovery and (data.get("streak", 0) >= 2 or not repeats):
        return min(discovery, key=rank)
    return min(repeats, key=rank) if repeats else None


if __name__ == "__main__":
    print(json.dumps(select(json.load(sys.stdin)), ensure_ascii=False))

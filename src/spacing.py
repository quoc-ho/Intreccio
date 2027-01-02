"""The Body row and its cut-specific deltas share one disjoint group format."""
import json


def unique(items):
    result = {}
    for key, value in items:
        if key in result:
            raise ValueError(f"Duplicate source key {key!r}")
        result[key] = value
    return result


def groups(path, selected=None):
    """Each left belongs to one row. The rights in that row form a partition."""
    seen = set()
    for lefts, columns in json.loads(path.read_bytes()):
        if not lefts or not columns:
            raise ValueError(f"{path}: empty spacing group")
        for left in lefts:
            if left in seen:
                raise ValueError(f"{path}: repeated left {left}")
            seen.add(left)
        if selected is not None:
            lefts = [a for a in lefts if a in selected]
            if not lefts:
                continue
        row = {}
        for value, rights in columns:
            if type(value) is not int or not value or not rights:
                raise ValueError(f"{path}: empty or invalid adjustment for {lefts[0]}")
            for right in rights:
                if right in row:
                    raise ValueError(f"{path}: repeated pair {lefts[0]} {right}")
                row[right] = value
        for left in lefts:
            yield left, row


def resolve(master, layer=None, selected=None):
    """Return private editable rows. Only this additive layer drops cancellations."""
    rows = {a: row.copy() for a, row in groups(master / 'spacing.json', selected)}
    delta = (layer or master) / 'kerning.json'
    if delta.exists():
        for a, changes in groups(delta, selected):
            row = rows.setdefault(a, {})
            for b, d in changes.items():
                value = row.get(b, 0) + d
                if value:
                    row[b] = value
                else:
                    row.pop(b, None)
    return rows

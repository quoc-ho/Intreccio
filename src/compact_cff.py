"""Share exact Type 2 drawing runs within a face. Never regenerate coordinates."""

from fontTools.cffLib import SubrsIndex
from fontTools.misc.psCharStrings import T2CharString, calcSubrBias, encodeIntT2


def instructions(cs):
    """Find empty-stack boundaries in the static compiler's Type 2 dialect."""
    start = pos = stems = nargs = 0
    while pos < len(cs.bytecode):
        op, operator, pos = cs.getToken(pos)
        if not operator:
            nargs += 1
            continue
        if op in ("hintmask", "cntrmask"):
            stems += nargs // 2
            pos += (stems + 7) // 8
        elif op in ("hstem", "hstemhm", "vstem", "vstemhm"):
            stems += nargs // 2
        elif op.endswith(
            ("moveto", "lineto", "curveto", "linecurve", "curveline", "flex")
        ):
            # Leave the width-bearing command in its caller.
            if start:
                yield start, pos
        elif op != "endchar":
            raise ValueError("Unexpected Type 2 operator " + op)
        start = pos
        nargs = 0
    if pos != len(cs.bytecode):
        raise ValueError("Truncated Type 2 program")


def candidates(data):
    """Suffix intervals give all maximal repeats ending on operator boundaries."""
    words, sizes, offsets, ends = {}, [], [], []
    suffixes = []
    for gid, cs in enumerate(data):
        run = []
        for a, b in instructions(cs):
            if run and a != ends[-1]:
                run = []
            word = cs.bytecode[a:b]
            index = words.setdefault(word, len(words))
            if index == len(sizes):
                sizes.append(len(word))
            run.append(index)
            offsets.append((gid, a))
            ends.append(b)
            # Reverse prefixes are suffixes of the reversed drawing. Limit
            # memory even for very long contours and never cross a hint mask.
            suffixes.append((tuple(run[-64:][::-1]), len(ends) - 1))
    suffixes.sort()
    stack, previous, found = [], (), []
    suffixes.append(((), None))
    for j, (key, _) in enumerate(suffixes):
        depth = 0
        for x, y in zip(previous, key):
            if x != y:
                break
            depth += 1
        start = j - 1
        while stack and stack[-1][0] > depth:
            count, start = stack.pop()
            length = sum(sizes[w] for w in previous[:count])
            # A call normally uses three bytes, the return and INDEX offset four.
            saving = (j - start) * (length - 3) - length - 4
            if saving > 0:
                found.append((saving, count, start, j, length))
        if depth and (not stack or depth > stack[-1][0]):
            stack.append((depth, start))
        previous = key
    for _, count, start, stop, length in sorted(found, reverse=True):
        yield length, [end for _, end in suffixes[start:stop]], count, offsets, ends


def share(font):
    top = font["CFF "].cff.topDictIndex[0]
    data = [top.CharStrings[n] for n in top.charset]
    if hasattr(top.Private, "Subrs") or len(top.GlobalSubrs):
        raise ValueError("Expected unsubroutinized CFF1")
    for cs in data:
        cs.compile()
    taken = set()
    replacements = [[] for _ in data]
    selected = []
    for length, ends, count, offsets, limits in candidates(data):
        used, occurrences = set(), []
        for end in ends:
            span = range(end - count + 1, end + 1)
            if taken.isdisjoint(span) and used.isdisjoint(span):
                occurrences.append(end)
                used.update(span)
        if len(occurrences) * (length - 3) <= length + 4:
            continue
        taken.update(used)
        gid, a = offsets[occurrences[0] - count + 1]
        body = data[gid].bytecode[a : a + length]
        index = len(selected)
        selected.append((len(occurrences), index, body))
        for end in occurrences:
            gid, a = offsets[end - count + 1]
            replacements[gid].append((a, limits[end], index))
        if len(selected) == 32767:
            break
    if not selected:
        return
    # Assign the one-byte operands to the most frequently used calls.
    bias = calcSubrBias(selected)
    slots = sorted(range(len(selected)), key=lambda n: len(encodeIntT2(n - bias)))
    bodies, calls = [None] * len(selected), {}
    for slot, (_, index, body) in zip(slots, sorted(selected, reverse=True)):
        bodies[slot] = T2CharString(bytecode=body + b"\x0b")
        calls[index] = encodeIntT2(slot - bias) + b"\x0a"
    subrs = top.Private.Subrs = SubrsIndex()
    for body in bodies:
        subrs.append(body)
    for cs, changes in zip(data, replacements):
        pos, out = 0, bytearray()
        for a, b, index in sorted(changes):
            if cs.bytecode[a:b] != selected[index][2] or a < pos:
                raise ValueError("Invalid Type 2 substitution")
            out.extend(cs.bytecode[pos:a])
            out.extend(calls[index])
            pos = b
        out.extend(cs.bytecode[pos:])
        cs.setBytecode(bytes(out))

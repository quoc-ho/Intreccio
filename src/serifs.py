"""Parameterized open parts used before the ordinary path expansion."""
import json
from functools import lru_cache
from pathlib import Path


@lru_cache(None)
def profiles():
    return json.loads(Path(__file__).with_name('Serifs.json').read_text(encoding='utf-8'))


@lru_cache(None)
def turns():
    return json.loads(Path(__file__).with_name('Turns.json').read_text(encoding='utf-8'))


def resolve(path):
    """Expand a ledge or bracket in its master's local integer coordinates."""
    if '^' not in path and '~' not in path and '!' not in path:
        return path
    spec = profiles()
    result = []
    words = iter(path.split())
    for token in words:
        if token.startswith('!'):
            x, y = int(next(words)), int(next(words))
            part = iter(turns()[token[1:]].split())
            for op in part:
                result.append(op)
                for _ in range({'L': 1, 'C': 3}[op]):
                    result.extend((str(x + int(next(part))), str(y + int(next(part)))))
            continue
        if token[0] not in '^~':
            result.append(token)
            continue
        key, side = token[1:].split(':')
        x, y = int(next(words)), int(next(words))
        if token[0] == '^':
            # b and c are the corners of the outer edge. A positive height
            # is a foot, a negative one is a head. a and d face the stem.
            profile = spec['ledges'][key]
            height, first, last = profile[:3]
            depth = height if len(profile) == 3 else profile[3]
            if '/' in side:
                side, rounding = side.split('/')
                p, q = map(int, rounding.split(','))
                if abs(p) > 1 or abs(q) > 1:
                    raise ValueError(f'Invalid rounding adjustment in {token}')
                first += p
                last += q
            width = int(next(words))
            if width <= 0 or not height:
                raise ValueError(f'Invalid serif span in {token}')
            end = x + (width if height > 0 else -width)
            points = {'a': (x+first, y+height), 'b': (x, y),
                      'c': (end, y), 'd': (end+last, y+depth)}
            for index, letter in enumerate(side):
                if letter == '*':
                    # The leading point completes a preceding cubic.
                    if index != 0:
                        raise ValueError(f'Misplaced cubic endpoint in {token}')
                    letter = 'a'
                else:
                    result.append('M' if letter.isupper() else 'L')
                result.extend(map(str, points[letter.lower()]))
        else:
            # Mirror the same cubic about the stem and baseline as required.
            # The start of the local frame is the intersection of the two
            # straight edges projected past the curve.
            w, h, u, v = spec['brackets'][key]
            if side not in ('TL', 'TR', 'BL', 'BR'):
                raise ValueError(f'Unknown bracket orientation {side}')
            dx = -1 if side[1] == 'L' else 1
            dy = -1 if side[0] == 'T' else 1
            points = [(x+dx*w, y), (x+dx*(w-u), y), (x, y+dy*v), (x, y+dy*h)]
            if side in ('TR', 'BL'):
                points.reverse()
            result.append('C')
            for point in points[1:]:
                result.extend(map(str, point))
    return ' '.join(result)

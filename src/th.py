"""Draw both crossings of the T bar with the rising h.

Work in the original coordinate system of each ligature. The two exposed
flanks determine the continuation, including any taper. The shoulder,
T foot, left finial and width stay in their individual masters.
"""
from design import q
from family import Part, original, inventory, profile_for


def landmarks(rows):
    # The high shelf is read backwards from the flare to the left serif.
    # Its lower edge runs in the other direction and can be slightly bowed.
    crown, = (i for i in range(1, len(rows)-1)
              if len(rows[i]) == 6 and rows[i][-1] > 640
              and len(rows[i+1]) == 2 and rows[i][-1] == rows[i+1][-1]
              and rows[i][-2] - rows[i+1][-2] > 250)
    shelf, = (i for i in range(1, len(rows)-1)
              if len(rows[i]) == 2 and len(rows[i+1]) == 6
              and 580 < rows[i][-1] < rows[crown][-1]
              and abs(rows[i][-1]-rows[i-1][-1]) < 5
              and rows[i][-2]-rows[i-1][-2] > 70
              and rows[i][-2] > rows[crown+1][-2]+330
              and rows[i+1][-1] < rows[i][-1]-40)
    neck = crown-3
    if [len(r) for r in rows[neck:crown]] != [2, 6, 2]:
        raise ValueError('Check the ascender of the Th ligature')
    return neck, crown, shelf


def extend(a, b, y):
    x0, y0 = a[-2:]
    x1, y1 = b[-2:]
    if abs(y1-y0) < 140:
        raise ValueError('Insufficient exposed stem')
    return [q(x0+(x1-x0)*(y-y0)/(y1-y0)), y]


def construct(rid, spec):
    part, = original(rid)
    old = part.rows
    neck, crown, shelf = landmarks(old)
    bottom, top = old[shelf-1][-1], old[crown][-1]
    cut = inventory()['profiles'][spec['profile']]
    hi, lo = top+cut['right'], top+cut['left']
    if not bottom < top < lo < hi:
        raise ValueError('Invalid Th bar or inclined tip')
    a, b = old[shelf+1:shelf+3]
    right = extend(old[neck-1], old[neck], hi)
    tip = [right, extend(a,b,lo), extend(a,b,top)]
    foot = extend(a,b,bottom)
    out, refs = [], []
    for i, row in enumerate(old):
        if i == neck:
            refs.append((len(out),len(out)+3,'h ascender and cut'))
            out.extend(tip)
        elif i == shelf:
            refs.append((len(out),len(out)+2,'level bar into h stem'))
            out.append(foot)
        elif not (neck < i <= crown or i == shelf+1):
            if i == shelf-1 and len(row) == 6:
                # Where the old bar rose, take out the last fraction
                # of its rise at the tangent of the entering bracket.
                row = [*row[:3],bottom,*row[-2:]]
            out.append(row)
    key = profile_for(spec['profile'])
    return [Part(out, 'Th ligature', (*part.parents, key),
                 tuple((key,a,b,label) for a,b,label in refs))]


def remap(hint, old):
    """Follow the two old flare removals without dropping the T's hint masks."""
    neck, crown, shelf = landmarks(old)
    def position(i):
        return i-int(i > crown)-int(i > shelf+1)
    out = dict(hint, commands=len(old)-2)
    masks = []
    for i, kind, stems in hint.get('masks', []):
        # The crest active on the old flare still serves the free left
        # finial. Use the bar itself on the new through stem.
        if neck < i < crown and kind == 'hint':
            continue
        if i == crown and kind == 'hint' and masks and masks[-1][1:] == [kind,stems]:
            continue
        masks.append([position(i),kind,stems])
    if masks:
        out['masks'] = masks
    if 'flex' in hint:
        out['flex'] = {str(position(int(i))):v for i,v in hint['flex'].items()}
    return out

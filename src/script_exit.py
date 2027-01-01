"""Lower sweep into the hairline of script v and w.

One falling and one rising cubic flank the low point of the flick.
The exit direction follows the tangent of the original rounded tip.
Keep the two operator slots and the extremum that the CFF hint touches.
"""
from math import sqrt
from fontTools.misc.bezierTools import calcCubicBounds


def construct(rows, spec):
    right = max(row[-2] for row in rows)
    matches = []
    for i in range(2, len(rows)-1):
        sweep, tip, cap = rows[i-1:i+2]
        if len(sweep)!=6 or len(tip)!=2 or len(cap)!=6:
            continue
        run = tip[0]-sweep[-2]
        rise = tip[1]-sweep[-1]
        if (23 < run < 45 and 1 < rise < 8 and 0 < right-tip[0] < 25
                and cap[0] > tip[0] and cap[1] > tip[1]
                and 0 <= sweep[5]-sweep[3] <= 1):
            matches.append(i)
    if len(matches)!=1:
        return []
    i, = matches
    a, b, c, d = rows[i-2:i+2]
    start = a[-2:]
    x, y = b[-2:]
    end, height = c
    run = end-x
    down = (b[1]-start[1])/(b[0]-start[0])
    up = (d[1]-height)/(d[0]-end)
    if not (down < 0 < up):
        return []
    low = calcCubicBounds(start,b[:2],b[2:4],b[4:])[1]
    # A longer flick begins its lift further back, following the bolder
    # v and the single-sweep script variants of w.
    x -= spec['shift']*run
    # Intersect the outer tangents with the low horizontal. Keep the
    # control polygon strictly convex throughout both halves.
    left = start[0]+(low-start[1])/down
    right = end+(low-height)/up
    approach = min(b[0]-start[0], (x-start[0])*.5,
                   (left-start[0])*spec['descent'])
    turn = spec['return']*run
    h = start[1]+approach*down
    k = height-turn*up
    if not (left < x < right and low < min(h,k)):
        return []
    # Equal curvature at a level extremum requires handle lengths in
    # the ratio of the square roots of the two control heights.
    ratio = sqrt((h-low)/(k-low))
    reach = min((x-start[0])*spec['reach'], (x-left)*.88,
                (right-x)*.88*ratio, (end-x)*.34*ratio)
    first, last = start[0]+approach, end-turn
    if not (first < x-reach < x < x+reach/ratio < last):
        return []
    b[:] = [first,h,x-reach,low,x,low]
    c[:] = [x+reach/ratio,low,last,k,end,height]
    return [(i-1,i+1,'hairline under the script exit')]

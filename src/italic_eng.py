"""Build italic ŋ with this cut's n body and j descender."""
from family import Part, linked, bounds
from ligatures import contact
from penwork import load, fixed, stem, hook
from fontTools.misc.roundTools import otRound


def construct(rid,spec):
    n, = linked(spec['base'])
    z = n.rows
    inward,outward = contact(z)
    # Both stem edges leave n's native shoulder at their original points.
    # Keep the difference in width from j symmetric through the hook.
    src = spec['bank'] + '.j'
    d = load()[src]
    at = stem(d)
    left, right = z[inward-1], z[outward]
    a = left[-2] - at(left[-1])[0]
    b = right[0] - at(right[1],1)[0]
    if abs(b-a)>5 or len(left)!=6 or len(z[outward+1])!=6:
        raise ValueError('Check donor widths at the n shoulder of '+rid)
    origin = fixed((a+b)/2)
    pen = stem(dict(d,left=d['left']+a-origin,width=d['width']+b-a))
    tail = [[fixed(x+origin) if i%2==0 else x for i,x in enumerate(row)]
            for row in hook(pen,d['hook'])]
    # Align both tangent handles around the long straight section.
    inner = left[:2]+[fixed(origin+pen(left[3])[0])]+left[3:]
    outer = z[outward+1]
    outer = [fixed(origin+pen(outer[1],1)[0])]+outer[1:]
    rows = z[:inward-1]+[inner]+tail+[right,outer]+z[outward+2:]
    source,axis = 'Writing.json#'+src,'Writing.json#axis'
    finish = inward + len(tail)
    labels = ((spec['base'],0,inward,'n stem and inner shoulder'),
              (source,inward,finish,'j hook fitted to n'),
              (axis,inward-1,finish+2,'shaft and shoulder tangencies'),
              (spec['base'],finish,len(rows),'n shoulder, entry and foot'))
    return [Part(rows,'descending n',(*n.parents,source,axis),labels)]


def hints(parts):
    """Use the two shoulder heights and the actual thickness of the hook."""
    p, = parts
    z = p.rows
    i,j = contact(z)
    low = min(r[-1] for r in z)
    # The inside low is the first horizontal turn of the descender.
    inside = next(r[-1] for r in z[i:j] if len(r)==6 and r[-1]==r[3] and r[-1]<0)
    crown = max(r[-1] for r in z)
    eye = max(r[-1] for r in z[:i])
    if not low<inside<0<eye<crown:
        raise ValueError('Check eng stem levels')
    band = lambda a,b:[otRound(a),otRound(b)-otRound(a)]
    shaft = band(z[i-1][-2],z[j][-2])
    return dict(h=[band(low,inside),[21,-21],band(eye,crown)],
                v=[shaft],commands=len(z))


def fit(face,names,adjustments,first):
    """Use n's incoming space where its entry projects toward the neighbor.

    Keep the extra room already provided for descenders. The dedicated
    fraction rules are applied separately to both n and eng.
    """
    from family import inventory
    case = inventory()['bindings'].get(face+'/eng',{})
    if case.get('method')!='italic eng':
        return
    model = case['base'].split('/')[1]
    for left in names:
        if left=='fraction':
            continue
        row = adjustments.get(left,{})
        goal = first(left,model)+row.get(model,0)-first(left,'eng')
        if goal>row.get('eng',0):
            adjustments.setdefault(left,{})['eng']=goal

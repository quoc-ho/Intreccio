"""Preserve the drawn return of Ŋ and the live stem hints of N, I and small I."""
from family import Part, linked, original, q, build
from letters import diagonal
from components import matching
from fontTools.misc.roundTools import otRound

def shaft(rows, after):
    """Find the straight edge rising out of the bottom right of the letter."""
    candidates = [i for i in range(after+1, len(rows)-1)
                  if len(rows[i])==2 and rows[i][-1]-rows[i-1][-1] > 120
                  and 3*abs(rows[i][-2]-rows[i-1][-2]) < rows[i][-1]-rows[i-1][-1]]
    if len(candidates)!=1:
        raise ValueError('Check outer right shaft of Eng')
    return candidates[0]

def construct(rid, spec):
    """N supplies the counters, thin strokes and serifs. Keep the Ŋ hook."""
    model, = linked(spec['base'])
    form, = original(rid)
    n,i = diagonal(model.rows)
    e,j = diagonal(form.rows)
    r,s = shaft(n,i),shaft(e,j)
    hook = e[j:s]
    if len(hook[0])!=2 or len(hook[-1])!=6 or min(a[-1] for a in hook)>-150:
        raise ValueError('Check Eng return in '+rid)
    # Continue the exact outer line through the final control of the hook.
    # Uprights already meet. The cursive shapes differ by about one unit.
    x,y = n[r-1][-2:]
    u,v = n[r]
    at = lambda h:q(x+(u-x)*(h-y)/(v-y))
    last = hook[-1]
    aligned = last[:2]+[at(last[3]),last[3],at(last[5]),last[5]]
    if max(abs(a-b) for a,b in zip(last,aligned))>2:
        raise ValueError('Realign the Eng return in '+rid)
    # Keep the inner landing, preserving both the weight of the hook and the
    # original space between the hook and the descending heavy diagonal.
    rows = n[:i]+hook[:-1]+[aligned]+n[r:-1]
    end = i+len(hook)
    tags = ((spec['base'],0,i,'N left stem, head and foot'),
            (form.id,i,end,'Eng diagonal landing and hook'),
            (spec['base'],end,len(rows)+1,'N right stem, head and diagonal'))
    return [Part(rows,'descending N',(*model.parents,*form.parents),tags)]

def hints(face,g,parts,source):
    """Translate the live base hints and locate masks by their on-curve points."""
    donor = {'Eng':'N','Iogonek':'I','iogonek.sc':'i.sc'}[g]
    parent, = build(face+'/'+donor)
    child, = parts
    def head(z):
        y = max(r[-1] for r in z)
        return min(r[-2] for r in z if r[-1]==y),y
    a,b = head(parent.rows)
    x,y = head(child.rows)
    dx,dy = otRound(x-a),otRound(y-b)
    just = source[donor]
    ys = {otRound(r[-1]) for r in child.rows}
    xs = {otRound(r[-2]) for r in child.rows}
    h = matching([[a+dy,b] for a,b in just['h']],ys)
    v = matching([[a+dx,b] for a,b in just['v']],xs)
    if len(h)!=2 or not v:
        raise ValueError('Check shared serifs and stems in '+face+'/'+g)
    if donor!='N' and just.get('masks'):
        # Regular small I uses a ghost over the left cut. Keep its transitions
        # on the same segments even when the hook inserts extra commands.
        masks = []
        for slot,kind,active in just['masks']:
            point = parent.rows[slot][-2:]
            found, = [k for k,r in enumerate(child.rows)
                      if r[-2:]==[point[0]+dx,point[1]+dy]]
            masks.append([found,kind,active])
        if not masks[0][0]==0 or masks!=sorted(masks):
            raise ValueError('Check small I head order')
        return dict(commands=len(child.rows),masks=masks,
                    h=[[a+dy,b] for a,b in just['h']],v=v)
    if donor=='N':
        low = min(r[-1] for r in child.rows)
        inside = next(r[-1] for r in child.rows if len(r)==6 and r[-1]==r[3] and r[-1]<-150)
        if not low<inside<-150:
            raise ValueError('Check Eng hook thickness in '+face)
        h.insert(0,[otRound(low),otRound(inside)-otRound(low)])
    return dict(commands=len(child.rows),h=h,v=v)

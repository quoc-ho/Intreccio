"""Probe named Design.json features without modifying any file.

For each probe, compare the dependency closure with an independent,
unfiltered expansion of every master, alias and fitted construction.
"""
from collections import defaultdict
from hashlib import sha256
from pathlib import Path
import json
import sys

ROOT=Path(__file__).resolve().parents[1]
sys.path[:0]=[str(ROOT/'src'),str(ROOT/'workshop')]
import design
import sources
import family
import tree
import relations


def edges(data):
    faces,pool,spans=data[:3]
    forward=defaultdict(set)
    for key,refs in spans.items():
        forward[key].update(r[0] for r in refs)
    relations.register(forward,{},pool)
    relations.register_fields(forward,spans)
    for face,chars in faces.items():
        for glyph,(_,parts) in chars.items():
            forward[face+'/'+glyph].update(p[0] for p in parts)
    users=defaultdict(set)
    for dst,refs in forward.items():
        for key in refs:users[key].add(dst)
    return users


def reach(users,key):
    queue=[key]
    seen=set()
    while queue:
        s=queue.pop()
        if s not in seen:
            seen.add(s)
            queue.extend(users.get(s,()))
    return seen


def expand():
    import weight_axes
    weight_axes.frame.cache_clear()
    family.original.cache_clear()
    family.build.cache_clear()
    sources.contour.cache_clear()
    return tree.tree()


def records(data):
    faces,pool=data[:2]
    hashes={k:sha256(repr(z).encode()).digest() for k,z in pool.items()}
    return {f+'/'+g:(w,tuple((hashes[s],x,y) for s,x,y in parts))
            for f,gs in faces.items() for g,(w,parts) in gs.items()}


PROBES=[
    ('scriptExit.Regular','shift',.02),
    ('scriptExit.Bold','shift',.02),
    ('relation.raised','along',.04),
    ('tip.RegularHook','return',.02),
    ('heel.BoldItalic','shelfDrop',1),
    ('heel.BoldItalic','reach',.01),
    ('branch.BoldItalic','ratio',.02),
    ('entry.RaisedBoldItalicV','entry',.01),
    ('roll.BoldItalic.vw','reach',.01),
    ('scriptShoulder.Bold','arm',.012),
    ('scriptLeg.Bold','ratio',.012),
    ('notch.RaisedItalic','lean',.005),
    ('spine.QuestionAlt','inset',.003),
    ('ear.SansG','depth',.025),
    ('loop.BoldSansG','slope',.015),
    ('pairedArm.Italic','arm',.06),
    ('fork.BoldSansY','ease',.04),
    ('hook.Italic','reach',.015),
    ('shelf.MonoB','reach',.01),
    ('wave.RaisedItalic','reach',.012),
    ('handTurn.knuckle','pull',.025),
    ('nablaTurn.foot','reach',.025),
    ('counter.MonoStem','fall',.025),
    ('counter.MonoStem','inset',.025),
    ('counter.MonoStem','right',.025),
    ('foot.BoldAE','stem',.015),
    ('alternateScript.RisingLoop','inset',.05),
    ('counter.SlashedBold','entry',.015),
    ('Caption.Regular.O','offset',1),
    ('Body.Regular.u','offset',1),
    ('Display.Bold.U','offset',1),
    ('return.Display.Bold.U','depth',.012),
    ('pairedArm.Bold','arm',.025),
    ('pairedArm.UpperBold','stem',.025),
    ('four.OldstyleBold','reach',.02),
    ('four.OldstyleEyeBold','reach',.02),
]


def run(output=None):
    data=expand()
    users=edges(data)
    ref=records(data)
    del data
    library=design.read('Design.json')
    horns=sources.load('Horns.json')
    snapshot=json.dumps([library,horns])
    rows=[]
    for key,field,step in PROBES:
        recipe=horns[key] if key in horns else library['profiles'][key]
        initial=recipe[field]
        prefix='Horns.json#' if key in horns else 'Design.json#profiles#'
        token=prefix+key
        if token+'#'+field in users:token+='#'+field
        expected=reach(users,token)&ref.keys()
        try:
            recipe[field]=[initial[0]+step,initial[1]] if field=='offset' else initial+step
            current=records(expand())
            assert ref.keys()==current.keys()
            diff={name for name in current if current[name]!=ref[name]}
        finally:
            recipe[field]=initial
        print(key,field,len(expected),len(diff),flush=True)
        rows.append(dict(profile=key,parameter=field,delta=step,expected=sorted(expected),actual=sorted(diff)))
        assert expected and diff==expected,(key,expected-diff,diff-expected)
    assert json.dumps([library,horns])==snapshot and records(expand())==ref
    if output:Path(output).write_text(json.dumps(dict(placements=len(ref),probes=rows,restored=True),indent=2))
    print(len(ref),'glyphs restored')

if __name__=='__main__':run(*sys.argv[1:])

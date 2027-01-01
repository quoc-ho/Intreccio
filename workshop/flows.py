"""Identify continuous curved boundaries without adding on-curve points.

Runs are cyclic. A long straight or a distinct turn delimits an interval,
including when the interval crosses the starting point of the contour.
These are inferred reading aids. The authoring graph never consumes them.
"""
from functools import lru_cache
from math import atan2,degrees
from detail import edges,row
from tree import svg


def tangent(arc):
    return next((p-arc[0] for p in arc[1:] if p!=arc[0]),0j)


def bend(e,f):
    v=-tangent(e[::-1]).conjugate()*tangent(f)
    if not v:return 180
    return degrees(atan2(v.imag,v.real))


@lru_cache(maxsize=40000)
def intervals(rows):
    a=list(edges(list(rows)))
    if len(a)<2:return ()
    limits=[]
    for i,(cmd,z) in enumerate(a):
        last=a[i-1][1]
        if (abs(bend(last,z))>=18 or
            any(len(q)==2 and abs(q[-1]-q[0])>45 for q in (z,last))):
            limits.append(i)
    if not limits:limits=[0]
    groups=[]
    for j,i in enumerate(limits):
        stop=limits[(j+1)%len(limits)]
        if stop<=i:stop+=len(a)
        seq=(a+a)[i:stop]
        if not any(len(z)==4 for k,z in seq):continue
        if len(seq)==1 and abs(seq[0][1][0]-seq[0][1][-1])<90:continue
        pts=[p for _,curve in seq for p in curve]
        left,right=min(p.real for p in pts),max(p.real for p in pts)
        low,high=min(p.imag for p in pts),max(p.imag for p in pts)
        if max(right-left,high-low)<66:continue
        start=seq[0][1][0]
        out=[row([start])]+[row(z[1:]) for k,z in seq]
        joins=[abs(bend(u[1],v[1])) for u,v in zip(seq,seq[1:])]
        entry=bend(a[i-1][1],seq[0][1])
        exit_turn=bend(seq[-1][1],a[stop%len(a)][1])
        groups.append((out,[k for k,_ in seq],(left,low,right,high),
                       tuple(round(v,3) for v in (entry,max(joins,default=0),exit_turn))))
    return groups


def flow_role(root,role,box,span):
    """Use the parent drawing to help name a sweep. Opt for a location
    when the sweep does not uniquely identify a functional element."""
    l,b,r,t=box
    left,low,right,high=span
    w,h=r-l,t-b
    if not w or not h:return 'turn'
    cy=((low+high)*.5-b)/h
    cx=((left+right)*.5-l)/w
    up=high-low
    side=right-left
    vertical='upper' if cy>.62 else 'lower' if cy<.38 else 'middle'
    flank='left' if cx<.40 else 'right' if cx>.60 else 'central'
    if role.startswith('upper tone'):return 'accent curve'
    if role=='counter boundary':return 'counter return' if side<.8*w else 'counter sweep'
    if role.startswith('mark') or ' mark' in role or role=='dot':return 'accent curve' if role!='dot' else 'dot boundary'
    if role.startswith('enclosure'):return 'frame curve'
    if root in ('O','o','0','Ο','ο') and up>.72*h and side>.70*w:return 'bowl sweep'
    if root in ('p','P','b','B','D','R','d','q') and up>.31*h and side>.34*w:
        return (('upper' if cy>=.54 else 'lower')+' lobe sweep') if root=='B' and up<.75*h else 'bowl sweep'
    if root in ('U','u') and low< b+.22*h and side>.39*w:return 'lower return'
    if root in ('n','m','h') and side>.19*w and up>.17*h and high>b+.52*h:
        return flank+' shoulder' if root=='m' else 'shoulder'
    if root in ('s','S') and up>.54*h and side>.40*w:return 'spine and return'
    if root in ('C','c','G','e') and up>.50*h and side>.38*w:return 'open bowl sweep'
    if root in ('J','j','y') and low<b+.10*h and side>.28*w:return 'descending turn'
    return vertical+' '+flank+' curve'


def candidates(z,meaning,role,box):
    root=meaning['base']
    if role.startswith('enclosed '):root=role[9:]
    if role.startswith('base '):root=role[5:]
    if meaning['kind'] in ('fraction','Roman numeral','letter group'):root=''
    for coords,indices,span,jumps in intervals(tuple(map(tuple,z))):
        name=flow_role(root,role,box,span)
        yield name,indices,svg(coords,False),jumps

"""Check single combining accents and protected contexts in all Math cuts.

Run python tests/raw_accents.py build/otf after the family build.
"""
from functools import lru_cache
from math import ceil, floor
from pathlib import Path
import sys

from fontTools.pens.boundsPen import BoundsPen
from fontTools.ttLib import TTFont
import uharfbuzz as hb


def check(path):
    tt = TTFont(path)
    font = hb.Font(hb.Face(path.read_bytes()))
    glyphs = tt.getGlyphSet()
    table = tt["MATH"].table.MathGlyphInfo.MathTopAccentAttachment
    axes = {g: r.Value for g,r in zip(table.TopAccentCoverage.glyphs, table.TopAccentAttachment)}

    @lru_cache(None)
    def box(glyph):
        pen = BoundsPen(glyphs)
        glyphs[glyph].draw(pen)
        return pen.bounds

    def shape(text, size, script, enabled=True):
        b = hb.Buffer()
        b.add_str(text)
        b.guess_segment_properties()
        b.script = script
        hb.shape(font, b, {"ssty": size, "mark": enabled})
        return [(tt.getGlyphName(g.codepoint), p.x_advance, p.x_offset, p.y_offset)
                for g, p in zip(b.glyph_infos, b.glyph_positions)]

    n = 0
    for script, size in (("latn",0), ("grek",0), ("math",0), ("math",1), ("math",2)):
        for seq in ("x̂","y̌","X̂","Y̌","α̂","β̌","Γ̂","Δ̌","𝑥̂","𝑦̌","𝛼̂","𝛽̌","x̣"):
            text = "⟨"+seq+"⟩"
            run = shape(text, size, script)
            old = shape(text, size, script, False)
            assert run[:2] == old[:2] and run[3:] == old[3:]
            _, (g,w,_,_), (m,mw,x,y), _ = run
            assert (m,mw) == old[2][:2] and mw == 0
            l,b,r,t = box(g)
            a,u,c,v = box(m)
            above = seq[-1] != "\u0323"
            center = round((floor(l)+ceil(r))/2)
            axis = axes.get(g,center) if above else center
            assert w+x+axes.get(m,0) == axis, (path,script,size,seq,run)
            assert (u+y-t if above else b-v-y) >= 52
            assert 0 <= x+w+a < x+w+c <= w
            n += 1

        # A narrow iota needs the spare sidebearings of both neighbours.
        # Check true clearance after pairing and preserve the MATH axis.
        for text in ("⟨ι̂⟩", "⟨ι̌⟩", "⟨l̂⟩", "+ι̂+"):
            run = shape(text, size, script)
            old = shape(text, size, script, False)
            assert run[:2] == old[:2] and run[3:] == old[3:]
            (p,pw,px,_), (g,w,_,_), (m,mw,x,y), (q,_,qx,_) = run
            assert (m,mw) == old[2][:2] and mw == 0
            assert w+x+axes.get(m,0) == axes[g], (path,script,size,text,run)
            a,u,c,v = box(m)
            assert u+y-box(g)[3] >= 53
            assert w+x+a - (box(p)[2]+px-pw) >= 12
            assert box(q)[0]+qx - (x+c) >= 12
            n += 1

        # Wide accents borrow at most 37 per side. Only the marked
        # base gains advance, retaining a real attachment on its axis.
        for text in ("+ι⃜+", "×i⃜÷", "=l⃡=", "±ι⃨−", "⊕ι͍⊕", "∑a⃜∏", "→𝑖⃜←"):
            run = shape(text, size, script)
            old = shape(text, size, script, False)
            (p,pw,px,_), (g,w,bx,by), (m,mw,x,y), (q,_,qx,_) = run
            assert run[0] == old[0] and run[3] == old[3]
            assert (m,mw) == old[2][:2] and mw == 0
            assert g == old[1][0] and by == old[1][3]
            l,b,r,t = box(g)
            a,u,c,v = box(m)
            above = text[2] not in ("⃨", "͍")
            center = round((floor(l)+ceil(r))/2)
            axis = axes.get(g,center) if above else center
            shift = axis-axes.get(m,0)
            nominal = tt["hmtx"][g][0]
            left = max(0, -floor(a)-shift-37)
            right = max(0, ceil(c)+shift-nominal-37)
            assert (w,bx) == (old[1][1]+left+right, old[1][2]+left), (path,text,run)
            assert w+x-bx == shift, (path,script,size,text,run)
            assert (u+y-t if above else b-v-y) >= 52
            assert w+x+a - (box(p)[2]+px-pw) >= 12
            assert box(q)[0]+qx - (x+c) >= 12
            n += 1
        for text in ("ι⃜", "ι⃜+", "+ι⃜", "Tι⃜+", "+ι⃜T", "𝑓ι⃜+", "+ι⃜𝑓",
                     "+ι⃜́+", "+ι⃥⃜+", "+ι⃜+⃥", "+⃥ι⃜+", "+ι⃜ι⃜+"):
            assert shape(text,size,script) == shape(text,size,script,False), (path,text,size)

        # A missing, tight or overhanging neighbour cannot grant extra room.
        for text in ("ι̂", "ι̂⟩", "⟨ι̂", "Tι̂⟩", "⟨ι̂T", "𝑓ι̂⟩", "⟨ι̂𝑓", "⟨ι̂́⟩"):
            assert shape(text,size,script) == shape(text,size,script,False), (path,text,size)

        # Fit the inside of the actuarial angle around one duration.
        # Its right leg belongs at the right flank, never over a stem.
        for text in ("⟨M⃧⟩","⟨W⃧⟩","⟨Μ⃧⟩","+n⃧+","=𝑛⃧=","×5⃧÷","±υ⃧−"):
            run = shape(text, size, script)
            old = shape(text, size, script, False)
            (p,pw,px,_), (g,w,bx,by), (m,mw,x,y), (q,_,qx,_) = run
            assert run[0] == old[0] and run[3] == old[3]
            assert (m,mw) == old[2][:2] and mw == 0 and m.startswith('uni20E7.')
            assert g == old[1][0] and by == old[1][3]
            a,u,c,v = box(m)
            l,b,r,t = box(g)
            assert w+x-bx >= r+52 and w+x-bx+a <= l+1, (path,text,run)
            assert v+y-t >= 102 and y < t
            assert w+x+a - (box(p)[2]+px-pw) >= 12
            assert box(q)[0]+qx - (x+c) >= 12
            n += 1
        for text in ("W⃧","W⃧+","Tι⃧+","+ι⃧T","+ι⃧́+","+ι⃧+⃥","x̂́","x̣̂","β̣̌","x̂ᷦ","x̍̂","x̍̍́","ά","𝑓t̂𝑓","𝒇ι̌𝒇","TAVo𝑓αΓΔ"):
            assert shape(text,size,script) == shape(text,size,script,False), (path,text,size)
    print(path.stem, n, "positions and protected contexts checked")


if __name__ == "__main__":
    paths = sorted(Path(sys.argv[1]).glob("IntreccioMath*-Regular.otf"))
    assert len(paths) == 4
    for path in paths:
        check(path)

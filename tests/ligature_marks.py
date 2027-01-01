"""Shape and measure ligatures carrying separate combining marks."""
import argparse
import csv
import io
from pathlib import Path

import uharfbuzz as hb
from fontTools.pens.boundsPen import BoundsPen
from fontTools.pens.recordingPen import RecordingPen
from fontTools.ttLib import TTFont


def proof(path):
    f = TTFont(path)
    if f.flavor:
        f.flavor = None
        stream = io.BytesIO()
        f.save(stream)
        contents = stream.getvalue()
    else:
        contents = path.read_bytes()
    font = hb.Font(hb.Face(contents))
    gs = f.getGlyphSet()
    order = f.getGlyphOrder()
    cmap = {g: chr(c) for c,g in f.getBestCmap().items()}
    sub, = [s for k in f["GPOS"].table.LookupList.Lookup for t in k.SubTable
            for s in [getattr(t,"ExtSubTable",t)] if type(s).__name__ == "MarkLigPos"]
    table = sub.LigatureArray
    assert len(table.LigatureAttach) == 16
    actual, direct, positions, smallest = 0, 0, 0, 1e5
    covered = set()
    bounds = {}
    for name in sub.LigatureCoverage.glyphs + sub.MarkCoverage.glyphs:
        pen = BoundsPen(None)
        gs[name].draw(pen)
        bounds[name] = pen.bounds
    for n, lig in zip(sub.LigatureCoverage.glyphs, table.LigatureAttach):
        text = n.replace("_","")
        assert len(text) == len(lig.ComponentRecord)
        left, bottom, right, top = bounds[n]
        for mark, r in zip(sub.MarkCoverage.glyphs, sub.MarkArray.MarkRecord):
            u,v,w,z = bounds[mark]
            assert mark in cmap
            assert r.Class in (0,1,3,4)
            for comp in lig.ComponentRecord:
                a = comp.LigatureAnchor[r.Class]
                x = a.XCoordinate - r.MarkAnchor.XCoordinate
                y = a.YCoordinate - r.MarkAnchor.YCoordinate
                gap = max(y+v-top,bottom-y-z,x+u-right,left-x-w)
                if mark=="uni20E7":
                    pen = RecordingPen()
                    gs[mark].draw(pen)
                    pts = [p[0] for _, p in pen.value[:-1]]
                    xb,yb = pts[4]
                    assert pts==[(w,v),(w,z),(u,z),(u,yb),(xb,yb),(xb,v)]
                    gap = min(y+yb-top,x+xb-right)
                assert gap > 0,(path,n,mark,gap)
                smallest = min(gap,smallest)
                positions += 1
            # A mark following the full input targets its last component.
            for txt in [text]+([cmap[n]] if n in cmap else []):
                buf = hb.Buffer()
                buf.add_str(txt+cmap[mark])
                buf.guess_segment_properties()
                hb.shape(font,buf,{"liga": True, "dlig": True, "mark": True})
                names = [order[i.codepoint] for i in buf.glyph_infos]
                if names != [n,mark]:
                    # A precomposed letter may prevent the substitution.
                    assert txt == text,(txt,mark,names)
                    continue
                p,q = buf.glyph_positions
                got = (p.x_advance + q.x_offset - p.x_offset, q.y_offset-p.y_offset, q.x_advance)
                assert got == (x,y,0),(n,txt,mark,got,(x,y,0))
                if txt == text:
                    covered.add(n)
                    actual += 1
                else:
                    direct += 1
    assert covered == set(sub.LigatureCoverage.glyphs), set(sub.LigatureCoverage.glyphs)-covered
    assert direct == 5*len(sub.MarkCoverage.glyphs)
    return len(covered),positions,actual,direct,round(smallest,3)


if __name__=="__main__":
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--out", type=Path, default=Path(__file__).resolve().parents[1]/"build")
    parser.add_argument("--web", action="store_true")
    args = parser.parse_args()
    import sys
    writer = csv.writer(sys.stdout,lineterminator="\n")
    writer.writerow(["font","ligatures","anchors_tested","shaped_sequences","encoded_sequences","least_gap"])
    for t in sorted((args.out/"otf").glob("Intreccio*.otf")):
        if "Math" in t.name:
            continue
        result = proof(t)
        if args.web:
            assert result == proof(args.out/"web"/(t.stem+".woff2"))
        writer.writerow([t.name,*result])
        sys.stdout.flush()

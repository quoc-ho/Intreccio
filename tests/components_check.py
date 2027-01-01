"""Check the expanded static builds against the final correction layer.

Usage: python tests/components_check.py build [previous-build]
Optional comparison uses the prior build under its own root with an otf directory.
"""
import json
import sys
from pathlib import Path
from fontTools.ttLib import TTFont
from fontTools.pens.recordingPen import RecordingPen

DATA = Path(__file__).resolve().parents[1] / "src" / "Components"
POOL = json.loads((DATA / "Contours.json").read_text())
sys.path.insert(0,str(DATA.parent))
from parts import expand
from clearance import check as verify_clearance, read_pairs, remove_verified
from design import construct
from crossings import make,recipes
from family import inventory,build,transform
from sources import placements,contour,load
POOL={k:construct("Components/Contours.json#"+k,expand(v))[0] for k,v in POOL.items()}
BUILD = Path(sys.argv[1])
BASE = Path(sys.argv[2]) if len(sys.argv)>2 else None


def outline(gs, glyph):
    p = RecordingPen()
    gs[glyph].draw(p)
    contours = []
    for op, points in p.value:
        if op == "moveTo":
            contours.append([])
        if op != "closePath":
            contours[-1].append([n for pt in points for n in pt])
    return contours


def check(path):
    name = path.stem
    face = BUILD / "otf" / (name + ".otf")
    edited = json.loads(path.read_text())
    tt = TTFont(face, checkChecksums=2)
    verify_clearance(tt,name)
    gs = tt.getGlyphSet()
    names = tt.getGlyphOrder()
    active={rid.split('/',1)[1] for rid in inventory()['bindings'] if rid.startswith(name+'/')}
    for g in active:
        assert outline(gs,g)==[p.rows for p in build(name+'/'+g)], (name,g,'family recipe mismatch')
    if name.endswith('-BoldItalic') and 'thorn.sc' in active:
        # Read real CFF edges, independently of the design recipe.
        from fontTools.misc.roundTools import otRound
        chars=tt['CFF '].cff.topDictIndex[0].CharStrings
        def fitted(g):
            cs=chars[g]
            cs.decompile()
            p=cs.program
            assert p.count('hstem')==p.count('vstem')==1 and 'hintmask' not in p,(name,g)
            args=p[:p.index('hstem')]
            from itertools import accumulate
            return list(accumulate(args[len(args)%2:]))
        levels=fitted('thorn.sc')
        shaft=fitted('i.sc')
        rows,=outline(gs,'thorn.sc')
        assert len(levels)==8 and len(shaft)==4,name
        assert levels[1]-levels[0]==shaft[1]-shaft[0] and levels[-1]-levels[-2]==shaft[-1]-shaft[-2],name
        ends={otRound(r[-1]) for r in rows}
        flats={otRound(b[-1]) for a,b in zip(rows,rows[1:]) if len(b)==2 and a[-1]==b[-1]}
        assert set(levels)<=ends and set(levels[::2]) & flats and {min(ends),max(ends)}<=flats,name
        assert set(levels)==flats|{otRound(r[-1]) for r in rows if len(r)==6 and r[-1]==r[-3]},name
    if 'Q.swsh' in active:
        # Preserve the white space of the donor independently of how the
        # outside union is segmented. Compare the compiled CFF contours.
        def counter(glyph):
            from outlines import path
            holes=[z for z in outline(gs,glyph) if path([z]).clockwise]
            assert len(holes)==1,(name,glyph,len(holes))
            return holes[0]
        assert counter('Q.swsh')==counter('O'), (name,'swash entered O counter')
    def check_changes(glyph, result, before, positions):
        # Authored Design bindings can also update a placed contour that
        # has no Components override. Resolve every changed slot, including
        # the other slots of a partially replaced glyph. Keep undeclared
        # edits to those slots a hard failure.
        assert len(result) == len(before), (name, glyph, 'shape count')
        if result == before:
            return
        paths = placements(name, glyph)[1]
        for i in positions:
            if before[i] == result[i]:
                continue
            src, x, y, *_ = paths[i]
            tokens = contour(src)[1]
            ranges = [(a,b) for owner, a, b, _ in tokens if owner.startswith('Turns.json#')]
            if any(k.startswith('Horns.json#') for k,_,_,_ in tokens):
                if any(tag=='stem and return' for *_,tag in tokens):
                    assert sum(tag=='stem and return' for *_,tag in tokens)==1
                else:
                    assert len(result[i])==len(before[i]),(name,glyph,i)
                    assert sum(tag=='outer bowl' for *_,tag in tokens)==2
            elif ranges and src not in load('Design.json')['bindings']:
                assert len(before[i]) == len(result[i]), (name, glyph, i, 'resegmented')
                # Only the commands actually owned by the shared turn
                # may differ. Verify their exact expansion below.
                for j, (a,b) in enumerate(zip(before[i], result[i])):
                    assert a == b or any(lo <= j < hi for lo,hi in ranges), (name, glyph, i, j)
            elif src not in load('Design.json')['bindings']:
                # A single full stop can occur at two or twelve origins.
                # Prove reuse, local placement and footprint against the
                # prior drawing before accepting a changed dot.
                from family import bounds
                count = {'asciidieresis': 2, 'uni23F0': 12}.get(glyph)
                assert count and sum(p[0] == src for p in paths) == count, (name,glyph,i,src,'unexpected change')
                assert len(result[i]) == 5 and all(len(z)==6 for z in result[i][1:])
                assert max(abs(a-b) for a,b in zip(bounds(before[i]),bounds(result[i]))) <= 2
            assert transform(contour(src)[0], x, y) == result[i], (name,glyph,i,src,'construction mismatch')

    if BASE:
        prior = TTFont(BASE / "otf" / face.name)
        ps = prior.getGlyphSet()
        assert prior.getGlyphOrder() == names
        for tag in ("cmap", "GSUB", "GDEF", "MATH", "kern", "name"):
            if tag in prior or tag in tt:
                if tag == "MATH":
                    from delimiter_metrics import compare
                    compare(prior, tt)
                elif tag == "GSUB" and "Math" not in name and prior.reader[tag] != tt.reader[tag]:
                    # Rebuild only the previous c2sc mapping for alternate
                    # capital sharp S. Require the complete resulting GSUB.
                    expected = prior[tag]
                    table = expected.table
                    changes = 0
                    for feature in table.FeatureList.FeatureRecord:
                        if feature.FeatureTag != "c2sc":
                            continue
                        for index in feature.Feature.LookupListIndex:
                            for st in table.LookupList.Lookup[index].SubTable:
                                mapping = getattr(st, "mapping", {})
                                if mapping.get("uni1E9E.ss02") == "uni1E9E.c2sc":
                                    mapping["uni1E9E.ss02"] = "germandbls.sc.ss02"
                                    changes += 1
                    assert changes == 1 and expected.compile(prior) == tt.reader[tag], (name, tag)
                else:
                    assert prior.reader[tag] == tt.reader[tag], (name, tag)
        # The source compiler positions mark anchors from glyph bounds.
        # Check the dedicated clearance classes, then compare all prior
        # positioning lookups, including every original kern pair.
        if "GPOS" in prior and prior.reader["GPOS"] != tt.reader["GPOS"]:
            def fixed_positions(font):
                # Work on the decoded table. Later comparisons read the unchanged binary reader.
                table = font["GPOS"]
                for lookup in table.table.LookupList.Lookup:
                    kind = lookup.LookupType
                    if kind == 9:
                        kind = lookup.SubTable[0].ExtensionLookupType
                    if kind in (4, 5):
                        lookup.SubTable = []
                return table.compile(font)
            if 'Math' in name and 'mark' not in {r.FeatureTag for r in prior['GPOS'].table.FeatureList.FeatureRecord}:
                # Reverse only the verified contextual single-mark route.
                from math_accents import remove_checked
                remove_checked(tt)
            if len(tt['GPOS'].table.LookupList.Lookup)==len(prior['GPOS'].table.LookupList.Lookup)+1:
                remove_verified(tt,name)
            elif name+'/i.sup' in inventory()['bindings'] and inventory()['bindings'][name+'/i.sup']['method']=='raised i':
                # Compare the complete, verified pair lookup to its older
                # version. Only the new entry of the raised i may differ.
                old=prior['GPOS'].table.LookupList.Lookup
                current=tt['GPOS'].table.LookupList.Lookup
                assert len(old)==len(current) and old[-2].LookupFlag==current[-2].LookupFlag==8
                previous=read_pairs(old[-2])
                present=read_pairs(current[-2])
                assert all(present.get(k)==d for k,d in previous.items()), name
                assert all(b=='i.sup' for a,b in present.keys()-previous.keys()), name
                current[-2]=old[-2]
            assert fixed_positions(prior) == fixed_positions(tt), name
        for g in names:
            assert prior["hmtx"][g][0] == tt["hmtx"][g][0], (name, g)
            if g not in active and g not in edited and g not in recipes()['placements'][name]:
                if prior["CFF "].cff.topDictIndex[0].CharStrings[g].bytecode != tt["CFF "].cff.topDictIndex[0].CharStrings[g].bytecode:
                    result = outline(gs, g)
                    check_changes(g, result, outline(ps, g), range(len(result)))
    for g, (replace, parts) in edited.items():
        if g in active:continue
        result = outline(gs, g)
        if g in recipes()['placements'][name]:
            assert list(make(name,g)[0].values())==result,(name,g)
            continue
        assert len(parts) == len(result), (name, g)
        for i, part in enumerate(parts):
            if not part:
                if BASE:
                    check_changes(g, result, outline(ps, g), [i])
                continue
            key, x, y = part
            if key.startswith("@"):
                raw = contour("Shared.json#" + key[1:])[0]
            else:
                raw = POOL[key]
            target = [[a + (x if j % 2 == 0 else y) for j, a in enumerate(row)]
                      for row in raw]
            assert target == result[i], (name, g, i, "drawing differs")
    if "Math" not in name and (BUILD / "web").exists():
        web = TTFont(BUILD / "web" / (name + ".woff2"))
        for tag in ("CFF ", "cmap", "hmtx", "GPOS", "GSUB"):
            if tag in tt:
                assert tt.reader[tag] == web.reader[tag], (name, tag)
    print(name, len(names), len(edited), flush=True)
    return len(names), len(edited)


if __name__ == "__main__":
    masters = sorted(DATA.glob("Intreccio*.json"))
    assert len(masters) == 20
    from multiprocessing import Pool
    with Pool(3) as pool:
        counts = pool.map(check, masters)
    print("Checked", sum(n for n, m in counts), "glyphs including", sum(m for n, m in counts), "updated entries")

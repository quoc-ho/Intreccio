"""Small reproducible cases for row ownership, zeros and lookup filtering."""
from pathlib import Path
import sys
import tempfile
import unittest
import json
from fontTools.otlLib.builder import buildLookup, buildPairPosGlyphs, buildPairPosClassesSubtable, buildValue
import uharfbuzz as hb
sys.path.insert(0, str(Path(__file__).resolve().parents[1] / 'src'))
from compact import mark_tables, optical_tables
from clearance import read_pairs
from spacing import resolve, unique
from layout_equivalence import calls
from position_runs import shape


class Packing(unittest.TestCase):
    def test_first_match_and_margin_reader(self):
        ids = dict(a=0, b=1, c=2, d=3)
        def value(v):
            return buildValue({'XAdvance': v}), None
        first = buildPairPosGlyphs({('a', 'b'): value(0), ('a', 'c'): value(-3)}, ids)
        fallback = buildPairPosClassesSubtable({(('a',), ('b', 'c')): value(-18)}, ids)
        late = buildPairPosGlyphs({('a', 'd'): value(-27)}, ids)
        lookup = buildLookup(first + [fallback] + late)
        self.assertEqual(read_pairs(lookup), {('a', 'c'): -3})
        tables = optical_tables({'a': {'b': -18, 'c': -18}}, ids, first)
        self.assertEqual(read_pairs(buildLookup(tables)), {('a', 'c'): -3})

    def test_groups(self):
        with tempfile.TemporaryDirectory() as tmp:
            p = Path(tmp)
            row = [['a', 'b'], [[4, ['c', 'd']]]]
            (p/'spacing.json').write_text(json.dumps([row]))
            (p/'kerning.json').write_text(json.dumps([[['a'], [[-4, ['d']]]]]))
            self.assertEqual(resolve(p), {'a': {'c': 4}, 'b': {'c': 4, 'd': 4}})
            (p/'kerning.json').write_text(json.dumps([row, row]))
            self.assertRaises(ValueError, resolve, p)
            self.assertRaises(ValueError, unique, [('a', 1), ('a', 2)])

    def test_two_lookahead_roles(self):
        ids = dict(a=0, b=1, c=2, d=3, e=4)
        rules = {'a': [('b','c',1), ('b','d',1), ('c','b',2)]}
        refs = {1: 5, 2: 6}
        self.assertEqual(calls(list(mark_tables(rules, refs, ids))),
                         {('a','b','c'): 5, ('a','b','d'): 5, ('a','c','b'): 6})
        rules['a'].append(('b','c',2))
        with self.assertRaises(ValueError):
            list(mark_tables(rules, refs, ids))

    def test_math_overlay_margins(self):
        # The Math margin calculation must read the same winning pair as GPOS.
        font = hb.Font(hb.Face((folder/'IntreccioMath-Regular.otf').read_bytes()))
        for text, level, advance, dx, dy in [
                ("\U0001D6AA\u0336", 0, 541, -269, -43),
                ("\U0001D73B\u0334", 1, 512, -248, -89),
                ("\U0001D73B\u0336", 1, 537, -273, -146),
                ("\U0001D73B\u0334", 2, 526, -246, -89),
                ("\U0001D73B\u0336", 2, 551, -271, -146)]:
            base, mark = shape(font, text, {"ssty": level}, "Math")
            self.assertEqual((base[2], *mark[2:]), (advance, 0, 0, dx, dy))

    def test_live_kerning(self):
        font = hb.Font(hb.Face((folder/'Intreccio-Regular.otf').read_bytes()))
        for text, delta in [('tj', 0), ('t̄j', -3), ('Tr', -112), ('city', 3),
                            ('Tr̄', -8), ('T̄r̄', 47)]:
            on, off = (sum(v[2] for v in shape(font, text, {'kern': k})) for k in (1, 0))
            self.assertEqual(on-off, delta, text)


if __name__ == '__main__':
    folder = Path(sys.argv.pop(1)) if len(sys.argv) > 1 else Path('build/otf')
    unittest.main()

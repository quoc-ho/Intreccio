"""Verify the prime series in each compiled optical Math face.

Run with the otf directory as the first argument.
"""
from itertools import product
from pathlib import Path
import sys

import uharfbuzz as hb
from fontTools.pens.recordingPen import RecordingPen
from fontTools.ttLib import TTFont


def partitions(group, count):
    """Enumerate every encoding with the same number of strokes."""
    if count == 0:
        yield ''
        return
    for size, glyph in enumerate(group[:count], 1):
        for tail in partitions(group, count - size):
            yield glyph + tail


def check(path):
    font = TTFont(path)
    glyphs = font.getGlyphSet()
    hbfont = hb.Font(hb.Face(path.read_bytes()))
    em = font['head'].unitsPerEm
    hbfont.scale = (em, em)

    def run(text, script, style, kern=True):
        buf = hb.Buffer()
        buf.add_str(text)
        buf.guess_segment_properties()
        buf.script = script
        hb.shape(hbfont, buf, {'kern': kern, 'ssty': style})
        assert len(buf.glyph_infos) == len(text)
        pieces = []
        x = 0
        for i, pos in zip(buf.glyph_infos, buf.glyph_positions, strict=True):
            assert i.codepoint
            pen = RecordingPen()
            glyphs[font.getGlyphName(i.codepoint)].draw(pen)
            pieces.extend((cmd, [(u + x + pos.x_offset, v + pos.y_offset)
                                  for u, v in pts]) for cmd, pts in pen.value)
            x += pos.x_advance
        return x, pieces

    for style, script in product(range(3), ('math', 'latn', 'DFLT')):
        for group in ('′″‴⁗', '‵‶‷'):
            for count, char in enumerate(group, 1):
                expected = run(char, script, style, False)
                for text in partitions(group, count):
                    assert run(text, script, style) == expected, (path, text, style, script)
            for first, second in product(group, repeat=2):
                text = first + second
                count = group.index(first) + group.index(second) + 2
                assert run(text, script, style) == run(group[0] * count, script, style)
        for text in ('′‵', '‵′', '″‶', '‶″', "''", '’’', '𝑥′', '′𝑥'):
            assert run(text, script, style) == run(text, script, style, False)
    print(path.stem, 'prime spacing verified')


if __name__ == '__main__':
    for optical in ('Caption', '', 'Subhead', 'Display'):
        check(Path(sys.argv[1]) / ('IntreccioMath' + optical + '-Regular.otf'))


"""Proof the text fit after substitution, including the turn into a diagonal."""

from io import BytesIO
from pathlib import Path
import sys
from unicodedata import normalize

from fontTools.ttLib import TTFont
import uharfbuzz as hb

from pairs import positioned

# Final advances with kern enabled minus disabled, in design units.
# The columns follow the optical ranges of the package.
COLUMNS = ('Caption', '', 'Subhead', 'Display')
EXPECTED = {
    'Regular': {
        'Tr': (-86, -112, -122, -127),
        'ty': (-1, 4, 9, 15),
        'tw': (3, 8, 13, 18),
        'tv': (4, 9, 14, 19),
        'fty': (14, 13, 18, 18),
        'city': (-2, 3, 8, 14),
        'Tř': (-48, -49, -51, -52),
    },
    'Bold': {
        'Tr': (-86, -109, -119, -123),
        'ty': (-2, 3, 7, 11),
        'tw': (1, 6, 10, 12),
        'tv': (1, 6, 10, 12),
        'fty': (13, 12, 16, 20),
        'city': (-5, 0, 4, 8),
        'Tř': (-28, -29, -31, -32),
    },
    'Italic': {
        'Tr': (-57, -70, -78, -82),
        'ty': (-30, -30, -30, -30),
        '“W': (46, 48, 47, 46),
        'Re': (31, 33, 33, 30),
        'Ru': (-2, 1, 3, 9),
    },
    'BoldItalic': {
        'Tr': (-60, -70, -78, -85),
        'ty': (-27, -27, -27, -27),
        '“W': (69, 71, 70, 69),
        'Re': (42, 48, 53, 54),
        'Ru': (16, 19, 25, 27),
    },
}


def check(path, style, column):
    font = TTFont(path, recalcTimestamp=False)
    font.flavor = None
    data = BytesIO()
    font.save(data)
    live = hb.Font(hb.Face(data.getvalue()))

    def difference(word, **features):
        on = positioned(live, word, features)
        off = positioned(live, word, dict(features, kern=False))
        assert [v[0] for v in on] == [v[0] for v in off]
        return [a[1] - b[1] for a, b in zip(on, off)]

    for word, targets in EXPECTED[style].items():
        observed = sum(difference(word))
        assert observed == targets[column], (path, word, observed, targets[column])
    for word in ('Trần', 'Trường', 'Trịnh', 'Truyện', 'Trial', 'Trust', 'Troy'):
        assert difference(word)[0] == EXPECTED[style]['Tr'][column]
    for word in ('Trần', 'Třinec', 'tỷ lệ', 'tý', 'tỵ', 'công ty', 'tùy ý', 'Rừng'):
        assert positioned(live, word, {}) == positioned(live, normalize('NFD', word), {})
    assert [font.getGlyphName(v[0]) for v in positioned(live, 'Th', {})] == ['T_h']
    assert [font.getGlyphName(v[0]) for v in positioned(live, 'fty', {})] == ['f_t', 'y']
    assert difference('city')[2] == difference('ty')[0]
    assert difference('fifty', liga=False)[-2] == difference('ty')[0]
    if 'Italic' not in style:
        # Check a raw accent, intervening marks and their attached positions.
        # Compare the FIRST advance with its isolated pair in the same context.
        wide = (31, 72, 84, 96)[column]
        overline = (90, 128, 138, 145)[column]
        separated = (64, 108, 117, 124)[column]
        for plain, marked, amount in (
            ('Tr', 'Tr\u0310', wide),
            ('Tŗ', 'Tŗ\u0305', overline),
            ('Ṫr', 'Ṫr\u0304', separated),
            ('Tr\u0323', 'Tr\u0323\u0304', separated),
            ('Ṫr\u0323', 'Ṫr\u0323\u0304', separated),
            ('Tr', 'Tr\u0323', 0),
        ):
            assert difference(marked)[0] - difference(plain)[0] == amount, (path, marked)
            assert positioned(live, marked, {})[-1][1] == 0
        for vowel in 'yýỳỷỹỵŷÿȳ':
            assert difference('t' + vowel)[0] == difference('ty')[0]
    else:
        # T + r cedilla has no inherited allowance for a following macron.
        # With a below mark between r and the macron the old triple cannot match.
        for base, addition in (('Tŗ', (64, 92, 104, 122)), ('Tr\u0323', (80, 108, 120, 136))):
            marked = base + '\u0304'
            assert difference(marked)[0] - difference(base)[0] == addition[column], (path, marked)
            assert positioned(live, marked, {})[-1][1] == 0
        # The i loses its dot before the caron. A raw dot on the T interrupts
        # the inherited allowance, so test the actual substituted glyph.
        marked = 'Ṫi\u030c'
        ids = [font.getGlyphName(r[0]) for r in positioned(live, marked, {})]
        assert ids == ['T', 'uni0307', 'dotlessi', 'uni030C'], (path, ids)
        extra = difference(marked)[0] - difference('Ṫı')[0]
        assert extra == (18, 44, 54, 68)[column], (path, extra)
        # A below-only interruption leaves less space than a mark on T.
        assert difference('Ty̦̅')[0] - difference('Ty̦')[0] == (16, 46, 60, 68)[column]
    if 'Italic' not in style:
        for hook in ('f', 'ff'):
            assert (difference(hook + '̇v̆')[0] - difference(hook + '̇v')[0]
                    == (46, 42, 32, 0)[column])
    high = (72, 100, 110, 116) if 'Italic' in style else (24, 54, 66, 76)
    assert difference('Ṫı̅')[0] - difference('Ṫı')[0] == high[column]
    return len(EXPECTED[style])


def run(root):
    count = 0
    for i, cut in enumerate(COLUMNS):
        for style in EXPECTED:
            for folder, ext in [('otf', '.otf'), ('web', '.woff2')]:
                count += check(root / folder / ('Intreccio' + cut + '-' + style + ext), style, i)
    print(count, 'effective text checks plus ligatures, contexts and normalized accents')


if __name__ == '__main__':
    if not __debug__:
        raise RuntimeError('Run with assertions enabled')
    run(Path(sys.argv[1]) if sys.argv[1:] else Path(__file__).resolve().parents[1] / 'build')

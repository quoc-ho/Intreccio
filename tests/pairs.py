"""Shape glyph-ID test pairs through HarfBuzz without substitutions."""
from io import BytesIO

from fontTools.ttLib.tables._c_m_a_p import CmapSubtable
import uharfbuzz as hb


def mapped(t):
    del t["GSUB"]
    # Use the supplementary private plane for the full math inventory.
    large=len(t.getGlyphOrder())>0x1900
    sub=CmapSubtable.newSubtable(12 if large else 4)
    sub.platformID,sub.platEncID,sub.language=3,10 if large else 1,0
    origin=0xf0000 if large else 0xe000
    sub.cmap={origin+i:name for i,name in enumerate(t.getGlyphOrder())}
    t["cmap"].tables=[sub]
    data=BytesIO()
    t.save(data)
    return hb.Font(hb.Face(data.getvalue()))

def positioned(font, text, features):
    b=hb.Buffer()
    b.add_str(text)
    b.direction='ltr'
    b.script='Latn'
    b.language='vi'
    hb.shape(font,b,features)
    return tuple((i.codepoint,p.x_advance,p.y_advance,p.x_offset,p.y_offset)
                 for i,p in zip(b.glyph_infos,b.glyph_positions))

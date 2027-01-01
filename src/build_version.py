"""Build identity shared by the fonts, sample sources and release checks."""
from datetime import datetime, timezone
from hashlib import sha256
from io import BytesIO
from pathlib import Path
import re
import struct
from urllib.parse import quote

from fontTools.ttLib import TTFont

# Internal comparison label only. Real builds use the CLI label or UTC.
REFERENCE = "unreleased"


def resolve(value=None):
    if value is None:
        return datetime.now(timezone.utc).strftime("%Y-%m-%dT%H:%M:%SZ")
    if not value or not value.isprintable() or value != value.strip():
        raise ValueError("Pass a nonempty printable version without surrounding whitespace")
    return value


def revision(version):
    """Return the two integers used in the WOFF2 header and the 16.16 revision."""
    # Keep Intreccio's existing x.yzz convention for representable release tags.
    match = re.fullmatch(r"[vV]?([0-9]{1,5})\.([0-9])(?:\.([0-9]{1,2}))?(?:[-+].+)?", version)
    if match and int(match[1]) <= 32767:
        return int(match[1]), 100 * int(match[2]) + int(match[3] or 0)
    # A source identifier has no numeric ordering. Never interpret a hash as a number.
    return 0, 0  # An unnumbered development build, never a release claim.


def fields(version, psname):
    major, minor = revision(version)
    numeric = f"{major}.{minor:03d}"
    # OpenType name 5 requires a numeric version. Retain every character of
    # the caller's label, including the leading v of a tag.
    plain_tag = version == f"{major}.{minor // 100}"
    label = f"Version {version}" if plain_tag else f"Version {numeric}; {version}"
    unique = f"{version};INCH;{psname}"
    # CFF's String INDEX is byte based. The Windows names carry full Unicode.
    cff = version if version.isascii() else quote(version, safe="/+")
    return label, unique, cff, float(numeric)


def stamp(font, version):
    names = font["name"]
    label, unique, cff, number = fields(version, names.getDebugName(6))
    names.setName(label, 5, 3, 1, 0x409)
    names.setName(unique, 3, 3, 1, 0x409)
    font["CFF "].cff.topDictIndex[0].version = cff
    font["head"].fontRevision = number


def web_header(stream, version):
    # fontTools normally copies the *binary fraction* of the fixed-point
    # head revision. This family uses the three decimal digits instead.
    stream.seek(0)
    if stream.read(4) != b"wOF2":
        raise ValueError("Expected a WOFF2 header")
    stream.seek(24)
    stream.write(struct.pack(">HH", *revision(version)))


def check_stamp(font, version, psname):
    names = font["name"]
    label, unique, cff, number = fields(version, psname)
    assert names.getDebugName(6) == psname
    assert names.getDebugName(5) == label, psname
    assert names.getDebugName(3) == unique, psname
    assert font["CFF "].cff.topDictIndex[0].version == cff, psname
    assert abs(font["head"].fontRevision - number) <= 1 / 131072, psname
    if font.flavor == "woff2":
        assert (font.flavorData.majorVersion, font.flavorData.minorVersion) == revision(version)


def reference_digest(path, version):
    """Validate the live version, then undo only its fields on an in-memory copy."""
    path = Path(path)
    with TTFont(path, recalcBBoxes=False, recalcTimestamp=False, checkChecksums=2) as font:
        assert font.flavor == ("woff2" if path.suffix == ".woff2" else None)
        check_stamp(font, version, path.stem)
        if version == REFERENCE:
            return sha256(path.read_bytes()).hexdigest()
        stamp(font, REFERENCE)
        buf = BytesIO()
        font.save(buf)
        if font.flavor == "woff2":
            web_header(buf, REFERENCE)
        return sha256(buf.getvalue()).hexdigest()


def tex_declaration(version):
    """Never execute a user-supplied tag as a TeX or Lua program."""
    if re.fullmatch(r"[-A-Za-z0-9.:/+]+", version):
        return r"\def\IntreccioVersion{" + version + "}"
    # LuaTeX catcode table -2 produces literal characters, even for %, #, _ and braces.
    points = ",".join(str(ord(c)) for c in version)
    return r"\edef\IntreccioVersion{\directlua{tex.sprint(-2,utf8.char(" + points + "))}}"

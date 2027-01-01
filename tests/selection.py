"""Check actual NFSS choices in the LuaLaTeX log, including the switch points."""
from pathlib import Path
from math_spacing import check_probes
import re
import shutil
import subprocess
import sys
from tempfile import TemporaryDirectory

STYLES = ("Regular", "Italic", "Bold", "BoldItalic")
EXPECTED = {"7": "Caption", "8.49": "Caption", "8.5": "", "12.99": "",
            "13": "Subhead", "19.99": "Subhead", "20": "Display", "30": "Display"}


def check(root, option, math, base=None):
    with TemporaryDirectory() as name:
        work = Path(name)
        body = "body" in option.split(",") or "bodyonly" in option.split(",")
        paths = root.glob("*.otf")
        for font in paths:
            if not body or font.stem.split("-")[0] in ("Intreccio", "IntreccioMath"):
                shutil.copyfile(font, work / font.name)
        shutil.copy(root / "intreccio.sty", work)
        shutil.copy(Path(__file__).with_suffix(".tex"), work)
        tex = r"\PassOptionsToPackage{" + option + "}{intreccio}" if option else ""
        if base:
            tex += r"\def\basept{" + base + "}"
        tex += r"\input{selection.tex}"
        result = subprocess.run(["lualatex", "-halt-on-error", "-interaction=nonstopmode",
                                 "-jobname=probe", tex], cwd=work, text=True,
                                stdout=subprocess.PIPE, stderr=subprocess.STDOUT)
        if result.returncode:
            print(result.stdout[-2600:])
            result.check_returncode()
        check_probes(work / "probe.pdf", work)
        text = (work / "probe.log").read_text()
        actual = re.findall(r"^CUT/([0-9.]+)/\[([^]]+)\]", text, re.M)
        expected = [(size, "Intreccio" + ("" if body else cut) + "-" + style + ".otf")
                    for size, cut in EXPECTED.items() for style in STYLES]
        assert actual == expected, (option, actual)
        equation = re.findall(r"^EQUATION/\[([^]]+)\]", text, re.M)
        assert equation == [f"IntreccioMath{math}-Regular.otf"], (option, base, equation)
        print(f"{option or 'automatic'} at {base or '10'} pt: {len(actual)} selections, {equation[0]}", flush=True)


if __name__ == "__main__":
    directory = Path(sys.argv[1])
    for mode, face, size in [("", "", None), ("", "Caption", "8"), ("", "Subhead", "14"),
                             ("", "Display", "24"), ("body", "", "24"),
                             ("bodyonly,displaymath", "", None), ("opticals,bodymath", "", "24"),
                             ("captionmath", "Caption", None), ("subheadmath", "Subhead", None),
                             ("displaymath", "Display", None)]:
        check(directory, mode, face, size)

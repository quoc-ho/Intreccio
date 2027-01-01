"""Create both offline glyph readers and regenerate the construction catalogue."""
import argparse
from pathlib import Path
import subprocess
import sys

ROOT = Path(__file__).resolve().parents[1]


def run(script, *args, log=None):
    print("Running", script, flush=True)
    with (cat / (log or (script + ".log"))).open("w") as out:
        path = ROOT / ("review" if script in {"generate", "enlarged"} else "workshop") / (script + ".py")
        subprocess.run([sys.executable, path, *args], check=True, stdout=out)


if __name__ == "__main__":
    p = argparse.ArgumentParser(description=__doc__)
    p.add_argument("--before", type=Path, help="optional earlier build with otf/ and web/")
    p.add_argument("--after", type=Path, default=ROOT / "build")
    p.add_argument("--out", type=Path, default=ROOT / "work")
    args = p.parse_args()
    work = args.out.resolve()
    after = args.after.resolve()
    before = (args.before or args.after).resolve()
    for root in [before, after]:
        if not (root / "otf/Intreccio-Regular.otf").exists():
            p.error(f"Build the full family first. Cannot find fonts under {root}")
    cat = work / "catalogue"
    m = cat / "measurements"
    m.mkdir(parents=True, exist_ok=True)
    a, b = work / "before.pkl", work / "after.pkl"
    data, reader = work / "data.json", work / "Review.html"
    for tool in ["geometry", "normals"]:
        base = ROOT / "workshop" / tool
        subprocess.run(["g++", "-O3", "-std=c++17", "-fPIC", "-shared",
                        base.with_suffix(".cpp"), "-o", base.with_suffix(".so")], check=True)
    run("tree", b)
    run("validate", b, after, log="compiled-check.log")
    if before == after:
        a = b
    else:
        run("baseline", before, after, a)
    run("scan", b, m / "final.csv")
    run("turns", b, m / "joins.csv")
    run("landmarks", b, cat)
    run("spans", b, cat)
    run("normals", b, cat)
    run("relative", work)
    run("junctions", b, cat)
    run("layout", before, after, cat)
    run("reconcile", a, b, cat)
    run("catalogue", before, after, a, b, cat, data)
    run("construction_index", b, cat)
    run("roles", after, cat)
    run("generate", data, reader)
    run("reader_check", reader, after, cat)
    print(reader)
    run("enlarged", work, "--otf", after / "otf")
    print(work / "enlarged-review.html")

"""Package native-unit SVG paths and a catalogue into one offline reader.

The catalogue producer emits one instance per line. Reading this format as
a stream avoids holding several copies of the entire drawing pool in RAM.
"""
import base64
import gzip
import hashlib
import io
import json
from pathlib import Path
import sys

HERE = Path(__file__).resolve().parent


def compact(x):
    return json.dumps(x, ensure_ascii=False, separators=(',', ':'), allow_nan=False)


def encode_row(r, f):
    for field in ("parts", "similar", "uses", "findings"):
        r.setdefault(field, [])
    assert len(set(p["id"] for p in r["parts"])) == len(r["parts"]), r["id"]
    # Conservative relocation. Even lossless resegmentation prompts a check.
    content = [r["name"], r["unicode"], f["upm"], r["aw"],
               r["b"] if r["a"] is None else r["a"],
               sorted([p["id"], p["part"], p["source"], p["path"]]
                      for p in r["parts"])]
    r["fingerprint"] = hashlib.sha256(compact(content).encode()).hexdigest()
    return compact(r).encode()


def package(data, filename, profiles=None):
    header = {k:v for k,v in data.items() if k != 'rows'}
    if profiles is not None and profiles.exists():
        header['profiles']=json.loads(profiles.read_bytes())
    faces = {f["id"]: f for f in header["faces"]}
    assert len(faces) == len(header["faces"])
    ids, seen = set(), set()
    payload = io.BytesIO()
    with gzip.GzipFile(fileobj=payload, mode='wb', compresslevel=4, mtime=0) as out:
        out.write(compact(header)[:-1].encode()+b',"rows":[')
        for r in data['rows']:
            out.write(b'\n,' if ids else b'\n')
            assert r["id"] not in ids, r["id"]
            ids.add(r["id"])
            key = (r["logical"], r["face"])
            assert key not in seen, key
            seen.add(key)
            out.write(encode_row(r,faces[r["face"]]))
        assert ids
        out.write(b'\n]}')
    app = (HERE / "Review.html").read_text(encoding="utf8")
    head, tail = app.split("<!-- source-only -->", 1)
    app = head + tail.split("<!-- /source-only -->", 1)[1].lstrip("\n")
    app = app.replace("/*CSS*/", (HERE / "review.css").read_text(encoding="utf8"))
    app = app.replace("/*JS*/", (HERE / "review.js").read_text(encoding="utf8"))
    pre,post=app.replace('id="data"','id="data" data-rows="lines"').split("PAYLOAD")
    with Path(filename).open("wb") as output:
        output.write(pre.encode())
        output.write(base64.b64encode(payload.getbuffer()))
        output.write(post.encode())
    print(f"{len(ids):,} instances, {len(faces)} faces, {len(set(k[0] for k in seen)):,} pages. {filename}")


def row_stream(first, stream):
    yield json.loads(first)
    for raw in stream:
        line=raw.strip()
        if line==b']}':
            if stream.read().strip():
                raise ValueError('Unexpected content after rows')
            return
        if not line.startswith(b','):
            raise ValueError('Expected comma-delimited row')
        yield json.loads(line[1:])
    raise ValueError('Incomplete inventory')


def generate(src, filename):
    with Path(src).open('rb') as stream:
        first=stream.readline().strip()
        head, sep, row = first.partition(b',"rows":[')
        if sep and row.startswith(b'{"id":') and stream.peek(1).startswith(b','):
            data = json.loads(head+b'}')
            data['rows'] = row_stream(row,stream)
        else:
            stream.seek(0)
            data=json.load(stream)
        profiles = Path(src).parent / "catalogue/profiles.json"
        package(data, filename, profiles)


if __name__ == '__main__':
    if len(sys.argv) != 3:
        raise SystemExit("python review/generate.py INPUT.json OUTPUT.html")
    generate(sys.argv[1],sys.argv[2])

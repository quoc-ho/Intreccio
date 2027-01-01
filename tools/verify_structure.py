"""Rebuild the catalogue, adjudicate it and verify shared constructions offline."""
from pathlib import Path
from hashlib import sha256
import argparse, json, os, subprocess,sys
os.environ.setdefault("SOURCE_DATE_EPOCH","1798502400")
from release import check_files
ROOT=Path(__file__).resolve().parents[1]

def run():
    ap=argparse.ArgumentParser(description=__doc__)
    ap.add_argument('--after',type=Path,default=ROOT/'build',help='Approved complete family built by build.py')
    ap.add_argument('--out',type=Path,default=ROOT/'structural-work')
    ap.add_argument('--jobs',type=int,default=2)
    a=ap.parse_args()
    if not __debug__ or os.environ.get('PYTHONOPTIMIZE'):ap.error('Enable Python assertions.')
    work=a.out.resolve();fonts=a.after.resolve()
    if work.exists() and any(work.iterdir()):ap.error('Use a new output directory to keep earlier evidence intact.')
    if not 1<=a.jobs<=8:ap.error('Use one to eight workers.')
    baseline=ROOT/'tests/fonts.sha256'
    seal=sha256(baseline.read_bytes()).hexdigest()
    check_files(fonts)
    cat=work/'catalogue'
    data=work/'after.pkl'
    trial=work/'propagation'
    trial.mkdir(parents=True)
    def command(path,*args):
        print('Checking',path,flush=True)
        subprocess.run([sys.executable,str(ROOT/path),*map(str,args)],check=True,cwd=ROOT)
    command('tools/review.py','--after',fonts,'--out',work)
    command('workshop/continuity.py',data,cat)
    command('workshop/interpret.py',data,cat,fonts)
    command('tests/placements.py')
    command('workshop/isolate.py',data,cat,trial)
    command('workshop/sensitivity.py',data,trial)
    command('tests/crown_limits.py',trial)
    command('workshop/lineage.py',cat,trial/'ancestry.csv',trial)
    command('workshop/blind.py',data,cat,trial,a.jobs)
    command('workshop/impact.py',data,cat,trial)
    command('workshop/structure.py',data,cat,trial,work/'Intreccio-Structure.html')
    command('tests/structure.py',cat,trial)
    assert sha256(baseline.read_bytes()).hexdigest()==seal
    check_files(fonts)
    print((trial/'summary.json').read_text())
if __name__=='__main__':run()

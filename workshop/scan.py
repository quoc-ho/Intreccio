from tree import *
from ctypes import *
from shapely.geometry import LinearRing
from shapely.validation import explain_validity
import csv
def scan(data,where):
    func=CDLL(str(Path(__file__).with_name('geometry.so'))).measure
    func.argtypes=[c_int,c_void_p,c_void_p,c_void_p,c_int]
    buff=(c_double*40000)();out=(c_double*22)()
    faces,pool=data[:2]; u=users(faces)
    with open(where,'w') as sink:
        wr=csv.writer(sink);wr.writerow('source example users shortest end corner end2 moderate end3 kGap degenerate inflections area turn netTurn e6 x6 y6 e22 x22 y22 e65 x65 y65 endK topology'.split())
        for key,rows in pool.items():
            nums=[q for r in rows for q in [len(r)]+r+[0]*(6-len(r))]
            arr=(c_double*len(nums))(*nums)
            for j in [1,3,5]:out[j]=0
            n=func(len(rows),arr,out,buff,20000);assert n>=3,key
            ring=LinearRing(list(zip(buff[:2*n:2],buff[1:2*n:2])))
            wr.writerow([key,u[key][0],len(u[key])]+[round(x,5) for x in out]+[explain_validity(ring) if not ring.is_simple else 'simple'])
if __name__=='__main__':scan(pickle.load(open(sys.argv[1],'rb')),sys.argv[2])

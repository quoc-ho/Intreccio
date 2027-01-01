// Measure sustained ink bands, including spans which straddle a path seam.
// Lengths are in font units. The samples belong to the native drawing.
#include "normals.cpp"
extern "C" int bands(int n, double *cmd, double *dst, int cap){
    vector<Edge> poly;
    vector<pair<int,int>> rings;
    P a{}; int part=-1,j=0,start=0;
    for(int k=0;k<n;k++){
        double *r=cmd+7*k;
        if(r[0]==0){
            if(part>=0) rings.emplace_back(start,poly.size());
            start=poly.size(); a={r[1],r[2]}; ++part; j=0;continue;
        }
        int kind=r[0]; ++j; P end={r[kind-1],r[kind]};
        vector<P> pts;
        if(kind==2)pts.push_back(end);
        else B{a,{r[1],r[2]},{r[3],r[4]},end}.sample(pts);
        for(P b:pts){ if((a-b).mag()>1e-8)poly.push_back({a,b,part,j});a=b; }
    }
    if(part>=0) rings.emplace_back(start,poly.size());
    int count=0;
    for(auto ring:rings){
        int begin=ring.first,limit=ring.second;
        double len=0;
        for(int i=begin;i<limit;i++)len+=(poly[i].a-poly[i].b).mag();
        if(len<1.)continue;
        int samples=max(12,(int)ceil(len/6.));
        double step=len/samples, s=0;
        int i=begin;
        for(int k=0;k<samples;k++){
            double aim=(k+.5)*step;
            while(i+1<limit && s+(poly[i].b-poly[i].a).mag()<aim){
                s+=(poly[i].b-poly[i].a).mag(); ++i;
            }
            const Edge& edge=poly[i];
            P v=edge.b-edge.a;
            P t=v*(1/v.mag());
            P x=edge.a+t*(aim-s);
            auto other=across(poly,x,t);
            if(count>=cap) return -1;
            *dst++=edge.contour; *dst++=edge.command; *dst++=x.x;*dst++=x.y;
            *dst++=atan2(t.y,t.x)*180/M_PI;
            *dst++=other.w; *dst++=other.angle; *dst++=other.contour;
            *dst++=other.command; *dst++=step;
            ++count;
        }
    }
    return count;
}

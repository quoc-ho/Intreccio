// g++ -O3 -std=c++17 -shared -fPIC posture.cpp -o posture.so
// A scan is independent of the semantic names and of path segmentation.
// Fit two exposed edges first, then verify the opposite edge on actual ink.
#include "normals.cpp"
struct Sample{double x,s;int edge;};
struct Interval{double y;Sample l,r;};
struct Fit{double s,c,err;};
static Fit fit(const vector<Interval>& v, int side, int trim=0) {
    double n=v.size()-2*trim,y=0,x=0;
    for(int i=trim;i<int(v.size())-trim;i++){
        x+=(side?v[i].r:v[i].l).x; y+=v[i].y;
    }
    x/=n; y/=n;
    double xx=0,xy=0;
    for(int i=trim;i<int(v.size())-trim;i++){
        xx+=(v[i].y-y)*(v[i].y-y);
        xy+=(v[i].y-y)*((side?v[i].r:v[i].l).x-x);
    }
    double s=xy/xx, c=x-y*s,err=0;
    for(int i=trim;i<int(v.size())-trim;i++)
        err=max(err,abs(s*v[i].y+c-(side?v[i].r:v[i].l).x));
    return {s,c,err};
}
extern "C" int posture(int n,double *cmd,double *dst,int cap){
    vector<Edge>poly;
    P a{},first{}; int contour=-1,s=0;
    double bottom=1e20,top=-1e20;
    for(int j=0;j<n;j++){
        double *r=cmd+7*j;
        if(!r[0]){a=first={r[1],r[2]};contour++;s=0;continue;}
        int kind=r[0];s++; P d={r[kind-1],r[kind]};
        vector<P> sample;
        if(kind==2)sample.push_back(d);
        else B{a,{r[1],r[2]},{r[3],r[4]},d}.sample(sample);
        for(auto p:sample) {
            bottom=min(bottom,p.y);top=max(top,p.y);
            if((a-p).mag()>1e-9)poly.push_back({a,p,contour,s});
            a=p;
        }
    }
    vector<vector<Interval>> tracks;
    int count=0;
    auto record=[&](const vector<Interval>& v){
        if(v.size()<10 || count>=cap)return;
        auto L=fit(v,0),R=fit(v,1);
        auto Lt=fit(v,0,v.size()/5),Rt=fit(v,1,v.size()/5);
        double sh=.5*(L.s+R.s),scale=hypot(1,sh);
        if(max(L.err,R.err)>2.25)return;
        auto deg=[](double s){return atan(s)*180/M_PI;};
        double trim=max(abs(deg(Lt.s)-deg(L.s)),abs(deg(Rt.s)-deg(R.s)));
        auto p=v[v.size()/2]; auto l=poly[p.l.edge],r=poly[p.r.edge];
        double* row=dst+count*23;
        double angle=(deg(L.s)+deg(R.s))*.5;
        vector<double>data={v.front().y,v.back().y,p.l.x,p.r.x,p.y,deg(L.s),deg(R.s),angle,
             (p.r.x-p.l.x)/scale,L.err,R.err,trim,double(l.contour),double(l.command),double(r.contour),double(r.command)};
        copy(data.begin(),data.end(),row);
        int i=16,hits=0;
        for(double frac:{.19,.5,.81}){
            auto t=v[int(frac*v.size())];
            auto c=across(poly,{t.l.x,t.y},{sh/scale,1/scale});
            row[i++]=c.w;row[i++]=c.angle;
            // Endpoint may fall on a neighbouring command of the same
            // flank. Require its contour, distance and tangent to agree.
            hits+=c.contour==poly[t.r.edge].contour &&
                  abs(c.w-(t.r.x-t.l.x)/scale)<max(1.5,c.w*.04) && c.angle<6;
        }
        row[22]=hits;count++;
    };
    for(double y=bottom+.723;y<=top && top-bottom<100000;y+=5){
        vector<Sample> hits;
        for(int i=0;i<int(poly.size());i++){
            auto &e=poly[i];
            if((e.a.y<y)==(e.b.y<y))continue;
            double sl=(e.b.x-e.a.x)/(e.b.y-e.a.y);
            hits.push_back({e.a.x+(y-e.a.y)*sl,sl,i});
        }
        sort(hits.begin(),hits.end(),[](Sample a,Sample b){return a.x<b.x;});
        vector<vector<Interval>> next;
        int wind=0; Sample start{};
        for(auto h:hits){
            if(!wind)start=h;
            auto e=poly[h.edge];wind+=e.b.y>y?1:-1;
            if(wind)continue;
            if(h.x-start.x<12 || h.x-start.x>225 ||
               abs(start.s)>.56 || abs(h.s)>.56 || abs(h.s-start.s)>.13)continue;
            vector<Interval>current;
            for(auto&v:tracks)if(!v.empty()){
                auto a=v.back(),b=v.front();
                if(abs(start.x-(a.l.x+a.l.s*5))<.38 &&
                   abs(h.x-(a.r.x+a.r.s*5))<.38 &&
                   abs(start.s-b.l.s)<.062 && abs(h.s-b.r.s)<.062){
                    current.swap(v);break;
                }
            }
            current.push_back({y,start,h});next.push_back(move(current));
        }
        for(auto&v:tracks)record(v);
        tracks.swap(next);
    }
    for(auto&v:tracks)record(v);
    return count==cap?-1:count;
}

// First occupied interval on the full drawing, measured normal to a local edge.
// Source and opposite edge references are retained independently of stroke names.
#include "geometry.cpp"
struct Edge { P a,b; int contour,command; };
struct Hit { double d,angle; int sign,contour,command; };
struct Cut { double w,angle; int contour,command; };
static Cut across(const vector<Edge>& poly,P p,P t){
    vector<Hit> hits;
    P normal={-t.y,t.x};
    for(const auto &e:poly){
        double a=normal.cross(e.a-p),b=normal.cross(e.b-p);
        if ((a<0)==(b<0))continue;
        P v=e.b-e.a;
        P q=(e.a-p)+v*(a/(a-b));
        double angle=abs(t.angle(v));
        hits.push_back({q.x*normal.x+q.y*normal.y,min(angle,180-angle),a<b?1:-1,e.contour,e.command});
    }
    sort(hits.begin(),hits.end(),[](const Hit&l,const Hit&r){return l.d<r.d;});
    int wind=0;Hit start{};
    for(auto h:hits){
        if(wind==0)start=h;
        wind+=h.sign;
        if(wind!=0)continue;
        if(min(abs(start.d),abs(h.d))>.24)continue;
        auto other=abs(start.d)<abs(h.d)?h:start;
        return {h.d-start.d,other.angle,other.contour,other.command};
    }
    return {-1,0,-1,-1};
}
extern "C" int normals(int n,double *cmd,double *output,int cap){
    vector<Edge> poly;
    vector<pair<B,pair<int,int>>> curves;
    P a={},first={};int contour=-1,s=0;
    for(int j=0;j<n;j++){
        double *r=cmd+7*j;
        if(r[0]==0){a=first={r[1],r[2]};contour++;s=0;continue;}
        int kind=int(r[0]);s++;
        P d={r[kind-1],r[kind]};
        if((a-d).mag()==0 && kind==2)continue;
        B z=kind==2?B{a,a+(d-a)*(1./3),a+(d-a)*(2./3),d}:B{a,{r[1],r[2]},{r[3],r[4]},d};
        vector<P> sample;
        if(kind==2)sample.push_back(d);else z.sample(sample);
        for(auto pt:sample){poly.push_back({a,pt,contour,s});a=pt;}
        if((z.a-z.d).mag()>=36)curves.push_back({z,{contour,s}});
    }
    int total=0;
    for(auto &entry:curves){
        if(total>=cap)return -1;
        B z=entry.first;
        *output++=entry.second.first;*output++=entry.second.second;
        for(double t:{.30,.50,.70}){
            double u=1-t;
            P q=z.a*(u*u*u)+z.b*(3*t*u*u)+z.c*(3*t*t*u)+z.d*(t*t*t);
            P d=(z.b-z.a)*(u*u)+(z.c-z.b)*(2*u*t)+(z.d-z.c)*(t*t);
            if(d.mag()<1e-6)d=z.d-z.a;
            auto c=across(poly,q,d*(1./d.mag()));
            if(t==.50){*output++=q.x;*output++=q.y;*output++=atan2(d.y,d.x)*180/M_PI;}
            *output++=c.w;*output++=c.angle;*output++=c.contour;*output++=c.command;
        }
        total++;
    }
    return total;
}

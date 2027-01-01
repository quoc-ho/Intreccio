// g++ -O3 -std=c++17 -fPIC -shared geometry.cpp -o geometry.so
#include <algorithm>
#include <cmath>
#include <vector>
using namespace std;
struct P{ double x,y;
 P operator+(P b)const{return {x+b.x,y+b.y};}
 P operator-(P b)const{return {x-b.x,y-b.y};}
 P operator*(double k)const{return {x*k,y*k};}
 double mag()const{return hypot(x,y);}
 double cross(P b)const{return x*b.y-y*b.x;}
 double angle(P b)const{return atan2(cross(b),x*b.x+y*b.y)*180/M_PI;}
};
struct B{P a,b,c,d;
 double k()const{
  P v=b-a;if(v.mag()<1e-7)return 0;
  return 2*v.cross(c-b)/(3*pow(v.mag(),3));
 }
 P dir()const{return (a-b).mag()>1e-7?b-a:(a-c).mag()>1e-7?c-a:d-a;}
 B rev()const{return {d,c,b,a};}
 void sample(vector<P>&pts,int depth=0)const{
  P v=d-a;
  double err=max(abs(v.cross(b-a)),abs(v.cross(c-a)));
  double L=(b-a).mag()+(c-b).mag()+(d-c).mag();
  if(depth>14 || (err<=.11*v.mag() && L-v.mag()<.02 && L<12)){pts.push_back(d);return;}
  P e=(a+b)*.5,f=(b+c)*.5,g=(c+d)*.5,h=(e+f)*.5,i=(f+g)*.5,j=(h+i)*.5;
  B{a,e,h,j}.sample(pts,depth+1); B{j,i,g,d}.sample(pts,depth+1);
 }
};
extern "C" int measure(int n, double *r, double *out, P *poly,int cap){
 vector<B>b;vector<int>typ;vector<P>p; P a={r[1],r[2]},first=a;
 int deg=0,inflections=0;double maxk=0;
 for(int j=1;j<=n;j++){
  double *q=r+7*j; int kind=j==n?2:int(q[0]);P d=j==n?first:P{q[kind-1],q[kind]};
  if(kind==2 && (d-a).mag()<1e-7){deg+=j!=n;continue;}
  if(kind==2)b.push_back({a,a+(d-a)*(1./3),a+(d-a)*(2./3),d});
  else{
   P u={q[1],q[2]},v={q[3],q[4]};b.push_back({a,u,v,d});
   deg+=((u-a).mag()<1e-7 || (v-d).mag()<1e-7);
   auto A=u-a,D=v-u,C=d-v;
   double c=A.cross(D),l=A.cross(C)-2*c,k=c-A.cross(C)+D.cross(C);
   if(abs(k)>1e-9&&l*l>4*c*k){for(double s:{-1.,1.}){double t=(-l+s*sqrt(l*l-4*c*k))/(2*k);inflections+=t>0&&t<1;}}
   else if(abs(k)<1e-9&&abs(l)>1e-9){double t=-c/l;inflections+=t>0&&t<1;}
  }
  typ.push_back(kind);a=d;
 }
 int m=b.size();if(!m)return 0;
 double minL=1e10,sharp=0,soft=0,jump=0,micro=0;
 for(int j=0;j<m;j++){
  auto z=b[j],w=b[(j+1)%m];int old=p.size();
  if(typ[j]==2)p.push_back(z.d);else z.sample(p);
  double L=0;P u=z.a;
  for(int i=old;i<int(p.size());i++){L+=(p[i]-u).mag();u=p[i];}
  if(L<minL){minL=L;out[1]=j+1;}
  auto t=z.rev().dir()*-1; double ang=abs(t.angle(w.dir()));
  if(ang>sharp){sharp=ang;out[3]=j+1;}
  if(ang<36 && ang>soft){soft=ang;out[5]=j+1;}
  if(ang<3)jump=max(jump,abs(-z.rev().k()-w.k()));
  maxk=max({maxk,abs(z.k()),abs(z.rev().k())});
 }
 m=p.size();if(m>cap)return -1;
 vector<double>s(m*2+1),net(m*2+1),tot(m*2+1);
 double area=0;
 for(int j=0;j<2*m;j++){
  P x=p[(j+m-1)%m],y=p[j%m],z=p[(j+1)%m];
  if(j<m){area+=y.cross(z)*.5;poly[j]=y;}
  double ang=(y-x).angle(z-y);
  s[j+1]=s[j]+(z-y).mag();net[j+1]=net[j]+ang;tot[j+1]=tot[j]+abs(ang);
 }
 int idx=12;
 for(double window:{6.,22.,65.}){
  int k=0;double worst=-1;
  for(int j=0;j<m;j++){
   while(k<j+m&&s[k]-s[j]<=window)k++;
   double excess=tot[k]-tot[j]-abs(net[k]-net[j]);
   if(excess>worst){worst=excess;out[idx+1]=p[j].x;out[idx+2]=p[j].y;}
  }
  out[idx]=worst;idx+=3;
 }
 out[0]=minL;out[2]=sharp;out[4]=soft;out[6]=jump;out[7]=deg;out[8]=inflections;out[9]=area;out[10]=tot[m];out[11]=net[m];out[21]=maxk;
 return m;
}

// Analyse closed, adaptively sampled contours with windows relative to
// local stroke width. A probe may not cross a second ink interval.
// Include the seam. Report weaker nearest-edge estimates separately.
#include "geometry.cpp"
struct Node { P pos; int cmd; };
extern "C" int relative(int n,double *raw,double *out){
 vector<Node> pts;
 vector<double> widths(n+1,0.);
 P a={raw[1],raw[2]},first=a;
 for(int j=1;j<=n;j++){
   double *r=raw+8*j;
   int k=(int)r[0];
   P d={r[k-1],r[k]};
   if(k==2 && (a-d).mag()<1e-8)continue;
   widths[j]=r[7];
   if(k==2)pts.push_back({d,j});
   else{
     B z{a,{r[1],r[2]},{r[3],r[4]},d};
     vector<P> flat;z.sample(flat);
     for(P p:flat)if((p-(pts.empty()?first:pts.back().pos)).mag()>1e-9)pts.push_back({p,j});
   }
   a=d;
 }
 const int m=pts.size();
 if(m<3)return 0;
 vector<double>s(2*m+1),total(2*m+1),net(2*m+1);
 vector<int>good;
 for(int j=0;j<2*m;j++){
   const P p=pts[(j+m-1)%m].pos,q=pts[j%m].pos,r=pts[(j+1)%m].pos;
   double turn=(q-p).angle(r-q);
   s[j+1]=s[j]+(r-q).mag();
   net[j+1]=net[j]+turn;
   total[j+1]=total[j]+abs(turn);
   if(j<m && widths[pts[j].cmd]>0)good.push_back(j);
 }
 out[0]=s[m];out[1]=good.size();out[2]=m;
 for(int k=0;k<3;k++)out[3+8*k]=-1;
 for(int j=0;j<m;j++){
   int origin=j;
   double distance=0;
   if(good.empty())origin=-1;
   else if(widths[pts[j].cmd]==0){
     auto i=lower_bound(good.begin(),good.end(),j);
     int next=i==good.end()?m+good.front():*i;
     int prev=i==good.begin()?good.back():*(i-1);
     double back=s[j+(prev>j?m:0)]-s[prev],forward=s[next]-s[j];
     origin=back<forward?prev:next%m;
     distance=min(back,forward);
   }
   double width=origin<0?40:widths[pts[origin].cmd];
   int k=0;
   for(double mult:{.2,.65,1.6}){
     double bound=s[j]+width*mult;
     int stop=upper_bound(s.begin()+j,s.begin()+j+m,bound)-s.begin();
     double angle=net[stop]-net[j],absTurn=total[stop]-total[j];
     double excess=absTurn-abs(angle);
     double *z=out+3+8*k++;
     if(excess>z[0]){
       z[0]=excess;z[1]=pts[j].cmd;z[2]=pts[j].pos.x;z[3]=pts[j].pos.y;
       z[4]=width;z[5]=origin<0?-1:distance;z[6]=angle;z[7]=absTurn;
     }
   }
 }
 return m;
}

#version 430
// Analytic intersection of a square plate and its short edge. Coordinates are
// physical plate pitches. Each hinge runs through the centre of solid stock.
uniform sampler2D frontInk;
uniform sampler2D backInk;
uniform ivec2 grid;
uniform vec2 resolution;
uniform float pitch;
uniform vec2 jitter;
uniform vec2 lampJitter;
uniform vec4 hinge[96];  // cosine, sine, axis, eased phase
uniform float weight;
uniform vec3 lining;
out vec4 printColor;
const float sheet=.013;
const vec3 boundary=vec3(.499805,.499805,sheet);
const vec3 eye=vec3(0.,0.,-1.);
int id(ivec2 cell){return cell.y*grid.x+cell.x;}
vec3 into(vec3 v, vec4 q){
 if(q.z<.5)return vec3(q.x*v.x-q.y*v.z,v.y,q.y*v.x+q.x*v.z);
 return vec3(v.x,q.x*v.y-q.y*v.z,q.y*v.y+q.x*v.z);
}
vec3 from(vec3 v, vec4 q){q.y=-q.y;return into(v,q);}
float block(vec3 p, vec3 d, out vec3 normal) {
 vec3 inv=sign(d+vec3(1e-14))/max(vec3(1.e-9),abs(d));
 vec3 k=-p*inv, e=abs(inv)*boundary;
 vec3 a=k-e,b=k+e;
 float lo=max(max(a.x,a.y),a.z),hi=min(min(b.x,b.y),b.z);
 if(hi<max(0.,lo))return 100.;
 normal=-sign(d)*step(a.yzx,a)*step(a.zxy,a);
 return lo;
}
bool blockshadow(vec3 p,vec3 d){
 vec3 inv=sign(d+vec3(1e-14))/max(vec3(1e-8),abs(d));
 vec3 c=-p*inv, r=abs(inv)*boundary;
 vec3 v=c-r,u=c+r;
 return min(min(u.x,u.y),u.z)>max(max(v.x,v.y),max(.00025,v.z));
}
float occ(vec3 pos,vec3 d,ivec2 cell,int skip){
 // Limiting the area light to the upper-left octant bounds the shadow traversal
 // to at most four cells. The sheet is too thin to enter a neighbour's volume.
 vec3 p0=pos-vec3(vec2(cell)+.5,0.);
 for(int i=0;i<4;i++){
  ivec2 delta=ivec2(-(i&1),-(i>>1));
  ivec2 here=cell+delta;
  if(any(lessThan(here,ivec2(0))))continue;
  int k=id(here);if(k==skip)continue;
  vec4 q=hinge[k];
  if(pos.z>=.013&&abs(q.y)<.0001)continue;
  vec3 p=p0-vec3(delta,0.);
  if(p.x>(.506+(.512-pos.z)*-d.x)||p.y>(.506+(.512-pos.z)*-d.y))continue;
  if(blockshadow(into(p,q),into(d,q)))return 1.;
 }
 return 0.;
}
vec3 ink(vec2 p,bool back,float stretch){
 vec2 uv=(p-vec2(grid)*.5)*(pitch/resolution)+.5;
 float lod=clamp(log2(1./max(.03,stretch))*.86,0.,4.85);
 return back?textureLod(backInk,uv,lod).rgb:textureLod(frontInk,uv,lod).rgb;
}
void main(){
 vec2 pix=gl_FragCoord.xy;
 vec2 at=(pix-.5*resolution+jitter)/pitch+vec2(grid)*.5;
 ivec2 cell=ivec2(floor(at));int k=id(cell);vec4 q=hinge[k];
 vec3 p=vec3(fract(at)-.5,1.);
 vec3 o=into(p,q),d=into(eye,q),n;
 float t=block(o,d,n);
 vec3 hit=o+t*d;
 bool sleepy=(q.w==0.||q.w==1.);
 if(sleepy){t=1.-sheet;hit=o+t*d;n=vec3(0.,0.,q.x);}
 bool deck=t>5.;
 bool edge=abs(n.z)<.5;
 vec3 paper;
 if(deck){
  t=1.642;
  n=vec3(0.,0.,1.);
  paper=lining;
 }else if(edge){
  n=from(n,q);
  float bevel=smoothstep(.44,1.,abs(hit.z)/sheet);
  paper=mix(vec3(.48,.431,.377),vec3(.81,.777,.697),bevel);
 }else{
  bool back=n.z<0.;
  vec2 uv=hit.xy;
  if(back)uv*=q.z<.5?vec2(-1.,1.):vec2(1.,-1.);
  vec2 base=vec2(cell)+.5+uv;
  if(sleepy)base=(pix-.5*resolution)/pitch+vec2(grid)*.5;
  paper=ink(base,back,abs(q.x));
  n=from(n,q);
 }
 vec3 point=vec3(at,1.-t);
 if(sleepy&&cell.x>0&&cell.y>0&&abs(hinge[k-1].y)+abs(hinge[k-grid.x].y)+abs(hinge[k-grid.x-1].y)==0.){
  printColor=vec4(paper*paper,1.)*weight;
  return;
 }
 float a=dot(n,vec3(-.552,-.396,1.));
 float shadow=0.;
 if(a>.001){
  for(int i=0;i<4;i++){
   vec2 l=vec2(float(i&1)-.5,float(i>>1)-.5);
   vec3 light=vec3(vec2(-.552,-.396)+.228*(l+lampJitter),1.);
   shadow+=.25*occ(point,light,cell,deck?-1:k);
  }
 }
 vec3 ambient=vec3(.18,.171,.168);
 vec3 printed=paper*paper;
 vec3 illum=ambient+max(0.,a)*(1.-ambient)*(1.-shadow);
 illum*=deck?.82:.75+.25*smoothstep(-.52,.005,point.z);
 float glaze=pow(max(0.,dot(n,normalize(vec3(-.552,-.396,2.35)))),40.)*.053*(1.-shadow);
 if(sleepy)glaze=0.;
 else if(!deck)glaze*=smoothstep(.03,.52,abs(q.y));
 vec3 col=illum*printed+glaze*vec3(1.,.93,.83);
 // Camera-linear integration across the shutter.
 printColor=vec4(col,1.)*weight;
}

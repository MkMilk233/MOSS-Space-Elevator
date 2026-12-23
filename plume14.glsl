// Thrust corrections on the service vehicles, from the shutter-open and -close
// poses of the animated rear manifolds. Each root has two small offset ports.
uniform int shortCount;
uniform vec4 shortOpen[4],shortShut[4],shortDir[4],shortSeam[4];
vec3 assistance14(vec3 col,vec3 rd,float z) {
 for(int j=0;j<shortCount;++j){
  vec3 o=shortOpen[j].xyz-eye;
  vec3 turn=shortShut[j].xyz-shortOpen[j].xyz;
  float size=shortShut[j].w;
  vec3 axis=shortDir[j].xyz;
  vec3 twin=shortSeam[j].xyz;
  vec3 mid=o+.5*turn+axis*(5.6*size);
  float depth=dot(mid,rd);
  float width=8.9*size+.52*length(turn);
  if(depth<1.||depth>z+width||length(mid-depth*rd)>width)continue;
  float sin2=max(.005,1.-sq(dot(rd,axis)));
  float w=shortOpen[j].w;
  vec3 acc=vec3(0.);
  const int cnt=17;
  for(int i=0;i<cnt;i++){
   vec3 p=o+turn*((float(i)+.5)/float(cnt));
   float u=dot(p,rd);
   float nearAxis=(u-dot(p,axis)*dot(rd,axis))/sin2;
   float lo=max(1.,max(u-4.*size,nearAxis-size*5.5));
   float hi=min(z+.13,min(u+14.*size,nearAxis+size*5.5));
   if(hi<=lo)continue;
   float stepSize=(hi-lo)/(20.*size);
   vec3 base=(lo*rd-p)/size;
   for(int h=0;h<20;h++){
    vec3 v=base+rd*(stepSize*(float(h)+.5));
    float x=dot(v,axis);
    if(x<=0.||x>13.2)continue;
    vec3 t=v-x*axis;
    float rad=.298+.124*x;
    float r2=dot(t,t)+sq(.416)-.832*abs(dot(twin,t));
    if(r2>4.*rad*rad)continue;
    float core=exp(-1.29*r2/(rad*rad)-.411*x);
    core*=(1.-smoothstep(9.4,13.2,x))*(.845+.155*sin(4.4*x+.18*seconds));
    acc+=stepSize*core*mix(vec3(.85,.922,1.),vec3(.312,.466,.628),smoothstep(.31,5.6,x));
   }
  }
  col+=acc*(1.568*w/float(cnt));
 }
 return col;
}

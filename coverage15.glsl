// Cycles samples Z just once, even with a physically integrated shutter and
// defocus. Where silhouettes overlap the vents, split the depth neighbourhood
// into near and far surfaces. Integrate separate transmittances to both, using
// coverage as the weight. A mean depth would move the fire out onto the metal.
vec3 distribution15(vec3 rd,float center){
 vec2 fs=uv;
 float lo=min(center,8500.),hi=lo;
 vec2 px=(wh.x/3840.)/wh;
 float scale=mix(.762,1.614,smoothstep(16.2,20.6,s));
 scale-=.428*smoothstep(22.47,25.811,s);
 vec2 step15=px*scale*vec2(1.32,1.);
 float mul=length(vec3((fs-.5)*vec2(1.,-wh.y/wh.x)*fov,-1.));
 for(int j=0;j<8;j++){
  vec2 point=fs+vec2(cos(float(j)*2.399963),sin(float(j)*2.399963))*step15*(1.083+.514*float(j));
  float sampleZ=min(textureLod(depthMap,point,0.).r*mul,8500.);
  lo=min(lo,sampleZ);hi=max(hi,sampleZ);
 }
 if(hi-lo<max(.7,.0025*lo)||lo>=5430.)return vec3(center,center,0.);
 float mid=mix(lo,hi,.462);
 // The slit should not grow at subpixel scale. Keep the center sample inside the estimate.
 float d0=min(center,8500.);
 vec2 sums=d0<mid?vec2(d0,0.):vec2(0.,d0);
 vec2 count=d0<mid?vec2(1.,0.):vec2(0.,1.);
 for(int j=0;j<36;j++){
  float j0=float(j)+.5;
  float r=sqrt(j0/36.);
  vec2 dir=vec2(cos(j0*2.399963),sin(j0*2.399963));
  vec2 coord=fs+dir*step15*r*4.667;
  float Z=min(textureLod(depthMap,coord,0.).r*mul,8500.);
  vec2 wt=(Z<mid?vec2(1.,0.):vec2(0.,1.))*exp(-1.87*r*r);
  sums+=wt*Z;
  count+=wt;
 }
 if(min(count.x,count.y)<.035)return vec3(dot(sums,vec2(1.))/dot(count,vec2(1.)),center,0.);
 float pass=count.y/(count.x+count.y);
 return vec3(sums/count,pass);
}
vec3 front15(vec3 col,vec3 rd,float z){
 for(int j=0;j<8;j++)col=ruptureCloud(col,rd,z,j);
 col=mix(col,mantle(col,rd,z),haveMass15==1?.416:.97);
 if(s>20.1){
  float burn=smoothstep(20.1,22.1,s)*(1.-.397*smoothstep(25.,27.2,s));
  col=mix(col,ruptureCloud(col,rd,z,8),burn*.861);
 }
 if(haveMass15==1)col=stationDrift15(col,rd,z);
 return col;
}
vec3 seal15(vec3 col,vec3 rd,float z){
 vec3 ab=distribution15(rd,z);
 vec3 a=front15(col,rd,ab.x);
 if(ab.z>.003)a=mix(a,front15(col,rd,ab.y),ab.z);
 return a;
}


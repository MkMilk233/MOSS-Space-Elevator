#version 430 core
// Photographic type between the elevator and the earth. The type receives
// the shadows of the guide cables and both cabins. Keep receiver lights out of the bloom pass.
uniform sampler2D photograph;
uniform sampler2D letters;
uniform sampler2D holdout;
uniform sampler2D density;
uniform vec2 size;
uniform vec4 gate;
uniform vec2 page;
uniform float exposure;
uniform float style;
in vec2 st;
out vec4 dst;
float sat(float v){return clamp(v,0.,1.);}
float hash(vec2 x){
 vec3 p3=fract(x.xyx*vec3(.1031,.1030,.0973));p3+=dot(p3,p3.yzx+33.33);
 return fract((p3.x+p3.y)*p3.z);
}
float n(vec2 x){
 vec2 p=floor(x),s=fract(x);s*=s*(3.-2.*s);
 return mix(mix(hash(p),hash(p+vec2(1.,0)),s.x),mix(hash(p+vec2(0,1)),hash(p+1.),s.x),s.y);
}
float vapour(vec2 q){
 mat2 m=mat2(1.38,1.43,-1.43,1.38);
 float f=.56*n(q); q=m*q+3.38;
 f+=.273*n(q);q=m*q+1.4;
 f+=.126*n(q);q=m*q;q+=.66;f+=.069*n(q);q=m*q;
 return (f+.033*n(q)+.015*n(m*q));
}
float Y(vec3 c){return dot(c,vec3(.262,.665,.073));}
vec3 base(vec2 p,float l){return textureLod(photograph,clamp(p,vec2(0.),vec2(1.)),l).rgb;}
vec3 screen(vec3 a,vec3 b){return a+b-a*b;}
vec3 fire(vec2 uv,float xsize,float bright){
 vec2 t=uv*xsize;
 vec2 k=floor(t);vec2 v=fract(t)-vec2(.5);
 float r=hash(k+3.1),f=hash(k+1.2);
 v+=(vec2(r,f)-.5)*.41;
 vec2 dir=normalize(vec2(.38,.75)+.58*vec2(f,r));
 vec2 p=vec2(dot(v,dir),dot(v,vec2(dir.y,-dir.x)));
 float a=hash(k-2.1);
 p.x/=2.4+4.8*r;
 float d=length(p)*67./(.14+.96*a);
 float e=(.74*exp(-d*d)+.26*exp(-d*.52))*bright*smoothstep(.87,.994,f);
 return e*mix(vec3(1.,.29,.038),vec3(1.,.90,.686),sat(e*1.65));
}
void main(){
 vec2 p=gate.xy+st*gate.zw;
 vec2 uv=(p-vec2(.5))*vec2(1.,.75);
 vec3 raw=base(p,0.);vec3 far=base(p,5.35);vec3 close=base(p,2.16);
 vec3 m=textureLod(holdout,p,.14).rgb;
 float near=m.x,car=m.y;
 // Short exposure contrast with a soft neutral toe. Chroma stays in the hot welds.
 float y=max(Y(raw),.0001);
 vec3 tint=vec3(1.025,1.053,1.105);
 float br=exposure*(style<.5?1.27:1.68);
 vec3 film=pow(max(vec3(0.),raw-.009),vec3(.863))*tint;
 film*=br/(1.+film*(br-.992));
 film+=.396*(raw-close)*(.85+.38*car)+.32*(close-far);
 film+=vec3(.01,.022,.034)*(.6+.4*y);
 vec3 sun=max(vec3(.0),far-vec3(.38,.32,.25));
 film+=.28*sun*vec3(1.,.59,.30);
 vec2 flame=style<.5 ? vec2(.397,.594) : vec2(.402,.49);
 vec2 radial=(p-flame)*vec2(1.,.75);
 float dist=length(radial);
 float b=exp(-6.5*dist);
 float flare=exp(-18.5*dist)+.82*exp(-length((p-(style<.5?vec2(.277,.519):vec2(.477,.321)))*vec2(1.,.75))*29.);
 vec2 t=uv*7.35-vec2(.31,1.92);
 float drift=vapour(t+vec2(.67*vapour(t),.43*vapour(t-2.36)));
 float an=pow(sat(1.37*drift-.314),1.32);
 float g=sat((.7*Y(far)+.3*Y(raw))*3.-.08);
 float vapor=(.14+.7*an)*(.026+g*.106+.087*b)*(1.-.74*car);
 film=screen(film,vec3(.637,.759,.862)*vapor);
 film=screen(film,vec3(1.,.446,.133)*(b*.101+flare*.27)*(.7+an));
 float vign=smoothstep(.26,.796,length((st-vec2(.514,.432))*vec2(1.,.78)));
 film*=1.-.35*vign;
 vec2 pixel=1./size;
 vec3 key=textureLod(letters,st,0.).rgb;
 float sub=key.g;float red=key.b;
 vec3 glow=textureLod(letters,st,3.7).rgb;
 float present=max(key.r,max(key.g,key.b));
 float ttl=key.r;
 float weight=textureLod(letters,st-vec2(.0012,.0036),2.93).r+.53*textureLod(letters,st-vec2(.003,.014),5.04).r;
 float shadow=.37*textureLod(holdout,p+vec2(.007,.009),4.3).r+.37*textureLod(holdout,p+vec2(.012,.017),5.7).r;
 shadow+=.23*textureLod(holdout,p+vec2(.0019,.0021),2.1).r;
 float obscured=near*(1.-.145*smoothstep(.74,.83,st.x)*(1.-smoothstep(.29,.42,st.y))*(1.-car));
 float smoke=textureLod(density,p,0.).r;
 float soot=sat(1.14*an+.25*g-.41);
 float brush=hash(st*size)*.016;
 float relief=0.;
 for(int a=1;a<=4;a++)
  relief+=.17*(textureLod(letters,st-vec2(.34,.58)*pixel*float(a),0.).r-textureLod(letters,st+vec2(.34,.58)*pixel*float(a),0.).r);
 vec3 bone=vec3(.994,.981,.924)+.013*vec3(0.,.4,1.);
 bone*=1.-.076*st.y-brush-.074*soot;
 bone-=.318*relief;
 bone=mix(bone,vec3(.407,.484,.57),sat(shadow*.78));
 bone+=vec3(.111,.055,.005)*b;
 vec3 paper=mix(bone,vec3(1.,.985,.925),sub);
 paper=mix(paper,vec3(1.,.224,.10),red);
 float burnt=smoothstep(.13,.55,raw.r-max(raw.b,raw.g*.39));
 float wisp=clamp(soot*.148+.126*smoke,0.,.36);
 float alpha=present*(1.-(1.-max(sub,red))*(wisp+burnt*.44));
 alpha*=1.-sat(obscured*(1.-max(sub,red)));
 vec3 labelShadow=textureLod(letters,st-vec2(.0007,.002),4.65).rgb;
 film*=1.-.68*sat((labelShadow.g+labelShadow.b)*1.76);
 vec3 c=mix(film*(1.-sat(weight*.57)*(1.-near)*.586),paper,alpha);
 c+=.049*(glow.r+glow.g*.7)*(1.-present)*vec3(.71,.83,.89);
 vec3 emb=fire(uv+1.3,41.,1.55)+fire(uv+1.856,67.,1.02)+fire(uv+1.862,114.,.755);
 emb+=(.68*fire(uv*vec2(1.,1.3)+.926,14.6,1.48));
 c=screen(c,emb*(.044+1.11*b+.79*flare+.18*an)*(.86-.64*car));
 float grain=(hash(st*size+.58)-.5)*.018;
 c+=grain*vec3(1.,1.,1.)*(1.-.25*present);
 dst=vec4(clamp(c,0.,1.),1.);
}

#version 430 core
// Per-particle geometry entirely in metric space. Project both endpoints of
// the shutter from the adjacent cameras, not just the object's own velocity.
uniform vec3 eye,eye0,eye1;
uniform mat3 cam,cam0,cam1;
uniform vec3 lens;
uniform vec2 wh;
uniform float focal,shutter,wide;
in vec3 pt;
in vec3 vel;
in vec3 radiance;
in vec4 mode;
out vec2 local;
flat out vec4 val,foot;
flat out float Z;
vec3 project(vec3 p,vec3 e,mat3 c,float l){
 vec3 q=(p-e)*c;
 float z=-q.z;
 return vec3(wh*.5+q.xy*vec2(1.,-1.)*wh.x*(l/36.)/max(.1,z),z);
}
void main(){
 int id=gl_VertexID;
 vec2 delta=vec2((id==0||id==3||id==5)?-1.:1.,(id==0||id==1||id==3)?-1.:1.);
 vec3 center=project(pt,eye,cam,lens.y);
 Z=center.z;
 if(Z<2.3||mode.y<.0001||any(greaterThan(abs(center.xy/wh-.5),vec2(.68)))){
  gl_Position=vec4(3.,3.,0.,1.);return;
 }
 vec3 aft=project(pt+vel,eye1,cam1,lens.z);
 vec3 fore=project(pt-vel,eye0,cam0,lens.x);
 vec2 motion=(aft.xy-fore.xy)*(.25*shutter);
 float distance=length(motion);
 vec2 u=distance<.015?vec2(1.,0.):motion/distance;
 float f=wh.x/3840.;
 float span=min(94.*f,distance);
 float radius=clamp(wh.x*lens.y/36.*mode.x/Z,.075,9.4*f);
 float aperture=mix(340.,1740.,smoothstep(165.,1390.,focal))*f;
 float circle=min(16.62*f,aperture*abs(1./Z-1./max(focal,6.)))*wide;
 float blur=sqrt(radius*radius+.55*circle*circle+.386);
 float area=radius*radius/max(.093,blur*(blur+1.06*span));
 float power=pow(area,.802);
 float energy=mode.y*min(1.,power)*smoothstep(2.38,9.1,Z);
 float w=blur*2.07;
 local=vec2(span+w,w)*delta;
 vec2 screen=center.xy+local.x*u+local.y*vec2(-u.y,u.x);
 gl_Position=vec4(2.*screen/wh-1.,0.,1.);
 val=vec4(radiance*energy,min(.91,mode.z*energy));
 foot=vec4(span,1./blur,mode.w,circle/blur);
}


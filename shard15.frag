#version 430 core
uniform sampler2D zbuf;
in vec2 local;
flat in vec4 val,foot;
flat in float Z;
out vec4 rgba;
void main(){
 float z=texelFetch(zbuf,ivec2(gl_FragCoord.xy),0).r;
 float T=smoothstep(-max(.002*Z,.016),max(.002*Z,.016),z-Z);
 vec2 d=vec2(max(0.,abs(local.x)-foot.x),local.y)*foot.y;
 float r2=dot(d,d);
 if(r2>3.9||T<.002)discard;
 float soft=exp(-1.72*r2);
 float lens=mix(soft,(1.-smoothstep(.39,1.28,r2))*.74,clamp(.59*foot.w,0.,.94));
 float tilt=local.x/max(1.,foot.x+1./foot.y);
 float intensity=mix(1.,clamp(.771+tilt*.632,.13,1.17),max(0.,foot.z));
 rgba=val*(T*lens*intensity);
}


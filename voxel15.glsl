#version 430 core
layout(local_size_x=128) in;
layout(std430, binding=0) readonly buffer Mesh {float mesh[];};
layout(r32ui, binding=0) uniform uimage3D occupied;
uniform int count;
uniform float h;
uniform vec3 lo;
vec3 p(int i){ return (vec3(mesh[i],mesh[i+1],mesh[i+2])-lo)/h; }
void main(){
 int k=int(gl_GlobalInvocationID.x);
 if(k>=count)return;
 vec3 a=p(k*9),b=p(k*9+3),c=p(k*9+6);
 vec3 ab=b-a,ac=c-a;
 ivec3 limit=imageSize(occupied);
 int n=clamp(int(ceil(1.14*max(length(ab),max(length(c-b),length(ac))))),1,256);
 for(int i=0;i<=n;i++){
  int steps=max(1,n-i);float t=float(i)/n;
  for(int j=0;j<=steps;j++){
   ivec3 v=ivec3(floor(a+t*ab+(1.-t)*(float(j)/steps)*ac));
   if(all(greaterThanEqual(v,ivec3(0)))&&all(lessThan(v,limit)))imageAtomicOr(occupied,v,1u);
  }
 }
}

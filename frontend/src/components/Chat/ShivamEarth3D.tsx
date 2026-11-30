import { useEffect, useRef } from 'react';

const vertexShader = `
attribute vec3 aPosition;
attribute vec3 aNormal;
attribute vec2 aUv;
uniform mat4 uProjection;
uniform mat4 uView;
uniform mat4 uModel;
varying vec3 vNormal;
varying vec3 vPosition;
varying vec2 vUv;
void main() {
  vec4 world = uModel * vec4(aPosition, 1.0);
  vPosition = world.xyz;
  vNormal = mat3(uModel) * aNormal;
  vUv = aUv;
  gl_Position = uProjection * uView * world;
}`;

const fragmentShader = `
precision highp float;
varying vec3 vNormal;
varying vec3 vPosition;
varying vec2 vUv;
uniform float uTime;
uniform vec2 uResolution;
uniform float uPulse;
float hash(vec2 p) {
  return fract(sin(dot(p, vec2(127.1, 311.7))) * 43758.5453);
}
float noise(vec2 p) {
  vec2 i = floor(p), f = fract(p);
  f = f*f*(3.0-2.0*f);
  return mix(mix(hash(i), hash(i+vec2(1.0,0.0)), f.x),
             mix(hash(i+vec2(0.0,1.0)), hash(i+vec2(1.0,1.0)), f.x), f.y);
}
float fbm(vec2 p) {
  float v = 0.0, a = 0.5;
  for (int i=0; i<5; i++) { v += noise(p)*a; p*=2.03; a*=0.5; }
  return v;
}
void main() {
  vec3 n = normalize(vNormal);
  vec3 lightDir = normalize(vec3(-0.45, 0.55, 1.0));
  float diffuse = max(dot(n, lightDir), 0.0);
  float edge = pow(1.0-max(dot(n, vec3(0.0,0.0,1.0)),0.0), 2.2);
  vec2 uv = vUv;
  float lat = abs(uv.y-0.5);
  vec2 continentUv = uv*vec2(7.4,5.1);
  float warpA = fbm(continentUv + vec2(3.7,8.2));
  float warpB = fbm(continentUv + vec2(8.4,2.6));
  vec2 warpedUv = continentUv + (vec2(warpA,warpB)-0.5)*2.25;
  float land = fbm(warpedUv) * 0.76 + fbm(warpedUv*2.05)*0.24;
  land += 0.045*sin(uv.x*43.0 + sin(uv.y*27.0))*sin(uv.y*31.0);
  float continents = smoothstep(0.49,0.565,land);
  continents *= 1.0-smoothstep(0.16,0.50,lat);
  float detail = fbm(uv*vec2(142.0,82.0));
  float elevation = fbm(uv*vec2(39.0,23.0)+warpedUv*0.16);
  float oceanNoise = fbm(uv*vec2(105.0,54.0));
  vec3 deepOcean = vec3(0.003,0.018,0.075);
  vec3 shallowOcean = vec3(0.012,0.12,0.29);
  vec3 ocean = mix(deepOcean,shallowOcean,smoothstep(0.24,0.78,oceanNoise));
  ocean = mix(ocean,vec3(0.025,0.28,0.48),smoothstep(0.58,0.86,oceanNoise)*0.48);
  vec3 lowland = mix(vec3(0.035,0.17,0.105),vec3(0.13,0.32,0.15),detail*0.8);
  vec3 highland = mix(vec3(0.30,0.25,0.15),vec3(0.48,0.43,0.32),smoothstep(0.42,0.76,elevation));
  vec3 landColor = mix(lowland,highland,smoothstep(0.52,0.76,elevation));
  landColor = mix(landColor,vec3(0.78,0.82,0.77),smoothstep(0.72,0.91,elevation)*0.82);
  landColor = mix(landColor,vec3(0.88,0.94,0.98),smoothstep(0.34,0.49,lat)*0.72);
  vec3 color = mix(ocean,landColor,continents);
  float coast = smoothstep(0.475,0.51,land)-smoothstep(0.565,0.59,land);
  color += vec3(0.10,0.30,0.34)*coast*0.25;
  float cityMask = smoothstep(0.69,0.82,fbm(uv*vec2(270.0,135.0)+vec2(11.0,4.0)));
  float nightSide = 1.0-smoothstep(-0.2,0.52,dot(n,lightDir));
  color += vec3(1.0,0.58,0.22)*cityMask*continents*nightSide*0.32;
  float clouds = smoothstep(0.60,0.77,fbm(uv*vec2(36.0,21.0)+vec2(uTime*0.0018,0.0)));
  color = mix(color,vec3(0.72,0.86,0.94),clouds*0.24);
  color *= 0.30 + diffuse*0.92;
  color += vec3(0.025,0.36,0.62)*edge*(1.12+uPulse*1.8);
  color += vec3(0.0,0.12,0.22)*pow(max(dot(reflect(-lightDir,n),vec3(0.0,0.0,1.0)),0.0),22.0);
  gl_FragColor = vec4(color,1.0);
}`;

function shader(gl: WebGLRenderingContext, type: number, source: string) {
  const s = gl.createShader(type);
  if (!s) return null;
  gl.shaderSource(s, source);
  gl.compileShader(s);
  if (!gl.getShaderParameter(s, gl.COMPILE_STATUS)) { gl.deleteShader(s); return null; }
  return s;
}
function matrixPerspective(fov: number, aspect: number, near: number, far: number) {
  const f = 1 / Math.tan(fov / 2), nf = 1 / (near - far);
  return new Float32Array([f/aspect,0,0,0, 0,f,0,0, 0,0,(far+near)*nf,-1, 0,0,2*far*near*nf,0]);
}
function rotationY(a: number) {
  const c=Math.cos(a), s=Math.sin(a);
  return new Float32Array([c,0,-s,0, 0,1,0,0, s,0,c,0, 0,0,0,1]);
}
function rotationX(a: number) {
  const c=Math.cos(a), s=Math.sin(a);
  return new Float32Array([1,0,0,0, 0,c,s,0, 0,-s,c,0, 0,0,0,1]);
}
function translation(z: number) {
  return new Float32Array([1,0,0,0, 0,1,0,0, 0,0,1,0, 0,0,z,1]);
}
function multiply(a: Float32Array, b: Float32Array) {
  const out=new Float32Array(16);
  for(let c=0;c<4;c++) for(let r=0;r<4;r++)
    out[c*4+r]=a[r]*b[c*4]+a[4+r]*b[c*4+1]+a[8+r]*b[c*4+2]+a[12+r]*b[c*4+3];
  return out;
}

export function ShivamEarth3D() {
  const canvasRef = useRef<HTMLCanvasElement>(null);
  useEffect(() => {
    const canvas=canvasRef.current;
    if(!canvas) return;
    const gl=canvas.getContext('webgl',{alpha:true,antialias:true,powerPreference:'low-power'});
    if(!gl) return;
    const vs=shader(gl,gl.VERTEX_SHADER,vertexShader), fs=shader(gl,gl.FRAGMENT_SHADER,fragmentShader);
    if(!vs||!fs) return;
    const program=gl.createProgram();
    if(!program) return;
    gl.attachShader(program,vs); gl.attachShader(program,fs); gl.linkProgram(program);
    if(!gl.getProgramParameter(program,gl.LINK_STATUS)) return;
    gl.useProgram(program);
    const positions:number[]=[], normals:number[]=[], uvs:number[]=[], indices:number[]=[];
    const rows=72, cols=108;
    for(let y=0;y<=rows;y++){
      const v=y/rows, phi=v*Math.PI;
      for(let x=0;x<=cols;x++){
        const u=x/cols, theta=u*Math.PI*2;
        const px=-Math.cos(theta)*Math.sin(phi), py=Math.cos(phi), pz=Math.sin(theta)*Math.sin(phi);
        positions.push(px,py,pz); normals.push(px,py,pz); uvs.push(u,v);
      }
    }
    for(let y=0;y<rows;y++) for(let x=0;x<cols;x++){
      const a=y*(cols+1)+x,b=a+cols+1;
      indices.push(a,b,a+1,b,b+1,a+1);
    }
    const bind=(name:string,data:number[],size:number)=>{
      const buffer=gl.createBuffer(); gl.bindBuffer(gl.ARRAY_BUFFER,buffer);
      gl.bufferData(gl.ARRAY_BUFFER,new Float32Array(data),gl.STATIC_DRAW);
      const loc=gl.getAttribLocation(program,name); gl.enableVertexAttribArray(loc);
      gl.vertexAttribPointer(loc,size,gl.FLOAT,false,0,0);
    };
    bind('aPosition',positions,3); bind('aNormal',normals,3); bind('aUv',uvs,2);
    const ib=gl.createBuffer(); gl.bindBuffer(gl.ELEMENT_ARRAY_BUFFER,ib);
    gl.bufferData(gl.ELEMENT_ARRAY_BUFFER,new Uint16Array(indices),gl.STATIC_DRAW);
    const projectionLoc=gl.getUniformLocation(program,'uProjection');
    const viewLoc=gl.getUniformLocation(program,'uView');
    const modelLoc=gl.getUniformLocation(program,'uModel');
    const timeLoc=gl.getUniformLocation(program,'uTime');
    const resolutionLoc=gl.getUniformLocation(program,'uResolution');
    const reduced=window.matchMedia('(prefers-reduced-motion: reduce)').matches;
    let frame=0, started=0, disposed=false, voiceState='idle';
    const onVoiceState=(event:Event)=>{voiceState=String((event as CustomEvent<string>).detail||'idle');};
    window.addEventListener('shivamWakeStatus',onVoiceState);
    const resize=()=>{
      const rect=canvas.getBoundingClientRect(), dpr=Math.min(window.devicePixelRatio||1,1.5);
      const w=Math.max(1,Math.round(rect.width*dpr)),h=Math.max(1,Math.round(rect.height*dpr));
      if(canvas.width!==w||canvas.height!==h){canvas.width=w;canvas.height=h;gl.viewport(0,0,w,h);}
    };
    const draw=(now:number)=>{
      if(disposed) return;
      resize(); if(!started) started=now;
      const t=(now-started)/1000, aspect=canvas.width/Math.max(1,canvas.height);
      gl.clearColor(0,0,0,0); gl.clear(gl.COLOR_BUFFER_BIT|gl.DEPTH_BUFFER_BIT);
      gl.enable(gl.DEPTH_TEST); gl.disable(gl.CULL_FACE);
      gl.uniformMatrix4fv(projectionLoc,false,matrixPerspective(0.78,aspect,0.1,20));
      gl.uniformMatrix4fv(viewLoc,false,translation(-2.9));
      const rates:Record<string,number>={listening:0.34,capturing:0.62,thinking:0.28,speaking:0.78};
      const rate=rates[voiceState]??0.22;
      const spin=reduced?0.12:t*rate;
      const pulse=(voiceState==='idle'?0.08:0.45+0.25*Math.sin(t*4.2));
      const pulseLoc=gl.getUniformLocation(program,'uPulse');
      gl.uniform1f(pulseLoc,pulse);
      const model=multiply(rotationY(spin),rotationX(-0.12));
      gl.uniformMatrix4fv(modelLoc,false,model);
      gl.uniform1f(timeLoc,t); gl.uniform2f(resolutionLoc,canvas.width,canvas.height);
      gl.drawElements(gl.TRIANGLES,indices.length,gl.UNSIGNED_SHORT,0);
      if(!reduced) frame=requestAnimationFrame(draw);
    };
    const observer=new ResizeObserver(()=>{resize();if(reduced)draw(performance.now());});
    observer.observe(canvas);
    frame=requestAnimationFrame(draw);
    return ()=>{disposed=true;cancelAnimationFrame(frame);observer.disconnect();window.removeEventListener('shivamWakeStatus',onVoiceState);gl.getExtension('WEBGL_lose_context')?.loseContext();};
  },[]);
  return <canvas ref={canvasRef} className="shivam-earth-3d" aria-label="फिरती त्रिमितीय पृथ्वी" role="img" />;
}

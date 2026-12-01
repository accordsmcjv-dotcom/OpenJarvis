import { useEffect, useRef } from 'react';

type ReactorState = 'idle' | 'listening' | 'thinking' | 'speaking' | 'executing' | string;

const vertexShader = `
attribute vec2 a_position;
varying vec2 v_uv;
void main() {
  v_uv = a_position * 0.5 + 0.5;
  gl_Position = vec4(a_position, 0.0, 1.0);
}`;

const fragmentShader = `
precision highp float;
varying vec2 v_uv;
uniform vec2 u_resolution;
uniform float u_time;
uniform float u_energy;

float hash(vec3 p) {
  p = fract(p * 0.3183099 + vec3(.1,.2,.3));
  p *= 17.0;
  return fract(p.x * p.y * p.z * (p.x + p.y + p.z));
}
mat2 rot(float a) { float c=cos(a), s=sin(a); return mat2(c,-s,s,c); }

void main() {
  vec2 uv = (gl_FragCoord.xy - 0.5*u_resolution) / min(u_resolution.x,u_resolution.y);
  vec3 ro = vec3(0.0, 0.0, 3.65);
  vec3 rd = normalize(vec3(uv * 1.32, -1.85));
  float t = u_time;
  vec3 col = vec3(0.004,0.012,0.035);

  // Deep-space points behind the reactor.
  vec2 starCell = floor(uv * 95.0);
  float star = step(.997, hash(vec3(starCell, 2.0)));
  col += star * vec3(.12,.55,.9) * (.35 + .65*sin(t*1.4 + hash(vec3(starCell,1.))*6.));

  // A physically lit spherical core.
  float b = dot(rd, ro);
  float disc = b*b - (dot(ro,ro) - .92*.92);
  if (disc > 0.0) {
    float hit = b - sqrt(disc);
    vec3 p = ro + rd * hit;
    vec3 n = normalize(p);
    vec3 lightDir = normalize(vec3(-.55,.72,1.2));
    float diffuse = max(dot(n,lightDir),0.0);
    float fresnel = pow(1.0-max(dot(n,-rd),0.0),3.2);
    float bands = sin(atan(n.y,n.x)*13.0 + n.z*22.0 - t*2.2);
    float plasma = .5 + .5*sin(n.x*17.0+n.y*13.0+n.z*19.0-t*2.8);
    vec3 base = mix(vec3(.008,.16,.48),vec3(.02,.72,1.0),plasma*.48+.18);
    col = base*(.22 + diffuse*.95) + vec3(.0,.28,.62)*fresnel*1.8;
    col += vec3(.08,.58,1.0)*pow(max(bands,0.0),8.0)*.18;
    col += vec3(.55,.9,1.0)*pow(max(dot(reflect(-lightDir,n),-rd),0.0),30.0)*.75;
    col *= 1.0 + u_energy*.18;
  }

  // Three tilted orbital planes, ray/plane intersections and annular geometry.
  for (int i=0; i<3; i++) {
    float fi = float(i);
    float angle = t*(.22 + fi*.075)*(mod(fi,2.0)*2.0-1.0);
    vec3 rro = ro;
    vec3 rrd = rd;
    rro.xy = rot(angle) * rro.xy;
    rrd.xy = rot(angle) * rrd.xy;
    float tilt = (fi-1.0)*.47 + .24;
    rro.yz = rot(tilt) * rro.yz;
    rrd.yz = rot(tilt) * rrd.yz;
    if (abs(rrd.z) > .0001) {
      float planeT = -rro.z/rrd.z;
      if (planeT > 0.0) {
        vec3 q = rro + rrd*planeT;
        float radius = length(q.xy);
        float ring = exp(-pow((radius-(1.12+fi*.105))/.018,2.0));
        float glow = exp(-pow((radius-(1.12+fi*.105))/.065,2.0));
        float sweep = .5+.5*sin(atan(q.y,q.x)*5.0-t*(1.8+fi));
        vec3 ringColor = mix(vec3(.02,.3,.85),vec3(.15,.92,1.0),sweep);
        col += ringColor*(ring*.95+glow*.2)*(.75+u_energy*.55);
        float node = exp(-pow(sin(atan(q.y,q.x)*3.0-t*(1.1+fi))/.055,2.0))*ring;
        col += vec3(.45,.9,1.0)*node*1.8;
      }
    }
  }

  // Soft atmospheric halo and vignette.
  float halo = exp(-pow(length(uv)-.72,2.0)/.075);
  col += vec3(.0,.16,.38)*halo*(.35+u_energy*.35);
  float vignette = smoothstep(1.45,.18,length(uv));
  col *= vignette;
  col = col/(1.0+col);
  gl_FragColor = vec4(col,1.0);
}`;

function compile(gl: WebGLRenderingContext, type: number, source: string) {
  const shader = gl.createShader(type);
  if (!shader) throw new Error('WebGL shader तयार झाला नाही');
  gl.shaderSource(shader, source);
  gl.compileShader(shader);
  if (!gl.getShaderParameter(shader, gl.COMPILE_STATUS)) {
    const message = gl.getShaderInfoLog(shader) || 'Shader compile अयशस्वी';
    gl.deleteShader(shader);
    throw new Error(message);
  }
  return shader;
}

export function ShivamReactor3D({ state = 'idle' }: { state?: ReactorState }) {
  const canvasRef = useRef<HTMLCanvasElement>(null);
  const stateRef = useRef(state);
  stateRef.current = state;

  useEffect(() => {
    const canvas = canvasRef.current;
    if (!canvas) return;
    const gl = canvas.getContext('webgl', { alpha: false, antialias: true, powerPreference: 'low-power' });
    if (!gl) return;

    let program: WebGLProgram | null = null;
    let frame = 0;
    let raf = 0;
    let start = performance.now();
    let width = 1;
    let height = 1;
    const reducedMotion = window.matchMedia('(prefers-reduced-motion: reduce)').matches;

    try {
      const vs = compile(gl, gl.VERTEX_SHADER, vertexShader);
      const fs = compile(gl, gl.FRAGMENT_SHADER, fragmentShader);
      program = gl.createProgram();
      if (!program) throw new Error('WebGL program तयार झाला नाही');
      gl.attachShader(program, vs);
      gl.attachShader(program, fs);
      gl.linkProgram(program);
      gl.deleteShader(vs);
      gl.deleteShader(fs);
      if (!gl.getProgramParameter(program, gl.LINK_STATUS)) throw new Error(gl.getProgramInfoLog(program) || 'WebGL link अयशस्वी');

      const buffer = gl.createBuffer();
      gl.bindBuffer(gl.ARRAY_BUFFER, buffer);
      gl.bufferData(gl.ARRAY_BUFFER, new Float32Array([-1,-1, 1,-1, -1,1, -1,1, 1,-1, 1,1]), gl.STATIC_DRAW);
      gl.useProgram(program);
      const position = gl.getAttribLocation(program, 'a_position');
      gl.enableVertexAttribArray(position);
      gl.vertexAttribPointer(position, 2, gl.FLOAT, false, 0, 0);
      const resolution = gl.getUniformLocation(program, 'u_resolution');
      const time = gl.getUniformLocation(program, 'u_time');
      const energy = gl.getUniformLocation(program, 'u_energy');

      const resize = () => {
        const rect = canvas.getBoundingClientRect();
        const dpr = Math.min(window.devicePixelRatio || 1, 1.5);
        width = Math.max(1, Math.floor(rect.width*dpr));
        height = Math.max(1, Math.floor(rect.height*dpr));
        canvas.width = width;
        canvas.height = height;
        gl.viewport(0,0,width,height);
        gl.useProgram(program);
        gl.uniform2f(resolution,width,height);
        draw();
      };
      const draw = () => {
        if (!program) return;
        const current = stateRef.current;
        const power = current === 'listening' ? .95 : current === 'thinking' ? 1 : current === 'speaking' ? .82 : current === 'executing' ? 1 : .35;
        gl.useProgram(program);
        gl.uniform1f(time, reducedMotion ? 0 : (performance.now()-start)/1000);
        gl.uniform1f(energy,power);
        gl.drawArrays(gl.TRIANGLES,0,6);
      };
      const animate = () => { draw(); if (!reducedMotion) raf = requestAnimationFrame(animate); };
      const observer = new ResizeObserver(resize);
      observer.observe(canvas);
      resize();
      if (!reducedMotion) raf = requestAnimationFrame(animate);
      return () => {
        cancelAnimationFrame(raf);
        observer.disconnect();
        if (buffer) gl.deleteBuffer(buffer);
        if (program) gl.deleteProgram(program);
      };
    } catch {
      // Keep the home screen usable on devices without a working WebGL driver.
      gl.clearColor(.005,.025,.07,1);
      gl.clear(gl.COLOR_BUFFER_BIT);
    }

    return () => { cancelAnimationFrame(raf); if (program) gl.deleteProgram(program); };
  }, []);

  return (
    <div className="shivam-reactor-3d" role="img" aria-label={`SHIVAM प्रत्यक्ष 3D ऊर्जा केंद्र — ${state}`}>
      <canvas ref={canvasRef} className="shivam-reactor-3d-canvas" />
      <span className="shivam-reactor-3d-label">SHIVAM · QUANTUM CORE</span>
    </div>
  );
}

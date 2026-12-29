/* BMO procedural WebGL companion: offline 3D mesh + transform-based character rig. */
(()=>{'use strict';
const mount=document.getElementById('bmo3dMount');if(!mount)return;
const canvas=document.getElementById('bmo3dCanvas'),status=document.getElementById('bmo3dStatus');
const gl=canvas.getContext('webgl',{alpha:true,antialias:true,powerPreference:'low-power'});
if(!gl){status.textContent='3D rendering unavailable; use the classic BMO fallback.';mount.classList.add('no3d');const fallback=document.getElementById('bmoMascot');if(fallback)fallback.style.display='flex';return;}
const vs=`attribute vec3 p;attribute vec3 n;uniform mat4 mvp;uniform mat4 model;varying vec3 normal;varying vec3 pos;void main(){pos=(model*vec4(p,1.)).xyz;normal=mat3(model)*n;gl_Position=mvp*vec4(p,1.);}`;
const fs=`precision mediump float;uniform vec3 color;varying vec3 normal;varying vec3 pos;void main(){vec3 L=normalize(vec3(-.4,.8,1.));float d=max(dot(normalize(normal),L),0.);float rim=pow(1.-max(dot(normalize(normal),normalize(vec3(0.,0.,3.)-pos)),0.),2.);gl_FragColor=vec4(color*(.38+.62*d)+vec3(.08,.22,.3)*rim,1.);}`;
function shader(type,src){const s=gl.createShader(type);gl.shaderSource(s,src);gl.compileShader(s);if(!gl.getShaderParameter(s,gl.COMPILE_STATUS))throw Error(gl.getShaderInfoLog(s));return s;}
const prog=gl.createProgram();gl.attachShader(prog,shader(gl.VERTEX_SHADER,vs));gl.attachShader(prog,shader(gl.FRAGMENT_SHADER,fs));gl.linkProgram(prog);if(!gl.getProgramParameter(prog,gl.LINK_STATUS))throw Error(gl.getProgramInfoLog(prog));gl.useProgram(prog);
const loc={p:gl.getAttribLocation(prog,'p'),n:gl.getAttribLocation(prog,'n'),mvp:gl.getUniformLocation(prog,'mvp'),model:gl.getUniformLocation(prog,'model'),color:gl.getUniformLocation(prog,'color')};
function mesh(data){let b=gl.createBuffer();gl.bindBuffer(gl.ARRAY_BUFFER,b);gl.bufferData(gl.ARRAY_BUFFER,new Float32Array(data),gl.STATIC_DRAW);return b;}
function cube(){let p=[],n=[],faces=[[1,0,0,1,0,0],[-1,0,0,-1,0,0],[0,1,0,0,1,0],[0,-1,0,0,-1,0],[0,0,1,0,0,1],[0,0,-1,0,0,-1]];faces.forEach(f=>{let a=f.slice(0,3),nn=f.slice(3),u=[0,1,0],v=[0,0,1];if(a[1]){u=[1,0,0];v=[0,0,1]}if(a[2]){u=[1,0,0];v=[0,1,0]}let pts=[];for(let i of [-1,1])for(let j of [-1,1])pts.push([a[0]+u[0]*i+v[0]*j,a[1]+u[1]*i+v[1]*j,a[2]+u[2]*i+v[2]*j]);let ix=[0,1,3,0,3,2];ix.forEach(k=>{p.push(...pts[k]);n.push(...nn)});});return {b:mesh(p),n:mesh(n),count:p.length/3};}
function sphere(){let p=[],n=[],lat=16,lon=24;for(let y=0;y<lat;y++){let a=y*Math.PI/lat,b=(y+1)*Math.PI/lat;for(let x=0;x<lon;x++){let c=x*2*Math.PI/lon,d=(x+1)*2*Math.PI/lon;let q=[[Math.sin(a)*Math.cos(c),Math.cos(a),Math.sin(a)*Math.sin(c)],[Math.sin(b)*Math.cos(c),Math.cos(b),Math.sin(b)*Math.sin(c)],[Math.sin(b)*Math.cos(d),Math.cos(b),Math.sin(b)*Math.sin(d)],[Math.sin(a)*Math.cos(d),Math.cos(a),Math.sin(a)*Math.sin(d)]];[0,1,2,0,2,3].forEach(i=>{p.push(...q[i]);n.push(...q[i]);});}}return {b:mesh(p),n:mesh(n),count:p.length/3};}
const box=cube(),ball=sphere();
function I(){return [1,0,0,0,0,1,0,0,0,0,1,0,0,0,0,1];}
function mul(a,b){let o=new Array(16);for(let c=0;c<4;c++)for(let r=0;r<4;r++)o[c*4+r]=a[r]*b[c*4]+a[4+r]*b[c*4+1]+a[8+r]*b[c*4+2]+a[12+r]*b[c*4+3];return o;}
function T(x,y,z){let m=I();m[12]=x;m[13]=y;m[14]=z;return m;}function S(x,y,z){let m=I();m[0]=x;m[5]=y;m[10]=z;return m;}
function RX(a){let m=I(),c=Math.cos(a),s=Math.sin(a);m[5]=c;m[6]=s;m[9]=-s;m[10]=c;return m;}function RY(a){let m=I(),c=Math.cos(a),s=Math.sin(a);m[0]=c;m[2]=-s;m[8]=s;m[10]=c;return m;}
function persp(f,asp,n,z){let t=1/Math.tan(f/2),m=new Array(16).fill(0);m[0]=t/asp;m[5]=t;m[10]=(z+n)/(n-z);m[11]=-1;m[14]=2*z*n/(n-z);return m;}
function look(){let m=I();m[13]=-.15;m[14]=-5.6;return m;}
function draw(g,model,col,viewproj){gl.bindBuffer(gl.ARRAY_BUFFER,g.b);gl.enableVertexAttribArray(loc.p);gl.vertexAttribPointer(loc.p,3,gl.FLOAT,false,0,0);gl.bindBuffer(gl.ARRAY_BUFFER,g.n);gl.enableVertexAttribArray(loc.n);gl.vertexAttribPointer(loc.n,3,gl.FLOAT,false,0,0);gl.uniformMatrix4fv(loc.model,false,model);gl.uniformMatrix4fv(loc.mvp,false,mul(viewproj,model));gl.uniform3fv(loc.color,col);gl.drawArrays(gl.TRIANGLES,0,g.count);}
let mode='idle',summoned=false,follow=false,roam=true,paused=false,start=performance.now(),x=0,z=0,yaw=0,last=0,gesture='';const reducedMotion=window.matchMedia('(prefers-reduced-motion: reduce)').matches;const face=document.getElementById('bmo3dFace');
function setMode(m){mode=m;status.textContent='BMO · '+m.toUpperCase();if(face)face.textContent=({idle:'⌣‿⌣',listening:'◉‿◉',thinking:'•‿•',speaking:'⌣ᴗ⌣',happy:'^‿^',error:'˃︿˂',summon:'✦‿✦',goodbye:'⌣︿⌣'})[m]||'⌣‿⌣';}
function drawBMO(t){let bob=Math.sin(t*2.4)*.045,turn=Math.sin(t*.65)*.12,walk=mode==='walking'?Math.sin(t*8)*.25:0,arm=mode==='greeting'?Math.sin(t*7)*.8:Math.sin(t*.8)*.05;
let root=mul(T(x,.1+bob,z),RY(yaw+turn));root=mul(root,S(1,1,1));
draw(box,mul(root,mul(T(0,.65,0),S(.68,.82,.28))),[.08,.72,.72],VP);
draw(box,mul(root,mul(T(0,.67,.30),S(.51,.58,.055))),[.035,.13,.19],VP);
draw(ball,mul(root,mul(T(-.19,.83,.37),S(.09,.12,.07))),[.96,.99,1],VP);draw(ball,mul(root,mul(T(.19,.83,.37),S(.09,.12,.07))),[.96,.99,1],VP);
draw(ball,mul(root,mul(T(-.19,.83,.43),S(.035,.055,.025))),[.02,.07,.12],VP);draw(ball,mul(root,mul(T(.19,.83,.43),S(.035,.055,.025))),[.02,.07,.12],VP);
draw(box,mul(root,mul(T(0,.55,.39),S(.16,mode==='speaking'?.055+Math.abs(Math.sin(t*12))*.05:.025,.025))),[.04,.26,.32],VP);
draw(ball,mul(root,mul(T(-.42,.4,.02),mul(RZ(arm),S(.12,.34,.13)))),[.08,.68,.7],VP);draw(ball,mul(root,mul(T(.42,.4,.02),mul(RZ(-arm),S(.12,.34,.13)))),[.08,.68,.7],VP);
draw(box,mul(root,mul(T(-.28,-.27,0),mul(RX(walk),S(.16,.35,.16)))),[.04,.3,.4],VP);draw(box,mul(root,mul(T(.28,-.27,0),mul(RX(-walk),S(.16,.35,.16)))),[.04,.3,.4],VP);
draw(ball,mul(root,mul(T(-.25,.32,.34),S(.08,.08,.05))),[1,.75,.1],VP);draw(ball,mul(root,mul(T(.25,.32,.34),S(.08,.08,.05))),[1,.75,.1],VP);
}
function RZ(a){let m=I(),c=Math.cos(a),s=Math.sin(a);m[0]=c;m[1]=s;m[4]=-s;m[5]=c;return m;}
let VP;
function frame(now){if(paused)return;let t=(now-start)/1000,dt=Math.min(.04,(now-last)/1000||.016);last=now;const w=canvas.clientWidth,h=canvas.clientHeight,dpr=Math.min(devicePixelRatio||1,1.5);if(canvas.width!==Math.floor(w*dpr)||canvas.height!==Math.floor(h*dpr)){canvas.width=Math.floor(w*dpr);canvas.height=Math.floor(h*dpr);}gl.viewport(0,0,canvas.width,canvas.height);gl.clearColor(0,0,0,0);gl.clear(gl.COLOR_BUFFER_BIT|gl.DEPTH_BUFFER_BIT);gl.enable(gl.DEPTH_TEST);VP=mul(persp(0.8,canvas.width/canvas.height,.1,30),look());
if(roam&&!reducedMotion&&!summoned&&mode==='idle'&&t-lastRoam>7){lastRoam=t;goalX=(Math.random()-.5)*1.6;goalZ=(Math.random()-.5)*.35;setMode('walking');}
if(mode==='walking'){x+=(goalX-x)*dt*.55;z+=(goalZ-z)*dt*.55;yaw=Math.atan2(goalX-x,1);if(Math.abs(goalX-x)<.08&&Math.abs(goalZ-z)<.08)setMode('idle');}
if(follow&&summoned){x+=(0-x)*dt*.8;z+=(0-z)*dt*.8;}
if(mode==='summon'){let q=Math.min(1,(now-actionAt)/1300);x=0;z=0;mount.style.setProperty('--summon-progress',q);if(q>=1)setMode('happy');}
drawBMO(reducedMotion?0:t);requestAnimationFrame(frame);}
let lastRoam=0,goalX=0,goalZ=0,actionAt=performance.now();
function command(c){actionAt=performance.now();summoned=true;switch(c){case'summon':setMode('summon');mount.classList.add('materializing');setTimeout(()=>mount.classList.remove('materializing'),1400);break;case'dismiss':setMode('goodbye');summoned=false;follow=false;roam=true;mount.classList.add('vanishing');setTimeout(()=>{mount.classList.remove('vanishing');setMode('idle');},700);break;case'follow':follow=true;setMode('happy');break;case'stop':follow=false;roam=false;setMode('idle');break;case'greet':setMode('greeting');setTimeout(()=>setMode('idle'),1600);break;case'listen':setMode('listening');break;case'think':setMode('thinking');break;case'speak':setMode('speaking');setTimeout(()=>setMode('idle'),2500);break;case'error':setMode('error');break;case'happy':setMode('happy');setTimeout(()=>setMode('idle'),1300);break;}}
window.BMO3D={command,setMode,available:true};
mount.querySelectorAll('[data-bmo3d]').forEach(b=>b.addEventListener('click',()=>command(b.dataset.bmo3d)));
canvas.addEventListener('click',()=>command('greet'));canvas.addEventListener('touchstart',()=>command('greet'),{passive:true});
let touch=null;canvas.addEventListener('pointerdown',e=>{touch=e.clientX;canvas.setPointerCapture(e.pointerId)});canvas.addEventListener('pointerup',e=>{if(touch!==null&&Math.abs(e.clientX-touch)>20){roam=true;setMode('walking');goalX=(e.clientX/canvas.clientWidth-.5)*2;touch=null;}});
setMode('idle');requestAnimationFrame(frame);
document.addEventListener('visibilitychange',()=>{paused=document.hidden;if(!paused)requestAnimationFrame(frame);});
})();
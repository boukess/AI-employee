/* FRBOUKE top-header liquid glass navigation. Public destinations only.
   Player, cart, and hamburger stay in the original right-side controls. */
(function(){
"use strict";
const paths=["/","/shop.html","/work.html","/clothing.html","/donate.html","/about.html",null];
const names=["Home","Packages","MK's Archive of the WRLD","Clothing","Donate","About","Search"];
const titles=["Home","Editing packages and game-day coverage","MK's Archive of the WRLD","Clothing","Donate","About and help","Search the site"];
const icons=[
'<path d="M10 34V20a12 12 0 0 1 24 0v14"/><path d="M22 34v-8"/>',
'<rect x="6" y="8" width="32" height="28" rx="5"/><path d="M18 15l12 7-12 7z"/>',
'<rect x="7" y="9" width="30" height="26" rx="4"/><circle cx="28" cy="17" r="3"/><path d="M8 30l9-9 7 7 4-4 8 8"/>',
'<path d="M15 9l-9 5 4 9 5-2v15h14V21l5 2 4-9-9-5a7 7 0 0 1-14 0z"/>',
'<path d="M22 35S6 25 6 17a8 8 0 0 1 16-1 8 8 0 0 1 16 1c0 8-16 18-16 18z"/>',
'<circle cx="22" cy="15" r="6"/><path d="M10 35a12 12 0 0 1 24 0"/>',
'<circle cx="19" cy="19" r="11"/><path d="M27 27l10 10"/>'
];
const xs=[240,390,540,690,840,990,1140],acc=[[.55,.4,1],[.2,.75,1],[1,.62,.2],[1,.32,.6],[.3,1,.7],[.7,.7,1],[.14,.85,1]];
const routes={"/":0,"/index.html":0,"/shop.html":1,"/work.html":2,"/clothing.html":3,"/donate.html":4,"/about.html":5};
const path=location.pathname, route=routes[path];
if(route===undefined || document.querySelector(".fr-flow"))return;
const header=document.querySelector("header.h-top"), row=header?.querySelector(".h-bar"), actions=row?.querySelector(".h-actions"), form=document.getElementById("h-search");
if(!row||!actions||!form)return;
const dock=document.createElement("div");dock.className="fr-flow";
const canvas=document.createElement("canvas");canvas.className="fr-flow-canvas";canvas.setAttribute("aria-hidden","true");
const nav=document.createElement("nav");nav.setAttribute("aria-label","Explore FRBOUKE");dock.append(canvas,nav);
let current=route, frame=0, moving=false, destination=null, started=0, duration=0, complete=null, timer=0;
const reduce=window.matchMedia("(prefers-reduced-motion: reduce)");
const clamp=v=>Math.min(1,Math.max(0,v)),lerp=(a,b,u)=>a+(b-a)*u,eIO=u=>u<.5?4*u*u*u:1-Math.pow(-2*u+2,3)/2;
const panel=document.createElement("div");panel.className="fr-flow-search-panel";panel.id="fr-flow-search-panel";panel.hidden=true;
const links=names.map((name,i)=>{
 const a=document.createElement(i===6?"button":"a");a.className="fr-flow-link"+(i===2?" fr-flow-archive":"");a.style.setProperty("--tab-x",((xs[i]-100)/1180*100)+"%");
 a.title=titles[i];a.setAttribute("aria-label",titles[i]);
 if(i===6){a.type="button";a.setAttribute("aria-expanded","false");a.setAttribute("aria-controls",panel.id);}else{a.href=paths[i];if(i===route)a.setAttribute("aria-current","page");}
 a.innerHTML='<span class="fr-flow-icon" aria-hidden="true"><svg viewBox="0 0 44 44">'+icons[i]+'</svg></span><span class="fr-flow-label">'+name+'</span>';
 for(const stroke of a.querySelectorAll("path,rect,circle")){stroke.setAttribute("pathLength","1");stroke.style.strokeDasharray="1";stroke.style.strokeDashoffset="0";}
 nav.append(a);return a;
});
let g=null;
const VS="#version 300 es\nin vec2 a;void main(){gl_Position=vec4(a,0.,1.);}";
const FS="#version 300 es\nprecision highp float;\nuniform vec2 uRes;uniform float uDpr,uT;uniform vec3 uView,uB,uAcc,uTap;uniform float uSw;\nout vec4 o;\nconst float TAU=6.2831853;\nfloat sq(float x){return x*x;}\nfloat h21(vec2 p){p=fract(p*vec2(123.34,456.21));p+=dot(p,p+45.32);return fract(p.x*p.y);}\nfloat noise(vec2 p){vec2 i=floor(p),f=fract(p);f=f*f*(3.-2.*f);return mix(mix(h21(i),h21(i+vec2(1,0)),f.x),mix(h21(i+vec2(0,1)),h21(i+1.),f.x),f.y);}\nfloat fbm(vec2 p){float s=0.,a=.5;for(int i=0;i<4;i++){s+=a*noise(p);p=mat2(1.6,1.2,-1.2,1.6)*p+7.1;a*=.5;}return s;}\nfloat sdBox(vec2 p,vec2 b,float r){vec2 q=abs(p)-b+r;return length(max(q,0.))+min(max(q.x,q.y),0.)-r;}\nfloat smin(float a,float b,float k){float h=clamp(.5+.5*(b-a)/k,0.,1.);return mix(b,a,h)-k*h*(1.-h);}\nvec2 bead(){return vec2(uB.x,572.-uB.y*46.);}\nfloat shape(vec2 p){\n float bar=sdBox(p-vec2(690.,600.),vec2(554.,62.),46.);\n vec2 q=p-bead();float sx=uB.z;q.x/=sx;q.y*=mix(1.,sx,.35);\n float bd=(length(q)-46.)*min(1.,1./mix(1.,sx,.35));\n return smin(bar,bd,38.);}\nvec3 bg(vec2 p){\n float ph=TAU*uT/8.;\n vec3 c=vec3(.012,.012,.018);\n vec2 u=p/1380.;\n float n=fbm(u*2.2+vec2(cos(ph),sin(ph))*.18);\n c+=vec3(.05,.06,.11)*smoothstep(.35,.85,n)*.7;\n vec2 d=p-vec2(uB.x,650.);\n c+=uAcc*exp(-dot(d*vec2(1.,1.5),d*vec2(1.,1.5))/(2.*230.*230.))*.42;\n vec2 d2=p-vec2(1380.-uB.x,430.);\n c+=uAcc.zxy*exp(-dot(d2,d2)/(2.*300.*300.))*.1;\n return c;}\nvoid main(){\n vec2 p=(vec2(gl_FragCoord.x,uRes.y-gl_FragCoord.y)/uDpr-uView.xy)/uView.z+vec2(690.,540.);\n float d=shape(p);float e=1.5;\n vec2 g=vec2(shape(p+vec2(e,0.))-d,shape(p+vec2(0.,e))-d)/e;\n float inM=smoothstep(.8,-.8,d);\n vec3 col=bg(p);\n col*=1.-.5*exp(-max(d,0.)/34.)*(1.-inM)*smoothstep(520.,640.,p.y+40.);\n if(inM>0.){\n  float edge=exp(d/15.);\n  vec2 off=-g*edge*46.;\n  vec3 fr=vec3(0.);\n  for(int i=0;i<4;i++){float an=float(i)*1.5708+.6;fr+=bg(p+off+vec2(cos(an),sin(an))*40.);}\n  fr*=.25;\n  vec3 glass=fr*.5+vec3(.03,.03,.04);\n  glass+=fr*edge*.4;\n  // light source living inside the glass, travelling with the active tab\n  vec2 b=bead();vec2 q=p-vec2(b.x,b.y+10.);\n  float l=length(q*vec2(1./uB.z,1.15));\n  glass+=uAcc*(exp(-l/78.)*.5+exp(-l/26.)*.55*uB.y)+vec3(1.)*exp(-l/12.)*.12*uB.y;\n  // tap ripple\n  float r=length(p-vec2(uTap.x,600.));\n  glass+=(uAcc*.6+.2)*exp(-sq((r-20.-uTap.y*90.)/3.))*max(0.,1.-uTap.y/.45)*.22*step(0.,uTap.y);\n  // rim\n  float rim=exp(-sq((d+1.3)/1.1));\n  float lit=.2+.8*pow(clamp(dot(normalize(g+1e-4),normalize(vec2(-.35,-.94))),0.,1.),1.4);\n  glass+=(vec3(1.)*.55+uAcc*.35)*rim*lit;\n  float ang=atan(g.y,g.x);\n  glass+=(.5+.5*cos(ang*2.+p.x*.006+vec3(0.,2.1,4.2)))*rim*.16;\n  // one soft light sweep across the glass after each landing\n  float sx=136.+1108.*uSw+(p.y-600.)*.7;\n  glass+=vec3(1.)*exp(-sq((p.x-sx)/46.))*sin(3.14159*uSw)*.06;\n  glass+=vec3(1.)*.05*smoothstep(-30.,-4.,d)*clamp((600.-p.y)/62.,0.,1.);\n  // small specular on the bead cap\n  vec2 s=p-(b+vec2(-14.,-20.)*uB.y);\n  glass+=vec3(1.)*exp(-dot(s*vec2(.6,1.4),s*vec2(.6,1.4))/60.)*.22*uB.y;\n  glass+=(h21(p)-.5)*.012;\n  col=mix(col,glass,inM);\n }\n col*=1.-.35*smoothstep(420.,900.,length(p-vec2(690.,540.)));\n col=1.-exp(-col*1.25);\n col+=(h21(p+fract(uT*7.))-.5)/255.;\n float alpha=max(inM, .42*exp(-max(d,0.)/22.));\n o=vec4(col,alpha);}";
function initGL(){
 let gl=canvas.getContext("webgl2",{alpha:true,antialias:false,premultipliedAlpha:false});
 if(!gl)return null;
 function compile(type,src){
  const s=gl.createShader(type);gl.shaderSource(s,src);gl.compileShader(s);
  if(!gl.getShaderParameter(s,gl.COMPILE_STATUS)){gl.deleteShader(s);throw Error("Shader compile failed");}
  return s;
 }
 const vert=compile(gl.VERTEX_SHADER,VS),frag=compile(gl.FRAGMENT_SHADER,FS),pr=gl.createProgram();
 gl.attachShader(pr,vert);gl.attachShader(pr,frag);gl.linkProgram(pr);
 if(!gl.getProgramParameter(pr,gl.LINK_STATUS))throw Error("Shader link failed");
 gl.useProgram(pr);
 const buf=gl.createBuffer();gl.bindBuffer(gl.ARRAY_BUFFER,buf);gl.bufferData(gl.ARRAY_BUFFER,new Float32Array([-1,-1,3,-1,-1,3]),gl.STATIC_DRAW);
 const a=gl.getAttribLocation(pr,"a");gl.enableVertexAttribArray(a);gl.vertexAttribPointer(a,2,gl.FLOAT,false,0,0);
 const u=Object.fromEntries(["uRes","uDpr","uT","uView","uB","uAcc","uTap","uSw"].map(n=>[n,gl.getUniformLocation(pr,n)]));
 return {gl,u};
}
function render(s,t){
 const w=dock.clientWidth,h=dock.clientHeight,k=w/1180;
 if(!w||!h)return;
 const col=s.color.map(x=>Math.round(x*255));
 dock.style.setProperty("--bead-x",((s.x-100)/1180*100)+"%");
 dock.style.setProperty("--bead-y",((h/2+(572-46*s.rise-570)*k)/h*100)+"%");
 dock.style.setProperty("--bead-color","rgb("+col.join(",")+")");
 dock.style.setProperty("--bead-scale",String(1/(1+.35*(s.sx-1))));
 dock.style.setProperty("--bead-wide",String(s.sx));
 if(g){
 const {gl,u}=g, dpr=Math.min(2,devicePixelRatio||1);
 if(canvas.width!==Math.round(w*dpr)||canvas.height!==Math.round(h*dpr)){canvas.width=Math.round(w*dpr);canvas.height=Math.round(h*dpr);}
 gl.viewport(0,0,canvas.width,canvas.height);
 gl.uniform2f(u.uRes,canvas.width,canvas.height);gl.uniform1f(u.uDpr,dpr);gl.uniform1f(u.uT,t%8);
 gl.uniform3f(u.uView,w/2,h/2-30*k,k);gl.uniform3f(u.uB,s.x,s.rise,s.sx);
 gl.uniform3fv(u.uAcc,s.color);gl.uniform3f(u.uTap,s.tapX,s.tapAge,0);gl.uniform1f(u.uSw,s.sweep);
 gl.drawArrays(gl.TRIANGLES,0,3);
 }
 links.forEach((a,i)=>{
 const lift=Math.pow(clamp(1-Math.abs(s.x-xs[i])/96),1.5)*clamp(s.rise);
 a.style.setProperty("--lift",(72*k*lift)+"px");
 a.style.setProperty("--growth",String(1+.1*lift));
 a.style.setProperty("--icon-opacity",String(lerp(.62,1,clamp(lift*1.3))));
 a.style.setProperty("--label-opacity",String(lerp(.75,1,lift)));
 for(const stroke of a.querySelectorAll("path,rect,circle")) stroke.style.strokeDashoffset=String(i===s.target?1-s.draw:0);
 });
}
function settled(i){return {x:xs[i],rise:1,sx:1,color:acc[i],tapX:xs[i],tapAge:-1,sweep:0,target:i,draw:1};}
let last=settled(route);
function finish(){
 if(!moving)return;
 moving=false;cancelAnimationFrame(frame);clearTimeout(timer);current=destination;last=settled(current);render(last,0);
 const action=complete;complete=null;if(action)action();
}
function next(now){
 if(!moving)return;
 const t=(now-started)/1000,k=clamp(t/duration),u=eIO(k);
 const dive=Math.sin(Math.PI*Math.min(1,k*1.08));
 last={x:lerp(xs[current],xs[destination],u),rise:1-.9*Math.pow(dive,.7),sx:1+.55*Math.sin(Math.PI*k)*(Math.abs(destination-current)>1?1.25:1),color:acc[current].map((v,i)=>lerp(v,acc[destination][i],u)),tapX:xs[destination],tapAge:t,sweep:clamp((t-duration*.9)/.9),target:destination,draw:k<.5?1-eIO(clamp((k-.25)/.25)):1-Math.pow(1-clamp((t-duration*.5)/.6),5)};
 render(last,t);
 if(k>=1){finish();return;}frame=requestAnimationFrame(next);
}
function cancelMove(){
 if(!moving)return;moving=false;cancelAnimationFrame(frame);clearTimeout(timer);complete=null;
 current=destination;last=settled(current);render(last,0);
}
function animate(i,action){
 cancelMove();
 if(reduce.matches||i===current){current=i;last=settled(i);render(last,0);if(action)action();return;}
 destination=i;moving=true;started=performance.now();duration=Math.abs(i-current)<=1?.7:Math.abs(i-current)<=3?.9:1;complete=action;
 frame=requestAnimationFrame(next);timer=setTimeout(finish,duration*1000+200);
}
function closeSearch(reset=true){
 if(panel.hidden)return;panel.hidden=true;links[6].setAttribute("aria-expanded","false");
 if(reset){cancelMove();current=route;last=settled(route);render(last,0);}
}
function toggleSearch(){
 if(!panel.hidden){closeSearch();links[6].focus();return;}
 window.boukeMenu?.close();panel.hidden=false;links[6].setAttribute("aria-expanded","true");
 animate(6,null);form.querySelector('input[type="search"]')?.focus();
}
links.forEach((link,i)=>link.addEventListener("click",e=>{
 if(i===6){toggleSearch();return;}
 if(e.defaultPrevented||e.button!==0||e.metaKey||e.ctrlKey||e.shiftKey||e.altKey||reduce.matches)return;
 if(moving){cancelMove();return;}
 if(i===route&&panel.hidden)return;
 e.preventDefault();closeSearch(false);animate(i,()=>location.assign(link.href));
}));
document.addEventListener("click",e=>{if(!panel.hidden&&!panel.contains(e.target)&&!links[6].contains(e.target)&&!dock.contains(e.target))closeSearch();});
document.addEventListener("keydown",e=>{if(e.key==="Escape"&&!panel.hidden){closeSearch();links[6].focus();}});
const sheet=document.createElement("link");sheet.rel="stylesheet";sheet.href="/assets/flow-nav.css";
sheet.addEventListener("load",()=>{
 if(dock.isConnected)return;
 const archiveMenu=document.querySelector('#h-drawer a[href="./work.html"]');
 if(archiveMenu){for(const node of archiveMenu.childNodes){if(node.nodeType===3&&node.textContent.trim())node.textContent=names[2];}archiveMenu.setAttribute("aria-label",names[2]);}
 const style=document.createElement("style");style.textContent="\n/* Navigation is part of the existing shared header, not a separate page section. */\n.fr-flow-top{display:flex!important;align-items:center;gap:12px;flex-wrap:nowrap;padding-block:2px}\n.fr-flow-top .h-logo{order:0;flex-shrink:0}\n.fr-flow-top .h-actions{order:2;flex-shrink:0;margin-left:0}\n.fr-flow-top .fr-flow{order:1;flex:1;min-width:0;width:100%;max-width:760px;margin:0 auto;aspect-ratio:1180/220;--bead-x:11.864%}\n.fr-flow-top .fr-flow::before{left:3.05%;right:3.05%}\n.fr-flow-top .fr-flow::after{width:7.797%}\n.fr-flow-top .fr-flow-link{width:12.7119%;background:none;border:0;padding:0;font:inherit;cursor:pointer;color:#fff}\n.fr-flow-top .fr-flow-icon{width:31%;max-width:32px;top:63.64%}\n.fr-flow-top .fr-flow-label{font-size:clamp(9px,1.1vw,12px);top:72%;letter-spacing:-.015em}\n.fr-flow-top .fr-flow-archive .fr-flow-icon{top:53%}\n.fr-flow-top .fr-flow-archive .fr-flow-label{top:68%;white-space:normal;line-height:1.08;font-size:clamp(8px,1vw,11px);overflow-wrap:normal;text-wrap:balance}\n.fr-flow-top .fr-flow-link:focus-visible{outline:2px solid white;outline-offset:-2px}\n.fr-flow-search-panel{padding:0 0 10px}\n.fr-flow-search-panel .h-search{display:flex!important;max-width:720px;margin:0 auto;min-height:42px}\n.fr-flow-search-panel[hidden]{display:none!important}\n.fr-flow-search-panel .h-search input{min-width:0}\n@media(max-width:1000px){\n .fr-flow-top{flex-wrap:wrap;padding-block:9px 0;gap:0 8px}\n .fr-flow-top .h-logo{order:0}\n .fr-flow-top .h-actions{order:1;margin-left:auto}\n .fr-flow-top .fr-flow{order:2;flex:1 0 100%;width:100%;max-width:760px;margin:0 auto}\n}\n@media(max-width:440px){\n .fr-flow-top .fr-flow{aspect-ratio:1180/245;min-height:90px}\n .fr-flow-top .fr-flow-label{font-size:9px;top:73%}\n .fr-flow-top .fr-flow-archive .fr-flow-icon{top:40%}\n .fr-flow-top .fr-flow-archive .fr-flow-label{top:54%;font-size:8px;line-height:1.08}\n .fr-flow-top .h-actions{gap:4px}\n .fr-flow-top .h-actions .h-player{padding-inline:7px}\n .fr-flow-top .h-act:not(.h-player){width:36px;height:38px}\n}\n";document.head.append(style);
 if(!actions.querySelector(".h-player")){
  const player=document.createElement("a");player.className="h-act h-player";player.href="/videos.html";
  player.innerHTML='<svg aria-hidden="true" viewBox="0 0 24 24"><path d="M7 4l13 8-13 8Z"/></svg>Player';actions.prepend(player);
 }
 row.classList.add("fr-flow-top");row.insertBefore(dock,actions);
 panel.append(form);row.after(panel);
 try{g=initGL();}catch(_){g=null;}
 dock.classList.toggle("fr-flow-gl",!!g);render(last,0);
 if(window.ResizeObserver)new ResizeObserver(()=>render(last,0)).observe(dock);
 else window.addEventListener("resize",()=>render(last,0),{passive:true});
});
canvas.addEventListener("webglcontextlost",e=>{e.preventDefault();g=null;dock.classList.remove("fr-flow-gl");canvas.hidden=true;});
document.head.append(sheet);
})();

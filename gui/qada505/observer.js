"use strict";
const $=id=>document.getElementById(id);
function int(id,lo,hi){const v=Number($(id).value);if(!Number.isInteger(v)||v<lo||v>hi)throw Error("out of range");return v}
function mul(a,b){let r=0;for(let i=0;i<2;i++)if(b&(1<<i))r^=a<<i;if(r&4)r^=7;return r}
function matrix(){try{const a=int("x",0,3),b=int("z",0,3),m=$("model").value;
const rows=Array.from({length:4},()=>Array(4).fill("0"));
for(let j=0;j<4;j++){let k=m==="cyclic"?(j+a)%4:j^a;
let p=m==="cyclic"?b*j%4:m==="gf4"?2*(mul(b,j)^mul(mul(b,j),mul(b,j))):2*((((b&j)&1)+((b&j)>>1))%2);
rows[k][j]=["1","i","-1","-i"][p];}
$("matrix").textContent=rows.map(r=>r.map(x=>x.padStart(3)).join(" ")).join("\n");}catch(e){$("matrix").textContent=e.message}}
function fer(){try{const p=BigInt(int("p",0,1000000)),q=1000000n,den=(15n*q)**5n;
let n=0n;[0,0,2250,33450,247950,745470].forEach((v,w)=>{let k=BigInt(w);n+=BigInt(v)*p**k*(q-p)**(5n-k)*15n**(5n-k)});
function gcd(a,b){while(b){[a,b]=[b,a%b]}return a}
let d=gcd(n,den);$("fer").textContent="FER = "+n/d+" / "+den/d+"\nApprox. "+(Number(n)/Number(den)*100).toPrecision(9)+"% (ideal packed depolarisation)";}catch(e){$("fer").textContent=e.message}}
let data=null,rows=[],generation=0;
function draw(pcm){const c=$("wave"),ctx=c.getContext("2d");ctx.clearRect(0,0,c.width,c.height);
if(!pcm)return;const colors=["#6ee7b7","#fbbf24","#7dd3fc"];["original","noisy","filtered"].forEach((k,i)=>{const a=pcm[k];if(!Array.isArray(a)||a.length!==128||a.some(x=>!Number.isInteger(x)||x<-32768||x>32767))return;
ctx.strokeStyle=colors[i];ctx.beginPath();a.forEach((v,j)=>{const x=j*c.width/127,y=40+80*i-v/32768*36;if(j)ctx.lineTo(x,y);else ctx.moveTo(x,y)});ctx.stroke();ctx.fillStyle=colors[i];ctx.fillText(k,4,12+i*80)})}
function show(){try{let r=rows.length?rows[int("index",0,rows.length-1)]:data;draw(r&&r.pcm);$("details").textContent=JSON.stringify(r,null,2).slice(0,50000)}catch(e){$("details").textContent=e.message}}
$("file").addEventListener("change",async()=>{const token=++generation;data=null;rows=[];draw(null);$("details").textContent="";try{const f=$("file").files[0];if(!f||f.size>32*1024*1024)throw Error("missing or oversized receipt");const raw=await f.text();if(token!==generation)return;const obj=JSON.parse(raw);if(!obj||!["qada505.observer.v1","qada503.nexus.v1","qada502.exact.v1","qada504.transport.v1"].includes(obj.schema))throw Error("unsupported schema");
data=obj;rows=obj.schema==="qada505.observer.v1"?obj.rows:obj.schema==="qada503.nexus.v1"?obj.structured:obj.schema==="qada504.transport.v1"?obj.batches:[obj];if(!Array.isArray(rows)||rows.length>10000)throw Error("invalid records");$("index").max=Math.max(0,rows.length-1);$("index").value=0;$("status").textContent=obj.schema+" — imported, NOT VERIFIED ("+rows.length+" records)";show()}catch(e){if(token!==generation)return;data=null;rows=[];$("status").textContent=e.message}});
for(const id of ["model","x","z"])$(id).addEventListener("input",matrix);$("p").addEventListener("input",fer);$("index").addEventListener("input",show);matrix();fer();

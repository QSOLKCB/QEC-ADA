// SPDX-License-Identifier: MPL-2.0
// Bun-only orchestration; no packages, no shell, no network.
export const VERSION = "1.4.5";
const ROOT = import.meta.dir + "/..";
const MAX_INPUT = 4_000_000;
const MAX_OUTPUT = 32_000_000;
const ns = () => Math.round(performance.now() * 1e6);
const require = (ok, message) => { if (!ok) throw new Error(message); };

export function validate(groups) {
  require(Array.isArray(groups) && groups.length >= 1 && groups.length <= 6, "group bound");
  for (const g of groups) {
    require(g !== null && typeof g === "object" &&
      Object.keys(g).sort().join(",") === "args,engine,payloads", "group shape");
    const {engine, args, payloads} = g;
    require(engine === "bp" || engine === "joint", "engine");
    require(Array.isArray(args) && args.length === (engine === "bp" ? 5 : 4) &&
      args.slice(0,4).every(x => typeof x === "string" && /^[0-9]{1,3}$/.test(x)), "arguments");
    const [p,n,m,rounds] = args.slice(0,4).map(Number);
    require([2,3].includes(p) && n >= 1 && n <= (engine === "bp" ? 256 : 128) &&
      m >= 1 && m <= 128 && rounds >= 1 && rounds <= (engine === "bp" ? 32 : 6), "argument bounds");
    require(engine === "joint" || ["native","reuse"].includes(args[4]), "split policy");
    require(Array.isArray(payloads) && payloads.length >= 1 && payloads.length <= 64, "frame count");
    const q = engine === "bp" ? p : p*p;
    for (const payload of payloads) {
      require(typeof payload === "string" && payload.length <= 40000 && payload.endsWith("\n"), "frame bound");
      const lines = payload.slice(0,-1).split("\n");
      const rows = lines.slice(0,m);
      require(lines.length === m+1+n &&
        rows.every(r => r.length === n && [...r].every(c => /^[0-8]$/.test(c) && Number(c)<q)) &&
        rows.reduce((s,r) => s+[...r].filter(c=>c!=="0").length,0)<=2048 &&
        lines[m].length === m && [...lines[m]].every(c=>/^[0-2]$/.test(c)&&Number(c)<p),
        "matrix or syndrome");
      for (const row of lines.slice(m+1)) {
        require(row.length===2*q && /^[0-9]+$/.test(row), "prior shape");
        const costs=row.match(/../g).map(Number);
        require(Math.min(...costs)===0 && Math.max(...costs)<=31,"prior range");
      }
    }
  }
  return groups;
}

export function shards(payloads) {
  const result=[];
  for(let i=0;i<payloads.length;i+=4) result.push(payloads.slice(i,i+4));
  return result;
}

async function launch(g,payloads,batch) {
  const executable=ROOT+"/build/bin/qec_"+g.engine+(batch?"_batch":"_cli");
  const args=[executable,...g.args,...(batch?[String(payloads.length)]:[])];
  const proc=Bun.spawn(args,{cwd:ROOT,stdin:new TextEncoder().encode(payloads.join("")),
    stdout:"pipe",stderr:"pipe",timeout:45000,killSignal:"SIGKILL",maxBuffer:MAX_OUTPUT});
  const [out,err,exit]=await Promise.all([
    new Response(proc.stdout).arrayBuffer(),new Response(proc.stderr).arrayBuffer(),proc.exited
  ]);
  require(exit===0 && err.byteLength===0 && out.byteLength<=MAX_OUTPUT,"native failure/output bound");
  const bytes=new Uint8Array(out);
  require(bytes.every(b=>b<128),"non-ASCII native output");
  return new TextDecoder().decode(bytes);
}

export async function dispatch(groups,mode,run=launch) {
  require(["B","D","E"].includes(mode),"Bun mode");
  validate(groups);
  const outputs=[];
  let launches=0;
  for(const group of groups) {
    const payloads=group.payloads;
    if(mode==="B") {
      const pieces=[];
      for(const p of payloads) { pieces.push(await run(group,[p],false)); launches++; }
      outputs.push(pieces.join(""));
    } else if(mode==="D") {
      outputs.push(await run(group,payloads,true)); launches++;
    } else {
      const chunks=shards(payloads),pieces=[];
      for(let i=0;i<chunks.length;i+=4) {
        const settled=await Promise.allSettled(chunks.slice(i,i+4).map(p=>run(group,p,true)));
        launches+=settled.length;
        for(const r of settled) {
          if(r.status!=="fulfilled") throw r.reason;
          pieces.push(r.value);
        }
      }
      outputs.push(pieces.join(""));
    }
  }
  return {outputs,launches};
}

if(import.meta.main) {
  require(Bun.version===VERSION,"pinned Bun version required: "+VERSION);
  require(process.argv.length===3 && ["B","D","E"].includes(process.argv[2]),"driver mode");
  let start=ns();
  const reader=Bun.stdin.stream().getReader();
  const decoder=new TextDecoder("utf-8",{fatal:true});
  let raw="",size=0;
  try {
    while(true) {
      const {done,value}=await reader.read();
      if(done) break;
      size+=value.byteLength;
      require(size<=MAX_INPUT,"input bound");
      raw+=decoder.decode(value,{stream:true});
    }
    raw+=decoder.decode();
  } finally {
    await reader.cancel();
    reader.releaseLock();
  }
  const groups=validate(JSON.parse(raw));
  const parse_ns=ns()-start;
  start=ns();
  const {outputs,launches}=await dispatch(groups,process.argv[2]);
  const dispatch_ns=ns()-start;
  start=ns();
  const body=JSON.stringify(outputs);
  const encode_ns=ns()-start;
  const header=JSON.stringify({parse_ns,dispatch_ns,encode_ns,launches});
  await Bun.write(Bun.stdout,header.slice(0,-1)+',"outputs":'+body+"}\n");
}

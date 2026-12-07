// SPDX-License-Identifier: MPL-2.0
import {test,expect} from "bun:test";
import {validate,dispatch,shards,VERSION} from "../scripts/qada_opt_driver.mjs";

const payload="1\n0\n0006\n";
const group={engine:"bp",args:["2","1","1","1","native"],payloads:Array(16).fill(payload)};
test("pin and frame validation",()=>{
  expect(Bun.version).toBe(VERSION);
  expect(validate([group])).toEqual([group]);
  expect(()=>validate([{...group,engine:"/bin/sh"}])).toThrow();
  expect(()=>validate([{...group,payloads:["1\n0\n0106\n"]}])).toThrow();
  expect(()=>validate([{...group,payloads:Array(65).fill(payload)}])).toThrow();
  expect(shards(group.payloads).map(x=>x.length)).toEqual([4,4,4,4]);
});
test("five-mode driver: ordered shards and concurrency bound",async()=>{
  let active=0,peak=0,seq=0;
  const frames=Array.from({length:16},(_,i)=>"1\n"+(i%2)+"\n0006\n");
  const g={...group,payloads:frames};
  const mock=async(_,ps,batch)=>{
    const id=seq++; active++; peak=Math.max(peak,active);
    await Bun.sleep((4-id%4)*2);
    active--;
    expect(batch).toBe(true);
    return ps.join("");
  };
  const r=await dispatch([g],"E",mock);
  expect(r.outputs).toEqual([frames.join("")]);
  expect(r.launches).toBe(4);
  expect(peak).toBe(4);
});
test("single and serial batch launch inventories",async()=>{
  const fake=async(_,ps)=>ps.join("");
  expect((await dispatch([group],"B",fake)).launches).toBe(16);
  expect((await dispatch([group],"D",fake)).launches).toBe(1);
});
test("failed shard rejects entire group after settling",async()=>{
  let calls=0,finished=0;
  const bad=async()=>{const n=calls++;await Bun.sleep(n+1);finished++;if(n===1)throw Error("fault");return "";};
  await expect(dispatch([group],"E",bad)).rejects.toThrow("fault");
  expect(finished).toBe(4);
});

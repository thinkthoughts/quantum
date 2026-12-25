// QSN-001 review: which records does the page's own reader accept? usage: node lanes.mjs SITE. Runs readRecord() of SITE/record.js in a separate context.
import fs from "node:fs"; import vm from "node:vm";
const site=process.argv[2], src=fs.readFileSync(site+"/record.js","utf8"), i=src.lastIndexOf("(async()=>{");
const read=vm.runInNewContext(src.slice(0,i)+";readRecord",{}); const base=fs.readFileSync(site+"/records/rlt-qec-002.json","utf8");
const find=(r,id)=>Object.values(r.lanes).flat().find(s=>s.id===id);
const link=JSON.parse(base).lanes.proof[0].source;
const obs=k=>r=>{r.lanes.observation=[{id:"T1",status:"OBSERVED",text:"INVENTED TEST VALUE",basis:"Invented for this test.",source:link,origin:"device",device:"Chip A",date:"2026-01-02",raw_data_sha256:"a".repeat(64),analysis:"Mean.",uncertainty:"0.02",...k}];r.empty={};};
const cases=[
 ["the committed record",r=>{},true],
 ["execution word in proof lane",r=>find(r,"P2").status="PASS",false],["proof word in execution lane",r=>find(r,"E1").status="REVIEWED_ARGUMENT",false],
 ["observation word in proof lane",r=>find(r,"P2").status="OBSERVED",false],["overall field added",r=>r.verdict="VERIFIED",false],
 ["interval above its weaker part",r=>find(r,"P4").status="CERTIFICATE_CHECKED",false],["interval combines an execution",r=>find(r,"P4").combines=["P2","E1"],false],
 ["P3 names P1, which its text rests on, as a part",r=>find(r,"P3").combines=["P1"],"?"],
 ["P3 raised to KERNEL_CHECKED, P4 unchanged",r=>find(r,"P3").status="KERNEL_CHECKED","?"],
 ["P2 relabelled as an exact value",r=>find(r,"P2").bound="exact","?"],
 ["OBSERVED with the page's five details, and no inspection, recomputation, calibration, specimen or measurer",obs({}),"?"],
 ["OBSERVED, device 'Aer' (a simulator)",obs({device:"Aer"}),"?"],["OBSERVED, date 2026-99-99",obs({date:"2026-99-99"}),"?"],["OBSERVED, device 'AerSimulator'",obs({device:"AerSimulator"}),false],
 ["KERNEL_CHECKED with native_decide and the compiler listed (007B lowers this to CERTIFICATE_CHECKED)",r=>Object.assign(find(r,"P2"),{status:"KERNEL_CHECKED",methods:["native_decide"],trusts:["the Lean compiler"]}),"?"],
 ["P4 combining P2 with the report P5, status REPORTED_BY_SOURCE (007B never counts a report)",r=>Object.assign(find(r,"P4"),{status:"REPORTED_BY_SOURCE",combines:["P2","P5"]}),"?"],
 ["REPORTED_BY_SOURCE in the observation lane, device 'AerSimulator'",obs({status:"REPORTED_BY_SOURCE",device:"AerSimulator"}),"?"]];
let bad=0; for(const [n,f,want] of cases){const r=JSON.parse(base);f(r);let got;try{read(r);got=true;}catch{got=false;} if(want!=="?"&&got!==want)bad++; console.log(`${got?"readable":"refused "}  ${want==="?"?"probe   ":got===want?"expected":"WRONG   "}  ${n}`);}
console.log("LANES="+(bad?"FAIL":"PASS")); process.exit(bad?1:0);

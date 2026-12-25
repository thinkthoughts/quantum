"use strict";
// Shows one record in four lanes. Every status is copied from the record file, which tools/build_record.py builds from a pinned
// commit. A record that breaks any rule below is unreadable, and then no status is shown. This page runs no checker.
const LANES=[
 ["convention","Convention","What was defined or assumed.",{STATED:"Written down as a definition or assumption. It is chosen, and nothing proves it."}],
 ["proof","Mathematical proof","Arguments that cover all cases.",{
  KERNEL_CHECKED:"A small proof checker accepted every step.",
  CERTIFICATE_CHECKED:"A short program checked an explicit certificate. Level V in the source.",
  REVIEWED_ARGUMENT:"A written argument was read and accepted by a reviewer. No machine checked every step. Level R in the source.",
  REPORTED_BY_SOURCE:"Someone else states it, and we have not checked it. Marked as reported in the source.",
  NONE_RECORDED:"Nothing is recorded in this lane."}],
 ["execution","Computational execution","Programs that ran.",{
  PASS:"The run did what was written down in advance.",FAIL:"The run contradicted what was written down in advance.",DEVIATION:"The run finished and differed from the plan.",
  UNSUPPORTED:"The program cannot handle this case.",TIMEOUT:"The run hit its time limit.",INCONCLUSIVE:"The run finished without an answer.",
  BLOCKED:"Something needed was missing, so it could not start.",INCOMPLETE:"Only part of it ran.",NOT_RUN:"It has not been run.",
  NONE_RECORDED:"Nothing is recorded in this lane."}],
 ["observation","Physical observation","Measurements of a device or of nature.",{
  OBSERVED:"Measured, with device, date, raw data, analysis and uncertainty on record.",
  REPORTED_BY_SOURCE:"Someone else published it, and those details are not all on record here.",
  NONE_RECORDED:"Nothing is recorded in this lane."}]];
const STRENGTH=["NONE_RECORDED","REPORTED_BY_SOURCE","REVIEWED_ARGUMENT","CERTIFICATE_CHECKED","KERNEL_CHECKED"];
const BOUNDS={none:"",lower:"Lower bound",upper:"Upper bound",interval:"Lower and upper bound",exact:"Equality"};
const COMPILER="the Lean compiler";
// How a level in a source table is translated into a status word.
const LEVELS={"K":"KERNEL_CHECKED","V":"CERTIFICATE_CHECKED","R":"REVIEWED_ARGUMENT","K (Lean), reported":"REPORTED_BY_SOURCE"};

function readRecord(r){
 const need=ok=>{if(!ok)throw Error("unreadable");};
 const keys=(o,names)=>need(o&&typeof o==="object"&&!Array.isArray(o)&&Object.keys(o).sort().join()===[...names].sort().join());
 const text=(...v)=>{for(const s of v)need(typeof s==="string"&&s.trim()&&s.length<=1200);};
 const hex=(s,n)=>need(typeof s==="string"&&s.length===n&&/^[0-9a-f]+$/.test(s));
 const list=(a,min)=>need(Array.isArray(a)&&a.length>=min&&a.length<=60);
 const link=l=>{keys(l,["label","url"]);text(l.label);need(/^https:\/\/github\.com\/(thinkthoughts|QECLean)\/[A-Za-z0-9._-]+\/(blob|tree)\/[0-9a-f]{40}(\/[A-Za-z0-9._\/-]+)?$/.test(l.url)&&!l.url.includes(".."));};
 keys(r,["format","id","title","summary","text_origin","lanes","empty","contradictions","open","identity","links","credit"]);
 need(r.format==="quantum-record/2");text(r.id,r.title,r.summary,r.text_origin,r.credit);
 keys(r.lanes,LANES.map(l=>l[0]));
 const all={},extra={convention:[],proof:["level","bound","trusts","methods","combines"],execution:["kind"],observation:["origin","device","date","raw_data_sha256","analysis","uncertainty"]};
 for(const [lane,,,words] of LANES){
  list(r.lanes[lane],0);
  for(const s of r.lanes[lane]){
   keys(s,["id","status","text","basis","source",...extra[lane]]);text(s.id,s.text,s.basis);link(s.source);
   need(Object.hasOwn(words,s.status)&&s.status!=="NONE_RECORDED"&&!Object.hasOwn(all,s.id));all[s.id]={lane,s};
  }
 }
 keys(r.empty,LANES.map(l=>l[0]).filter(l=>!r.lanes[l].length));text(...Object.values(r.empty));
 // Does statement i rest on statement j, directly or through others? A circle counts as yes.
 const restsOn=(i,j,path=[])=>i===j||path.includes(i)||(all[i]?.s.combines||[]).some(x=>restsOn(x,j,[...path,i]));
 for(const p of r.lanes.proof)list(p.combines,0);
 for(const p of r.lanes.proof){
  need(Object.hasOwn(LEVELS,p.level)&&LEVELS[p.level]===p.status);need(Object.hasOwn(BOUNDS,p.bound));list(p.trusts,1);text(...p.trusts);list(p.methods,0);if(p.methods.length)text(...p.methods);
  if(p.methods.some(m=>["native_decide","bv_decide"].includes(m)))need(p.trusts.includes(COMPILER));
  for(const i of p.combines)need(all[i]?.lane==="proof"&&!restsOn(i,p.id)&&STRENGTH.indexOf(p.status)<=STRENGTH.indexOf(all[i].s.status));
 }
 for(const e of r.lanes.execution)need(["program","proof checker","simulation"].includes(e.kind));
 for(const o of r.lanes.observation){
  need(["device","nature"].includes(o.origin));
  if(o.status==="OBSERVED"){text(o.device,o.date,o.analysis,o.uncertainty);need(/^\d{4}-\d{2}-\d{2}$/.test(o.date)&&!/simulat|emulat/i.test(o.device));hex(o.raw_data_sha256,64);}
  else for(const k of extra.observation)need(typeof o[k]==="string");
 }
 list(r.contradictions,0);
 for(const c of r.contradictions){keys(c,["proof","execution","text"]);text(c.text);need(all[c.proof]?.lane==="proof"&&all[c.execution]?.lane==="execution");}
 list(r.open,1);text(...r.open);list(r.links,1);r.links.forEach(link);
 keys(r.identity,["commit","manifests"]);hex(r.identity.commit,40);list(r.identity.manifests,1);
 for(const m of r.identity.manifests){keys(m,["folder","sha256"]);text(m.folder);hex(m.sha256,64);}
 return r;
}

async function fetchRecord(){
 const get=async f=>{const a=await fetch("records/"+f,{credentials:"omit",cache:"no-cache"});if(!a.ok)throw Error("unreadable");return a.arrayBuffer();};
 const parse=b=>JSON.parse(new TextDecoder("utf-8",{fatal:true}).decode(b));
 const index=parse(await get("index.json")),row=index.records[0];
 if(index.format!=="quantum-records/1"||index.records.length!==1||!/^[a-z0-9-]+\.json$/.test(row.file))throw Error("unreadable");
 const bytes=await get(row.file);
 const digest=[...new Uint8Array(await crypto.subtle.digest("SHA-256",bytes))].map(b=>b.toString(16).padStart(2,"0")).join("");
 if(digest!==row.sha256)throw Error("unreadable");
 return readRecord(parse(bytes));
}

function drawRecord(r){
 const el=(tag,content,cls)=>{const e=document.createElement(tag);if(cls)e.className=cls;for(const c of [content].flat())e.append(c);return e;};
 const a=l=>{const e=el("a",l.label);e.href=l.url;e.target="_blank";e.rel="noopener noreferrer";return e;};
 const facts=rows=>el("dl",rows.filter(x=>x[1]&&x[1].length).map(([k,v])=>el("div",[el("dt",k),el("dd",v)])));
 const against=s=>r.contradictions.filter(c=>c.proof===s.id||c.execution===s.id).map(c=>el("p",`Contradicted by ${c.proof===s.id?c.execution:c.proof}: ${c.text}`,"against"));
 const statement=s=>el("li",[el("p",[el("span",s.id,"id")," ",el("span",s.status,"status")]),el("p",s.text,"says"),...against(s),facts([
  ["Kind",BOUNDS[s.bound]||(s.kind==="simulation"?"Simulation, which is a computation":"")],["Level in the source",s.level||""],["Because",s.basis],["Rests on",(s.combines||[]).join(", ")],["Trusts",(s.trusts||[]).join("; ")],["Methods",(s.methods||[]).join(", ")],
  ["Device",s.device||""],["Date",s.date||""],["Raw data SHA-256",s.raw_data_sha256||""],["Analysis",s.analysis||""],["Uncertainty",s.uncertainty||""],["Source",[a(s.source)]]])]);
 const lane=([key,name,what,words])=>{
  const rows=r.lanes[key],body=rows.length?el("ul",rows.map(statement),"statements"):el("p",[el("span","NONE_RECORDED","status")," ",r.empty[key]]);
  const guide=el("details",[el("summary",`Status words in this lane`),el("dl",Object.entries(words).map(([w,t])=>el("div",[el("dt",w),el("dd",t)])))]);
  const s=el("section",[el("h3",name),el("p",what,"muted"),body,guide],"lane");s.dataset.lane=key;return s;};
 return el("article",[el("p",r.id,"muted"),el("h2",r.title),el("p",r.summary),
  el("p","Each lane has its own evidence and its own status words. No lane lends its status to another, so there is no result for the record as a whole. This page ran no checker."),
  ...LANES.map(lane),el("section",[el("h3","Open questions"),el("ul",r.open.map(o=>el("li",o)))],"open"),
  el("section",[el("h3","Where this comes from"),facts([["Commit",r.identity.commit],...r.identity.manifests.map(m=>[`Manifest of ${m.folder}, SHA-256`,m.sha256]),["Links",r.links.flatMap((l,i)=>i?[" · ",a(l)]:[a(l)])],["Credit",r.credit],["About this text",r.text_origin]])],"origin")]);
}

(async()=>{
 const place=document.getElementById("record");
 try{const r=await fetchRecord();place.replaceChildren(drawRecord(r));if(r.lanes.observation.length)document.getElementById("none-yet").remove();}
 catch{const p=document.createElement("p");p.textContent="The record could not be read, so no status is shown.";place.replaceChildren(p);}
 place.dataset.ready="yes";
})();

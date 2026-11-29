/* World (Explore | Overview) and the Person connections graph. Both are read-only projections of the same evidence. Simulated. */
(function(){
"use strict";
const SF=window.SF,{h,icon,S,D,IMG,byId,people,canon,fmtDate,ago,face,pchip,tag,note,seg,menu,toast,nav,can,empty,relationships,relsOf,EV_LABEL,stateLabel,eventsOf}=SF;
const NS="http://www.w3.org/2000/svg";
const s=(t,a,...k)=>{const e=document.createElementNS(NS,t);for(const x in a||{}){ if(x.startsWith("on"))e.addEventListener(x.slice(2),a[x]); else if(a[x]!=null&&a[x]!==false)e.setAttribute(x,a[x]); } k.flat().forEach(c=>c!=null&&c!==false&&e.append(c.nodeType?c:document.createTextNode(c)));return e};
const rerender=()=>SF.render(true);
/* Explore opens exactly as the product does: Clusters, "Seen together" only, at least 2 pieces of evidence, weaker links off.
   W.types/min/weak are the APPLIED graph settings; W.d is the draft edited in the rail and committed by Apply. */
const STD=()=>({types:{co:true,mention:false,manual:false},min:2,weak:false});
const SCOPE0=()=>({from:"",to:"",place:"all",country:"all",rank:"",tag:"all",life:"active",types:{co:true,mention:true,manual:true},min:1,order:"strength",count:"scope",limit:"100"});
const W=S.world=S.world||{mode:"explore",...STD(),d:STD(),coll:"clusters",period:"30",item:null,sel:null,zoom:1,pan:[0,0],range:"all",otab:"rels",scope:SCOPE0(),sd:SCOPE0(),page:0};
const same=(a,b)=>a.min===b.min&&a.weak===b.weak&&["co","mention","manual"].every(k=>a.types[k]===b.types[k]);
const weight=n=>h("span.weight",{title:`${n} piece${n>1?"s":""} of evidence`},[0,1,2,3].map(i=>h("i"+(i<Math.min(n,4)?"":".o"))));
const evLine=r=>[...new Set(r.evidence.map(x=>x.type))].map(t=>{const n=r.evidence.filter(x=>x.type===t).length;return EV_LABEL[t]+(n>1?` ×${n}`:"")}).join(" · ");
const hashN=str=>{let x=7;for(const c of str)x=(x*31+c.charCodeAt(0))%100003;return x};

/* deterministic force layout, cached per node/edge set */
const cache={};
function layout(nodes,edges,w,hh){ const key=nodes.join(",")+"|"+edges.map(e=>e.key+e.w).join(",")+"|"+w+"x"+hh; if(cache[key]) return cache[key];
  const P={}; nodes.forEach((id,i)=>{const a=hashN(id)/100003*6.283, r=120+(i%7)*38; P[id]={x:w/2+Math.cos(a)*r,y:hh/2+Math.sin(a)*r*0.7,vx:0,vy:0}});
  const K=Math.max(118,Math.min(170,Math.sqrt(w*hh/Math.max(nodes.length,1))*0.85));
  for(let it=0;it<420;it++){ const t=1-it/420;
    for(let i=0;i<nodes.length;i++)for(let j=i+1;j<nodes.length;j++){const a=P[nodes[i]],b=P[nodes[j]];let dx=a.x-b.x,dy=a.y-b.y,d=Math.hypot(dx,dy)||1;const f=K*K/d/d*2.4;dx/=d;dy/=d;a.vx+=dx*f;a.vy+=dy*f;b.vx-=dx*f;b.vy-=dy*f}
    edges.forEach(e=>{const a=P[e.a],b=P[e.b];if(!a||!b)return;let dx=b.x-a.x,dy=b.y-a.y,d=Math.hypot(dx,dy)||1;const f=(d-K)*0.05;dx/=d;dy/=d;a.vx+=dx*f;a.vy+=dy*f;b.vx-=dx*f;b.vy-=dy*f});
    nodes.forEach(id=>{const p=P[id];p.vx+=(w/2-p.x)*0.012;p.vy+=(hh/2-p.y)*0.02;p.x+=Math.max(-14,Math.min(14,p.vx))*t;p.y+=Math.max(-14,Math.min(14,p.vy))*t;p.vx*=0.55;p.vy*=0.55;p.x=Math.max(60,Math.min(w-60,p.x));p.y=Math.max(54,Math.min(hh-64,p.y))}); }
  const ids=nodes.filter(id=>P[id]); if(ids.length>1){ const xs=ids.map(i=>P[i].x), ys=ids.map(i=>P[i].y); const x0=Math.min(...xs),x1=Math.max(...xs),y0=Math.min(...ys),y1=Math.max(...ys);
    const k=Math.min(2.2,(w-170)/Math.max(1,x1-x0),(hh-170)/Math.max(1,y1-y0)); if(k>1.05) ids.forEach(i=>{P[i].x=w/2+(P[i].x-(x0+x1)/2)*k;P[i].y=hh/2+(P[i].y-(y0+y1)/2)*k}); }
  return cache[key]=P; }
function radial(center,rels,w,hh){ const P={}; P[center]={x:w/2,y:hh/2}; const n=rels.length; rels.forEach((r,i)=>{const a=-Math.PI/2+i/n*6.283; const R=Math.min(w,hh)*(n>8?(i%2?0.40:0.29):0.33); P[r.other]={x:w/2+Math.cos(a)*R*1.25,y:hh/2+Math.sin(a)*R}}); return P; }

/* shared graph drawing: photo nodes, weighted edges, selection, keyboard */
function drawGraph(o){ const {nodes,edges,P,w,hh,sel}=o; const R=o.r||30;
  const svg=s("svg",{viewBox:`0 0 ${w} ${hh}`,role:"group","aria-label":o.label||"Connections graph",preserveAspectRatio:"xMidYMid meet"});
  const g=s("g",{transform:`translate(${W.pan[0]} ${W.pan[1]}) scale(${o.zoom||1})`,"transform-origin":`${w/2} ${hh/2}`}); svg.append(g);
  const selEdge=sel&&sel.type==="edge"?sel.key:null, selNode=sel&&sel.type==="person"?sel.id:null;
  const near=new Set(); if(selNode){near.add(selNode);edges.forEach(e=>{if(e.a===selNode)near.add(e.b);if(e.b===selNode)near.add(e.a)})} if(selEdge){const e=edges.find(x=>x.key===selEdge);if(e){near.add(e.a);near.add(e.b)}}
  const dimming=near.size>0;
  edges.forEach(e=>{const a=P[e.a],b=P[e.b];if(!a||!b)return; const on=!dimming||(selEdge?e.key===selEdge:(e.a===selNode||e.b===selNode));
    g.append(s("line",{class:"gedge"+(e.weak?" weak":"")+(e.key===selEdge?" sel":"")+(on?"":" dim"),x1:a.x,y1:a.y,x2:b.x,y2:b.y,"stroke-width":e.weak?1.5:Math.min(1.5+e.w*1.3,8)}),
      s("line",{class:"gedge-hit",x1:a.x,y1:a.y,x2:b.x,y2:b.y,tabindex:0,role:"button","aria-label":`Connection between ${byId[e.a].name} and ${byId[e.b].name}, ${e.w} piece${e.w>1?"s":""} of evidence`,onclick:x=>{x.stopPropagation();o.onEdge(e)},onkeydown:x=>{if(x.key==="Enter"||x.key===" "){x.preventDefault();o.onEdge(e)}}},s("title",{},`${byId[e.a].name} — ${byId[e.b].name}`)))});
  const defs=s("defs"); svg.prepend(defs);
  nodes.forEach(id=>{const p=byId[id],pt=P[id]; if(!pt)return; const inactive=p.state!=="active", r=id===o.center?R+10:R; const cid="c"+id+(o.uid||"");
    defs.append(s("clipPath",{id:cid},s("circle",{cx:pt.x,cy:pt.y,r})));
    const first=p.name.length>18?p.name.split(/[ ,]/).slice(0,2).join(" "):p.name; const second=p.name.length>18?p.name.slice(first.length).replace(/^[ ,]+/,""):null;
    const n=s("g",{class:"gnode"+(id===selNode?" sel":"")+(inactive?" inactive":"")+(dimming&&!near.has(id)?" dim":""),tabindex:inactive?null:0,role:inactive?"img":"button","aria-label":p.name+(inactive?`, ${stateLabel(p).toLowerCase()}, not selectable`:`, ${p.role}`),
        onclick:x=>{x.stopPropagation(); if(inactive){toast(`${p.name} is ${stateLabel(p).toLowerCase()}. Their connections are kept for the record.`,can("destroy")?{label:"Open profile",onclick:()=>SF.openPerson(id)}:null);return} o.onNode(id)}, ondblclick:()=>!inactive&&SF.openPerson(id), onkeydown:x=>{if(x.key==="Enter"||x.key===" "){x.preventDefault();o.onNode(id)}}},
      p.photo?s("image",{href:IMG+p.photo,x:pt.x-r,y:pt.y-r,width:2*r,height:2*r,preserveAspectRatio:"xMidYMin slice","clip-path":`url(#${cid})`}):[s("circle",{cx:pt.x,cy:pt.y,r,fill:"var(--surface-3, #d9d9d4)"}),s("text",{x:pt.x,y:pt.y+5,"text-anchor":"middle",style:"font-weight:600;stroke:none;font-size:14px"},p.name.split(/\s+/).map(x=>x[0]).slice(0,2).join(""))],
      s("circle",{class:"ring",cx:pt.x,cy:pt.y,r:r+1.5}),
      p.tag==="watch"&&!inactive?s("circle",{cx:pt.x+r*0.72,cy:pt.y-r*0.72,r:5.5,fill:"var(--warn)",stroke:"var(--bg)","stroke-width":2}):null,
      s("text",{x:pt.x,y:pt.y+r+16,"text-anchor":"middle"},first), second?s("text",{x:pt.x,y:pt.y+r+30,"text-anchor":"middle"},second):null,
      inactive?s("text",{x:pt.x,y:pt.y+r+(second?44:30),"text-anchor":"middle",style:"font-size:10.5px;fill:var(--text-3)"},stateLabel(p)):null);
    g.append(n)});
  svg.addEventListener("click",()=>o.onClear&&o.onClear());
  let drag=null; svg.addEventListener("pointerdown",e=>{if(e.target.closest(".gnode,.gedge-hit"))return;drag=[e.clientX-W.pan[0],e.clientY-W.pan[1]];svg.style.cursor="grabbing"});
  svg.addEventListener("pointermove",e=>{if(!drag)return;W.pan=[e.clientX-drag[0],e.clientY-drag[1]];g.setAttribute("transform",`translate(${W.pan[0]} ${W.pan[1]}) scale(${o.zoom||1})`)});
  ["pointerup","pointerleave"].forEach(k=>svg.addEventListener(k,()=>{drag=null;svg.style.cursor=""}));
  return svg; }
const zoomCtl=()=>h(".ctl",h("button.btn.icon",{"aria-label":"Zoom out",title:"Zoom out",onclick:()=>{W.zoom=Math.max(.6,W.zoom-.2);rerender()}},icon("minus",14)),h("button.btn.icon",{"aria-label":"Zoom in",title:"Zoom in",onclick:()=>{W.zoom=Math.min(2,W.zoom+.2);rerender()}},icon("plus",14)),h("button.btn",{title:"Fit everything in view",onclick:()=>{W.zoom=1;W.pan=[0,0];rerender()}},"Fit"));

/* inspector content shared by World and Person graph */
function evidenceList(r){ return h(".rows",r.evidence.map(x=>x.type==="co"?h(".r.click",{title:"Open this Event",onclick:()=>nav("event",{id:x.ev.id})},h("img.ev-thumb",{src:IMG+x.ev.img,alt:""}),h(".grow",{style:{minWidth:0}},h(".truncate",{style:{fontWeight:600,fontSize:"13px"}},x.ev.title),h(".t-cap.truncate",`Seen together · ${fmtDate(x.ev.date)}`),h(".t-cap.truncate",x.ev.place+(x.ev.context==="Public / group"?" · public setting":""))),icon("chevR",12))
  :x.type==="mention"?h(".r",{style:{alignItems:"flex-start"}},h("span.muted",icon("note",16)),h(".grow",h("div",{style:{fontWeight:600,fontSize:"13px"}},`Mentioned in a note about ${byId[x.from].name}`),h(".t-cap","“"+x.text.slice(0,110)+(x.text.length>110?"…":"")+"”")))
  :h(".r",{style:{alignItems:"flex-start"}},h("span.muted",icon("link",16)),h(".grow",h("div",{style:{fontWeight:600,fontSize:"13px"}},"Linked by an operator"),h(".t-cap",`${x.m.by} · ${fmtDate(x.m.date)}`),x.m.why?h(".t-cap","“"+x.m.why+"”"):null)))); }
function inspEdge(r,back){ const a=byId[r.a],b=byId[r.b]; return h(".insp",back||null,h(".row",{style:{justifyContent:"center",gap:"10px",margin:"6px 0 4px"}},face(a,54),h("span",{style:{width:"36px",height:"3px",borderRadius:"2px",background:"var(--accent)"}}),face(b,54)),
  h("div",{style:{textAlign:"center",fontWeight:650,fontSize:"15px"}},a.name," and ",b.name),h("div.t-cap",{style:{textAlign:"center"}},`${r.evidence.length} piece${r.evidence.length>1?"s":""} of evidence`),
  h("h4","WHY THEY ARE CONNECTED"),evidenceList(r),h("p.t-cap",{style:{marginTop:"10px"}},"Each item stands on its own. Open an Event to see the photo."),
  h(".col",{style:{marginTop:"14px",display:"grid",gap:"6px"}},h("button.btn.sm.grow",{onclick:()=>SF.openPerson(a.id),title:"Open "+a.name,style:{overflow:"hidden",textOverflow:"ellipsis",whiteSpace:"nowrap",display:"block"}},"Open "+a.name),h("button.btn.sm.grow",{onclick:()=>SF.openPerson(b.id),title:"Open "+b.name,style:{overflow:"hidden",textOverflow:"ellipsis",whiteSpace:"nowrap",display:"block"}},"Open "+b.name))); }
function inspPerson(p,rels,onPick,extra){ const evs=eventsOf(p.id); return h(".insp",h(".row",{style:{gap:"12px",alignItems:"flex-start"}},face(p,64,true),h(".grow",h(".row.wrap",h("span",{style:{fontWeight:650,fontSize:"16px"}},p.name),tag(p)),h(".t-cap",`${p.role} · ${p.country}`),h(".t-cap",evs.length?`Last seen ${ago(evs[0].date).toLowerCase()} · ${evs[0].place}`:"No sightings yet"))),
  h(".row",{style:{marginTop:"12px"}},h("button.btn.sm.grow",{onclick:()=>SF.openPerson(p.id)},"Open profile"),extra||null),
  h("h4",`CONNECTIONS SHOWN (${rels.length})`),rels.length?h(".rows",rels.map(r=>h(".conn",{onclick:()=>onPick(r)},face(byId[r.other],30),h(".grow",{style:{minWidth:0}},h(".truncate",{style:{fontWeight:600,fontSize:"13px"}},byId[r.other].name),h(".t-cap.truncate",evLine(r))),weight(r.evidence.length),icon("chevR",12)))):h("p.t-cap","None at the current settings.")); }

/* ---------- World ---------- */
function scoped(){ const c=W.scope; const okP=id=>{const p=byId[id]; return p&&(c.life==="all"||p.state===c.life||(c.life==="active"&&p.state==="active"))&&(c.country==="all"||p.country===c.country)&&(c.tag==="all"||p.tag===c.tag)&&(!c.rank||p.role.toLowerCase().includes(c.rank.toLowerCase()))};
  const inD=e=>(!c.from||e.date>=c.from)&&(!c.to||e.date<=c.to)&&(c.place==="all"||e.place===c.place);
  return relationships().map(r=>{ const inScope=r.evidence.filter(x=>c.types[x.type]&&(x.type!=="co"||inD(x.ev))); return {...r,scopeN:inScope.length,evidence:c.count==="scope"?inScope:r.evidence.filter(x=>c.types[x.type])}; }).filter(r=>r.scopeN&&r.evidence.length>=c.min&&(okP(r.a)||okP(r.b))); }
function filtered(){ const all=relationships().map(r=>({...r,evidence:r.evidence.filter(x=>W.types[x.type]&&(W.range==="all"||x.type!=="co"||SF.dayDiff(x.ev.date,D.today)<=+W.range))})).filter(r=>r.evidence.length); return {all,strong:all.filter(r=>r.evidence.length>=W.min),weak:all.filter(r=>r.evidence.length<W.min)}; }
SF.views.world=function(el,params,tb){ SF.onKey=null; if(S.worldSel){W.sel=S.worldSel;W.mode="explore";S.worldSel=null}
  tb.append(seg([["explore","Explore"],["overview","Connections"]],W.mode,v=>{W.mode=v;rerender()},"World view"));
  if(S.sparse==="empty") return el.append(h(".page",h(".card",empty("graph","No connections yet","Connections appear when people are seen together in an Event, mentioned in a note, or linked by an operator.",can("add")?h("button.btn.primary",{onclick:()=>nav("check")},"Check a photo"):null))));
  W.mode==="explore"?explore(el):overview(el); };
function collections(strong){ const inP=SF.events.filter(e=>!e.deleted&&SF.dayDiff(e.date,D.today)<=+W.period); const cnt={}, pl={}, last={};
  inP.forEach(e=>[...new Set(e.members.map(m=>canon(m.p)))].forEach(id=>{cnt[id]=(cnt[id]||0)+1;(pl[id]=pl[id]||new Set()).add(e.place)}));
  SF.events.filter(e=>!e.deleted).forEach(e=>e.members.forEach(m=>{const id=canon(m.p); if(!last[id]||e.date>last[id].date) last[id]=e;}));
  const ok=id=>byId[id]&&byId[id].state==="active";
  return { clusters:components(strong).map((g,i)=>({key:"c"+i,ids:g,title:`Cluster ${i+1}`,sub:`${g.length} people`})),
    frequent:Object.keys(cnt).filter(ok).filter(id=>cnt[id]>=2).sort((a,b)=>cnt[b]-cnt[a]).slice(0,12).map(id=>({key:id,pid:id,title:byId[id].name,sub:`${cnt[id]} sightings in ${W.period} days`})),
    multi:Object.keys(pl).filter(ok).filter(id=>pl[id].size>=2).sort((a,b)=>pl[b].size-pl[a].size).slice(0,12).map(id=>({key:id,pid:id,title:byId[id].name,sub:`${pl[id].size} places in ${W.period} days`})),
    recent:Object.keys(last).filter(ok).sort((a,b)=>last[b].date.localeCompare(last[a].date)).slice(0,12).map(id=>({key:id,pid:id,title:byId[id].name,sub:`${ago(last[id].date)} · ${last[id].place}`})) }; }
const COLLS=[["clusters","Clusters","Groups of people linked to each other",false],["frequent","Frequent","Seen most often in the period",true],["multi","Multiple places","Seen at more than one place in the period",true],["recent","Recently seen","Most recent sightings",false]];
function explore(el){ const {all,strong,weak}=filtered(); const C=collections(strong); const items=C[W.coll]; const it=items.find(x=>x.key===W.item)||null;
  // Which people are on the canvas: the chosen cluster, or the chosen person and their connections; otherwise everyone connected.
  let nodes; if(it&&it.ids) nodes=it.ids.slice(); else if(it&&it.pid) nodes=[it.pid,...strong.filter(r=>r.a===it.pid||r.b===it.pid).map(r=>r.a===it.pid?r.b:r.a)]; else nodes=[...new Set(strong.flatMap(r=>[r.a,r.b]))];
  if(W.sel&&W.sel.type==="person"&&!nodes.includes(W.sel.id)&&!it){ const extra=strong.filter(r=>r.a===W.sel.id||r.b===W.sel.id); if(extra.length) nodes.push(W.sel.id); }
  const inView=r=>nodes.includes(r.a)&&nodes.includes(r.b);
  // Weaker links never bring new people in: they are drawn only between people already shown.
  const weakIn=weak.filter(inView); const shown=strong.filter(inView).concat(W.weak?weakIn:[]);
  const edges=shown.map(r=>({key:r.key,a:r.a,b:r.b,w:r.evidence.length,weak:r.evidence.length<W.min}));
  W.selHidden=(W.sel&&W.sel.type==="person"&&!nodes.includes(W.sel.id))?W.sel.id:null;
  const w=1000,hh=720,P=layout(nodes,edges,w,hh); const sel=W.sel; const selRel=sel&&sel.type==="edge"&&shown.find(r=>r.key===sel.key);
  const svg=drawGraph({nodes,edges,P,w,hh,sel,zoom:W.zoom,label:"World graph",onNode:id=>{W.sel={type:"person",id};rerender()},onEdge:e=>{W.sel={type:"edge",key:e.key};rerender()},onClear:()=>{if(W.sel){W.sel=null;rerender()}}});
  const d=W.d, dirty=!same(d,W), std=same(W,STD())&&same(d,STD()); const nT=Object.values(d.types).filter(Boolean).length;
  const evPop=a=>{ const box=h(".pop",{role:"dialog","aria-label":"Kinds of evidence"}); const row=(k,l,t)=>h("label.check",{style:{padding:"5px 0"}},h("input",{type:"checkbox",checked:d.types[k],onchange:e=>{ if(!e.target.checked&&nT<=1&&d.types[k]){e.target.checked=true;toast("At least one kind of evidence is needed.");return} d.types[k]=e.target.checked; close(); rerender(); }}),h("span",l,h("br"),h("span.t-cap",t)));
    const close=()=>{box.remove();document.removeEventListener("mousedown",out,true)}; const out=e=>{ if(!box.contains(e.target)) close(); };
    box.append(h(".t-label","KINDS OF EVIDENCE"),row("co","Seen together","In the same Event, and included"),row("mention","Mentioned in a note","A person chosen in a Person or Sighting note"),row("manual","Linked by an operator","A statement someone recorded"),h("p.t-cap",{style:{marginTop:"6px"}},"Your choice takes effect when you press Apply.")); document.body.append(box); const r=a.getBoundingClientRect(); box.style.left=r.left+"px"; box.style.top=(r.bottom+4)+"px"; setTimeout(()=>document.addEventListener("mousedown",out,true)); };
  let q=""; const res=h("div");
  const left=h(".col.l",h(".insp",
    h(".search",icon("search",14),h("input.input",{placeholder:"Find a person in World","aria-label":"Find a person in World",oninput:e=>{q=e.target.value.toLowerCase();res.replaceChildren(...(q?people.filter(p=>p.state==="active"&&p.name.toLowerCase().includes(q)).slice(0,6).map(p=>h("button.cand",{onclick:()=>{W.item=null;W.sel={type:"person",id:p.id};rerender()}},face(p,26),h("span.grow.truncate",{style:{fontSize:"13px"}},p.name),strong.some(r=>r.a===p.id||r.b===p.id)?null:h("span.t-cap","no connection shown"))):[]))}})),res,
    h("h4","DISCOVER"),
    h(".collseg",{role:"tablist","aria-label":"World collection"},COLLS.map(([k,l,t])=>h("button",{role:"tab",title:t,"aria-selected":String(W.coll===k),onclick:()=>{W.coll=k;W.item=null;W.sel=null;rerender()}},l,h("span.c",C[k].length)))),
    COLLS.find(c=>c[0]===W.coll)[3]?h(".row",{style:{margin:"8px 0 6px",gap:"8px"}},h("span.t-cap.grow","Period"),seg([["7","7 days"],["30","30 days"],["90","90 days"]],W.period,v=>{W.period=v;W.item=null;rerender()},"Discovery period")):h("p.t-cap",{style:{margin:"8px 0 6px"}},"Period does not apply to this collection."),
    h(".coll-list",items.length?items.map(x=>h("button.cand",{type:"button","aria-pressed":String(W.item===x.key),onclick:()=>{ W.item=W.item===x.key?null:x.key; W.sel=x.pid&&W.item?{type:"person",id:x.pid}:null; rerender(); }},x.pid?face(byId[x.pid],28):h(".faces-row",x.ids.slice(0,3).map(id=>face(byId[id],22))),h("div.grow",{style:{minWidth:0}},h("div.truncate",{style:{fontSize:"13px",fontWeight:600}},x.title),h("div.t-cap.truncate",x.sub)))):h("p.t-cap",{style:{padding:"10px 4px"}},"Nothing in this collection"+(COLLS.find(c=>c[0]===W.coll)[3]?" for this period. Try a longer period.":" at the current settings."))),
    h("h4","CONNECTIONS SHOWN"),
    h(".row",{style:{gap:"8px"}},h("span.grow",{style:{fontSize:"13px"}},"Evidence"),h("button.btn.sm",{"aria-haspopup":"dialog",onclick:e=>evPop(e.currentTarget)},nT===3?"All kinds":nT===1?({co:"Seen together",mention:"Mentions",manual:"Operator links"})[Object.keys(d.types).find(k=>d.types[k])]:`${nT} of 3 kinds`,icon("chevD",11))),
    h(".row",{style:{gap:"8px",marginTop:"8px"}},h("span.grow",{style:{fontSize:"13px"}},"Minimum strength"),h("button.btn.sm.icon",{"aria-label":"Require less evidence",disabled:d.min<=1,onclick:()=>{d.min--;rerender()}},icon("minus",13)),h("b.num",{style:{minWidth:"18px",textAlign:"center"},"aria-live":"polite"},d.min),h("button.btn.sm.icon",{"aria-label":"Require more evidence",disabled:d.min>=5,onclick:()=>{d.min++;rerender()}},icon("plus",13))),
    h("p.t-cap",{style:{marginTop:"4px"}},d.min===1?"Any single piece of evidence counts.":`A pair needs at least ${d.min} pieces of evidence. One shared photo can be chance.`),
    h("label.check",{style:{padding:"8px 0 2px"}},h("input",{type:"checkbox",checked:d.weak,onchange:e=>{d.weak=e.target.checked;rerender()}}),h("span","Weaker links in view",h("br"),h("span.t-cap","Also draws links below the minimum, only between people already shown."))),
    h(".row",{style:{marginTop:"10px",gap:"8px"}},h("button.btn.sm.grow"+(dirty?".primary":""),{disabled:!dirty,onclick:()=>{ W.types={...d.types};W.min=d.min;W.weak=d.weak;W.item=null;W.sel=null;toast("World updated.");rerender(); }},"Apply"),h("button.btn.sm.grow",{disabled:std,title:"Seen together, at least 2, weaker links off",onclick:()=>{ Object.assign(W,STD()); W.d=STD(); W.item=null; W.sel=null; rerender(); }},"Reset")),
    dirty?h("p.t-cap",{style:{marginTop:"6px",color:"var(--warn)"}},"Changes not applied yet. The graph still shows the earlier settings."):null));
  const hint=W.selHidden?h(".hint",icon("info",14),`${byId[W.selHidden].name} has no connection at these settings.`,h("button.btn.sm",{onclick:()=>nav("pgraph",{id:W.selHidden})},"Open their graph")):
    it?h(".hint",icon("info",14),`Showing ${it.title}${it.pid?" and connections":""}.`,h("button.btn.sm",{onclick:()=>{W.item=null;W.sel=null;rerender()}},"Show everyone")):
    weakIn.length&&!W.weak?h(".hint",icon("info",14),`${weakIn.length} weaker link${weakIn.length>1?"s":""} between these people not drawn`):
    W.weak&&weakIn.length?h(".hint",icon("info",14),"Dashed lines are weaker links, below the minimum strength."):null;
  const canvas=h(".canvas",nodes.length?svg:empty("graph","Nothing to show at these settings","No pair of people has this much evidence in the chosen period.",h("button.btn",{onclick:()=>{Object.assign(W,STD());W.d=STD();W.item=null;rerender()}},"Reset")),hint,nodes.length?zoomCtl():null,
    h(".legend",h("span.row",{style:{gap:"6px"}},h("span",{style:{width:"22px",height:"2px",background:"var(--accent)",display:"inline-block"}}),h("span",{style:{width:"22px",height:"6px",borderRadius:"3px",background:"var(--accent)",display:"inline-block"}}),"Thicker line = more evidence"),h("span.row",{style:{gap:"6px"}},h("span",{style:{width:"9px",height:"9px",borderRadius:"50%",background:"var(--warn)",display:"inline-block"}}),"Watch"),h("span","Dashed ring = archived")));
  let right;
  if(selRel) right=inspEdge(selRel);
  else if(sel&&sel.type==="person"){ const p=byId[sel.id]; const rels=shown.filter(r=>r.a===p.id||r.b===p.id).map(r=>({...r,other:r.a===p.id?r.b:r.a})).sort((a,b)=>b.evidence.length-a.evidence.length); right=inspPerson(p,rels,r=>{W.sel={type:"edge",key:r.key};rerender()},h("button.btn.sm.grow",{onclick:()=>nav("pgraph",{id:p.id})},"Their graph")); }
  else { const top=[...strong].sort((a,b)=>b.evidence.length-a.evidence.length).slice(0,6); right=h(".insp",h("div.t-head","World"),h("p.t-cap",{style:{marginTop:"4px"}},"Everyone on file who is connected to someone else, and why. Select a person or a line to see the evidence."),
      h(".stat",h("div",h("b.num",nodes.length),h("span","people shown")),h("div",h("b.num",edges.length),h("span","connections")),h("div",h("b.num",weakIn.length),h("span",W.weak?"weaker, dashed":"weaker, not drawn"))),
      h("h4","STRONGEST CONNECTIONS"),h(".rows",top.map(r=>h(".conn",{onclick:()=>{W.sel={type:"edge",key:r.key};rerender()}},h(".faces-row",face(byId[r.a],26),face(byId[r.b],26)),h(".grow",{style:{minWidth:0}},h(".truncate",{style:{fontSize:"13px",fontWeight:600}},byId[r.a].name.split(",")[0]+" · "+byId[r.b].name.split(",")[0]),h(".t-cap.truncate",evLine(r))),weight(r.evidence.length))))); }
  el.append(h(".world",left,canvas,h(".col.r",right))); }
function components(rels){ const par={}; const f=x=>par[x]===x?x:(par[x]=f(par[x])); rels.forEach(r=>{[r.a,r.b].forEach(x=>par[x]=par[x]||x);par[f(r.a)]=f(r.b)}); const g={}; Object.keys(par).forEach(x=>(g[f(x)]=g[f(x)]||[]).push(x)); return Object.values(g).sort((a,b)=>b.length-a.length); }
function overview(el){ const all=scoped(), strong=all; const groups=components(strong); const sc=W.scope, sd=W.sd; const inPeriod=SF.events.filter(e=>!e.deleted&&(!sc.from||e.date>=sc.from)&&(!sc.to||e.date<=sc.to)&&(sc.place==="all"||e.place===sc.place));
  const places={}; inPeriod.forEach(e=>{const pl=places[e.place]=places[e.place]||{n:0,ppl:{}};pl.n++;e.members.forEach(m=>{const id=canon(m.p);pl.ppl[id]=(pl.ppl[id]||0)+1})});
  const recurring=Object.entries(places).map(([pl,v])=>({pl,n:v.n,rep:Object.entries(v.ppl).filter(([,c])=>c>=2).sort((a,b)=>b[1]-a[1])})).filter(x=>x.rep.length).sort((a,b)=>b.rep.length-a.rep.length);
  const connected=new Set(strong.flatMap(r=>[r.a,r.b])); const t=W.otab;
  const openRel=r=>{W.sel={type:"edge",key:r.key};W.mode="explore";rerender()};
  const lastOf=r=>r.evidence.filter(x=>x.ev).map(x=>x.ev.date).sort().pop()||""; const PG=12;
  const ordered=[...all].sort(sc.order==="recent"?(a,b)=>lastOf(b).localeCompare(lastOf(a)):sc.order==="name"?(a,b)=>byId[a.a].name.localeCompare(byId[b.a].name):(a,b)=>b.evidence.length-a.evidence.length).slice(0,+sc.limit);
  const pager=ordered.length>PG?h(".row",{style:{marginTop:"10px",gap:"8px"}},h("span.t-cap.grow",`${W.page*PG+1}–${Math.min(ordered.length,W.page*PG+PG)} of ${ordered.length}${all.length>ordered.length?` (limited from ${all.length})`:""}`),h("button.btn.sm",{disabled:!W.page,onclick:()=>{W.page=0;rerender()}},"Back to first page"),h("button.btn.sm",{disabled:(W.page+1)*PG>=ordered.length,onclick:()=>{W.page++;rerender()}},"Next")):null;
  let body;
  if(t==="groups") body=groups.length?h("div",{style:{display:"grid",gridTemplateColumns:"repeat(auto-fill,minmax(340px,1fr))",gap:"14px"}},groups.map((g,i)=>{const rs=strong.filter(r=>g.includes(r.a));const hub=g.map(id=>[id,rs.filter(r=>r.a===id||r.b===id).length]).sort((a,b)=>b[1]-a[1])[0][0];
      return h(".card.pad",h(".row",h("div.t-head.grow",`Group ${i+1}`),h("span.t-cap.num",`${g.length} people · ${rs.length} connection${rs.length>1?"s":""}`)),h(".row.wrap",{style:{margin:"12px 0",gap:"6px"}},g.map(id=>pchip(id))),h(".t-cap",`Most connected: ${byId[hub].name}`),h(".row",{style:{marginTop:"12px"}},h("button.btn.sm",{onclick:()=>{W.sel={type:"person",id:hub};W.mode="explore";rerender()}},icon("graph",13),"Show in Explore")))}))
    :h(".card",empty("graph","No groups in this period","No pair of people has two or more pieces of evidence in the chosen period."));
  else if(t==="rels") body=h("table.list",h("thead",h("tr",["People","Evidence","Most recent","Strength",""].map(x=>h("th",x)))),h("tbody",ordered.slice(W.page*PG,W.page*PG+PG).map(r=>{const last=r.evidence.filter(x=>x.type==="co").map(x=>x.ev.date).sort().pop();return h("tr.click",{onclick:()=>openRel(r)},h("td",h(".row",{style:{gap:"6px"}},pchip(r.a,{onclick:()=>{}}),pchip(r.b,{onclick:()=>{}}))),h("td",evLine(r)),h("td",last?fmtDate(last):"—"),h("td",weight(r.evidence.length),r.evidence.length<2?h("span.t-cap",{style:{marginLeft:"6px"}},"weaker"):null),h("td",{style:{width:"30px",color:"var(--text-3)"}},icon("chevR",12)))}))),body=h("div",body,pager);
  else body=recurring.length?h(".rows",recurring.map(x=>h(".r",{style:{alignItems:"flex-start"}},h("span.muted",{style:{marginTop:"2px"}},icon("pin",16)),h(".grow",h("div",{style:{fontWeight:600}},x.pl),h(".t-cap",`${x.n} Event${x.n>1?"s":""} in this period`),h(".row.wrap",{style:{marginTop:"8px",gap:"6px"}},x.rep.slice(0,6).map(([id,c])=>h("span.row",{style:{gap:"4px"}},pchip(id),h("span.t-cap.num",`${c} times`))))),h("button.btn.sm",{onclick:()=>{S.evFilter={place:x.pl};nav("events")}},"See Events"))))
    :h(".card",empty("pin","No repeat visits in this period","A pattern appears when the same person is recorded at the same place more than once."));
  const dirty=JSON.stringify(sc)!==JSON.stringify(sd), isStd=JSON.stringify(sc)===JSON.stringify(SCOPE0())&&!dirty;
  const sel=(label,key,opts)=>h(".sf",h("label",label),h("select.select",{"aria-label":label,onchange:e=>{sd[key]=e.target.value;rerender()}},opts.map(o=>{const [v,l]=Array.isArray(o)?o:[o,o];return h("option",{value:v,selected:String(sd[key])===String(v)},l)})));
  const uniq=a=>[...new Set(a)].sort();
  const scope=h(".scope",{role:"group","aria-label":"World scope"},
    h(".sf",h("label","From"),h("input.input",{type:"date","aria-label":"From",value:sd.from,max:D.today,onchange:e=>{sd.from=e.target.value;rerender()}})),
    h(".sf",h("label","To"),h("input.input",{type:"date","aria-label":"To",value:sd.to,max:D.today,onchange:e=>{sd.to=e.target.value;rerender()}})),
    sel("Place","place",[["all","All places"],...uniq(SF.events.map(e=>e.place))]),
    sel("Country","country",[["all","All countries"],...uniq(people.map(p=>p.country))]),
    h(".sf",h("label","Rank"),h("input.input",{"aria-label":"Rank",placeholder:"Any",value:sd.rank,onchange:e=>{sd.rank=e.target.value;rerender()}})),
    sel("Tag","tag",[["all","Any tag"],["regular","Regular"],["important","Important"],["watch","Watch"]]),
    sel("People","life",[["active","Active"],["archived","Archived"],["all","Active and archived"]]),
    h(".sf.w2",h("label","Evidence"),h(".row",{style:{gap:"12px",height:"32px",whiteSpace:"nowrap"}},[["co","Seen together"],["mention","Mentions"],["manual","Operator links"]].map(([k,l])=>h("label.check",{style:{fontSize:"12.5px"}},h("input",{type:"checkbox",checked:sd.types[k],onchange:e=>{ if(!e.target.checked&&Object.values(sd.types).filter(Boolean).length<=1){e.target.checked=true;return} sd.types[k]=e.target.checked;rerender()}}),l)))),
    sel("Minimum strength","min",[[1,"Any evidence"],[2,"At least 2"],[3,"At least 3"],[4,"At least 4"]]),
    sel("Count evidence","count",[["scope","Within these dates and place"],["all","From the whole record"]]),
    sel("Order","order",[["strength","Strongest first"],["recent","Most recent first"],["name","By name"]]),
    sel("Show up to","limit",[["50","50 connections"],["100","100 connections"],["200","200 connections"]]),
    h(".sf.act",h("button.btn"+(dirty?".primary":""),{disabled:!dirty,onclick:()=>{ sd.min=+sd.min; W.scope=JSON.parse(JSON.stringify(sd)); W.page=0; toast("Scope applied."); rerender(); }},"Apply scope"),h("button.btn",{disabled:isStd,onclick:()=>{W.scope=SCOPE0();W.sd=SCOPE0();W.page=0;rerender()}},"Reset"),h("button.btn.ghost",{title:"Read World again from the saved records",onclick:()=>{toast("World refreshed from the saved records.");rerender()}},icon("undo",13),"Refresh")));
  el.append(h(".page",{style:{maxWidth:"var(--page-wide,1400px)"}},h(".page-head",h(".grow",h("h2.t-large","Connections"),h("p.muted",{style:{fontSize:"15px",maxWidth:"760px"}},`${connected.size} people in ${groups.length} group${groups.length===1?"":"s"} match this scope. ${inPeriod.length} Events at ${Object.keys(places).length} places.`))),
    scope, dirty?h("p.t-cap",{style:{margin:"-4px 0 10px",color:"var(--warn)"}},"Scope changed but not applied. The results below still use the earlier scope."):null,
    h(".tabs",{role:"tablist"},[["rels","Connections",all.length],["groups","Groups",groups.length],["places","Repeat visits",recurring.length]].map(([k,l,c])=>h("button",{role:"tab","aria-selected":String(t===k),onclick:()=>{W.otab=k;rerender()}},l,h("span.c",c)))),body,
    h("p.t-cap",{style:{marginTop:"16px"}},"Connections and Explore read the same evidence. Nothing here can be edited; corrections are made in the Event or the person’s profile."))); }

/* ---------- Person graph ---------- */
SF.views.pgraph=function(el,params,tb){ SF.onKey=null; const p=byId[params.id]; const G=S.pg=S.pg&&S.pg.id===p.id?S.pg:{id:p.id,sel:null,all:true};
  const rels=relsOf(p.id).filter(r=>G.all||r.evidence.length>=2); const w=1000,hh=720; const P=radial(p.id,rels,w,hh);
  const nodes=[p.id,...rels.map(r=>r.other)]; const edges=rels.map(r=>({key:r.key,a:r.a,b:r.b,w:r.evidence.length}));
  const others=relationships().filter(r=>r.a!==p.id&&r.b!==p.id&&nodes.includes(r.a)&&nodes.includes(r.b)); others.forEach(r=>edges.push({key:r.key,a:r.a,b:r.b,w:r.evidence.length,weak:true}));
  tb.append(seg([[true,"All"],[false,"Stronger only"]],G.all,v=>{G.all=v;G.sel=null;rerender()},"Evidence needed"),h("button.btn",{onclick:()=>{S.worldSel={type:"person",id:p.id};nav("world")}},icon("globe",14),"Show in World"));
  const selRel=G.sel&&[...rels,...others].find(r=>r.key===G.sel);
  const svg=drawGraph({nodes,edges,P,w,hh,center:p.id,uid:"g",sel:selRel?{type:"edge",key:selRel.key}:null,zoom:W.zoom,label:`Connections of ${p.name}`,onNode:id=>{ if(id===p.id){G.sel=null;rerender();return} const r=rels.find(x=>x.other===id); G.sel=r.key; rerender()},onEdge:e=>{G.sel=e.key;rerender()},onClear:()=>{if(G.sel){G.sel=null;rerender()}}});
  const right=selRel?inspEdge(selRel,h("button.btn.sm.ghost",{onclick:()=>{G.sel=null;rerender()}},icon("chevL",12),"All connections")):inspPerson(p,rels,r=>{G.sel=r.key;rerender()});
  el.append(h(".world",{style:{gridTemplateColumns:"minmax(0,1fr) 340px"}},h(".canvas",rels.length?svg:empty("graph","No connections recorded",`${p.name} has not been seen with anyone, mentioned in a note, or linked by an operator.`),rels.length?zoomCtl():null,
    rels.length?h(".legend",h("span","Solid lines: connections of "+p.name.split(" ")[0]),others.length?h("span","Dashed: connections between the others"):null,h("span","Double-click a person to open their profile")):null),h(".col.r",right))); };
})();

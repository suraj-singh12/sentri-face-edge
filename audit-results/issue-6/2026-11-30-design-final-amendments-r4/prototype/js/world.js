/* World (Explore | Overview) and the Person connections graph. Both are read-only projections of the same evidence. Simulated. */
(function(){
"use strict";
const SF=window.SF,{h,icon,S,D,IMG,byId,people,canon,fmtDate,ago,face,pchip,tag,note,seg,menu,toast,nav,can,empty,relationships,relsOf,EV_LABEL,stateLabel,eventsOf}=SF;
const NS="http://www.w3.org/2000/svg";
const s=(t,a,...k)=>{const e=document.createElementNS(NS,t);for(const x in a||{}){ if(x.startsWith("on"))e.addEventListener(x.slice(2),a[x]); else if(a[x]!=null&&a[x]!==false)e.setAttribute(x,a[x]); } k.flat().forEach(c=>c!=null&&c!==false&&e.append(c.nodeType?c:document.createTextNode(c)));return e};
const rerender=()=>SF.render(true);
/* Explore opens exactly as the product does: Clusters, "Seen together" only, at least 2 pieces of evidence, weaker links off.
   W.types/min/weak are the APPLIED graph settings; W.d is the draft edited in the rail and committed by Apply. */
const STD=()=>({types:{co:true,mention:false,manual:false},min:2,weak:true});
const SCOPE0=()=>({time:"",from:"",to:"",places:[],missing:"INCLUDE",order:"SALIENCE",life:[],identity:[],bio:[],country:[],rank:[],priority:[],etype:[],activity:[],pattern:[],rtype:[],min:""});
const W=S.world=S.world||{mode:"explore",...STD(),d:STD(),coll:"clusters",period:"30",item:null,sel:null,zoom:1,pan:[0,0],range:"all",otab:"people",scope:SCOPE0(),sd:SCOPE0(),page:0};
const same=(a,b)=>a.min===b.min&&a.weak===b.weak&&["co","mention","manual"].every(k=>a.types[k]===b.types[k]);
const weight=n=>h("span.weight",{title:`${n} piece${n>1?"s":""} of evidence`},[0,1,2,3].map(i=>h("i"+(i<Math.min(n,4)?"":".o"))));
const evLine=r=>[...new Set(r.evidence.map(x=>x.type))].map(t=>{const n=r.evidence.filter(x=>x.type===t).length;return ({co:"Co-observed",mention:"Note references",manual:"Manual associations"})[t]+(n>1?` ×${n}`:"")}).join(" · ");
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
function filtered(){ const all=relationships().map(r=>({...r,evidence:r.evidence.filter(x=>W.types[x.type]&&(W.range==="all"||x.type!=="co"||SF.dayDiff(x.ev.date,D.today)<=+W.range))})).filter(r=>r.evidence.length); return {all,strong:all.filter(r=>r.evidence.length>=W.min),weak:all.filter(r=>r.evidence.length<W.min)}; }
SF.views.world=function(el,params,tb){ SF.onKey=null; if(S.worldSel){W.sel=S.worldSel;W.mode="explore";S.worldSel=null}
  tb.append(seg([["explore","Explore"],["overview","Connections"]],W.mode,v=>{W.mode=v;rerender()},"World view"));
  if(S.sparse==="empty") return el.append(h(".page",h(".card",empty("graph","No connections yet","Connections appear when people are seen together in an Event, mentioned in a note, or linked by an operator.",can("add")?h("button.btn.primary",{onclick:()=>nav("check")},"Check a photo"):null))));
  W.mode==="explore"?explore(el):overview(el); };
function collections(strong){ const inP=SF.events.filter(e=>!e.deleted&&SF.dayDiff(e.date,D.today)<=+W.period); const cnt={}, pl={}, last={};
  inP.forEach(e=>[...new Set(e.members.map(m=>canon(m.p)))].forEach(id=>{cnt[id]=(cnt[id]||0)+1;(pl[id]=pl[id]||new Set()).add(e.place)}));
  SF.events.filter(e=>!e.deleted).forEach(e=>e.members.forEach(m=>{const id=canon(m.p); if(!last[id]||e.date>last[id].date) last[id]=e;}));
  const ok=id=>byId[id]&&byId[id].state==="active";
  return { clusters:components(strong).map((g,i)=>({key:"c"+i,ids:g,title:`Cluster ${i+1}`,sub:`${g.length} people`,n:g.length})),
    frequent:Object.keys(cnt).filter(ok).filter(id=>cnt[id]>=2).sort((a,b)=>cnt[b]-cnt[a]).slice(0,12).map(id=>({key:id,pid:id,title:byId[id].name,sub:`${cnt[id]} sightings in ${W.period} days`,n:cnt[id]})),
    multi:Object.keys(pl).filter(ok).filter(id=>pl[id].size>=2).sort((a,b)=>pl[b].size-pl[a].size).slice(0,12).map(id=>({key:id,pid:id,title:byId[id].name,sub:`${pl[id].size} places in ${W.period} days`,n:pl[id].size})),
    recent:Object.keys(last).filter(ok).sort((a,b)=>last[b].date.localeCompare(last[a].date)).slice(0,12).map(id=>({key:id,pid:id,title:byId[id].name,sub:`${ago(last[id].date)} · ${last[id].place}`,n:ago(last[id].date)})) }; }
const COLLS=[["clusters","Clusters","Groups of people linked to each other",false],["frequent","Frequent","Seen most often in the period",true],["multi","Multiple locations","Seen at more than one place in the period",true],["recent","Recently seen","Most recent sightings",false]];
/* r2 Explore: compact rail (Discover + Evidence shown), canvas has priority, inspector appears only for a selection. */
const TYPE_LABEL={co:"Co-observed",mention:"Note references",manual:"Manual associations"};
function explore(el){ const {all,strong,weak}=filtered(); const C=collections(strong); const items=C[W.coll]; const it=items.find(x=>x.key===W.item)||null;
  let nodes; if(it&&it.ids) nodes=it.ids.slice(); else if(it&&it.pid) nodes=[it.pid,...strong.filter(r=>r.a===it.pid||r.b===it.pid).map(r=>r.a===it.pid?r.b:r.a)]; else nodes=[...new Set(strong.flatMap(r=>[r.a,r.b]))];
  if(W.sel&&W.sel.type==="person"&&!nodes.includes(W.sel.id)&&!it){ if(strong.some(r=>r.a===W.sel.id||r.b===W.sel.id)) nodes.push(W.sel.id); }
  const inView=r=>nodes.includes(r.a)&&nodes.includes(r.b);
  const weakIn=weak.filter(inView); const shown=strong.filter(inView).concat(W.weak?weakIn:[]);
  const edges=shown.map(r=>({key:r.key,a:r.a,b:r.b,w:r.evidence.length,weak:r.evidence.length<W.min}));
  W.selHidden=(W.sel&&W.sel.type==="person"&&!nodes.includes(W.sel.id))?W.sel.id:null;
  const w=1000,hh=720,P=layout(nodes,edges,w,hh); const sel=W.sel; const selRel=sel&&sel.type==="edge"&&shown.find(r=>r.key===sel.key);
  const pick=x=>{W.sel=x;rerender()};
  const svg=drawGraph({nodes,edges,P,w,hh,sel,zoom:W.zoom,label:"World graph",onNode:id=>pick({type:"person",id}),onEdge:e=>pick({type:"edge",key:e.key}),onClear:()=>{if(W.sel)pick(null)}});
  const d=W.d, dirty=d.min!==W.min||["co","mention","manual"].some(k=>d.types[k]!==W.types[k]); const std=same(W,STD())&&same(d,STD()); const nT=Object.values(d.types).filter(Boolean).length;
  const evPop=a=>{ const box=h(".pop",{role:"dialog","aria-label":"Relationship evidence selection"}); const close=()=>{box.remove();document.removeEventListener("mousedown",out,true)}; const out=e=>{ if(!box.contains(e.target)) close(); };
    const row=k=>h("label.check",{style:{padding:"5px 0"}},h("input",{type:"checkbox",checked:d.types[k],onchange:e=>{ if(!e.target.checked&&nT<=1){e.target.checked=true;toast("Select at least one evidence type.",{color:"orange"});return} d.types[k]=e.target.checked; close(); rerender(); }}),h("span",TYPE_LABEL[k]));
    box.append(h(".t-label","Count evidence from"),row("co"),row("mention"),row("manual"),h("p.t-cap",{style:{marginTop:"6px"}},"Selected types take effect with Apply.")); document.body.append(box); const r=a.getBoundingClientRect(); box.style.left=r.left+"px"; box.style.top=(r.bottom+4)+"px"; setTimeout(()=>document.addEventListener("mousedown",out,true)); };
  const collBtn=k=>{ const c=COLLS.find(x=>x[0]===k); return h("button.xcoll",{type:"button",title:c[2],"aria-pressed":String(W.coll===k),onclick:()=>{W.coll=k;W.item=null;W.sel=null;W.xpage=0;rerender()}},c[1]); };
  const PG=8, pg=W.xpage||0, pageItems=items.slice(pg*PG,pg*PG+PG); const periodic=COLLS.find(c=>c[0]===W.coll)[3];
  const left=h(".xrail",{"aria-label":"World Explore controls"},
    h("section.xsec",
      h(".xhead",h("h3","Discover"),h("span.t-cap.num",items.length?`${pg*PG+1}–${Math.min(items.length,pg*PG+PG)} of ${items.length}`:"0")),
      h(".xgroup",h(".xrow",h("span.xlabel","Period-based"),seg([["7","7d"],["30","30d"],["90","90d"]],W.period,v=>{W.period=v;W.item=null;W.xpage=0;rerender()},"Discovery Period in days")),h(".xpair",collBtn("frequent"),collBtn("multi"))),
      h(".xgroup",h(".xrow",h("span.xlabel","Independent of Period")),h(".xpair",collBtn("recent"),collBtn("clusters"))),
      h("p.t-cap.xctx",periodic?`Last ${W.period} days up to the latest observed day, ${fmtDate(D.today)}.`:"Period does not apply to this collection."),
      h(".xlist",pageItems.length?pageItems.map(x=>h("button.xitem",{type:"button","aria-pressed":String(W.item===x.key),onclick:()=>{ W.item=W.item===x.key?null:x.key; W.sel=!W.item?null:x.pid?{type:"person",id:x.pid}:{type:"cluster",key:x.key}; rerender(); }},x.pid?face(byId[x.pid],24):h(".faces-row",x.ids.slice(0,3).map(id=>face(byId[id],20))),h("span.grow.truncate",x.pid?x.title:`Cluster · ${x.ids.length} Persons`),h("span.xcount.num",x.n))):h("p.t-cap",{style:{padding:"8px 2px"}},"No results in this collection.")),
      items.length>PG?h(".xrow",{style:{marginTop:"4px"}},h("button.btn.sm",{disabled:pg===0,onclick:()=>{W.xpage=pg-1;rerender()}},"Previous"),h("span.grow"),h("button.btn.sm",{disabled:(pg+1)*PG>=items.length,onclick:()=>{W.xpage=pg+1;rerender()}},"Next")):null),
    h("section.xsec",
      h(".xhead",h("h3","Evidence shown"),dirty?h("span.xdirty","Not applied"):null),
      h(".xrow",h("span.xlabel.grow","Min. evidence strength"),h(".stepper",h("button.btn.sm.icon",{"aria-label":"Decrease minimum evidence strength",disabled:d.min<=1,onclick:()=>{d.min--;rerender()}},icon("minus",12)),h("b.num",{"aria-live":"polite"},d.min),h("button.btn.sm.icon",{"aria-label":"Increase minimum evidence strength",onclick:()=>{d.min++;rerender()}},icon("plus",12)))),
      h(".xrow",h("span.xlabel.grow","Evidence"),h("button.btn.sm",{"aria-haspopup":"dialog","aria-label":`Evidence · ${nT}/3`,onclick:e=>evPop(e.currentTarget)},nT===1?TYPE_LABEL[Object.keys(d.types).find(k=>d.types[k])]:`${nT} of 3 types`,icon("chevD",11))),
      h(".xrow.xapply",h("button.btn.sm.grow"+(dirty?".primary":""),{disabled:!dirty,onclick:()=>{ W.types={...d.types};W.min=d.min;W.item=null;W.sel=null;W.xpage=0;rerender(); }},"Apply"),h("button.btn.sm.grow",{disabled:std,title:"Co-observed, minimum strength 2, weaker links on",onclick:()=>{ Object.assign(W,STD()); W.d=STD(); W.item=null; W.sel=null; rerender(); }},"Reset")),
      h("label.xswitch",{title:"Shows relationships below the minimum strength only when both people are already visible."},h("span.grow","Weaker links in view"),h("input",{type:"checkbox",role:"switch",checked:W.weak,"aria-label":"Weaker links in view",onchange:e=>{W.weak=d.weak=e.target.checked;rerender()}}),h("span.sw"))));
  const hint=W.selHidden?h(".hint",icon("info",14),`${byId[W.selHidden].name} has no qualifying relationship at these settings.`,h("button.btn.sm",{onclick:()=>nav("pgraph",{id:W.selHidden})},"Open their graph")):
    it?h(".hint",icon("info",14),it.pid?`Focused on ${it.title}`:`Cluster · ${it.ids.length} Persons`,h("button.btn.sm",{onclick:()=>{W.item=null;W.sel=null;rerender()}},"Reset canvas")):null;
  const legend=h(".legend",h("span.row",{style:{gap:"6px"}},h("i.lg-line"),h("i.lg-line.thick"),"More evidence"),W.weak?h("span.row",{style:{gap:"6px"}},h("i.lg-line.dash"),"Below minimum"):null,h("span.row",{style:{gap:"6px"}},h("i.lg-dot"),"Suspicious"),h("span.t-cap.num",`${nodes.length} people · ${edges.length} relationships`));
  const insp=sel&&!W.selHidden?exploreInspector(sel,{shown,strong,nodes,it,items}):null;
  const canvas=h(".canvas",nodes.length?svg:empty("graph","Nothing to show at these settings","No pair of people has this much evidence.",h("button.btn",{onclick:()=>{Object.assign(W,STD());W.d=STD();W.item=null;rerender()}},"Reset")),hint,nodes.length?zoomCtl():null,legend);
  const dr=drillPanel(); el.append(h(".world2"+(insp&&!dr?".has-insp":""),left,canvas,dr?null:insp,dr)); }
function xFact(l,v){ return h(".xfact",h("span",l),h("b",v)); }
function exploreInspector(sel,ctx){ const close=h("button.btn.ghost.icon.sm",{"aria-label":"Close inspector",title:"Close",onclick:()=>{W.sel=null;rerender()}},icon("x",13));
  let kind,title,body=[],actions=[]; const evDate=e=>fmtDate(e.date)+" · "+(e.place||"Location unknown");
  if(sel.type==="person"){ const p=byId[sel.id]; kind="Person"; title=p.name; const evs=eventsOf(p.id); const rels=ctx.strong.filter(r=>r.a===p.id||r.b===p.id); const places=[...new Set(evs.map(e=>e.place).filter(Boolean))];
    body=[h(".xi-sub",face(p,40,true),h("div",h(".row.wrap",{style:{gap:"4px"}},h("span.tag",stateLabel[p.state]||"Active"),h("span.tag",p.unidentified?"Unidentified":"Identified")),h(".t-cap",[p.role,p.country].filter(Boolean).join(" · ")))),
      h(".xfind",h(".t-cap","Events"),h("b.num",evs.length),h("p.t-cap","Distinct Event appearances in the applied World scope.")),
      h(".xmetrics",h("div",h("b.num",rels.length),h("span","Qualifying relationships")),h("div",h("b.num",rels.reduce((n,r)=>n+r.evidence.length,0)),h("span","Qualifying evidence"))),
      h("h4","Context"),h("p.t-cap","Event activity and relationships are measured separately. Inspect source records and provenance in supporting proof."),
      places.length?[h("h4","Recorded locations"),h(".row.wrap",{style:{gap:"4px"}},places.slice(0,6).map(x=>h("span.tag",x)))]:null,
      evs.length?[h("h4","Source Events"),h(".xsrc",evs.slice(0,5).map(e=>h("button.linkrow",{onclick:()=>proof([{t:"person",id:p.id},{t:"event",id:e.id}])},evDate(e))))]:null];
    actions=[h("button.btn.sm",{disabled:p.state!=="active",title:p.state!=="active"?"Archived people stay on the graph but cannot be focused or opened":"",onclick:()=>{W.coll="frequent";W.item=null;S.worldFocus=p.id;W.sel={type:"person",id:p.id};W.item=p.id;rerender()}},"Focus Person"),h("button.btn.sm",{disabled:p.state!=="active",onclick:()=>SF.openPerson(p.id)},"Open profile"),h("button.btn.sm.primary",{onclick:()=>proof([{t:"person",id:p.id}])},"Inspect supporting proof")]; }
  else if(sel.type==="edge"){ const r=ctx.shown.find(x=>x.key===sel.key); if(!r) return null; const a=byId[r.a],b=byId[r.b]; kind="Direct relationship"; title=`${a.name} · ${b.name}`; const q=r.evidence.length>=W.min; const cnt={}; r.evidence.forEach(x=>cnt[x.type]=(cnt[x.type]||0)+1); const co=r.evidence.filter(x=>x.ev).map(x=>x.ev).sort((x,y)=>x.date.localeCompare(y.date));
    body=[h(".xi-sub",h(".faces-row",face(a,36),face(b,36))),
      h(".xfind",h(".t-cap","Selected evidence strength"),h(".row",h("b.num",r.evidence.length),h("span.grow"),h("span.tag"+(q?".ok":""),q?"Qualifies":"Below threshold")),h("p.t-cap","Active records from the selected evidence types under the applied criteria.")),
      h(".xmetrics",h("div",h("b.num",new Set(co.map(e=>e.id)).size),h("span","Supporting Events"))),
      h("h4","Supporting evidence"),Object.keys(cnt).map(k=>xFact(TYPE_LABEL[k],cnt[k])),
      h("h4","Context"),h("p.t-cap",q?"This direct relationship contributes to cluster membership under the applied criteria.":"This direct relationship is below threshold and does not contribute to cluster membership."),
      co.length?[xFact("First recorded",fmtDate(co[0].date)),xFact("Last recorded",fmtDate(co[co.length-1].date))]:null,
      co.length?[h("h4","Source Events"),h(".xsrc",[...new Set(co)].slice(0,5).map(e=>h("button.linkrow",{onclick:()=>proof([{t:"rel",key:r.key},{t:"event",id:e.id}])},evDate(e))))]:null];
    actions=[h("button.btn.sm.primary",{onclick:()=>proof([{t:"rel",key:r.key}])},"Inspect supporting proof")]; }
  else { const c=ctx.items.find(x=>x.key===sel.key)||ctx.it; if(!c||!c.ids) return null; kind="Cluster"; title="Evidence-connected cluster"; const rels=ctx.strong.filter(r=>c.ids.includes(r.a)&&c.ids.includes(r.b));
    body=[h(".xfind",h(".t-cap","Cluster members"),h("b.num",c.ids.length),h("p.t-cap","People connected by qualifying evidence under the applied criteria.")),
      h(".xmetrics",h("div",h("b.num",rels.length),h("span","Qualifying relationships")),h("div",h("b.num",rels.reduce((n,r)=>n+r.evidence.length,0)),h("span","Qualifying evidence"))),
      h("h4","Context"),h("p.t-cap","Membership follows qualifying evidence under the applied criteria. Shared membership does not imply a direct relationship between every pair."),
      h("h4","Member preview"),h(".xsrc",c.ids.slice(0,6).map(id=>h("button.linkrow",{onclick:()=>{W.sel={type:"person",id};rerender()}},face(byId[id],20),byId[id].name))),c.ids.length>6?h("p.t-cap","More members in supporting proof."):null];
    actions=[h("button.btn.sm.primary",{onclick:()=>proof([{t:"cluster",ids:c.ids,key:c.key}])},"Inspect supporting proof")]; }
  return h("aside.xinsp",{"aria-label":"Inspector"},h(".xi-head",h("span.tag",kind),h("span.grow"),close),h("h3.xi-title",title),h(".xi-body",body),h(".xi-actions",actions)); }
function proof(stack){ openDrill(stack); }
function components(rels){ const par={}; const f=x=>par[x]===x?x:(par[x]=f(par[x])); rels.forEach(r=>{[r.a,r.b].forEach(x=>par[x]=par[x]||x);par[f(r.a)]=f(r.b)}); const g={}; Object.keys(par).forEach(x=>(g[f(x)]=g[f(x)]||[]).push(x)); return Object.values(g).sort((a,b)=>b.length-a.length); }
function overview(el){ const sc=W.scope, sd=W.sd; const t=W.otab; const PG=12;
  const ago=n=>{const d=new Date(D.today);d.setDate(d.getDate()-n);return d.toISOString().slice(0,10)};
  const from=sc.time?ago(+sc.time):sc.from, to=sc.time?"":sc.to;
  const evOk=e=>!e.deleted&&(!from||e.date>=from)&&(!to||e.date<=to)&&(!sc.places.length||sc.places.includes(e.place))&&(sc.missing!=="ONLY"||!e.place)&&(sc.missing!=="EXCLUDE"||!!e.place);
  const inScope=SF.events.filter(evOk); const nEv={}; inScope.forEach(e=>[...new Set(e.members.map(m=>canon(m.p)))].forEach(id=>nEv[id]=(nEv[id]||0)+1));
  const bucket=id=>{const c=nEv[id]||0;return c===0?"NONE":c<=2?"LOW":c<=9?"MEDIUM":"HIGH"};
  const KIND={co:"co",mention:"mention",manual:"manual"};
  const pOk=id=>{const p=byId[id]; if(!p||p.state==="bin"||p.state==="merged")return false; const m=(k,v)=>!sc[k].length||sc[k].includes(v);
    return m("life",p.state==="archived"?"ARCHIVED":"ACTIVE")&&m("identity",(!p.role||p.role==="Unknown")?"UNKNOWN":"IDENTIFIED")&&m("bio",p.photo?"ENROLLED":"NO_FACE")&&m("country",p.country)&&m("rank",p.role)&&m("priority",p.tag||"regular")&&m("activity",bucket(id))};
  const all=relationships().map(r=>({...r,evidence:r.evidence.filter(x=>(!sc.etype.length||sc.etype.includes(x.type))&&(x.type!=="co"||!x.ev||evOk(x.ev)))})).filter(r=>r.evidence.length>=(+sc.min||1)&&pOk(r.a)&&pOk(r.b));
  const groups=components(all); const relCount={}, evCount={}; all.forEach(r=>[r.a,r.b].forEach(id=>{relCount[id]=(relCount[id]||0)+1;evCount[id]=(evCount[id]||0)+r.evidence.length}));
  const lastSeen=id=>inScope.filter(e=>e.members.some(m=>canon(m.p)===id)).map(e=>e.date).sort().pop()||"";
  const ppl=[...new Set([...Object.keys(nEv),...Object.keys(relCount)])].filter(pOk);
  const rank={SALIENCE:(a,b)=>((evCount[b]||0)*2+(nEv[b]||0))-((evCount[a]||0)*2+(nEv[a]||0)),RECENT_ACTIVITY:(a,b)=>lastSeen(b).localeCompare(lastSeen(a)),EVIDENCE_COUNT:(a,b)=>(evCount[b]||0)-(evCount[a]||0),DISPLAY_NAME:(a,b)=>byId[a].name.localeCompare(byId[b].name)}[sc.order];
  ppl.sort(rank); const rels=[...all].sort((a,b)=>b.evidence.length-a.evidence.length);
  const noPlace=inScope.filter(e=>!e.place).length, noTime=inScope.filter(e=>!e.time).length;
  const patterns=(!sc.pattern.length||sc.pattern.includes("DATA_QUALITY"))?[noPlace?{k:"place",title:`${noPlace} Event${noPlace>1?"s have":" has"} no location`,detail:"Events without a location cannot be counted in location figures.",n:noPlace}:null,noTime?{k:"time",title:`${noTime} Event${noTime>1?"s have":" has"} no time`,detail:"The date is known; the time of day was recorded as unknown.",n:noTime}:null].filter(Boolean):[];
  const places=[...new Set(inScope.map(e=>e.place).filter(Boolean))];
  W.connAll=all; const pick=x=>openDrill([x.type==="person"?{t:"person",id:x.id}:x.type==="group"?{t:"cluster",ids:groups[x.id]}:x.type==="rel"?{t:"rel",key:x.id}:{t:"pattern",k:x.id}]); const cur=W.drill&&W.drill[0]; const isSel=(ty,id)=>!!cur&&((ty==="person"&&cur.t==="person"&&cur.id===id)||(ty==="rel"&&cur.t==="rel"&&cur.key===id)||(ty==="pattern"&&cur.t==="pattern"&&cur.k===id)||(ty==="group"&&cur.t==="cluster"&&groups[id]&&cur.ids.join()===groups[id].join()));
  const page=(list)=>{ const tot=list.length, a=W.page*PG; return {rows:list.slice(a,a+PG), bar:h(".row",{style:{marginTop:"10px",gap:"8px"}},h("span.t-cap.grow",tot?`Page ${W.page+1} · ${Math.min(PG,tot-a)} of ${tot}`:"Nothing in this scope"),W.page?h("button.btn.sm",{onclick:()=>{W.page=0;rerender()}},"Back to first page"):null,(a+PG<tot)?h("button.btn.sm",{onclick:()=>{W.page++;rerender()}},"Next page",icon("chevR",12)):null)}; };
  const personRow=id=>{const p=byId[id];return h(".conn"+(isSel("person",id)?".sel":""),{role:"button",tabindex:0,"aria-label":`Inspect ${p.name}`,onclick:()=>pick({type:"person",id})},face(p,32),h(".grow",{style:{minWidth:0}},h(".truncate",{style:{fontSize:"13px",fontWeight:600}},p.name,p.state==="archived"?h("span.t-cap"," · Archived"):null),h(".t-cap.truncate",`${p.role||"Unknown"} · ${p.country||"—"}`)),h("span.t-cap.num",{style:{whiteSpace:"nowrap"}},`${nEv[id]||0} events · ${relCount[id]||0} relations · ${evCount[id]||0} evidence`))};
  const groupCard=(g,i)=>{const rs=all.filter(r=>g.includes(r.a));return h(".card.pad"+(isSel("group",i)?".sel":""),{style:{cursor:"pointer"},role:"button",tabindex:0,"aria-label":`Open cluster ${i+1}`,onclick:()=>pick({type:"group",id:i})},h(".row",h("div.t-head.grow",`Cluster ${i+1}`),h("span.t-cap.num",`${g.length} people · ${rs.length} relationship${rs.length>1?"s":""}`)),h(".row",{style:{marginTop:"10px",gap:"4px"}},g.slice(0,6).map(id=>face(byId[id],28)),g.length>6?h("span.t-cap",`+${g.length-6} more`):null),h(".t-cap",{style:{marginTop:"8px"}},"Connected by evidence. Not an affiliation."))};
  const relRow=r=>h(".conn"+(isSel("rel",r.key)?".sel":""),{role:"button",tabindex:0,onclick:()=>pick({type:"rel",id:r.key})},h(".faces-row",face(byId[r.a],26),face(byId[r.b],26)),h(".grow",{style:{minWidth:0}},h(".truncate",{style:{fontSize:"13px",fontWeight:600}},byId[r.a].name.split(",")[0]+" · "+byId[r.b].name.split(",")[0]),h(".t-cap.truncate",evLine(r))),h("span.t-cap.num",`${r.evidence.length} evidence`),weight(r.evidence.length));
  const patRow=x=>h(".conn"+(isSel("pattern",x.k)?".sel":""),{role:"button",tabindex:0,onclick:()=>pick({type:"pattern",id:x.k})},h("span.muted",icon("info",16)),h(".grow",h("div",{style:{fontSize:"13px",fontWeight:600}},x.title),h(".t-cap",x.detail)));
  const sect=(title,sub,count,body)=>h(".card",{style:{overflow:"hidden"}},h(".row",{style:{padding:"10px 14px",borderBottom:"1px solid var(--line)"}},h(".grow",h("div.t-head",title),h(".t-cap",sub)),h("span.badge",count)),h("div",{style:{maxHeight:"460px",overflow:"auto"}},body));
  const none=(a,b)=>empty("graph",a,b);
  let body,bar=null;
  if(t==="people"){ const pg=page(ppl); bar=pg.bar; body=h(".two",{style:{alignItems:"start"}},sect("Ranked people","People in this scope, ranked by evidence",ppl.length,ppl.length?h(".rows",pg.rows.map(personRow)):none("No people in this scope","No one in this scope has qualifying evidence yet.")),
      h("div",{style:{display:"grid",gap:"14px"}},sect("Clusters","Groups connected by evidence, not affiliations",groups.length,groups.length?h("div",{style:{display:"grid",gap:"10px",padding:"10px"}},groups.slice(0,4).map(groupCard)):none("No clusters","No group of people is connected by enough evidence in this scope.")),
        sect("Patterns","Measured facts about this scope",patterns.length,patterns.length?h(".rows",patterns.map(patRow)):none("No measured patterns","Nothing was measured for this scope.")))); }
  else if(t==="groups"){ const pg=page(groups.map((g,i)=>[g,i])); bar=pg.bar; body=groups.length?h("div",{style:{display:"grid",gridTemplateColumns:"repeat(auto-fill,minmax(300px,1fr))",gap:"14px"}},pg.rows.map(([g,i])=>groupCard(g,i))):h(".card",none("No clusters","No group of people is connected by enough evidence in this scope.")); }
  else if(t==="rels"){ const pg=page(rels); bar=pg.bar; body=rels.length?h(".card",h(".rows",pg.rows.map(relRow))):h(".card",none("No relationships","No relationships have been recorded in this scope.")); }
  else { body=patterns.length?h(".card",h(".rows",patterns.map(patRow))):h(".card",none("No measured patterns","Nothing was measured for this scope.")); }
  /* scope */
  const dirty=JSON.stringify(sc)!==JSON.stringify(sd), isStd=JSON.stringify(sc)===JSON.stringify(SCOPE0())&&!dirty;
  const uniq=a=>[...new Set(a.filter(Boolean))].sort();
  const sel=(label,key,opts,extra)=>h(".sf",h("label",label),h("select.select",{"aria-label":label,...(extra||{}),onchange:e=>{sd[key]=e.target.value; if(key==="time"&&e.target.value){sd.from="";sd.to=""} rerender()}},opts.map(([v,l])=>h("option",{value:v,selected:String(sd[key])===String(v)},l))));
  const multi=(label,key,opts,all)=>{ const n=sd[key].length; return h(".sf",h("label",label),h("button.select",{type:"button","aria-label":label,"aria-haspopup":"listbox",style:{textAlign:"left",overflow:"hidden",textOverflow:"ellipsis",whiteSpace:"nowrap"},onclick:e=>{ const r=e.currentTarget.getBoundingClientRect(); document.querySelectorAll(".pop").forEach(x=>x.remove());
      const pop=h(".pop",{role:"listbox","aria-label":label,style:{left:Math.min(r.left,innerWidth-296)+"px",top:Math.min(r.bottom+4,innerHeight-320)+"px",maxHeight:"300px",overflow:"auto"}},opts.length?opts.map(([v,l])=>h("label.check",{style:{display:"flex",padding:"4px 2px",fontSize:"13px"}},h("input",{type:"checkbox",checked:sd[key].includes(v),onchange:ev=>{sd[key]=ev.target.checked?[...sd[key],v]:sd[key].filter(x=>x!==v)}}),l)):h("p.t-cap","No values in this scope."),h(".row",{style:{marginTop:"8px",justifyContent:"flex-end"}},h("button.btn.sm",{onclick:()=>{pop.remove();rerender()}},"Done")));
      document.body.append(pop); }},n?(n===1?(opts.find(o=>o[0]===sd[key][0])||[0,sd[key][0]])[1]:`${n} selected`):all)); };
  const advN=["life","identity","bio","country","rank","priority","etype","activity","pattern","rtype"].filter(k=>sd[k].length).length+(sd.min?1:0);
  const adv=h(".scope",{role:"group","aria-label":"More filters",style:{marginTop:"-6px"}},
    multi("Lifecycle","life",[["ACTIVE","Active"],["ARCHIVED","Archived"]],"Any"),
    multi("Identity state","identity",[["IDENTIFIED","Identified"],["UNKNOWN","Unknown"]],"Any"),
    multi("Biometric state","bio",[["ENROLLED","Enrolled"],["NO_FACE","No face"]],"Any"),
    multi("Country","country",uniq(people.map(p=>p.country)).map(x=>[x,x]),"Any"),
    multi("Rank","rank",uniq(people.map(p=>p.role)).map(x=>[x,x]),"Any"),
    multi("Priority","priority",[["regular","Regular"],["important","Important"],["watch","Suspicious"]],"Any"),
    multi("Evidence type","etype",[["co","Co-observed"],["mention","Note references"],["manual","Manual associations"]],"Any"),
    multi("Activity","activity",[["NONE","No Events"],["LOW","1–2 Events"],["MEDIUM","3–9 Events"],["HIGH","10 or more Events"]],"Any"),
    multi("Pattern type","pattern",[["DATA_QUALITY","Data quality"]],"Any"),
    h(".sf",h("label","Relationship type"),h("input.input",{"aria-label":"Relationship type",placeholder:"Any",value:sd.rtype.join(", "),onchange:e=>{sd.rtype=e.target.value.split(",").map(x=>x.trim()).filter(Boolean);rerender()}})),
    h(".sf",h("label","Minimum evidence strength"),h("input.input",{type:"number",min:1,step:1,"aria-label":"Minimum evidence strength",placeholder:"Any",value:sd.min,onchange:e=>{sd.min=e.target.value?String(Math.max(1,Math.floor(+e.target.value))):"";rerender()}})),
    h("p.t-cap",{style:{gridColumn:"1/-1"}},"Selections express request intent. The applied-scope line above the results states the effective scope."));
  const scope=h(".scope",{role:"group","aria-label":"World scope"},
    sel("Time","time",[["","All time"],["7","Last 7 days"],["30","Last 30 days"],["90","Last 90 days"]]),
    h(".sf",h("label","From"),h("input.input",{type:"date","aria-label":"From",value:sd.from,max:D.today,disabled:!!sd.time,onchange:e=>{sd.from=e.target.value;rerender()}})),
    h(".sf",h("label","To"),h("input.input",{type:"date","aria-label":"To",value:sd.to,max:D.today,disabled:!!sd.time,onchange:e=>{sd.to=e.target.value;rerender()}})),
    multi("Location","places",uniq(SF.events.map(e=>e.place)).map(x=>[x,x]),"All locations"),
    sel("Missing location","missing",[["INCLUDE","Include"],["EXCLUDE","Exclude"],["ONLY","Only missing"]]),
    sel("Order","order",[["SALIENCE","Scope salience"],["RECENT_ACTIVITY","Recent activity"],["EVIDENCE_COUNT","Evidence count"],["DISPLAY_NAME","Display name"]]),
    h(".sf.act",h("button.btn",{"aria-expanded":String(!!W.adv),onclick:()=>{W.adv=!W.adv;rerender()}},icon("filter",13),`More filters${advN?` · ${advN}`:""}`),
      h("button.btn"+(dirty?".primary":""),{disabled:!dirty,onclick:()=>{ W.scope=JSON.parse(JSON.stringify(sd)); W.page=0; W.osel=null; toast("Scope applied.",{color:"gray"}); rerender(); }},"Apply scope"),h("button.btn",{disabled:isStd,onclick:()=>{W.scope=SCOPE0();W.sd=SCOPE0();W.page=0;W.osel=null;rerender()}},"Reset"),h("button.btn.ghost",{"aria-label":"Refresh World",title:"Read World again from the saved records",onclick:()=>{toast("World refreshed from the saved records.",{color:"gray"});rerender()}},icon("undo",13),"Refresh")));
  const LBL={life:"Lifecycle",identity:"Identity state",bio:"Biometric state",country:"Country",rank:"Rank",priority:"Priority",etype:"Evidence type",activity:"Activity",pattern:"Pattern type",rtype:"Relationship type"};
  const VAL={ACTIVE:"Active",ARCHIVED:"Archived",IDENTIFIED:"Identified",UNKNOWN:"Unknown",ENROLLED:"Enrolled",NO_FACE:"No face",co:"Co-observed",mention:"Note references",manual:"Manual associations",NONE:"No Events",LOW:"1–2 Events",MEDIUM:"3–9 Events",HIGH:"10 or more Events",DATA_QUALITY:"Data quality",regular:"Regular",important:"Important",watch:"Suspicious"};
  const drop=fn=>{fn(W.scope);W.sd=JSON.parse(JSON.stringify(W.scope));W.page=0;W.drill=null;rerender()};
  const chips=[]; const chip=(l,fn)=>chips.push(h("span.fchip",l,h("button",{"aria-label":"Remove filter: "+l,title:"Remove this filter",onclick:()=>drop(fn)},icon("x",10))));
  if(sc.time) chip(`Last ${sc.time} days`,x=>x.time=""); if(sc.from) chip(`From ${fmtDate(sc.from)}`,x=>x.from=""); if(sc.to) chip(`To ${fmtDate(sc.to)}`,x=>x.to="");
  sc.places.forEach(v=>chip(`Location: ${v}`,x=>x.places=x.places.filter(y=>y!==v))); if(sc.missing!=="INCLUDE") chip(sc.missing==="ONLY"?"Only missing location":"Missing location excluded",x=>x.missing="INCLUDE");
  if(sc.order!=="SALIENCE") chip("Order: "+({RECENT_ACTIVITY:"Recent activity",EVIDENCE_COUNT:"Evidence count",DISPLAY_NAME:"Display name"})[sc.order],x=>x.order="SALIENCE");
  Object.keys(LBL).forEach(k=>sc[k].forEach(v=>chip(`${LBL[k]}: ${VAL[v]||v}`,x=>x[k]=x[k].filter(y=>y!==v)))); if(sc.min) chip(`Minimum evidence strength ${sc.min}`,x=>x.min="");
  const summary=h(".fsum",{role:"status","aria-label":"Applied scope"},h("span.t-cap","Applied scope"),chips.length?chips:h("span.fchip.plain","All recorded time · All locations · no other filters"),chips.length?h("button.linkrow",{onclick:()=>{W.scope=SCOPE0();W.sd=SCOPE0();W.page=0;rerender()}},"Clear all"):null);
  const totals=h(".ctotals",[[ppl.length,"Effective people"],[inScope.length,"Finalized events"],[all.length,"Relationships"],[groups.length,"Evidence clusters"],[places.length,"Location facets"],[noPlace,"Missing location"]].map(([n,l])=>h("div",h("b.num",String(n)),h("span",l))));
  const dr=drillPanel();
  el.append(h(".conn2"+(dr?".has-drawer":""),h(".page",{style:{maxWidth:"var(--page-wide,1560px)"}},
    scope, W.adv?adv:null, dirty?h("p.t-cap",{style:{margin:"-4px 0 10px",color:"var(--warn)"}},"Scope changed but not applied. The results below still use the earlier scope."):null,
    summary, totals,
    h(".tabs",{role:"tablist","aria-label":"World collection"},[["people","Overview",ppl.length],["groups","Clusters",groups.length],["rels","Relationships",all.length],["patterns","Patterns",patterns.length]].map(([k,l,c])=>h("button",{role:"tab","aria-selected":String(t===k),onclick:()=>{W.otab=k;W.page=0;W.drill=null;rerender()}},l,h("span.c",c)))),
    h("div",{style:{minWidth:0}},body,bar),
    h("p.t-cap",{style:{marginTop:"16px"}},"World summarizes recorded evidence in this scope. Select any row to see why it appears and the records behind it. Nothing here can be edited; corrections are made in the Event or the person’s profile.")),dr)); }

/* r2 World supporting records: one contextual drawer for Explore and Connections.
   Each level is the product's own drilldown (Cluster > Person > Event > Evidence > Media) with its backend explanation. Simulated. */
const TYPE_CODE={co:"CO_OBSERVED",mention:"NOTE_REFERENCE",manual:"MANUAL_ASSOCIATION"};
function drillScope(){ const ex=W.mode==="explore"; const rels=ex?filtered().all:(W.connAll||[]); const min=ex?W.min:(+W.scope.min||1);
  const sc=W.scope; const label=ex?"All recorded time":(sc.time?`Last ${sc.time} days`:(sc.from||sc.to)?`${sc.from?fmtDate(sc.from):"Start"} to ${sc.to?fmtDate(sc.to):"today"}`:"All recorded time");
  const types=ex?Object.keys(W.types).filter(k=>W.types[k]):(sc.etype.length?sc.etype:["co","mention","manual"]);
  return {rels,min,label,types,q:rels.filter(r=>r.evidence.length>=min)}; }
function evidenceId(r,i){ return "EV-"+String(hashN(r.key+i)).padStart(6,"0"); }
function evDateOf(x){ return x.ev?x.ev.date:x.m?x.m.date:null; }
document.addEventListener("keydown",e=>{ if(e.key!=="Escape"||S.route.view!=="world"||document.querySelector(".scrim, .menu")) return; if(W.drill){W.drill=null;rerender()} else if(W.sel){W.sel=null;rerender()} });
function openDrill(stack){ W.drill=stack; W.dtab=null; W.dpage=0; W.dsel=null; W.dmedia=null; rerender(); }
SF.worldProof=openDrill;
function drillPush(x){ W.drill=[...W.drill,x]; W.dtab=null; W.dpage=0; W.dsel=null; W.dmedia=null; rerender(); }
const DNAME={cluster:"Cluster",person:"Person",event:"Event",rel:"Relationship",evidence:"Evidence",pattern:"Pattern",media:"Media"};
function explain(title,sub,rows,open){ return h("details.xwhy",{open:open!==false},h("summary",h("span",title),sub?h("span.t-cap",sub):null),h("dl.xdl",rows.filter(Boolean).map(([k,v])=>[h("dt",k),h("dd",Array.isArray(v)?h("ul",v.map(x=>h("li",x))):v)]))); }
function dfacts(rows){ return h("dl.xdl",rows.filter(Boolean).map(([k,v])=>[h("dt",k),h("dd",v)])); }
function drillPanel(){ const st=W.drill; if(!st||!st.length) return null; const cur=st[st.length-1]; const sc=drillScope(); const PG=6;
  const close=()=>{W.drill=null;rerender()};
  const crumbs=h("nav.xcrumbs",{"aria-label":"Supporting records path"},h("button",{onclick:close},W.mode==="explore"?"Explore":"World scope"),st.map((x,i)=>[h("span","›"),i===st.length-1?h("b",DNAME[x.t]):h("button",{onclick:()=>{W.drill=st.slice(0,i+1);W.dtab=null;W.dpage=0;W.dsel=null;rerender()}},DNAME[x.t])]));
  const tabs=(list)=>{ const t=W.dtab&&list.some(l=>l[0]===W.dtab)?W.dtab:list[0][0]; return [t,h(".xtabs",{role:"tablist","aria-label":DNAME[cur.t]+" collection"},list.map(([k,l,n])=>h("button",{role:"tab","aria-selected":String(t===k),onclick:()=>{W.dtab=k;W.dpage=0;W.dsel=null;rerender()}},l,n!=null?h("span.c",n):null)))]; };
  const paged=(list,row,noun)=>{ const a=(W.dpage||0)*PG, rows=list.slice(a,a+PG); return [list.length?h(".xrows",rows.map(row)):h("p.t-cap",{style:{padding:"10px 2px"}},`No ${noun} in this scope.`),
    h(".xpager",h("span.t-cap.num.grow",list.length?`Page ${(W.dpage||0)+1} · ${rows.length} of ${list.length}`:""),list.length>PG?h("span.t-cap","Bounded collection"):null,W.dpage?h("button.btn.sm",{onclick:()=>{W.dpage=0;rerender()}},"Back to first page"):null,a+PG<list.length?h("button.btn.sm",{onclick:()=>{W.dpage=(W.dpage||0)+1;rerender()}},"Next page"):null)]; };
  const relsOfP=id=>sc.q.filter(r=>r.a===id||r.b===id); const evCount=r=>r.evidence.length;
  const span=r=>{ const d=r.evidence.map(evDateOf).filter(Boolean).sort(); return d.length?[fmtDate(d[0]),fmtDate(d[d.length-1])]:["Not recorded","Not recorded"]; };
  const typeLine=r=>[...new Set(r.evidence.map(x=>x.type))].map(t=>`${TYPE_LABEL[t]} ${r.evidence.filter(x=>x.type===t).length}`).join(" · ");
  const relRow=r=>h("button.xrow2",{onclick:()=>drillPush({t:"rel",key:r.key})},h(".faces-row",face(byId[r.a],24),face(byId[r.b],24)),h(".grow",h(".truncate.b",`${byId[r.a].name} · ${byId[r.b].name}`),h(".t-cap.truncate",typeLine(r))),h("span.xcount.num",evCount(r)),icon("chevR",12));
  const personRow=id=>{ const p=byId[id]; const n=SF.events.filter(e=>!e.deleted&&e.members.some(m=>canon(m.p)===id)).length; return h("button.xrow2",{onclick:()=>drillPush({t:"person",id})},face(p,28),h(".grow",h(".truncate.b",p.name),h(".t-cap.truncate",`${n} events · ${relsOfP(id).length} relations · ${relsOfP(id).reduce((s,r)=>s+evCount(r),0)} evidence`)),p.state==="archived"?h("span.tag","Archived"):null,icon("chevR",12)); };
  const eventRow=e=>h("button.xrow2",{onclick:()=>drillPush({t:"event",id:e.id})},h("img.ev-thumb",{src:IMG+e.img,alt:""}),h(".grow",h(".truncate.b",e.title),h(".t-cap.truncate",`${fmtDate(e.date)} · ${e.place||"Location not recorded"}`),h(".t-cap",`${new Set(e.members.map(m=>canon(m.p))).size} participants · ${(e.media||[]).length+1} media`)),icon("chevR",12));
  const evidRow=(r,i)=>{ const x=r.evidence[i]; return h("button.xrow2",{onclick:()=>drillPush({t:"evidence",key:r.key,i})},h("span.muted",icon(x.type==="co"?"calendar":x.type==="mention"?"note":"link",15)),h(".grow",h(".truncate.b",`${TYPE_LABEL[x.type]} · ${evDateOf(x)?fmtDate(evDateOf(x)):"Date not recorded"}`),h(".t-cap.truncate",`${evidenceId(r,i)} · ${byId[r.a].name} · ${byId[r.b].name}`)),icon("chevR",12)); };
  const scopeLine=`${sc.label} · ${sc.types.map(t=>TYPE_LABEL[t]).join(", ")} · minimum evidence strength ${sc.min}`;
  let kind=DNAME[cur.t], title="", head=null, body=[], foot=[];
  if(cur.t==="cluster"){ const ids=cur.ids; const rs=sc.q.filter(r=>ids.includes(r.a)&&ids.includes(r.b)); const evs=[...new Set(rs.flatMap(r=>r.evidence.filter(x=>x.ev).map(x=>x.ev)))].sort((a,b)=>b.date.localeCompare(a.date)); const allEv=rs.flatMap(r=>r.evidence.map((x,i)=>[r,i]));
    const dates=evs.map(e=>e.date).sort(); const top=[...rs].sort((a,b)=>evCount(b)-evCount(a)).slice(0,3);
    title="Evidence-connected cluster"; head=h(".xmetrics.three",h("div",h("b.num",ids.filter(id=>byId[id].state==="active").length),h("span","Active members")),h("div",h("b.num",rs.length),h("span","Relationships")),h("div",h("b.num",allEv.length),h("span","Evidence")));
    const [t,tb]=tabs([["members","Members",ids.length],["rels","Relationships",rs.length],["evidence","Evidence",allEv.length],["events","Event contributions",evs.length]]);
    body=[explain("Why this cluster exists","Factual explanation",[["Ranking context",`Ranked by members, then qualifying evidence, within ${sc.label.toLowerCase()}.`],["Grouping method","People joined, directly or through others, by qualifying relationships."],["Occurrence",dates.length?`${fmtDate(dates[0])} to ${fmtDate(dates[dates.length-1])}`:"No dated evidence"],["Effective scope",scopeLine],["Factual factors",[`${ids.length} members`,`${rs.length} qualifying relationships`,`${allEv.length} evidence records`,`${evs.length} contributing Events`]],["Strongest qualifying relationships",top.map(r=>`${byId[r.a].name} · ${byId[r.b].name} (${evCount(r)})`)],["Method","Connected components over qualifying direct relationships."],["Threshold",`A relationship qualifies with at least ${sc.min} selected evidence record${sc.min>1?"s":""}.`],["Limitations",["Shared membership does not imply a direct relationship between every pair.","Clusters describe scoped evidence connectivity, not organizations or affiliations."]]],false),
      tb, t==="members"?paged(ids,personRow,"members"):t==="rels"?paged(rs,relRow,"relationships"):t==="evidence"?paged(allEv,([r,i])=>evidRow(r,i),"evidence"):paged(evs,eventRow,"Event contributions")]; }
  else if(cur.t==="person"){ const p=byId[cur.id]; const rs=relsOfP(p.id); const evs=SF.events.filter(e=>!e.deleted&&e.members.some(m=>canon(m.p)===p.id)).sort((a,b)=>b.date.localeCompare(a.date)); const cl=components(sc.q).filter(g=>g.includes(p.id)); const act=evs.length===0?"None":evs.length<=2?"Low":evs.length<=9?"Medium":"High";
    title=p.name; head=[h(".xi-sub",face(p,40,true),h("div",h(".row.wrap",{style:{gap:"4px"}},h("span.tag",p.state==="archived"?"Archived":"Active"),h("span.tag",p.photo?"Enrolled":"No face")),h(".t-cap",[p.role,p.country].filter(Boolean).join(" · ")||"No profile facets"))),h(".xmetrics.three",h("div",h("b.num",evs.length),h("span","Finalized events")),h("div",h("b.num",rs.reduce((s,r)=>s+evCount(r),0)),h("span","Evidence")),h("div",h("b",act),h("span","Activity")))];
    const [t,tb]=tabs([["rels","Relationships",rs.length],["events","Finalized events",evs.length],["clusters","Clusters",cl.length]]);
    body=[explain("Scoped person summary","Identity and allowed actions",[["Canonical identity",p.id.toUpperCase()],["Lifecycle",p.state==="archived"?"Archived":"Active"],["Biometric state",p.photo?"Enrolled":"No face"],["Effective scope",scopeLine],["Allowed actions",p.state==="active"?"Open profile, focus in Explore":"View only. Archived people cannot be opened from World."],["Limitations",["Event activity and relationships are measured separately."]]],false),
      tb, t==="rels"?paged(rs,relRow,"relationships"):t==="events"?paged(evs,eventRow,"finalized events"):[h("p.t-cap",{style:{margin:"8px 0"}},"Groups this person belongs to, based on current evidence. Clusters describe scoped evidence connectivity, not organizations or affiliations."),paged(cl,g=>h("button.xrow2",{onclick:()=>drillPush({t:"cluster",ids:g})},h(".faces-row",g.slice(0,3).map(id=>face(byId[id],22))),h(".grow.b",`Cluster · ${g.length} Persons`),icon("chevR",12)),"cluster memberships")]];
    foot=[p.state==="active"?h("button.btn.sm",{onclick:()=>{W.drill=null;W.mode="explore";W.item=null;W.sel={type:"person",id:p.id};rerender()}},"Show in Explore"):null,h("button.btn.sm",{disabled:p.state!=="active",onclick:()=>SF.openPerson(p.id)},"Open profile")]; }
  else if(cur.t==="event"){ const e=SF.evById?SF.evById[cur.id]:SF.events.find(x=>x.id===cur.id); const parts=[...new Set(e.members.filter(m=>!m.removed).map(m=>canon(m.p)))]; const ev=sc.rels.flatMap(r=>r.evidence.map((x,i)=>[r,i,x])).filter(([r,i,x])=>x.ev&&x.ev.id===e.id); const media=[e.img,...(e.media||[])]; const hist=e.history||[];
    title=e.title; head=h(".t-cap",`Finalized observation · ${fmtDate(e.date)} · ${e.time||"Time unknown"} · ${e.place||"Location not recorded"}`);
    const [t,tb]=tabs([["parts","Participants",parts.length],["raw","Raw provenance",e.members.length],["evidence","Evidence",ev.length],["media","Media",media.length]]);
    body=[explain("Event fact","Finalized observation and explanation",[["Event ID",e.id.toUpperCase()],["Observed",`${fmtDate(e.date)} · ${e.time||"Time unknown"}`],["Location",e.place||"Not recorded"],["Source","Operator review"],["Context",e.context||"No context supplied"],["Effective scope",scopeLine],["Limitations",["Selected Event Note mentions are not relationship evidence.",hist.length?"Participants reflect later corrections; the raw record is kept under Raw provenance.":"No correction has been recorded for this Event."]]],false),
      tb, t==="parts"?paged(parts,personRow,"participants")
        :t==="raw"?[h("p.t-cap",{style:{margin:"8px 0"}},"Raw → effective. The saved mapping, including corrections and merges."),paged(e.members,m=>{const c=canon(m.p);return h(".xrow2.static",face(byId[c],26),h(".grow",h(".truncate.b",m.p===c?byId[c].name:`${byId[m.p]?byId[m.p].name:m.p} → ${byId[c].name}`),h(".t-cap",m.removed?"Removed by correction":m.p===c?"No endpoint divergence":"Interpretation changed · merged identity")))},"raw participants"),hist.length?[h("h4","Correction operations"),hist.map(x=>h(".xnote",h("b",`${fmtDate(x.date)} · ${x.by}`),h("div",x.text),x.reason?h(".t-cap","Reason: "+x.reason):null))]:h("p.t-cap","Correction operations: none supplied.")]
        :t==="evidence"?paged(ev,([r,i])=>evidRow(r,i),"evidence")
        :paged(media,(src,i)=>h("button.xrow2",{onclick:()=>drillPush({t:"media",src,ev:e.id,n:i+1})},h("img.ev-thumb",{src:IMG+src,alt:""}),h(".grow",h(".b",`Media ${i+1}`),h(".t-cap",`Occurred ${fmtDate(e.date)}`)),h("span.t-cap","Inspect"),icon("chevR",12)),"media")];
    foot=[h("button.btn.sm",{onclick:()=>nav("event",{id:e.id})},"Open Event")]; }
  else if(cur.t==="rel"){ const r=sc.rels.find(x=>x.key===cur.key); if(!r){ W.drill=null; return null; } const [f,l]=span(r); const q=evCount(r)>=sc.min; title=`${byId[r.a].name} · ${byId[r.b].name}`;
    head=[h(".xi-sub",h(".faces-row",face(byId[r.a],36),face(byId[r.b],36)),h("div",h(".b",`Direct relationship · ${evCount(r)} selected evidence record${evCount(r)>1?"s":""}`),h("span.tag"+(q?".ok":""),q?"Qualifies":"Below threshold")))];
    body=[explain("Why this relationship is listed","Factual explanation",[["Types",[...new Set(r.evidence.map(x=>TYPE_LABEL[x.type]))].join(", ")],["Directionality",r.evidence.some(x=>x.type==="mention")?"Undirected; Note references keep their written direction":"Undirected"],["Evidence count",String(evCount(r))],["Evidence types",typeLine(r)],["Strength basis","Count of active evidence records of the selected types."],["First occurrence",f],["Last occurrence",l],["Threshold",`Minimum evidence strength ${sc.min}`],["Effective scope",scopeLine],["Limitations",["Each record stands on its own; removing one does not remove the others.","Being seen together does not state what the relationship is."]]]),
      h("h4","Supporting evidence"),paged(r.evidence.map((x,i)=>i),i=>evidRow(r,i),"evidence")];
    foot=[h("button.btn.sm",{onclick:()=>{W.drill=null;W.mode="explore";W.item=null;W.sel={type:"edge",key:r.key};rerender()}},"Show in Explore")]; }
  else if(cur.t==="evidence"){ const r=sc.rels.find(x=>x.key===cur.key)||relationships().find(x=>x.key===cur.key); const x=r.evidence[cur.i]; const id=evidenceId(r,cur.i); const d=evDateOf(x);
    const rawA=x.ev?(x.ev.members.find(m=>canon(m.p)===r.a)||{}).p:r.a, rawB=x.ev?(x.ev.members.find(m=>canon(m.p)===r.b)||{}).p:r.b; const div=(rawA&&rawA!==r.a)||(rawB&&rawB!==r.b); const nm=i=>byId[i]?byId[i].name:i;
    title=`${TYPE_LABEL[x.type]} · ${d?fmtDate(d):"Date not recorded"}`;
    const [t,tb]=tabs([["detail","Evidence detail"],["media","Supporting media",x.ev?1:0]]);
    const ms=W.dmedia;
    body=[tb, t==="detail"?[dfacts([["Evidence ID",id],["Type",TYPE_CODE[x.type]],["Direction",x.type==="mention"?`${nm(x.from)} → ${nm(x.from===r.a?r.b:r.a)}`:"Undirected"]]),
        h("h4","Authoritative endpoints"),h("p.t-cap","Historical raw identity remains distinct from current effective identity."),dfacts([["Raw endpoints",`${nm(rawA||r.a)} · ${nm(rawB||r.b)}`],["Current effective endpoints",`${nm(r.a)} · ${nm(r.b)}`],["Resolution",h("span.tag"+(div?"":".ok"),div?"Interpretation changed":"No endpoint divergence")]]),
        h("h4","Provenance and source"),dfacts([["Origin record",x.ev?`Event ${x.ev.id.toUpperCase()} · ${x.ev.title}`:x.type==="mention"?`${x.scope==="sighting"?"Sighting Note":"Person Note"} about ${nm(x.from)}`:"Manual association"],["Created operation",x.ev?"Review completed":x.type==="mention"?"Note saved":"Association recorded"],["Provenance source",x.m?`${x.m.by} · ${fmtDate(x.m.date)}`:x.ev?"Operator review":"Not supplied"],x.m&&x.m.why?["Statement","“"+x.m.why+"”"]:null,x.text?["Note text","“"+x.text+"”"]:null]),
        explain("What this evidence supports","Factual explanation",[["Basis",x.type==="co"?"Both people are confirmed participants of the same finalized Event and the pair is included.":x.type==="mention"?"One person was selected by ID in a saved note about the other.":"An operator recorded a standing association between the two people."],["Method","One evidence record per origin record and pair."],["Occurrence",d?fmtDate(d):"Not recorded"],["Effective scope",scopeLine],["Factual factors",[`Counts as 1 toward evidence strength`,`Type ${TYPE_LABEL[x.type]}`]],["Limitations",[x.type==="co"?(x.ev.context==="Public / group"?"Recorded in a public or group setting; shared presence can be chance.":"Shared presence does not state what the relationship is."):"Written by an operator; not observed in media."]]])]
      : !x.ev?h("p.t-cap",{style:{padding:"10px 2px"}},"No supporting media for this evidence type.")
      : ms==="fail"?h(".xnote.warn",h("b","Supporting media request failed"),h("div","No successful media page was returned. This is not an empty result."),h("button.btn.sm",{style:{marginTop:"6px"},onclick:()=>{W.dmedia="ok";rerender()}},"Retry supporting media"))
      : ms==="ok"?paged([x.ev.img,...(x.ev.media||[])],(src,i)=>h("button.xrow2",{onclick:()=>drillPush({t:"media",src,ev:x.ev.id,evid:id,n:i+1})},h("img.ev-thumb",{src:IMG+src,alt:""}),h(".grow",h(".b",`Media ${i+1}`),h(".t-cap",`Occurred ${fmtDate(x.ev.date)}`)),icon("chevR",12)),"supporting media")
      : h(".xnote",h("b","Supporting media not requested"),h("div","Open this collection to request the media references."),h("button.btn.sm.primary",{style:{marginTop:"6px"},onclick:()=>{W.dmedia=S.fault==="media"?"fail":"ok";rerender()}},"Request supporting media"))];
    foot=[x.ev?h("button.btn.sm",{onclick:()=>drillPush({t:"event",id:x.ev.id})},"Open Event record"):null]; }
  else if(cur.t==="media"){ const e=SF.events.find(x=>x.id===cur.ev); title=`Media ${cur.n}`; head=h("span.tag","Inspection only");
    body=[h("img.xmedia",{src:IMG+cur.src,alt:`Media ${cur.n} of ${e.title}`,onclick:()=>SF.viewer&&SF.viewer(IMG+cur.src,e.title)}),dfacts([["Media ID",`M-${String(hashN(cur.src)).padStart(6,"0")}`],["Occurred",fmtDate(e.date)],["Source","Operator review"],["Supporting event",`${e.id.toUpperCase()} · ${e.title}`],["Supporting evidence",cur.evid||"—"],["Origin",cur.evid?`Opened as supporting media for Evidence ${cur.evid}`:`Opened from Event ${e.id.toUpperCase()}`]]),h("p.t-cap",{style:{marginTop:"10px"}},"This preview uses the existing authorized media path. It does not run recognition or create World identity, evidence, participant, or relationship state.")]; }
  else if(cur.t==="pattern"){ const evs=SF.events.filter(e=>!e.deleted&&(cur.k==="place"?!e.place:!e.time)); title=cur.k==="place"?"Events without a location":"Events without a time";
    body=[explain("Why this pattern is listed","Derived calculation",[["Basis","A count of finalized Events in the effective scope."],["Method",cur.k==="place"?"Events whose location was not recorded.":"Events whose time of day was recorded as unknown."],["Threshold","Listed when at least one Event matches."],["Sample",`${evs.length} of ${SF.events.filter(e=>!e.deleted).length} finalized Events`],["Effective scope",scopeLine],["Limitations",[cur.k==="place"?"These Events cannot be counted in location figures.":"The date is known. No time is assumed."]]]),h("h4","Supporting Events"),paged(evs,eventRow,"Events")]; }
  return h("aside.xdrawer",{role:"complementary","aria-label":"World supporting proof"},
    h(".xd-head",crumbs,h("button.btn.ghost.icon.sm",{"aria-label":"Refresh "+kind,title:"Refresh",onclick:()=>{toast(`${kind} view refreshed`,{color:"gray"});rerender()}},icon("undo",13)),h("button.btn.ghost.icon.sm",{"aria-label":"Close supporting proof",title:"Close",onclick:close},icon("x",13))),
    h(".xd-title",st.length>1?h("button.btn.ghost.icon.sm",{"aria-label":"Back to "+DNAME[st[st.length-2].t],title:"Back to "+DNAME[st[st.length-2].t],onclick:()=>{W.drill=st.slice(0,-1);W.dtab=null;W.dpage=0;rerender()}},icon("chevL",13)):null,h("div.grow",h("span.tag",kind),h("h3",title))),
    h(".xd-body",head,body),foot.filter(Boolean).length?h(".xi-actions.rowed",foot):null); }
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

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
  const pick=x=>{W.osel=x;rerender()}; const isSel=(ty,id)=>W.osel&&W.osel.type===ty&&W.osel.id===id;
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
  /* inspector */
  let insp; const o=W.osel;
  if(o&&o.type==="person"&&byId[o.id]){ const p=byId[o.id]; insp=h(".insp",h(".row",face(p,44),h(".grow",h("div.t-head",p.name),h(".t-cap",`${p.role||"Unknown"} · ${p.country||"—"}`))),
      h(".rows.facts",[["People",p.state==="archived"?"Archived":"Active"],["Photo",p.photo?"Has a recognition photo":"No photo"],["Events in scope",nEv[o.id]||0],["Relationships",relCount[o.id]||0],["Evidence items",evCount[o.id]||0],["Last seen in scope",lastSeen(o.id)?fmtDate(lastSeen(o.id)):"—"]].map(([a,b])=>h(".r",h("span.grow.muted",a),h("span",String(b))))),
      h("p.t-cap",{style:{margin:"10px 0"}},"Ranked from the Events and evidence inside this scope only."),
      h(".row",{style:{gap:"8px"}},h("button.btn.sm.primary.grow",{onclick:()=>{W.sel={type:"person",id:p.id};W.mode="explore";rerender()}},"Open in Explore"),h("button.btn.sm.grow",{onclick:()=>SF.openPerson(p.id)},"Open profile"))); }
  else if(o&&o.type==="group"&&groups[o.id]){ const g=groups[o.id], rs=all.filter(r=>g.includes(r.a)); insp=h(".insp",h("div.t-head",`Cluster ${o.id+1}`),h("p.t-cap",`${g.length} people connected by ${rs.length} relationship${rs.length>1?"s":""}. This is a summary of evidence, not an affiliation.`),
      h(".rows",g.map(id=>personRow(id))),h("h4","RELATIONSHIPS"),h(".rows",rs.map(relRow)),h(".row",{style:{marginTop:"12px"}},h("button.btn.sm.primary.grow",{onclick:()=>{const hub=g.map(id=>[id,rs.filter(r=>r.a===id||r.b===id).length]).sort((a,b)=>b[1]-a[1])[0][0];W.sel={type:"person",id:hub};W.mode="explore";rerender()}},icon("graph",13),"Open in Explore"))); }
  else if(o&&o.type==="rel"&&all.find(r=>r.key===o.id)) insp=inspEdge(all.find(r=>r.key===o.id));
  else if(o&&o.type==="pattern"&&patterns.find(x=>x.k===o.id)){ const x=patterns.find(y=>y.k===o.id); const evs=inScope.filter(e=>x.k==="place"?!e.place:!e.time); insp=h(".insp",h("div.t-head",x.title),h("p.t-cap",x.detail),h("h4","EVENTS"),h(".rows",evs.slice(0,12).map(e=>h(".conn",{onclick:()=>nav("event",{id:e.id})},h(".grow",h("div",{style:{fontSize:"13px",fontWeight:600}},e.title),h(".t-cap",fmtDate(e.date))),icon("chevR",12)))),evs.length>12?h("p.t-cap",`and ${evs.length-12} more`):null); }
  else insp=h(".insp",h("div.t-head","Details"),h("p.t-cap",{style:{marginTop:"4px"}},"Select a person, cluster, relationship or pattern to see why it is listed."));
  /* scope */
  const dirty=JSON.stringify(sc)!==JSON.stringify(sd), isStd=JSON.stringify(sc)===JSON.stringify(SCOPE0())&&!dirty;
  const uniq=a=>[...new Set(a.filter(Boolean))].sort();
  const sel=(label,key,opts,extra)=>h(".sf",h("label",label),h("select.select",{"aria-label":label,...(extra||{}),onchange:e=>{sd[key]=e.target.value; if(key==="time"&&e.target.value){sd.from="";sd.to=""} rerender()}},opts.map(([v,l])=>h("option",{value:v,selected:String(sd[key])===String(v)},l))));
  const multi=(label,key,opts,all)=>{ const n=sd[key].length; return h(".sf",h("label",label),h("button.select",{type:"button","aria-label":label,"aria-haspopup":"listbox",style:{textAlign:"left",overflow:"hidden",textOverflow:"ellipsis",whiteSpace:"nowrap"},onclick:e=>{ const r=e.currentTarget.getBoundingClientRect(); document.querySelectorAll(".pop").forEach(x=>x.remove());
      const pop=h(".pop",{role:"listbox","aria-label":label,style:{left:Math.min(r.left,innerWidth-296)+"px",top:Math.min(r.bottom+4,innerHeight-320)+"px",maxHeight:"300px",overflow:"auto"}},opts.length?opts.map(([v,l])=>h("label.check",{style:{display:"flex",padding:"4px 2px",fontSize:"13px"}},h("input",{type:"checkbox",checked:sd[key].includes(v),onchange:ev=>{sd[key]=ev.target.checked?[...sd[key],v]:sd[key].filter(x=>x!==v)}}),l)):h("p.t-cap","No values in this scope."),h(".row",{style:{marginTop:"8px",justifyContent:"flex-end"}},h("button.btn.sm",{onclick:()=>{pop.remove();rerender()}},"Done")));
      document.body.append(pop); }},n?(n===1?(opts.find(o=>o[0]===sd[key][0])||[0,sd[key][0]])[1]:`${n} selected`):all)); };
  const advN=["life","identity","bio","country","rank","priority","etype","activity","pattern","rtype"].filter(k=>sd[k].length).length+(sd.min?1:0);
  const adv=h(".scope",{role:"group","aria-label":"More filters",style:{marginTop:"-6px"}},
    multi("People","life",[["ACTIVE","Active"],["ARCHIVED","Archived"]],"Any"),
    multi("Identity","identity",[["IDENTIFIED","Identified"],["UNKNOWN","Unknown"]],"Any"),
    multi("Recognition photo","bio",[["ENROLLED","Has a photo"],["NO_FACE","No photo"]],"Any"),
    multi("Country","country",uniq(people.map(p=>p.country)).map(x=>[x,x]),"Any"),
    multi("Rank","rank",uniq(people.map(p=>p.role)).map(x=>[x,x]),"Any"),
    multi("Tag","priority",[["regular","Regular"],["important","Important"],["watch","Watch"]],"Any"),
    multi("Evidence","etype",[["co","Seen together"],["mention","Mentioned in a note"],["manual","Linked by an operator"]],"Any"),
    multi("Activity","activity",[["NONE","No Events"],["LOW","1–2 Events"],["MEDIUM","3–9 Events"],["HIGH","10 or more Events"]],"Any"),
    multi("Pattern","pattern",[["DATA_QUALITY","Record quality"]],"Any"),
    h(".sf",h("label","Relationship type"),h("input.input",{"aria-label":"Relationship type",placeholder:"Any",value:sd.rtype.join(", "),onchange:e=>{sd.rtype=e.target.value.split(",").map(x=>x.trim()).filter(Boolean);rerender()}})),
    h(".sf",h("label","Minimum strength"),h("input.input",{type:"number",min:1,step:1,"aria-label":"Minimum strength",placeholder:"Any",value:sd.min,onchange:e=>{sd.min=e.target.value?String(Math.max(1,Math.floor(+e.target.value))):"";rerender()}})),
    h("p.t-cap",{style:{gridColumn:"1/-1"}},"These are requests. The summary line above the results states the scope that was actually applied."));
  const scope=h(".scope",{role:"group","aria-label":"World scope"},
    sel("Time","time",[["","All time"],["7","Last 7 days"],["30","Last 30 days"],["90","Last 90 days"]]),
    h(".sf",h("label","From"),h("input.input",{type:"date","aria-label":"From",value:sd.from,max:D.today,disabled:!!sd.time,onchange:e=>{sd.from=e.target.value;rerender()}})),
    h(".sf",h("label","To"),h("input.input",{type:"date","aria-label":"To",value:sd.to,max:D.today,disabled:!!sd.time,onchange:e=>{sd.to=e.target.value;rerender()}})),
    multi("Location","places",uniq(SF.events.map(e=>e.place)).map(x=>[x,x]),"All locations"),
    sel("Events without a location","missing",[["INCLUDE","Include"],["EXCLUDE","Exclude"],["ONLY","Only these"]]),
    sel("Order","order",[["SALIENCE","Most evidence in scope"],["RECENT_ACTIVITY","Recent activity"],["EVIDENCE_COUNT","Evidence count"],["DISPLAY_NAME","Name"]]),
    h(".sf.act",h("button.btn",{"aria-expanded":String(!!W.adv),onclick:()=>{W.adv=!W.adv;rerender()}},icon("filter",13),`More filters${advN?` · ${advN}`:""}`),
      h("button.btn"+(dirty?".primary":""),{disabled:!dirty,onclick:()=>{ W.scope=JSON.parse(JSON.stringify(sd)); W.page=0; W.osel=null; toast("Scope applied."); rerender(); }},"Apply scope"),h("button.btn",{disabled:isStd,onclick:()=>{W.scope=SCOPE0();W.sd=SCOPE0();W.page=0;W.osel=null;rerender()}},"Reset"),h("button.btn.ghost",{"aria-label":"Refresh World",title:"Read World again from the saved records",onclick:()=>{toast("World refreshed from the saved records.");rerender()}},icon("undo",13),"Refresh")));
  const scopeLine=[sc.time?`Last ${sc.time} days`:(sc.from||sc.to)?`${sc.from?fmtDate(sc.from):"Start"} to ${sc.to?fmtDate(sc.to):"today"}`:"All time",sc.places.length?sc.places.join(", "):"All locations",advN&&!dirty?`${advN} more filter${advN>1?"s":""}`:null].filter(Boolean).join(" · ");
  const totals=h(".stat",{style:{margin:"0 0 14px",flexWrap:"wrap",gap:"28px"}},[[ppl.length,"people"],[inScope.length,"Events"],[all.length,"relationships"],[groups.length,"clusters"],[places.length,noPlace?`locations · ${noPlace} Events without one`:"locations"]].map(([n,l])=>h("div",h("b.num",n),h("span",l))));
  el.append(h(".page",{style:{maxWidth:"var(--page-wide,1560px)"}},h(".page-head",h(".grow",h("h2.t-large","Connections"),h("p.muted",{style:{fontSize:"14px"}},scopeLine))),
    scope, W.adv?adv:null, dirty?h("p.t-cap",{style:{margin:"-4px 0 10px",color:"var(--warn)"}},"Scope changed but not applied. The results below still use the earlier scope."):null,
    totals,
    h(".tabs",{role:"tablist","aria-label":"World collection"},[["people","Overview",ppl.length],["groups","Clusters",groups.length],["rels","Relationships",all.length],["patterns","Patterns",patterns.length]].map(([k,l,c])=>h("button",{role:"tab","aria-selected":String(t===k),onclick:()=>{W.otab=k;W.page=0;rerender()}},l,h("span.c",c)))),
    h(".ovw",h("div",{style:{minWidth:0}},body,bar),h("aside.card.pad.ovw-insp",{"aria-label":"Details"},insp)),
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

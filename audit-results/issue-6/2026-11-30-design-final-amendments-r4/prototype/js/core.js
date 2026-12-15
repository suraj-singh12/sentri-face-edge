/* SentriFace Edge design prototype — core: data model, helpers, shell, overlays. Simulated; nothing is saved. */
(function(){
"use strict";
const D = window.SF_DATA, IMG = "assets/img/";
const SF = window.SF = {D, IMG, views:{}};

/* r3: null/false children are skipped everywhere, so an absent optional part can never print as "null". */
["append","prepend","replaceChildren"].forEach(m=>{const o=Element.prototype[m];Element.prototype[m]=function(...k){return o.apply(this,k.flat(Infinity).filter(x=>x!=null&&x!==false&&x!==true))}});
/* ---------- DOM helper ---------- */
function h(tag, attrs, ...kids){
  const parts = tag.split(/(?=[.#])/); const el = document.createElement(parts[0] && !/^[.#]/.test(parts[0]) ? parts[0] : "div");
  parts.forEach(t=>{ if(t.length<2) return; if(t[0]===".")el.classList.add(t.slice(1)); else if(t[0]==="#")el.id=t.slice(1); });
  if(attrs && (attrs.nodeType || typeof attrs!=="object" || Array.isArray(attrs))){kids.unshift(attrs);attrs=null}
  for(const k in attrs||{}){const v=attrs[k]; if(v==null||v===false)continue;
    if(k.startsWith("on"))el.addEventListener(k.slice(2),v); else if(k==="class")v.split(/\s+/).filter(Boolean).forEach(c=>el.classList.add(c));
    else if(k==="style"&&typeof v==="object")Object.assign(el.style,v); else if(k==="html")el.innerHTML=v;
    else if(k in el && k!=="list" && typeof v!=="string")el[k]=v; else el.setAttribute(k,v===true?"":v)}
  const add=c=>{if(c==null||c===false)return; if(Array.isArray(c))c.forEach(add); else el.append(c.nodeType?c:document.createTextNode(String(c)))};
  kids.forEach(add); return el;
}
function flatAppend(el){ const ap=Node.prototype.append||Element.prototype.append; const fix=fn=>function(...k){ k.flat(Infinity).forEach(c=>{ if(c!=null&&c!==false) fn.call(el, c.nodeType?c:document.createTextNode(String(c))); }); }; el.append=fix(Element.prototype.append); el.prepend=function(...k){ k.flat(Infinity).reverse().forEach(c=>{ if(c!=null&&c!==false) Element.prototype.prepend.call(el,c.nodeType?c:document.createTextNode(String(c))); }); }; return el; }
const P = { // 16px stroke icons
 check:"M3 8.5l3.2 3.2L13 4.8", x:"M4 4l8 8M12 4l-8 8", plus:"M8 3v10M3 8h10", minus:"M3 8h10", search:"M7 12A5 5 0 107 2a5 5 0 000 10zM11 11l3 3",
 chevR:"M6 3l5 5-5 5", chevL:"M10 3L5 8l5 5", chevD:"M3 6l5 5 5-5", more:"M3.5 8h.01M8 8h.01M12.5 8h.01", star:"M8 2l1.8 3.8 4.2.5-3.1 2.9.8 4.1L8 11.3l-3.7 2 .8-4.1L2 6.3l4.2-.5z",
 camera:"M2 5h2.5l1-1.5h5l1 1.5H14v8H2zM8 11.2a2.2 2.2 0 100-4.4 2.2 2.2 0 000 4.4z", stack:"M2 5.5l6-3 6 3-6 3zM2 8.5l6 3 6-3M2 11.5l6 3 6-3",
 people:"M6 7.5a2.5 2.5 0 100-5 2.5 2.5 0 000 5zM1.5 13.5c.3-2.4 2.1-4 4.5-4s4.2 1.6 4.5 4M11 7a2 2 0 100-4M12 9.6c1.4.4 2.3 1.7 2.5 3.4", person:"M8 7.5a2.5 2.5 0 100-5 2.5 2.5 0 000 5zM3 13.5c.3-2.6 2.3-4.2 5-4.2s4.7 1.6 5 4.2",
 calendar:"M2.5 4h11v9.5h-11zM2.5 7h11M5.5 2.5v3M10.5 2.5v3", graph:"M4 5.5a1.5 1.5 0 100-3 1.5 1.5 0 000 3zM12 6.5a1.5 1.5 0 100-3 1.5 1.5 0 000 3zM7 13.5a1.5 1.5 0 100-3 1.5 1.5 0 000 3zM5.4 4.3l5.2.5M4.6 5.4l1.9 5.2M11.2 6.3l-3.4 4.5",
 gear:"M8 10.2a2.2 2.2 0 100-4.4 2.2 2.2 0 000 4.4zM8 1.8v1.6M8 12.6v1.6M2.6 4.9l1.4.8M12 10.3l1.4.8M2.6 11.1l1.4-.8M12 5.7l1.4-.8", moon:"M13 9.5A5.5 5.5 0 016.5 3 5.5 5.5 0 1013 9.5z", sun:"M8 11a3 3 0 100-6 3 3 0 000 6zM8 1.5v1.5M8 13v1.5M1.5 8H3M13 8h1.5M3.4 3.4l1 1M11.6 11.6l1 1M3.4 12.6l1-1M11.6 4.4l1-1",
 bell:"M4 11V7a4 4 0 018 0v4l1 1.5H3zM6.5 14h3", shield:"M8 1.8l5 1.8v4c0 3-2 5.3-5 6.6-3-1.3-5-3.6-5-6.6v-4z", info:"M8 14A6 6 0 108 2a6 6 0 000 12zM8 7.2v3.6M8 5.2h.01", warn:"M8 2.2l6.2 11H1.8zM8 6.5v3.2M8 11.6h.01",
 edit:"M10.8 2.7l2.5 2.5-7.6 7.6-3.2.7.7-3.2z", trash:"M3 4.5h10M6 4.5V3h4v1.5M4.2 4.5l.6 9h6.4l.6-9", archive:"M2 3h12v3H2zM3 6v7.5h10V6M6.5 9h3", merge:"M4 2.5v3c0 2 4 2.5 4 5V14M12 2.5v3c0 2-4 2.5-4 5", link:"M6.8 9.2a2.8 2.8 0 004 0l2-2a2.8 2.8 0 00-4-4l-.7.7M9.2 6.8a2.8 2.8 0 00-4 0l-2 2a2.8 2.8 0 004 4l.7-.7",
 photo:"M2 3h12v10H2zM2 10.5l3.2-3 2.6 2.4 2.2-1.8 4 3.4M10.5 6.2h.01", upload:"M8 10.5V2.8M5 5.5l3-3 3 3M2.8 10.5v2.7h10.4v-2.7", folder:"M2 4h4.2l1.3 1.5H14V12.5H2z", grid:"M2.5 2.5h4.5v4.5H2.5zM9 2.5h4.5v4.5H9zM2.5 9h4.5v4.5H2.5zM9 9h4.5v4.5H9z", list:"M5.5 4h8M5.5 8h8M5.5 12h8M2.5 4h.01M2.5 8h.01M2.5 12h.01",
 filter:"M2 3.5h12L9.5 8.8V13l-3-1.2v-3z", clock:"M8 14A6 6 0 108 2a6 6 0 000 12zM8 4.8V8l2.2 1.6", pin:"M8 14.2s4.5-3.9 4.5-7.4a4.5 4.5 0 10-9 0c0 3.500 4.5 7.400 4.5 7.400zM8 8.3a1.6 1.6 0 100-3.200 1.600 1.600 0 000 3.200z", key:"M9.800 8.700a3.300 3.300 0 10-2.500-2.500L2 11.500V14h2.500v-1.500H6V11h1.300zM10.800 5.200h.010", lock:"M4 7h8v6.500H4zM5.500 7V5a2.500 2.500 0 015 0v2",
 backup:"M3 4.500c0-1.100 2.200-2 5-2s5 .9 5 2-2.200 2-5 2-5-.9-5-2zM3 4.500v3.500c0 1.100 2.200 2 5 2s5-.9 5-2V4.500M3 8v3.500c0 1.100 2.200 2 5 2s5-.9 5-2V8", doc:"M4 2h5.500L12 4.500V14H4zM9.500 2v2.500H12M6 8h4M6 10.500h4", fit:"M2.500 6V2.500H6M10 2.500h3.500V6M13.500 10v3.500H10M6 13.500H2.500V10", eye:"M1.500 8S4 3.500 8 3.500 14.500 8 14.500 8 12 12.500 8 12.500 1.500 8 1.500 8zM8 10a2 2 0 100-4 2 2 0 000 4z",
 sidebar:"M2.5 3.5h11v9h-11zM6 3.5v9", back:"M9.500 3L4.500 8l5 5", fwd:"M6.500 3l5 5-5 5", undo:"M5 5.500H9.500a3.500 3.500 0 010 7H6M5 5.500L7.500 3M5 5.500L7.500 8", arrowR:"M3 8h10M9 4l4 4-4 4", skip:"M3.500 3.500l6 4.500-6 4.500zM12 3.500v9", flask:"M6 2h4M6.500 2v4L3 13.500h10L9.500 6V2", window:"M2 3h12v10H2zM2 6h12", help:"M8 14A6 6 0 108 2a6 6 0 000 12zM6.300 6.300a1.800 1.800 0 113 1.300c-.700.500-1.300.900-1.300 1.800M8 11.400h.010", sidebar:"M2 3h12v10H2zM6 3v10",
 note:"M3 2.500h10v8l-3 3H3zM10 13.500v-3h3M5.500 6h5M5.500 8.500h3", id:"M2 3.500h12v9H2zM5.500 9.200a1.400 1.400 0 100-2.800 1.400 1.400 0 000 2.800zM3.800 11c.300-.900.900-1.300 1.700-1.300s1.400.400 1.700 1.300M9.500 6.500h3M9.500 9h2", refresh:"M13 8a5 5 0 11-1.500-3.500M13 2.500V5h-2.500", download:"M8 2.800v7.700M5 7.500l3 3 3-3M2.800 10.500v2.700h10.400v-2.700", globe:"M8 14A6 6 0 108 2a6 6 0 000 12zM2 8h12M8 2c1.800 1.700 2.600 3.700 2.600 6S9.800 12.300 8 14M8 2C6.200 3.700 5.400 5.700 5.400 8s.8 4.300 2.600 6",
 activity:"M1.500 8h3l2-5 3 10 2-5h3", zoomIn:"M7 12A5 5 0 107 2a5 5 0 000 10zM11 11l3 3M5 7h4M7 5v4", zoomOut:"M7 12A5 5 0 107 2a5 5 0 000 10zM11 11l3 3M5 7h4", faceid:"M2.500 5.500v-3h3M10.500 2.500h3v3M13.500 10.500v3h-3M5.500 13.500h-3v-3M6 6.500v1M10 6.500v1M8 6.500V9h-.800M6 10.500c1.200.900 2.800.900 4 0"
};
function icon(name, size){const s=size||16; const el=document.createElementNS("http://www.w3.org/2000/svg","svg"); el.setAttribute("width",s);el.setAttribute("height",s);el.setAttribute("viewBox","0 0 16 16");el.setAttribute("fill","none");el.setAttribute("stroke","currentColor");el.setAttribute("stroke-width","1.4");el.setAttribute("stroke-linecap","round");el.setAttribute("stroke-linejoin","round");el.setAttribute("aria-hidden","true");
  const p=document.createElementNS("http://www.w3.org/2000/svg","path");p.setAttribute("d",P[name]||P.info); if(name==="star-f"){p.setAttribute("d",P.star);p.setAttribute("fill","currentColor")} el.append(p);return el}
function svg(tag, attrs, ...kids){const el=document.createElementNS("http://www.w3.org/2000/svg",tag);for(const k in attrs||{}){const v=attrs[k];if(v==null||v===false)continue;if(k.startsWith("on"))el.addEventListener(k.slice(2),v);else el.setAttribute(k,v)}kids.flat().forEach(c=>c!=null&&el.append(c.nodeType?c:document.createTextNode(c)));return el}

/* ---------- model ---------- */
const people = D.people, events = D.events;
const byId = Object.fromEntries(people.map(p=>[p.id,p])), evById = Object.fromEntries(events.map(e=>[e.id,e]));
const canon = id => { let p = byId[id]; while(p && p.mergedInto) p = byId[p.mergedInto]; return p ? p.id : id; };
const MONTHS=["Jan","Feb","Mar","Apr","May","Jun","Jul","Aug","Sep","Oct","Nov","Dec"];
const fmtDate = (iso, long) => { if(!iso) return "Date unknown"; const [y,m,d]=iso.split("-").map(Number); return `${d} ${long?["January","February","March","April","May","June","July","August","September","October","November","December"][m-1]:MONTHS[m-1]} ${y}`; };
const dayDiff = (a,b) => Math.round((new Date(b)-new Date(a))/864e5);
const ago = iso => { if(!iso) return "Never seen"; const n=dayDiff(iso,D.today); return n<=0?"Today":n===1?"Yesterday":n<14?`${n} days ago`:n<60?`${Math.round(n/7)} weeks ago`:fmtDate(iso); };
const pairKey = (a,b) => a<b?a+"|"+b:b+"|"+a;
const isExcluded = (e,a,b) => (e.excluded||[]).some(x=>pairKey(x[0],x[1])===pairKey(a,b));
function eventsOf(pid){ return events.filter(e=>!e.deleted && e.members.some(m=>canon(m.p)===pid)); }
function photosOf(pid){ const out=[]; const p=byId[pid];
  eventsOf(pid).forEach(e=>e.members.forEach(m=>{ if(canon(m.p)===pid && !m.removed) out.push({src:m.photo, ev:e, kind:"event"}); }));
  (p.refs||[]).forEach(r=>out.push({src:r, kind:"ref"})); return out; }
function lastSeen(pid){ const ev=eventsOf(pid); return ev.length?ev[0].date:null; }
function relationships(){ // one global graph, projected from evidence
  const R = {}; const get=(a,b)=>{a=canon(a);b=canon(b); if(a===b) return null; const k=pairKey(a,b); return R[k]||(R[k]={key:k,a:a<b?a:b,b:a<b?b:a,evidence:[]})};
  events.forEach(e=>{ if(e.deleted) return; const ids=[...new Set(e.members.map(m=>canon(m.p)))]; for(let i=0;i<ids.length;i++)for(let j=i+1;j<ids.length;j++){ if(isExcluded(e,ids[i],ids[j]))continue; const r=get(ids[i],ids[j]); r&&r.evidence.push({type:"co",ev:e}); }});
  const nm=p=>p.note?(p.note.mentions||(p.note.mention?[p.note.mention]:[])):[];
  people.forEach(p=>nm(p).forEach(t=>{ const r=get(p.id,t); r&&r.evidence.push({type:"mention",scope:"person",from:canon(p.id),text:p.note.text}); }));
  events.forEach(e=>{ if(e.deleted) return; e.members.forEach(m=>(m.mentions||[]).forEach(t=>{ if(m.removed) return; const r=get(m.p,t); r&&r.evidence.push({type:"mention",scope:"sighting",from:canon(m.p),text:m.note,ev:e}); })); });
  D.manual.forEach(m=>{ if(m.retired) return; const r=get(m.a,m.b); r&&r.evidence.push({type:"manual",m}); });
  return Object.values(R);
}
const EV_LABEL = {co:"Seen together", mention:"Mentioned in a note", manual:"Linked by an operator"};
function relsOf(pid){ return relationships().filter(r=>r.a===pid||r.b===pid).map(r=>({...r, other:r.a===pid?r.b:r.a})).sort((x,y)=>y.evidence.length-x.evidence.length); }
const stateLabel = p => ({archived:"Archived", bin:"In the Bin", merged:"Merged"})[p.state] || "";
const tagLabel = {important:"Important", watch:"Suspicious", regular:""};
Object.assign(SF,{flatAppend,people,events,byId,evById,canon,fmtDate,ago,dayDiff,pairKey,isExcluded,eventsOf,photosOf,lastSeen,relationships,relsOf,EV_LABEL,stateLabel,tagLabel,h,icon,svg});

/* ---------- roles ---------- */
const ROLES = {
  Viewer:{caps:["view","recognize"], blurb:"Can look people up and check a photo. Cannot change anything."},
  Operator:{caps:["view","recognize","add"], blurb:"Reviews photos and keeps People and Events up to date."},
  Custodian:{caps:["view","recognize","add","destroy","backups","backup_delete"], blurb:"Operator, plus archive, delete, restore from the Bin, and backups."},
  Technician:{caps:["view","recognize","backups","technical"], blurb:"Looks after backups and the technical health of this computer."},
  Administrator:{caps:["view","recognize","add","destroy","backups","backup_delete","technical","accounts","restore","integrity","license"], blurb:"Everything, including accounts, restore, recovery and the licence."}
};
const S = SF.S = { role:"Administrator", theme:"light", route:{view:"check"}, back:[], fwd:[], peopleColl:"all", scroll:{}, gate:null, toastsEl:null,
  draft:null, batches:null, prefs:{tile:168, peopleView:"grid", group:"none", sort:"recent"} };
const can = c => ROLES[S.role].caps.includes(c);
const me = () => D.accounts.find(a=>a.role===S.role);
Object.assign(SF,{ROLES,can,me});

/* ---------- shared components ---------- */
function face(p, size, sq){ size=size||24; if(p && p.photo) return h("img.face"+(sq?".sq":""),{src:IMG+p.photo,alt:"",width:size,height:sq?Math.round(size*1.25):size,loading:"lazy"});
  const ini=(p?p.name:"?").split(/\s+/).map(w=>w[0]).slice(0,2).join("").toUpperCase(); return h(".face-ph",{style:{width:size+"px",height:(sq?Math.round(size*1.25):size)+"px",fontSize:Math.max(9,size*.36)+"px",borderRadius:sq?"8px":"50%"},title:"No photo on file"},ini); }
function pchip(pid, opts){ opts=opts||{}; const p=byId[pid]; if(!p) return h("span.tag","Unknown");
  const inactive = p.state!=="active";
  return h("button.pchip"+(inactive?".inactive":""),{type:"button",title:p.name+(inactive?" — "+stateLabel(p):""),onclick:e=>{e.stopPropagation(); if(opts.onclick) return opts.onclick(p); openPerson(p.id);}},
    face(p, opts.size||22), h("span.nm",p.name), inactive?h("span.st",stateLabel(p)):null, opts.extra||null); }
function echip(e){ return h("button.echip",{type:"button",onclick:ev=>{ev.stopPropagation();nav("event",{id:e.id})}}, icon("calendar",13), e.title, h("span.faint","· "+fmtDate(e.date))); }
function tag(p){ return p.tag!=="regular" ? h("span.tag."+p.tag, tagLabel[p.tag]) : null; }
function openPerson(id){ const p=byId[id]; if(p.state==="merged"){ toast(`${p.name} was merged into ${byId[canon(id)].name}. Showing the surviving person.`); id=canon(id); } nav("person",{id}); }
function note(kind, text, ic){ return h(".note."+kind, icon(ic||(kind==="warn"?"warn":kind==="crit"?"warn":kind==="pos"?"check":"info")), h("div", text)); }
function field(label, control, hint, err){ const id="f"+Math.random().toString(36).slice(2,8); if(control.setAttribute && !control.id) control.id=id; return h(".field", h("label",{for:control.id},label), control, hint?h(".hint",hint):null, err?h(".err",{role:"alert"},err):null); }
function seg(options, value, onpick, label){ return h(".seg",{role:"group","aria-label":label||""}, options.map(o=>{const [v,l,ic]=Array.isArray(o)?o:[o,o]; return h("button",{type:"button","aria-pressed":String(v===value),title:l,onclick:()=>onpick(v)}, ic?icon(ic,14):null, ic&&o[3]?null:l)})); }
function empty(ic, title, text, action){ return h(".empty", h("div", h(".ico",{style:{margin:"0 auto 12px"}},icon(ic,22)), h("h3",title), h("p",text), action||null)); }
Object.assign(SF,{face,pchip,echip,tag,openPerson,note,field,seg,empty});
/* Shared note editor with explicit @Person mentions (R3).
   A mention exists only when a person is chosen from the list; typed "@Name" stays plain text.
   kind: "event" (mention only — no connection), "sighting" / "person" (creates a note connection). */
function mentionBox(o){ const st={text:o.text||"",ids:(o.ids||[]).slice()}; const ro=!!o.disabled;
  const ta=h("textarea.input",{placeholder:o.placeholder||"Type @ and three letters to mention someone.",disabled:ro},st.text);
  const sug=h(".msug",{role:"listbox","aria-label":"People to mention"}), chips=h(".mchips"), hint=h(".hint");
  const emit=()=>o.onchange&&o.onchange(st.text,st.ids.slice());
  const active=()=>{ const m=st.text.match(/(?:^|\s)@([^@,\n]*)$/); return m?m[1].trim():""; };
  const effect=p=> o.kind==="event" ? "Mentioned — not marked as present, no connection is created" : `Creates a note connection${o.ownerName?" between "+o.ownerName+" and "+p.name:""}`;
  function draw(){ const q=active().toLowerCase();
    const list=q.length>=3?people.filter(p=>p.state==="active"&&p.id!==o.ownerId&&!st.ids.includes(p.id)&&(p.name+" "+p.role+" "+p.country).toLowerCase().includes(q)).slice(0,6):[];
    sug.replaceChildren(...list.map(p=>h("button.cand",{type:"button",role:"option",onclick:()=>{ st.text=st.text.replace(/(^|\s)@([^@,\n]*)$/,(_,pre)=>`${pre}@${p.name}, `); ta.value=st.text; st.ids.push(p.id); emit(); draw(); ta.focus(); }}, face(p,28), h("div.grow",h("div",{style:{fontSize:"13px",fontWeight:600}},p.name),h("div.t-cap",p.role+" · "+p.country)), h("span.t-cap","Mention"))));
    if(q.length>=3&&!list.length) sug.append(h(".t-cap",{style:{padding:"6px 8px"}},`Nobody active is called “${active()}”.`, o.oncreate?h("a",{style:{marginLeft:"6px"},onclick:()=>o.oncreate(active(),pid=>{ st.text=st.text.replace(/(^|\s)@([^@,\n]*)$/,(_,pre)=>`${pre}@${byId[pid].name}, `); ta.value=st.text; st.ids.push(pid); emit(); draw(); })},`Create “${active()}” without a photo and mention them`):" Archived people and people in the Bin cannot be mentioned."));
    chips.replaceChildren(...st.ids.map(id=>{ const p=byId[id]; return h("span.mchip",{title:effect(p)}, face(p,18), h("span",p.name), p.state!=="active"?h("span.t-cap","· "+stateLabel(p)):null, ro?null:h("button",{type:"button","aria-label":"Remove mention of "+p.name,title:"Remove mention",onclick:()=>{ st.ids=st.ids.filter(x=>x!==id); emit(); draw(); }},icon("x",10))); }));
    const literal=(st.text.match(/@[^\s@,]+(?: [^\s@,]+)?/g)||[]).filter(t=>!st.ids.some(id=>t.slice(1).toLowerCase().startsWith(byId[id].name.toLowerCase().split(" ")[0]))&&t.length>1);
    const bits=[]; if(st.ids.length) bits.push(st.ids.length===1?effect(byId[st.ids[0]])+".":(o.kind==="event"?"Mentioned people are not marked as present, and no connection is created.":"Each mention creates a note connection."));
    if(literal.length&&!(q.length>=1)) bits.push(`“${literal[0]}” is plain text, not a mention. Choose a person from the list to mention them.`);
    if(!bits.length&&!ro) bits.push(q.length>0&&q.length<3?"Keep typing — three letters are needed.":"Type @ and three letters, then choose a person. Only a chosen person becomes a mention.");
    hint.textContent=bits.join(" "); }
  ta.addEventListener("input",()=>{ st.text=ta.value; emit(); draw(); });
  draw(); const el=h(".mbox",ta,sug,chips,hint); el.textarea=ta; return el; }
/* Read-only note text followed by its linked mentions. */
function mentionLine(ids){ ids=(ids||[]).filter(id=>byId[id]); return ids.length?h(".mchips.ro",h("span.t-cap","Mentions:"),ids.map(id=>{const p=byId[id]; return h("button.mchip.link",{type:"button",title:p.state==="active"?"Open "+p.name:p.name+" — "+stateLabel(p),onclick:()=>SF.openPerson(id)},face(p,18),h("span",p.name),p.state!=="active"?h("span.t-cap","· "+stateLabel(p)):null)})):null; }
const noteMentions=p=>p&&p.note?(p.note.mentions||(p.note.mention?[p.note.mention]:[])):[];
Object.assign(SF,{mentionBox,mentionLine,noteMentions});


/* ---------- overlays ---------- */
let overlayStack=[];
function trapFocus(el){ const f=()=>[...el.querySelectorAll('button:not([disabled]),input,select,textarea,[tabindex="0"]')].filter(x=>x.offsetParent!==null);
  el.addEventListener("keydown",e=>{ if(e.key!=="Tab")return; const l=f(); if(!l.length)return; const a=document.activeElement; if(e.shiftKey&&a===l[0]){e.preventDefault();l[l.length-1].focus()} else if(!e.shiftKey&&a===l[l.length-1]){e.preventDefault();l[0].focus()} }); }
function sheet(o){ // o:{title, sub, body, actions:[{label,kind,onclick,disabled,id}], wide, alert, left, onclose}
  const opener=document.activeElement; const close=()=>{ scrim.remove(); overlayStack=overlayStack.filter(x=>x!==api); o.onclose&&o.onclose(); opener&&opener.isConnected&&opener.focus(); };
  const foot=h(".sheet-f", o.left?h(".left",o.left):null);
  const api={close, el:null, setActions(acts){ foot.querySelectorAll(".btn").forEach(b=>b.remove()); (acts||[]).forEach(a=>{ foot.append(h("button.btn"+(a.kind?"."+a.kind:""),{type:"button",disabled:!!a.disabled,"data-id":a.id||"",onclick:()=>{ if(a.onclick){ if(a.onclick(api)===false) return; } if(!a.keep) close(); }}, a.label)); }); }};
  const box=h(".sheet"+(o.wide?".wide":"")+(o.alert?".alert":""),{role:o.alert?"alertdialog":"dialog","aria-modal":"true","aria-label":o.title},
    h(".sheet-h", o.icon?h("div",{style:{color:o.iconColor||"var(--text-2)",marginTop:"2px"}},icon(o.icon,20)):null, h("div",{style:{flex:1}}, h("h2",o.title), o.sub?h("p",o.sub):null), o.alert?null:h("button.btn.ghost.icon",{type:"button","aria-label":"Close",onclick:close},icon("x"))),
    h(".sheet-b", typeof o.body==="function"?o.body(api):o.body), foot);
  api.el=box; api.setActions(o.actions||[{label:"Done",kind:"primary"}]);
  const scrim=h(".scrim",{onmousedown:e=>{ if(e.target===scrim && !o.alert) close(); }}, box);
  document.body.append(scrim); trapFocus(box); overlayStack.push(api);
  const first=box.querySelector("[autofocus]")||box.querySelector(".sheet-b input,.sheet-b textarea,.sheet-b select")||(o.alert?foot.querySelector(".btn:not(.danger):not(.primary)"):foot.querySelector(".btn.primary"))||box.querySelector("button"); first&&first.focus();
  return api; }
function confirm(o){ // o:{title,text,confirm,kind,typed,detail,onconfirm,cancel}
  let inp; const body=h("div", h("p.muted",{style:{marginBottom:"10px"}},o.text), o.detail||null,
    o.typed?field(`Type ${o.typed} to confirm`, inp=h("input.input",{autocomplete:"off",spellcheck:false,oninput:()=>{ api.el.querySelector('[data-id="ok"]').disabled = inp.value.trim()!==o.typed; }})):null);
  const api=sheet({title:o.title, alert:true, icon:o.kind==="danger"?"warn":o.icon, iconColor:o.kind==="danger"?"var(--crit)":o.kind==="caution"?"var(--warn)":null, body,
    actions:[{label:o.cancel||"Cancel"},{label:o.confirm,kind:o.kind||"primary",id:"ok",disabled:!!o.typed,onclick:()=>{o.onconfirm&&o.onconfirm()}}]}); return api; }
let menuEl=null;
function closeMenu(){ if(menuEl){menuEl.remove();menuEl=null;document.removeEventListener("mousedown",outside,true)} }
function outside(e){ if(menuEl && !menuEl.contains(e.target)) closeMenu(); }
function menu(anchor, items){ closeMenu(); const r=anchor.getBoundingClientRect();
  menuEl=h(".menu",{role:"menu"}, items.filter(Boolean).map(it=> it==="-"?h("hr"): it.head?h(".mh",it.head): h("button"+(it.danger?".danger":""),{type:"button",role:"menuitem",disabled:!!it.disabled,title:it.title||"",onclick:()=>{closeMenu();it.onclick&&it.onclick()}}, it.icon?icon(it.icon):null, h("span",it.label), it.right?h("span.r",it.right):null, it.checked?h("span.r",icon("check",14)):null)));
  document.body.append(menuEl); const mw=menuEl.offsetWidth, mh=menuEl.offsetHeight; let x=Math.min(r.left, innerWidth-mw-8), y=r.bottom+4; if(y+mh>innerHeight-8) y=Math.max(8,r.top-mh-4);
  menuEl.style.left=Math.max(8,x)+"px"; menuEl.style.top=y+"px"; setTimeout(()=>document.addEventListener("mousedown",outside,true)); const f=menuEl.querySelector("button:not([disabled])"); f&&f.focus();
  menuEl.addEventListener("keydown",e=>{ const bs=[...menuEl.querySelectorAll("button:not([disabled])")]; const i=bs.indexOf(document.activeElement); if(e.key==="ArrowDown"){e.preventDefault();bs[(i+1)%bs.length].focus()} if(e.key==="ArrowUp"){e.preventDefault();bs[(i-1+bs.length)%bs.length].focus()} if(e.key==="Escape"){closeMenu();anchor.focus()} }); }
// Toasts mirror the current product (ToastStack.jsx): top-right stack, severity colour, optional title, close button,
// timed dismissal (4.5 s default), whole stack draggable, placement remembered, reset control, never covers an open dialog.
const TOAST_KEY="sf.proto.toastPosition"; const TOAST_KIND={teal:["check","Success"],red:["warn","Error"],orange:["warn","Caution"],gray:["info","Notice"]};
function toastSaved(){ try{ const v=JSON.parse(localStorage.getItem(TOAST_KEY)); if(v&&isFinite(v.x)&&isFinite(v.y)) return v; }catch(e){} return null; }
function placeToasts(){ const el=S.toastsEl; if(!el) return; { const sc=[...document.body.children].filter(n=>n.classList&&n.classList.contains("scrim")).pop(); const home=sc||document.body; if(el.parentNode!==home){ sc?sc.prepend(el):document.body.append(el); } } const vw=innerWidth, vh=innerHeight, E=16, w=Math.min(400,vw-E*2), hgt=el.offsetHeight; const sv=toastSaved();
  let left=vw-E-w, top=64; if(sv){ left=E+sv.x*Math.max(0,vw-w-E*2); top=Math.min(Math.max(8,sv.y*vh),Math.max(8,vh-8-hgt)); }
  const dlg=[...document.querySelectorAll(".scrim .sheet, .scrim .palette")].map(n=>n.getBoundingClientRect()).filter(r=>r.width>0);
  el.dataset.dialog=dlg.length?"1":"0"; el.dataset.moved=sv?"1":"0";
  if(dlg.length){ const hit=(l,t,ww)=>dlg.some(d=>l<d.right&&l+ww>d.left&&t<d.bottom&&t+hgt>d.top);
    if(hit(left,top,w)){ const u=dlg.reduce((a,d)=>({left:Math.min(a.left,d.left),right:Math.max(a.right,d.right),top:Math.min(a.top,d.top),bottom:Math.max(a.bottom,d.bottom)}));
      const rg=vw-u.right-E*2, lg=u.left-E*2; const c=[]; if(rg>=240)c.push([u.right+E,top,Math.min(w,rg)]); if(lg>=240)c.push([u.left-E-Math.min(w,lg),top,Math.min(w,lg)]); c.push([(vw-w)/2,u.top-8-hgt,w]); c.push([(vw-w)/2,u.bottom+8,w]);
      const fit=c.find(([l,t,ww])=>t>=8&&t+hgt<=vh-8&&!hit(l,t,ww)); if(fit){ left=fit[0]; top=fit[1]; el.style.width=fit[2]+"px"; el.style.left=left+"px"; el.style.top=top+"px"; return; } } }
  el.style.width=w+"px"; el.style.left=left+"px"; el.style.top=top+"px"; }
function toastDrag(e){ if(e.target.closest("button")||S.toastsEl.dataset.dialog==="1") return; const el=S.toastsEl, r=el.getBoundingClientRect(), sx=e.clientX, sy=e.clientY; let moved=false;
  const mv=ev=>{ const dx=ev.clientX-sx, dy=ev.clientY-sy; if(!moved&&Math.hypot(dx,dy)<4) return; moved=true; el.dataset.dragging="1"; const l=Math.min(Math.max(16,r.left+dx),innerWidth-16-r.width), t=Math.min(Math.max(8,r.top+dy),innerHeight-8-r.height); el.style.left=l+"px"; el.style.top=t+"px"; };
  const up=()=>{ removeEventListener("pointermove",mv); removeEventListener("pointerup",up); delete el.dataset.dragging; if(moved){ const b=el.getBoundingClientRect(); try{localStorage.setItem(TOAST_KEY,JSON.stringify({x:(b.left-16)/Math.max(1,innerWidth-b.width-32),y:b.top/innerHeight}))}catch(x){} placeToasts(); } };
  addEventListener("pointermove",mv); addEventListener("pointerup",up); }
function toastReset(){ try{localStorage.removeItem(TOAST_KEY)}catch(e){} placeToasts(); }
function toast(text, a, b){ // toast(text) | toast(text,{label,onclick}) | toast(text,{color,title,ms,action})
  let o={}; if(a&&a.onclick) o.action=a; else if(a) o=a; if(b) Object.assign(o,b);
  const color=o.color||"teal", K=TOAST_KIND[color]||TOAST_KIND.gray; const ms=o.ms||(o.action?7000:4500);
  const t=h(".toast."+color,{role:color==="red"?"alert":"status"},
    h("span.t-ico",{"aria-label":K[1]},icon(K[0],15)),
    h(".t-body", o.title?h(".tst-title",o.title):null, h(".t-msg",text), o.action?h("button.t-act",{type:"button",onclick:()=>{o.action.onclick();kill()}},o.action.label):null),
    h("button.t-reset",{type:"button","aria-label":"Move messages back to the top right",title:"Move messages back to the top right",onclick:toastReset},icon("undo",13)),
    h("button.t-x",{type:"button","aria-label":"Dismiss message",title:"Dismiss",onclick:()=>kill()},icon("x",13)));
  let timer; function kill(){ clearTimeout(timer); t.remove(); placeToasts(); }
  const arm=()=>{ timer=setTimeout(kill,ms) }; t.addEventListener("mouseenter",()=>clearTimeout(timer)); t.addEventListener("mouseleave",arm); arm();
  S.toastsEl.append(t); while(S.toastsEl.children.length>5) S.toastsEl.firstChild.remove(); placeToasts(); return t; }
function viewer(items, index, opts){ // items:[{src, ev?, kind, caption}]
  let i=index||0, boxes=true; const opener=document.activeElement;
  const el=h(".viewer",{role:"dialog","aria-modal":"true","aria-label":"Photo viewer",tabindex:"-1"}); 
  const close=()=>{el.remove();document.removeEventListener("keydown",key,true);opener&&opener.isConnected&&opener.focus()};
  const key=e=>{ if(e.key==="Escape"){e.stopPropagation();close()} if(e.key==="ArrowRight"&&i<items.length-1){i++;draw()} if(e.key==="ArrowLeft"&&i>0){i--;draw()} };
  function draw(){ const it=items[i], e=it.ev; el.replaceChildren(
    h(".vt", h("div",{style:{flex:1}}, h("div",{style:{fontWeight:600}}, e?e.title:(it.caption||"Reference photo")), h("div",{style:{fontSize:"12px",opacity:.7}}, e?`${fmtDate(e.date)} · ${e.time||"Time unknown"} · ${e.place}`:"Reference only — not from an Event")),
      h("span",{style:{fontSize:"12.5px",opacity:.7}}, `${i+1} of ${items.length}`),
      e&&e.members.length>1&&it.full?h("button.btn.sm",{onclick:()=>{boxes=!boxes;draw()}}, icon("faceid",14), boxes?"Hide face outlines":"Show face outlines"):null,
      e?h("button.btn.sm",{onclick:()=>{close();nav("event",{id:e.id})}}, icon("calendar",14),"Open Event"):null,
      h("button.btn.sm.icon",{"aria-label":"Close viewer",onclick:close},icon("x"))),
    h(".stage", i>0?h("button.nav-a",{style:{left:"12px"},"aria-label":"Previous photo",onclick:()=>{i--;draw()}},icon("chevL",18)):null,
      h(".wrap", h("img",{src:IMG+it.src,alt:e?`Photo from ${e.title}`:"Reference photo"}), (it.full&&boxes&&e)?faceBoxes(e,{onpick:m=>{close();openPerson(canon(m.p))}}):null),
      i<items.length-1?h("button.nav-a",{style:{right:"12px"},"aria-label":"Next photo",onclick:()=>{i++;draw()}},icon("chevR",18)):null),
    h(".vb", e&&it.full? [h("span",{style:{opacity:.7}},"In this photo:"), e.members.map(m=>pchip(canon(m.p),{onclick:p=>{close();openPerson(p.id)}}))] : h("span",{style:{opacity:.7}}, it.kind==="ref"?"Used only to help recognise this person. It says nothing about where or when they were seen.":(e?"Face from this Event":""))));
    el.focus(); }
  document.body.append(el); document.addEventListener("keydown",key,true); draw(); }
/* r3: every detected face keeps one fixed slot for the life of the photo. Boxes are placed from the slot and the photo's own face count,
   never from the participant list, so adding, changing or removing a participant cannot move another face's box.
   A participant with no face in this photo (box -1) gets no box. A face that no longer belongs to anyone stays as a dashed, unassigned box. */
function ensureBoxes(e){ if(e._slots) return e; const withFace=e.members.filter(m=>m.box!==-1); withFace.forEach((m,i)=>{ if(m.box==null) m.box=i; });
  e.boxN=e.boxN||Math.max(withFace.length,...withFace.map(m=>m.box+1),1); e.free=e.free||[]; e._slots=true; return e; }
function boxStyle(e,j){ const n=e.boxN; return {left:(j/n*100+(e.scene?1.5:1.2))+"%",width:(100/n-2.6)+"%",top:e.scene?"6%":"3%",height:e.scene?"62%":"94%"}; }
function faceBoxes(e, opts){ opts=opts||{}; ensureBoxes(e);
  return e.members.filter(m=>m.box!==-1).map(m=>{ const j=m.box; const p=byId[canon(m.p)]||{name:"Face "+(j+1)};
    return h("button.fbox"+(opts.sel===j?".sel":"")+(opts.cls?"."+opts.cls(j):""),{type:"button",title:opts.title?opts.title(j):p.name,"aria-label":opts.title?opts.title(j):p.name,
      style:boxStyle(e,j),onclick:ev=>{ev.stopPropagation();opts.onpick&&opts.onpick(m,j)}}, h("span.n",j+1)); })
   .concat((e.free||[]).map(j=>h("span.fbox.skip.free",{title:`Face ${j+1} — not assigned to anyone in this Event`,role:"img","aria-label":`Face ${j+1}, not assigned`,style:boxStyle(e,j)},h("span.n",j+1)))); }
Object.assign(SF,{sheet,confirm,menu,closeMenu,toast,toggleSide:()=>toggleSide(),viewer,faceBoxes,ensureBoxes});

/* ---------- navigation ---------- */
const TITLES = {check:"Check a photo", review:"Review photos", people:"People", events:"Events", world:"World", settings:"Settings"};
const NAV = [["Identify",[["check","Check a photo","camera"],["review","Review photos","stack"]]],["Library",[["people","People","people"],["events","Events","calendar"]]],["Connections",[["world","World","graph"]]]];
const COLLS = [["all","All people"],["fav","Favourites"],["nophoto","No photo"],["archived","Archived"],["bin","Bin"],["faces","Removed faces"]];
SF.COLLS=COLLS;
function contentEl(){ return document.querySelector(".content"); }
function routeKey(r){ return r.view+":"+JSON.stringify(r.params||{}); }
function nav(view, params, opt){ opt=opt||{}; const c=contentEl(); if(c) S.scroll[routeKey(S.route)]=c.scrollTop;
  if(!opt.replace){ S.back.push(S.route); S.fwd=[]; } S.route={view, params:params||{}}; render(); }
function goBack(){ if(!S.back.length) return; const c=contentEl(); if(c) S.scroll[routeKey(S.route)]=c.scrollTop; S.fwd.push(S.route); S.route=S.back.pop(); render(true); }
function goFwd(){ if(!S.fwd.length) return; S.back.push(S.route); S.route=S.fwd.pop(); render(true); }
function collCount(k){ const act=people.filter(p=>p.state==="active"); return k==="all"?act.length:k==="fav"?act.filter(p=>p.fav).length:k==="nophoto"?act.filter(p=>!p.photo||p.noBio).length:k==="archived"?people.filter(p=>p.state==="archived"||p.state==="merged").length:k==="bin"?people.filter(p=>p.state==="bin").length+events.filter(e=>e.deleted).length:(S.removedFaces||[]).length; }
function unfinished(){ let n=0; (S.batches||[]).forEach(b=>{ if(!b.done) n+=b.faces.filter(f=>!f.decision).length; }); return n; }
SF.unfinished=unfinished; SF.collCount=collCount;
function crumbs(){ const r=S.route, v=r.view; const c=[];
  if(v==="person"){ c.push(["People",()=>nav("people")]); c.push([byId[r.params.id].name]); }
  else if(v==="pgraph"){ c.push(["People",()=>nav("people")]); c.push([byId[r.params.id].name,()=>nav("person",{id:r.params.id})]); c.push(["Connections graph"]); }
  else if(v==="event"){ c.push(["Events",()=>nav("events")]); c.push([evById[r.params.id].title]); }
  else if(v==="people"){ c.push([COLLS.find(x=>x[0]===S.peopleColl)[1]==="All people"?"People":"People"]); if(S.peopleColl!=="all"){ c[0]=["People",()=>{S.peopleColl="all";render()}]; c.push([COLLS.find(x=>x[0]===S.peopleColl)[1]]); } }
  else if(v==="review"&&r.params.batch){ c.push(["Review photos",()=>nav("review")]); c.push([(S.batches.find(b=>b.id===r.params.batch)||{}).name||"Batch"]); }
  else c.push([TITLES[v]||v]);
  return c; }
function render(restore){
  closeMenu(); document.documentElement.dataset.theme=S.theme;
  const app=document.getElementById("app"); const r=S.route; const top = r.view==="person"||r.view==="pgraph"?"people":r.view==="event"?"events":r.view;
  const u=unfinished(); if(r.view==="review"&&!can("add")){ S.route={view:"check",params:{}}; return render(); } if(S.peopleColl==="faces"&&!can("destroy")) S.peopleColl="all";
  const side=h("aside.sidebar",{"aria-label":"Main navigation"},
    h(".brand", h("img.brand-icon",{src:"assets/img/sentriface-icon-64.png",alt:"",width:28,height:28}), h("div.brand-text", h(".brand-name","SentriFace Edge"), h(".brand-sub","Works offline on this computer")), h("button.btn.ghost.icon.side-toggle",{type:"button","aria-label":S.sideCollapsed?"Expand sidebar":"Collapse sidebar","aria-expanded":S.sideCollapsed?"false":"true",title:(S.sideCollapsed?"Expand sidebar":"Collapse sidebar")+"  ⌘\\",onclick:toggleSide}, icon("sidebar",15))),
    h("nav.nav", NAV.map(([g,items],gi)=>h(".nav-group", h(".nav-title",g), items.filter(([v])=>v!=="review"||can("add")).map(([v,l,ic],ii)=>[
      h("button.nav-item",{type:"button","aria-current":top===v?"page":null,title:`${l}  ⌘${NAV.slice(0,gi).reduce((a,x)=>a+x[1].length,0)+ii+1}`,onclick:()=>{ if(v==="people") S.peopleColl="all"; nav(v) }}, icon(ic), l, v==="review"&&u&&can("add")?h("span.badge",{title:`${u} faces still need a decision`},u):null),
      v==="people"&&top==="people"?h(".nav-sub", COLLS.filter(c=>c[0]!=="all"&&(c[0]!=="faces"||can("destroy"))).map(([k,cl])=>h("button.nav-item",{type:"button","aria-current":r.view==="people"&&S.peopleColl===k?"true":null,onclick:()=>{S.peopleColl=k;nav("people",{}, {replace:r.view==="people"})}}, cl, h("span.count",collCount(k))))):null
    ])))),
    h(".side-foot", h("button.nav-item",{type:"button","aria-current":top==="settings"?"page":null,onclick:()=>nav("settings")}, icon("gear"), "Settings", backupAttention()?h("span",{style:{marginLeft:"auto",color:"var(--warn)"},title:"Backups need attention"},icon("warn",14)):null),
      h("button.account-btn",{type:"button","aria-label":"Account menu",onclick:e=>accountMenu(e.currentTarget)}, h(".avatar-i", me().name.split(" ").map(w=>w[0]).join("")), h("div.grow", h(".truncate",{style:{fontWeight:600,fontSize:"13px",lineHeight:"16px"}},me().name), h(".t-cap",{style:{lineHeight:"14px"}},S.role)), icon("chevD",12))));
  const cr=crumbs();
  const bar=h("header.toolbar",
    h("button.btn.ghost.icon",{type:"button","aria-label":"Back",title:"Back  ⌘[",disabled:!S.back.length,onclick:goBack},icon("back")),
    h("button.btn.ghost.icon",{type:"button","aria-label":"Forward",title:"Forward  ⌘]",disabled:!S.fwd.length,onclick:goFwd},icon("fwd")),
    h(".path", cr.map((c,i)=>[ i?h("span.sep",icon("chevR",11)):null, i<cr.length-1?h("button.crumb",{type:"button",onclick:c[1]},c[0]):h("h1.here.truncate",c[0]) ])),
    h("div#toolbar-actions.row"),
    h("button.simpill",{type:"button",title:"This is a design prototype. Nothing is saved and no recognition runs. Click to preview other roles and special states.",onclick:e=>protoMenu(e.currentTarget)}, icon("flask",13), "Prototype · "+S.role, icon("chevD",11)),
    h("button.btn",{type:"button",style:{color:"var(--text-2)",minWidth:"170px",justifyContent:"flex-start"},title:"Find a person, Event or place",onclick:palette}, icon("search",14), h("span.grow",{style:{textAlign:"left"}},"Find"), h("span.kbd","⌘K")),
    h("button.btn.ghost.icon",{type:"button","aria-label":S.theme==="light"?"Switch to dark appearance":"Switch to light appearance",title:"Appearance",onclick:()=>{S.theme=S.theme==="light"?"dark":"light";render()}}, icon(S.theme==="light"?"moon":"sun")),
    notices().length?h("button.btn.ghost.icon",{type:"button","aria-label":notices().length+" notifications",title:"Notifications",style:{position:"relative"},onclick:e=>notifMenu(e.currentTarget)}, icon("bell"), h("span.ncount",String(notices().length))):null);
  const content=flatAppend(h("main.content",{id:"content",tabindex:"-1"}));
  app.classList.toggle("side-collapsed",!!S.sideCollapsed); app.replaceChildren(side, h(".main", bar, content));
  const fn=SF.views[r.view]||SF.views.check; fn(content, r.params||{}, bar.querySelector("#toolbar-actions"));
  content.scrollTop = restore ? (S.scroll[routeKey(r)]||0) : 0;
  document.title = cr[cr.length-1][0]+" — SentriFace Edge (design prototype)";
  renderGate();
}
function toggleSide(){ S.sideCollapsed=!S.sideCollapsed; try{localStorage.setItem("sf.proto.side",S.sideCollapsed?"1":"0")}catch(e){} render(true); }
function backupAttention(){ return SF.backupAttention?SF.backupAttention():true; }
function accountMenu(a){ menu(a,[{head:`Signed in as ${me().user}`},{label:"Change password…",icon:"key",onclick:()=>SF.changePassword&&SF.changePassword()},{label:"Lock SentriFace",icon:"lock",right:"⌘L",onclick:()=>setGate("locked")},{label:"Sign out",icon:"arrowR",onclick:()=>setGate("signin")}]); }
// Same notices as the current shell bell (SentriFaceApp.jsx shellNotifications); the bell is hidden when there are none.
function notices(){ const T=S.sys||{}; return [ !T.folder&&can("backups")?{label:"Your safety copy needs attention",sub:"Your latest external backup is not available. The owner can check it under Settings.",icon:"warn",onclick:can("technical")?()=>nav("settings",{s:"technical"}):null}:null,
  can("backups")&&!S.backedUp?{label:"Backup recommended",sub:"You have changes since your last backup.",icon:"archive",right:"Back up",onclick:()=>{S.backedUp=true;toast("Backup created and verified.",{color:"teal"});render()}}:null,
  S.demoMode!==false?{label:"Demo mode",sub:"Results are simulated for testing and are not real face matches.",icon:"info"}:null,
  S.researchOnly?{label:"Personal or research use only",sub:"The selected model files are not approved here for business or paid use.",icon:"warn"}:null,
  S.compatMode?{label:"Compatibility mode",sub:"Face search is still available, but may be slower than usual.",icon:"info"}:null ].filter(Boolean); }
function notifMenu(a){ menu(a,[{head:"Notifications"}]); menuEl.classList.add("notif"); menuEl.append(notices().map(n=>h(".nrow",icon(n.icon,15),h(".grow",h("b",n.label),h("p",n.sub),n.onclick?h("button.btn",{type:"button",onclick:()=>{closeMenu();n.onclick()}},n.right||"Open"):null))));
  const r=a.getBoundingClientRect(); menuEl.style.left=Math.max(8,Math.min(r.left,innerWidth-menuEl.offsetWidth-8))+"px"; }
function palette(){ let sel=0, list=[]; const inp=h("input",{placeholder:"Find a person, Event or place…","aria-label":"Find",autocomplete:"off"}); const res=h(".res",{role:"listbox"});
  const close=()=>scrim.remove(); const scrim=h(".scrim",{style:{placeItems:"start center"},onmousedown:e=>{if(e.target===scrim)close()}}, h(".palette",{role:"dialog","aria-label":"Find"},inp,res));
  function draw(){ const q=inp.value.trim().toLowerCase(); list=[];
    if(!q){ ["check","review","people","events","world","settings"].forEach(v=>list.push({ic:v==="check"?"camera":v==="review"?"stack":v==="people"?"people":v==="events"?"calendar":v==="world"?"graph":"gear",t:TITLES[v],s:"Go to",go:()=>nav(v)})); }
    else { people.filter(p=>p.state!=="merged"&&(p.name+" "+p.role+" "+p.country).toLowerCase().includes(q)).slice(0,7).forEach(p=>list.push({p,t:p.name,s:[p.role,p.country,stateLabel(p)].filter(Boolean).join(" · "),go:()=>openPerson(p.id)}));
      events.filter(e=>!e.deleted&&(e.title+" "+e.place).toLowerCase().includes(q)).slice(0,6).forEach(e=>list.push({ic:"calendar",t:e.title,s:`${fmtDate(e.date)} · ${e.place}`,go:()=>nav("event",{id:e.id})}));
      [...new Set(events.map(e=>e.place))].filter(pl=>pl.toLowerCase().includes(q)).slice(0,3).forEach(pl=>list.push({ic:"pin",t:pl,s:"Events at this place",go:()=>{S.evFilter={place:pl};nav("events")}})); }
    sel=Math.min(sel,Math.max(0,list.length-1));
    res.replaceChildren(...(list.length?list.map((it,i)=>h("button",{type:"button",role:"option","aria-selected":String(i===sel),onclick:()=>{close();it.go()},onmousemove:()=>{if(sel!==i){sel=i;draw()}}}, it.p?face(it.p,28):h("span",{style:{width:"28px",display:"grid",placeItems:"center"}},icon(it.ic)), h("div.grow",h("div.truncate",it.t),h("div.t-cap.muted.truncate",it.s)))):[h(".empty",{style:{padding:"28px"}},"Nothing matches “"+inp.value+"”.")])); }
  inp.addEventListener("input",()=>{sel=0;draw()});
  inp.addEventListener("keydown",e=>{ if(e.key==="ArrowDown"){e.preventDefault();sel=Math.min(list.length-1,sel+1);draw()} if(e.key==="ArrowUp"){e.preventDefault();sel=Math.max(0,sel-1);draw()} if(e.key==="Enter"&&list[sel]){close();list[sel].go()} if(e.key==="Escape")close(); });
  document.body.append(scrim); draw(); inp.focus(); }
Object.assign(SF,{nav,goBack,render,palette,TITLES,protoMenu:a=>protoMenu(a)});

/* ---------- prototype controls ---------- */
function setGate(g){ S.gate=g; renderGate(); }
function renderGate(){ document.querySelectorAll(".gate").forEach(x=>x.remove()); if(S.gate && SF.gates && SF.gates[S.gate]) document.body.append(SF.gates[S.gate]()); }
SF.setGate=setGate;
function protoMenu(a){ menu(a,[{head:"Preview as role (simulated sign-in)"}, ...Object.keys(ROLES).map(r=>({label:r,checked:S.role===r,onclick:()=>{S.role=r; if(S.route.view==="settings")S.route.params={}; toast(`Now previewing as ${me().name}, ${r}.`); render()}})), "-",{head:"Show a special state"},
  ...[["first","First launch"],["license","Licence needed"],["models","Recognition models missing"],["backupgate","Safety copy before first use"],["signin","Sign in"],["forcepw","Must change password"],["expired","Session expired"],["access","Access changed"],["otherwin","Open in another window"],["restart","Restart needed"],["recovery","Recovery mode"]].map(([k,l])=>({label:l,onclick:()=>setGate(k)})),
  "-",{head:"Exceptional states (simulated)"},{label:"Notice: Demo mode",checked:S.demoMode!==false,onclick:()=>{S.demoMode=S.demoMode===false;render()}},{label:"Notice: Personal or research use only",checked:!!S.researchOnly,onclick:()=>{S.researchOnly=!S.researchOnly;render()}},{label:"Notice: Compatibility mode",checked:!!S.compatMode,onclick:()=>{S.compatMode=!S.compatMode;render()}},{label:"Licence not activated (Settings)",checked:!!S.unlicensed,onclick:()=>{S.unlicensed=!S.unlicensed;render()}},{label:"Next Attach Media has nothing new",checked:!!S.attachNothingNew,onclick:()=>{S.attachNothingNew=!S.attachNothingNew;render()}},{label:"Next Attach Media retry finds the Event changed",checked:!!S.attachStale,onclick:()=>{S.attachStale=!S.attachStale;render()}},{label:"Next Event correction is out of date",checked:!!S.staleEvent,onclick:()=>{S.staleEvent=S.staleEvent?null:(S.route.params&&S.route.view==="event"?S.route.params.id:"any");toast(S.staleEvent?"The next correction you save will find the Event changed.":"Off.")}},{label:"Next review save finds a stale session",checked:!!S.staleReview,onclick:()=>{S.staleReview=!S.staleReview;toast(S.staleReview?"The next review you finish will be reported as out of date.":"Off.")}},
  "-",{head:"Photo used by “Choose a photo” (simulated file)"},...(SF.SAMPLE_NAMES||[]).map((l,i)=>({label:l,checked:(S.sampleIdx||0)===i,onclick:()=>{S.sampleIdx=i;S.draft=null;toast("The next photo you choose will be: "+l.split(" — ")[0]+".",{color:"gray"});render()}})),
  "-",{head:"Review photos"},{label:"Start with nothing waiting",checked:!!(S.batches&&!S.batches.length),onclick:()=>{ if(S.batches&&!S.batches.length) SF.seed(); else S.batches=[]; render(); }},
  "-",{head:"Data"},{label:"Full library",checked:!S.sparse,onclick:()=>{S.sparse=null;render()}},{label:"Empty library",checked:S.sparse==="empty",onclick:()=>{S.sparse="empty";render()}}]); }
function boot(){
  S.toastsEl=h(".toasts",{"aria-live":"polite"}); document.body.append(S.toastsEl); S.toastsEl.addEventListener("pointerdown",toastDrag); addEventListener("resize",placeToasts); new MutationObserver(()=>placeToasts()).observe(document.body,{childList:true}); try{S.sideCollapsed=localStorage.getItem("sf.proto.side")==="1"}catch(e){}
  document.addEventListener("keydown",e=>{ const mod=e.metaKey||e.ctrlKey; const typing=/INPUT|TEXTAREA|SELECT/.test((e.target.tagName||""));
    if(mod&&e.key.toLowerCase()==="k"){e.preventDefault();palette();return}
    if(e.key==="Escape"){ if(menuEl){closeMenu();return} const top=overlayStack[overlayStack.length-1]; if(top){top.close();return} }
    if(overlayStack.length||document.querySelector(".viewer,.palette,.gate")) return;
    if(mod&&/^[1-6]$/.test(e.key)){e.preventDefault();const v=["check","review","people","events","world","settings"][+e.key-1]; if(v==="people")S.peopleColl="all"; nav(v);return}
    if(mod&&e.key==="["){e.preventDefault();goBack();return} if(mod&&e.key==="]"){e.preventDefault();goFwd();return}
    if(mod&&e.key.toLowerCase()==="f"){ const s=document.querySelector(".content .search input"); if(s){e.preventDefault();s.focus()} return }
    if(!typing && SF.onKey) SF.onKey(e);
  });
  if(SF.seed) SF.seed();
  const hash=location.hash.slice(1); if(hash){ try{ const o=JSON.parse(decodeURIComponent(hash)); if(o.role)S.role=o.role; if(o.theme)S.theme=o.theme; if(o.coll)S.peopleColl=o.coll; if(o.view)S.route={view:o.view,params:o.params||{}}; if(o.gate)S.gate=o.gate; }catch(_){} }
  render();
}
SF.boot=boot;
})();

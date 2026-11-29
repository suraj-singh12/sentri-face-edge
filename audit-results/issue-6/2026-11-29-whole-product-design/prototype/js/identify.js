/* Check a photo + Review photos: one shared review workspace. Simulated recognition. */
(function(){
"use strict";
const SF=window.SF,{h,icon,S,D,IMG,byId,people,events,evById,canon,fmtDate,face,pchip,note,field,seg,sheet,confirm,menu,toast,nav,can,empty}=SF;
const BAND={4:"Strong similarity",3:"Moderate similarity",2:"Weak similarity",1:"Very weak similarity"};
const band=b=>h("span.band.b"+b,h("span.bars",h("i"),h("i"),h("i"),h("i")),BAND[b]);
const COUNTRIES=[...new Set(people.map(p=>p.country))].sort();
const PLACES=()=>[...new Set(events.map(e=>e.place))].sort();
let uid=0;
function mkFace(src, pid, alts){ const cands=[]; if(pid) cands.push({pid,band:alts&&alts.band||4}); ((alts&&alts.others)||[]).forEach(([p,b])=>cands.push({pid:p,band:b})); return {id:"f"+(++uid), src, cands, pick:cands[0]?cands[0].pid:null, decision:null, note:""}; }
function mkSession(kind, name, photos, slots){ return {id:"b"+(++uid), kind, name, photos, slots:slots||[{key:"A",title:"",date:D.today,time:"",place:"",context:"Ordinary / small",notes:"",confirmed:false}], mode:"one", step:kind==="check"?"event":"photos", cur:0, curPhoto:0, rel:{}, done:false,
  get faces(){return this.photos.filter(p=>p.slot!=="out").flatMap(p=>p.faces)} }; }
const ph=(img,faces,slot)=>({img, w:240*faces.length, h:300, faces, slot:slot||"A"});
const SAMPLES=[
  {t:"Lobby camera still", s:"3 faces · two look familiar", make:()=>[ph("n1.jpg",[mkFace("p22v3.jpg","p22",{others:[["p11",2]]}),mkFace("p06v2.jpg","p06",{band:3,others:[["p29",2],["p04",1]]}),mkFace("u1.jpg",null)])]},
  {t:"Car park still", s:"2 faces · both on the watch list", make:()=>[ph("n3.jpg",[mkFace("p36v1.jpg","p36",{band:3}),mkFace("p30v1.jpg","p30")])]},
  {t:"Visitor desk photo", s:"1 face · nobody similar on file", make:()=>[ph("n2.jpg",[mkFace("u2.jpg",null,{others:[["p08",1]]})])]},
  {t:"Board walk-through", s:"4 faces · a busy photo", make:()=>[ph("n7.jpg",[mkFace("p27v1.jpg","p27"),mkFace("p03v3.jpg","p03"),mkFace("p10v2.jpg","p10",{band:3,others:[["p15",2]]}),mkFace("u2.jpg",null)])]}
];
SF.seed=function(){
  const b=mkSession("batch","Dock 7 camera export",[
    ph("n4.jpg",[mkFace("p05v3.jpg","p05"),mkFace("u3.jpg",null),mkFace("p17v2.jpg","p17",{band:3,others:[["p14",2]]})],"A"),
    ph("n6.jpg",[mkFace("p04v2.jpg","p04"),mkFace("p15v1.jpg","p15",{band:3})],"A"),
    ph("n3.jpg",[mkFace("p36v1.jpg","p36",{band:3}),mkFace("p30v1.jpg","p30")],"B"),
    ph("n5.jpg",[mkFace("u4.jpg",null,{others:[["p21",2]]})],"B")],
    [{key:"A",title:"Dock 7 shift change",date:"2026-11-29",time:"",place:"Dock 7",context:"Ordinary / small",notes:"",confirmed:true},{key:"B",title:"Service gate camera still",date:"2026-11-29",time:"",place:"Dock 7",context:"Unknown",notes:"",confirmed:true}]);
  b.mode="many"; b.step="faces"; b.added="Today, 09:12"; b.photos[0].faces[0].decision={type:"existing",pid:"p05"}; b.photos[1].faces[0].decision={type:"existing",pid:"p04"}; b.photos[0].faces[1].decision={type:"skip"};
  S.batches=[b]; S.finished=[{name:"Insurance assessors' visit",when:"24 Nov 2026",ev:"scene2",n:4},{name:"Loading bay check",when:"23 Nov 2026",ev:"scene1",n:3}]; S.removedFaces=[];
};
const STEPS={check:[["event","Event"],["faces","Faces"],["relations","Relationships"],["finish","Finish"]],batch:[["photos","Photos"],["events","Events"],["faces","Faces"],["relations","Relationships"],["finish","Finish"]],attach:[["faces","Faces"],["relations","Relationships"],["finish","Finish"]]};
const decided=f=>f.decision&&f.decision.type!=="skip";
const faceName=f=>!f.decision?null:f.decision.type==="existing"?byId[f.decision.pid].name:f.decision.type==="new"?f.decision.person.name:f.decision.type==="skip"?"Skipped for now":"Not used";
const personKey=f=>f.decision&&(f.decision.type==="existing"?f.decision.pid:f.decision.type==="new"?"new:"+f.id:null);
function slotPairs(sess){ // pairs per Event slot between distinct decided people
  const out=[]; sess.slots.forEach(sl=>{ const fs=sess.photos.filter(p=>p.slot===sl.key).flatMap(p=>p.faces).filter(f=>personKey(f)); const seen=new Set(), uniq=[]; fs.forEach(f=>{const k=personKey(f); if(!seen.has(k)){seen.add(k);uniq.push(f)}});
    for(let i=0;i<uniq.length;i++)for(let j=i+1;j<uniq.length;j++) out.push({key:sl.key+"|"+personKey(uniq[i])+"|"+personKey(uniq[j]),slot:sl,a:uniq[i],b:uniq[j]}); }); return out; }
function stepIndex(sess){ return STEPS[sess.kind].findIndex(s=>s[0]===sess.step); }
function stepInfo(sess,k){ const fs=sess.faces; if(k==="faces"){const left=fs.filter(f=>!decided(f)).length; return left?`${left} to decide`:"all decided"} if(k==="relations"){const p=slotPairs(sess); const left=p.filter(x=>!sess.rel[x.key]).length; return p.length?(left?`${left} to confirm`:"all confirmed"):"none"} if(k==="events"){return sess.slots.every(s=>s.confirmed)?"confirmed":"details needed"} if(k==="photos") return sess.photos.length+" photos"; return ""; }

function workspace(el, sess, tb, onExit){
  const ro=!can("add"); const redraw=()=>workspace(el,sess,tb,onExit);
  const steps=STEPS[sess.kind], si=stepIndex(sess);
  tb.replaceChildren(ro?h("span.tag",icon("eye",12),"View only"):"",
    h("button.btn.ghost.icon",{"aria-label":"More actions",title:"More",onclick:e=>menu(e.currentTarget,[
      sess.kind!=="check"?{label:"Save and close",icon:"clock",onclick:()=>{toast("Saved as unfinished. Nothing is added to People or Events until you finish.");onExit()}}:null,
      {label:sess.kind==="check"?"Start over with another photo…":sess.kind==="attach"?"Cancel adding photos…":"Discard this batch…",icon:"trash",danger:true,disabled:ro&&sess.kind!=="check",onclick:()=>confirm({title:sess.kind==="check"?"Start over?":"Discard this batch?",text:`Your decisions for ${sess.faces.length} face${sess.faces.length>1?"s":""} will be lost. Nothing has been saved to People or Events, so nothing else changes.`,confirm:sess.kind==="check"?"Start over":"Discard batch",kind:"caution",cancel:"Keep working",onconfirm:()=>{ if(sess.kind==="check")S.draft=null; else S.batches=S.batches.filter(b=>b!==sess); onExit(true)}})}])},icon("more")));
  const stepsEl=h(".steps",{role:"list","aria-label":"Review steps"}, steps.map(([k,l],i)=>[i?h("span.arr",icon("chevR",10)):null,
    h("span.s"+(i<si?".done":i===si?".now":""),{role:"listitem","aria-current":i===si?"step":null}, h("span.i",i<si?icon("check",10):i+1), l, (i<=si&&stepInfo(sess,k))?h("span.faint",{style:{fontWeight:400}},"· "+stepInfo(sess,k)):null)]),
    h("span",{style:{marginLeft:"auto"},class:"t-cap"}, icon("lock",11)," Nothing is saved until you finish"));
  const photo=sess.photos.filter(p=>p.slot!=="out")[sess.curPhoto]||sess.photos[0];
  const allFaces=sess.faces; const curFace=photo.faces[Math.min(sess.cur,photo.faces.length-1)];
  const pe={members:photo.faces.map((f,i)=>({p:null,box:i})),boxN:photo.faces.length};
  const left=h(".left",
    h(".photo", h(".wrap", h("img.src",{src:IMG+photo.img,alt:"Photo being reviewed"}),
      sess.step==="faces"||sess.step==="relations"||sess.step==="event"?SF.faceBoxes(pe,{sel:sess.step==="faces"?photo.faces.indexOf(curFace):-1,cls:j=>{const d=photo.faces[j].decision;return d?(d.type==="skip"?"skip":"done"):""},title:j=>`Face ${j+1}${photo.faces[j].decision?": "+faceName(photo.faces[j]):""}`,onpick:(m,j)=>{sess.cur=j;if(sess.step!=="faces"&&sess.step!=="event")sess.step="faces";redraw()}}):null)),
    h(".strip",{role:"listbox","aria-label":"Faces in this review"},
      sess.photos.filter(p=>p.slot!=="out").map((p,pi)=>[pi?h("span",{style:{width:"1px",alignSelf:"stretch",background:"var(--line)",margin:"0 4px"}}):null,
        p.faces.map((f,fi)=>{const d=f.decision; return h("button.fthumb",{type:"button",role:"option","aria-selected":String(sess.step==="faces"&&f===curFace),title:`Photo ${pi+1}, face ${fi+1}${d?": "+faceName(f):" — needs a decision"}`,onclick:()=>{sess.curPhoto=pi;sess.cur=fi;if(sess.step!=="event"&&sess.step!=="photos"&&sess.step!=="events")sess.step="faces";redraw()}},
          h("img",{src:IMG+f.src,alt:""}), h("span.n",fi+1), d?h("span.st."+(d.type==="existing"?"ok":d.type==="new"?"new":d.type==="skip"?"skip":"x"),icon(d.type==="existing"?"check":d.type==="new"?"plus":d.type==="skip"?"clock":"x",10)):null)})]),
      h("span.grow"), h("span.t-cap.num",{style:{whiteSpace:"nowrap"}}, `${allFaces.filter(decided).length} of ${allFaces.length} decided`)));
  const body=SF.flatAppend(h(".body")), foot=SF.flatAppend(h(".foot")); const right=h(".right",body,foot);
  const go=s=>{sess.step=s;redraw()};
  ({event:stEvent,photos:stPhotos,events:stEvents,faces:stFaces,relations:stRelations,finish:stFinish})[sess.step]();
  el.replaceChildren(h("div",{style:{display:"grid",gridTemplateRows:"auto minmax(0,1fr)",height:"100%",overflow:"hidden"}}, stepsEl, h(".work",left,right)));
  SF.onKey=e=>{ if(sess.step!=="faces"||ro) return; const fs=photo.faces; const i=fs.indexOf(curFace);
    if(e.key==="ArrowRight"){ if(i<fs.length-1){sess.cur=i+1} else if(sess.curPhoto<sess.photos.filter(p=>p.slot!=="out").length-1){sess.curPhoto++;sess.cur=0} redraw(); }
    if(e.key==="ArrowLeft"){ if(i>0){sess.cur=i-1} else if(sess.curPhoto>0){sess.curPhoto--;sess.cur=sess.photos.filter(p=>p.slot!=="out")[sess.curPhoto].faces.length-1} redraw(); }
    if(e.key==="Enter"&&!curFace.decision&&curFace.pick){ e.preventDefault(); decide(curFace,{type:"existing",pid:curFace.pick}); }
    if(e.key.toLowerCase()==="n"&&!curFace.decision) newPerson(curFace); if(e.key.toLowerCase()==="b"&&!curFace.decision) browse(curFace); if(e.key.toLowerCase()==="s"&&!curFace.decision) decide(curFace,{type:"skip"}); };

  function eventForm(sl, compact){ const err={}; const f={};
    const el=h("div",
      field("What was happening?", f.title=h("input.input",{value:sl.title,placeholder:"For example: Morning shift arrival",oninput:e=>sl.title=e.target.value,disabled:ro})),
      h(".row",{style:{alignItems:"flex-start",gap:"12px"}}, h(".grow",field("Date", f.date=h("input.input",{type:"date",value:sl.date,max:D.today,oninput:e=>sl.date=e.target.value,disabled:ro}), sl.date===D.today?"Filled in with today’s date. Change it if the photo is older.":null)),
        h(".grow",field("Time", h("input.input",{type:"time",value:sl.time,oninput:e=>sl.time=e.target.value,disabled:ro}), sl.time?null:"Leave empty if you don’t know. It will show as “Time unknown”."))),
      field("Place", f.place=h("input.input",{value:sl.place,list:"places",placeholder:"Choose a place or type a new one",oninput:e=>sl.place=e.target.value,disabled:ro})),
      h("datalist#places",PLACES().map(p=>h("option",{value:p}))),
      compact?null:field("Setting", h("select.select",{onchange:e=>sl.context=e.target.value,disabled:ro},["Ordinary / small","Public / group","Unknown"].map(o=>h("option",{selected:o===sl.context},o))),"“Public / group” tells World that people in this photo may only have been in the same crowd."),
      compact?null:field("Event notes (optional)", h("textarea.input",{oninput:e=>sl.notes=e.target.value,disabled:ro},sl.notes)));
    el.validate=()=>{ let ok=true; [["title","Say what was happening."],["date","A date is needed."],["place","Choose or type a place."]].forEach(([k,msg])=>{ const bad=!sl[k].trim(); f[k].classList.toggle("bad",bad); let e=f[k].parentNode.querySelector(".err"); if(bad){ ok=false; if(!e) f[k].parentNode.append(h(".err",{role:"alert"},msg)); } else e&&e.remove(); }); if(!ok) el.querySelector(".bad").focus(); return ok; };
    return el; }
  function stEvent(){ const sl=sess.slots[0]; const form=eventForm(sl);
    body.append(h("h2.t-title","Where and when was this photo taken?"), h("p.muted",{style:{margin:"4px 0 16px"}},`${photo.faces.length} face${photo.faces.length>1?"s were":" was"} found. First describe the occasion — the Event — this photo belongs to.`), form);
    foot.append(h("span.grow"), h("button.btn.primary.lg",{disabled:ro,onclick:()=>{ if(form.validate()){sl.confirmed=true;go("faces")} }},"Continue to faces", icon("arrowR",14)));
    if(ro) body.prepend(note("info","Your account can check a photo but cannot record Events. Go to Faces to see who this might be."),h("div",{style:{height:"12px"}})), foot.replaceChildren(h("span.grow"),h("button.btn.primary.lg",{onclick:()=>go("faces")},"See possible matches",icon("arrowR",14))); }
  function stPhotos(){ body.append(h("h2.t-title",`${sess.photos.length} photos added`), h("p.muted",{style:{margin:"4px 0 16px"}},"Check that these are the photos you meant to add. Faces are found on this computer; nothing leaves it."),
      h(".rows", sess.photos.map((p,i)=>h(".r", h("img.ev-thumb",{src:IMG+p.img,alt:""}), h(".grow", h("div",`Photo ${i+1}`), h(".t-cap",`${p.faces.length} face${p.faces.length>1?"s":""} found`)), h("button.btn.sm.ghost",{onclick:()=>{sess.photos.splice(i,1); if(!sess.photos.length){S.batches=S.batches.filter(b=>b!==sess);onExit(true)} else redraw()}},"Remove")))));
    foot.append(h("span.grow"),h("button.btn.primary.lg",{onclick:()=>go("events")},"Continue to Events",icon("arrowR",14))); }
  function stEvents(){ const forms=[];
    body.append(h("h2.t-title","Which Event does each photo belong to?"), h("p.muted",{style:{margin:"4px 0 14px"}},"An Event is one occasion at one place. People in the same Event can be recorded as seen together."),
      seg([["one","All from one Event"],["many","Several Events"]],sess.mode,v=>{sess.mode=v; if(v==="one"){sess.slots=[sess.slots[0]];sess.photos.forEach(p=>p.slot="A")} else if(sess.slots.length<2) sess.slots.push({key:"B",title:"",date:D.today,time:"",place:"",context:"Ordinary / small",notes:"",confirmed:false}); redraw()},"Grouping"),
      h("div",{style:{height:"14px"}}),
      sess.slots.map((sl,i)=>{ const form=eventForm(sl,true); forms.push(form); return h(".card.pad",{style:{marginBottom:"12px"}}, h(".row",{style:{marginBottom:"10px"}}, h("span.tag.accent","Event "+(i+1)), h("span.grow"), sess.mode==="many"&&sess.slots.length>2?h("button.btn.sm.ghost",{onclick:()=>{sess.photos.forEach(p=>{if(p.slot===sl.key)p.slot="A"});sess.slots.splice(i,1);redraw()}},"Remove"):null),
        h(".row.wrap",{style:{marginBottom:"12px"}}, sess.photos.filter(p=>p.slot===sl.key).map(p=>h("img.ev-thumb",{src:IMG+p.img,alt:""})), sess.photos.filter(p=>p.slot===sl.key).length?null:h("span.t-cap","No photos in this Event yet")), form); }),
      sess.mode==="many"?[h("button.btn.sm",{onclick:()=>{sess.slots.push({key:String.fromCharCode(65+sess.slots.length),title:"",date:D.today,time:"",place:"",context:"Ordinary / small",notes:"",confirmed:false});redraw()}},icon("plus",13),"Add another Event"),
        h("h3.t-head",{style:{margin:"18px 0 8px"}},"Photos"), h(".rows", sess.photos.map((p,i)=>h(".r", h("img.ev-thumb",{src:IMG+p.img,alt:""}), h(".grow",`Photo ${i+1}`,h("span.t-cap",`  ·  ${p.faces.length} face${p.faces.length>1?"s":""}`)),
          h("select.select",{style:{width:"170px"},"aria-label":`Event for photo ${i+1}`,onchange:e=>{p.slot=e.target.value;redraw()}}, sess.slots.map((sl,j)=>h("option",{value:sl.key,selected:p.slot===sl.key},"Event "+(j+1)+(sl.title?" — "+sl.title:""))), h("option",{value:"out",selected:p.slot==="out"},"Leave this photo out")))))]:null);
    foot.append(h("button.btn",{onclick:()=>go("photos")},"Back"),h("span.grow"),h("button.btn.primary.lg",{onclick:()=>{ const used=sess.slots.filter(sl=>sess.photos.some(p=>p.slot===sl.key)); if(!used.length){toast("Put at least one photo in an Event.");return} let ok=true; sess.slots.forEach((sl,i)=>{ if(used.includes(sl)&&!forms[i].validate()) ok=false; }); if(!ok)return; sess.slots=used; used.forEach(s=>s.confirmed=true); sess.curPhoto=0;sess.cur=0; go("faces")}},"Confirm Events",icon("arrowR",14))); }
  function decide(f,d){ f.decision=d; if(d&&d.type!=="skip"){ /* advance to next undecided */ const act=sess.photos.filter(p=>p.slot!=="out"); for(let pi=0;pi<act.length;pi++){ const k=act[pi].faces.findIndex(x=>!x.decision); if(k>=0){ sess.curPhoto=pi; sess.cur=k; break; } } } redraw(); }
  function browse(f){ let q=""; const list=h("div",{style:{display:"grid",gridTemplateColumns:"repeat(auto-fill,minmax(180px,1fr))",gap:"6px",maxHeight:"46vh",overflow:"auto"}});
    const draw=()=>{ const cs=Object.fromEntries(f.cands.map(c=>[c.pid,c.band])); const ps=people.filter(p=>p.state==="active"&&(p.name+" "+p.role).toLowerCase().includes(q)).sort((a,b)=>(cs[b.id]||0)-(cs[a.id]||0)||a.name.localeCompare(b.name));
      list.replaceChildren(...(ps.length?ps.map(p=>h("button.cand",{type:"button",onclick:()=>{api.close();decide(f,{type:"existing",pid:p.id,manual:!cs[p.id]})}}, face(p,36), h("div.grow",h("div.truncate",{style:{fontWeight:600,fontSize:"13px"}},p.name),h("div.t-cap.truncate",cs[p.id]?BAND[cs[p.id]]:p.role)))):[h("p.muted",{style:{padding:"20px"}},"Nobody matches that search. You can add them as a new person instead.")])); };
    const api=sheet({title:"Who is this?",sub:"Choose from everyone on file. People are listed by similarity first, then by name. Archived people and people in the Bin are not offered.",wide:true,
      body:h("div", h(".row",{style:{marginBottom:"12px",alignItems:"flex-start"}}, h("img",{src:IMG+f.src,alt:"Face being decided",style:{width:"72px",height:"90px",objectFit:"cover",borderRadius:"10px"}}), h(".grow", h(".search", icon("search",14), h("input.input",{placeholder:"Search by name or role",autofocus:true,oninput:e=>{q=e.target.value.toLowerCase();draw()}})))), list),
      actions:[{label:"Cancel"},{label:"New person…",onclick:()=>{setTimeout(()=>newPerson(f))}}]}); draw(); }
  function newPerson(f){ const v={name:"",role:"",country:"",tag:"regular"}; let nm,co;
    sheet({title:"New person",sub:"Creates a profile from this face when you finish the review.",
      body:h("div", h(".row",{style:{alignItems:"flex-start",gap:"16px"}}, h("img",{src:IMG+f.src,alt:"",style:{width:"96px",height:"120px",objectFit:"cover",borderRadius:"12px"}}),
        h(".grow", field("Name", nm=h("input.input",{autofocus:true,placeholder:"Full name, or a description if unknown",oninput:e=>v.name=e.target.value}),"If you don’t know the name, describe them: “Man in grey hood, Car Park East”."),
          field("Role or rank", h("input.input",{placeholder:"For example: Courier",oninput:e=>v.role=e.target.value})))),
        h(".row",{style:{gap:"12px",alignItems:"flex-start"}}, h(".grow",field("Country", co=h("select.select",{onchange:e=>v.country=e.target.value},h("option",{value:""},"Choose…"),COUNTRIES.concat(["France","Germany","Greece","Kenya","Philippines"]).filter((x,i,a)=>a.indexOf(x)===i).sort().map(c=>h("option",c))))),
          h(".grow",field("Tag", h("select.select",{onchange:e=>v.tag=e.target.value},[["regular","Regular"],["important","Important"],["watch","Watch"]].map(([k,l])=>h("option",{value:k},l))))))),
      actions:[{label:"Cancel"},{label:"Use as new person",kind:"primary",onclick:()=>{ let ok=true; [[nm,v.name.trim(),"Enter a name or a short description."],[co,v.country,"Country is needed."]].forEach(([el,val,msg])=>{ el.classList.toggle("bad",!val); let e=el.parentNode.querySelector(".err"); if(!val){ok=false; if(!e)el.parentNode.append(h(".err",{role:"alert"},msg))} else e&&e.remove(); }); if(!ok) return false; decide(f,{type:"new",person:{name:v.name.trim(),role:v.role.trim()||"Unknown",country:v.country,tag:v.tag}}); }}]}); }
  function stFaces(){ const f=curFace, fi=photo.faces.indexOf(f)+1, d=f.decision; const sel=f.pick&&byId[f.pick]; const selBand=sel&&(f.cands.find(c=>c.pid===f.pick)||{}).band;
    body.append(h(".row", h("h2.t-title.grow",`Face ${fi} of ${photo.faces.length}`), sess.photos.length>1?h("span.t-cap",`Photo ${sess.curPhoto+1} of ${sess.photos.filter(p=>p.slot!=="out").length} · ${(sess.slots.find(s=>s.key===photo.slot)||{}).title||"Event"}`):null));
    if(d&&d.type!=="skip"){ const p=d.type==="existing"?byId[d.pid]:d.person;
      body.append(h(".compare", h("figure",h("img",{src:IMG+f.src,alt:"This face"}),h("figcaption","This face")), h(".vs",icon(d.type==="discard"?"x":"check",18)),
          d.type==="discard"?h("figure",h(".blank","Not used"),h("figcaption","Left out of this Event")):h("figure", d.type==="existing"&&p.photo?h("img",{src:IMG+p.photo,alt:p.name}):h("img",{src:IMG+f.src,alt:""}), h("figcaption",h("b",p.name),d.type==="new"?"New person · "+p.role:p.role))),
        h(".decided", icon("check",18), h(".grow", h("div",{style:{fontWeight:600}}, d.type==="discard"?"You chose not to use this face":d.type==="new"?`You chose: new person, ${p.name}`:`You chose: ${p.name}`), h(".t-cap", d.type==="discard"?"It will be kept under Removed faces and can be reviewed again.":"Your decision. Saved when you finish the review.")), ro?null:h("button.btn.sm",{onclick:()=>decide(f,null)},icon("undo",13),"Change")),
        d.type!=="discard"&&!ro?h("div",{style:{marginTop:"16px"}},field("Sighting note (optional)",h("textarea.input",{placeholder:"What was this person doing? Type @ to mention someone.",oninput:e=>f.note=e.target.value},f.note))):null);
    } else {
      body.append(h(".compare", h("figure",h("img",{src:IMG+f.src,alt:"This face"}),h("figcaption","This face")), h(".vs",icon("arrowR",16)),
        sel?h("figure",h("img",{src:IMG+sel.photo,alt:sel.name,style:{cursor:"pointer"},title:"Open profile",onclick:()=>SF.openPerson(sel.id)}),h("figcaption",h("b",sel.name),sel.role+" · "+sel.country)):h("figure",h(".blank","Nobody on file looks similar"),h("figcaption","No suggestion"))));
      if(d&&d.type==="skip") body.append(note("warn","Skipped for now. This Event cannot be finished until every face has a decision.","clock"),h("div",{style:{height:"12px"}}));
      if(sel) body.append(h(".suggest", h(".row", band(selBand), h("span.grow"), h("span.tag.outline","Suggestion")), h("p.t-cap",{style:{marginTop:"6px"}}, selBand>=4?"The faces are very alike. Compare them yourself before confirming.":selBand===3?"The faces are fairly alike. Check carefully — this is often a different person.":"Only a slight likeness. Probably someone else.", " Similarity is a measure of likeness, not a probability."),
          f.cands.length>1?h("div",{style:{marginTop:"10px"}}, h(".t-label",{style:{marginBottom:"4px"}},"Other possibilities"), f.cands.map(c=>{const p=byId[c.pid];return h("button.cand",{type:"button","aria-pressed":String(c.pid===f.pick),onclick:()=>{f.pick=c.pid;redraw()}}, face(p,32), h("div.grow",h("div",{style:{fontSize:"13px",fontWeight:600}},p.name),h("div.t-cap",p.role)), band(c.band))})):null));
      else body.append(note("info","Nobody on file looks similar to this face. Add them as a new person, or look through People yourself."));
      if(ro){ body.append(h("div",{style:{height:"12px"}}),note("info","Your account can look people up but cannot record who this is. Ask an Operator to review this photo.","eye")); if(sel) body.append(h("div",{style:{marginTop:"12px"}},h("button.btn",{onclick:()=>SF.openPerson(sel.id)},icon("person",14),`Open ${sel.name}’s profile`))); }
      else body.append(h(".stack",{style:{marginTop:"16px"}},
        sel?h("button.btn.primary.lg",{onclick:()=>decide(f,{type:"existing",pid:sel.id})},`Yes, this is ${sel.name}`,h("span.kbd","↩")):null,
        h(".row", h("button.btn.lg.grow"+(sel?"":".primary"),{onclick:()=>newPerson(f)},icon("plus",14),"New person…",h("span.kbd","N")), h("button.btn.lg.grow",{onclick:()=>browse(f)},icon("people",14),"Someone else…",h("span.kbd","B"))),
        h(".row", h("button.btn.ghost.grow",{onclick:()=>decide(f,{type:"skip"})},icon("clock",14),"Skip for now",h("span.kbd","S")), h("button.btn.ghost.grow",{onclick:()=>confirm({title:"Leave this face out?",text:"Use this for a face that should not be recorded — a poster, a reflection, or someone too unclear to identify. It will not be added to the Event. You can find it later under People → Removed faces.",confirm:"Leave face out",kind:"caution",onconfirm:()=>decide(f,{type:"discard"})})},icon("x",14),"Not a usable face…"))));
    }
    const left=allFaces.filter(f=>!decided(f)).length, skipped=allFaces.filter(f=>f.decision&&f.decision.type==="skip").length;
    foot.append(sess.kind==="check"?h("button.btn",{onclick:()=>go("event")},"Back"):sess.kind==="batch"?h("button.btn",{onclick:()=>go("events")},"Back"):null,
      h("span.grow.t-cap",{style:{textAlign:"right"}}, ro?"":left?`${left} face${left>1?"s":""} still need${left>1?"":"s"} a decision`:"Every face has a decision"),
      ro?null: (left&&skipped===left&&sess.kind==="check") ? h("button.btn.lg",{onclick:()=>{ sess.kind="batch"; sess.name=sess.slots[0].title||"Checked photo"; sess.added="Just now"; S.batches.unshift(sess); S.draft=null; toast("Moved to Review photos to finish later."); nav("review") }},"Finish later in Review photos")
        : h("button.btn.primary.lg",{disabled:!!left,title:left?"Decide every face first":"",onclick:()=>go(slotPairs(sess).length?"relations":"finish")},"Continue",icon("arrowR",14))); }
  function stRelations(){ const pairs=slotPairs(sess); const nm=f=>f.decision.type==="existing"?byId[f.decision.pid].name:f.decision.person.name;
    const fc=f=>h("img.face",{src:IMG+(f.decision.type==="existing"&&byId[f.decision.pid].photo||f.src),width:32,height:32,alt:""});
    body.append(h("h2.t-title","Were these people together?"), h("p.muted",{style:{margin:"4px 0 12px"}},"They appear in the same Event. Include a pair if they were genuinely together; exclude it if they only happened to share the frame. Included pairs become “seen together” evidence in World."),
      ro?null:h(".row",{style:{marginBottom:"10px"}}, h("button.btn.sm",{onclick:()=>{pairs.forEach(p=>sess.rel[p.key]="inc");redraw()}},"Include all"), h("button.btn.sm",{onclick:()=>{pairs.forEach(p=>sess.rel[p.key]="exc");redraw()}},"Exclude all"), h("span.grow"), h("span.t-cap",`${pairs.filter(p=>sess.rel[p.key]).length} of ${pairs.length} confirmed`)),
      sess.slots.map(sl=>{ const ps=pairs.filter(p=>p.slot===sl); if(!ps.length) return null; return [sess.slots.length>1?h(".t-label",{style:{margin:"12px 0 6px"}},sl.title):null, h(".rows", ps.map(p=>{ const v=sess.rel[p.key]; return h(".pair"+(v==="inc"?".inc":v==="exc"?".exc":""), fc(p.a), h("span",{style:{fontSize:"13px",lineHeight:"1.25",flex:"1 1 0",minWidth:"0",overflowWrap:"anywhere"}},nm(p.a)), h("span.link"), fc(p.b), h("span",{style:{fontSize:"13px",lineHeight:"1.25",flex:"1 1 0",minWidth:"0",overflowWrap:"anywhere"}},nm(p.b)),
          seg([["inc","Include"],["exc","Exclude"]],v,x=>{ if(ro)return; sess.rel[p.key]=x;redraw()},`Relationship between ${nm(p.a)} and ${nm(p.b)}`)); }))]; }),
      (sess.slots[0].context==="Public / group")?h("div",{style:{marginTop:"12px"}},note("info","This Event is marked Public / group. Sharing a crowded frame is weak evidence; exclude pairs you are not sure about.")):null);
    const left=pairs.filter(p=>!sess.rel[p.key]).length;
    foot.append(h("button.btn",{onclick:()=>go("faces")},"Back"),h("span.grow.t-cap",{style:{textAlign:"right"}},left?`${left} pair${left>1?"s":""} still to confirm`:""),h("button.btn.primary.lg",{disabled:!!left||ro,onclick:()=>go("finish")},"Continue",icon("arrowR",14))); }
  function stFinish(){ const pairs=slotPairs(sess); const inc=pairs.filter(p=>sess.rel[p.key]==="inc").length; const fs=allFaces; const nNew=fs.filter(f=>f.decision.type==="new").length, nEx=new Set(fs.filter(f=>f.decision.type==="existing").map(f=>f.decision.pid)).size, nDis=fs.filter(f=>f.decision.type==="discard").length;
    const target=sess.target&&evById[sess.target];
    body.append(h("h2.t-title","Check and finish"), h("p.muted",{style:{margin:"4px 0 14px"}},"This is what will be saved, all together. Until you finish, nothing has been added to People, Events or World."),
      sess.slots.map(sl=>{ const sf=sess.photos.filter(p=>p.slot===sl.key).flatMap(p=>p.faces); return h(".card.pad",{style:{marginBottom:"12px"}}, h(".row", icon("calendar"), h(".grow", h("div",{style:{fontWeight:600}},target?`Add to: ${target.title}`:sl.title), h(".t-cap",`${fmtDate(sl.date)} · ${sl.time||"Time unknown"} · ${sl.place}`))),
        h(".row.wrap",{style:{marginTop:"10px"}}, sf.filter(f=>f.decision.type!=="discard").map(f=>f.decision.type==="existing"?pchip(f.decision.pid):h("span.pchip",{style:{cursor:"default"}},h("img.face",{src:IMG+f.src,width:22,height:22,alt:""}),h("span.nm",f.decision.person.name),h("span.tag.important",{style:{height:"16px",fontSize:"10.5px"}},"New"))))); }),
      h(".rows", h(".r",h("span.k","People already on file"),h("span.num",nEx)), h(".r",h("span.k","New people"),h("span.num",nNew)), h(".r",h("span.k","Relationships included"),h("span.num",`${inc} of ${pairs.length}`)), nDis?h(".r",h("span.k","Faces left out"),h("span.num",nDis)):null));
    foot.append(h("button.btn",{onclick:()=>go(pairs.length?"relations":"faces")},"Back"),h("span.grow"),h("button.btn.primary.lg",{disabled:ro,onclick:()=>{ const made=commit(sess); sess.done=true; if(sess.kind==="check")S.draft=null; else {S.batches=S.batches.filter(b=>b!==sess); S.finished.unshift({name:sess.name,when:"Today",ev:made[0].id,n:fs.length});}
      S.lastDone={events:made,newPeople:nNew}; if(sess.target){ toast("Photos added to the Event."); nav("event",{id:sess.target}); } else onExit(false,made); }},icon("check",14),target?"Add to Event":"Finish review")); }
}
function commit(sess){ const made=[]; sess.slots.forEach(sl=>{ const phs=sess.photos.filter(p=>p.slot===sl.key); if(!phs.length) return; const members=[]; const seen=new Set();
    phs.forEach((p,pi)=>p.faces.forEach((f,fi)=>{ const d=f.decision; if(d.type==="discard"){ S.removedFaces.push({src:f.src,from:sl.title,date:sl.date}); return; } let pid;
      if(d.type==="new"){ pid="p"+(people.length+1); const np={id:pid,name:d.person.name,role:d.person.role,country:d.person.country,tag:d.person.tag,state:"active",photo:f.src,isNew:true}; people.push(np); byId[pid]=np; d.type="existing"; d.pid=pid; } else pid=d.pid;
      if(seen.has(pid)){ members.push({p:pid,note:null,photo:f.src,box:-1,dup:true}); return; } seen.add(pid); members.push({p:pid,note:f.note||null,photo:f.src,box:pi===0?fi:-1}); }));
    const excluded=[]; Object.keys(sess.rel).forEach(k=>{ const [s,a,b]=k.split("|"); if(s===sl.key&&sess.rel[k]==="exc"){ const r=x=>x.startsWith("new:")?(sess.faces.find(f=>"new:"+f.id===x)||{decision:{}}).decision.pid:x; excluded.push([r(a),r(b)]); } });
    if(sess.target){ const e=evById[sess.target]; e.media=(e.media||[]).concat(phs.map(p=>p.img)); members.forEach(m=>{ if(!e.members.some(x=>canon(x.p)===m.p)){ m.box=-1; e.members.push(m); } }); e.excluded=(e.excluded||[]).concat(excluded); (e.history=e.history||[]).unshift({kind:"media",date:D.today,by:SF.me().name,text:`Added ${phs.length} photo${phs.length>1?"s":""} after the Event was first recorded.`,reason:""}); made.push(e); return; }
    const e={id:"n"+Date.now()+sl.key,title:sl.title,place:sl.place,date:sl.date,time:sl.time||null,context:sl.context,notes:sl.notes,img:phs[0].img,w:phs[0].w,h:300,boxN:phs[0].faces.length,members:members.filter(m=>!m.dup),excluded,media:phs.slice(1).map(p=>p.img),isNew:true};
    events.unshift(e); events.sort((a,b)=>b.date.localeCompare(a.date)); evById[e.id]=e; made.push(e); });
  return made; }
SF.startAttach=function(evId){ const e=evById[evId]; const s=mkSession("attach","More photos for "+e.title,[ph("n6.jpg",[mkFace("p04v2.jpg","p04"),mkFace("p15v1.jpg","p15",{band:3})])],[{key:"A",title:e.title,date:e.date,time:e.time||"",place:e.place,context:e.context||"Unknown",notes:"",confirmed:true}]); s.step="faces"; s.target=evId; s.added="Just now"; S.batches.unshift(s); nav("review",{batch:s.id}); };

function doneScreen(el, made, again){ const e=made[0]; el.replaceChildren(h(".page.narrow", h(".empty", h("div", h(".ico",{style:{margin:"0 auto 12px",background:"var(--pos-soft)",color:"var(--pos)"}},icon("check",24)), h("h3","Review finished and saved"), h("p",`${made.length>1?made.length+" Events were":"“"+e.title+"” was"} added, with ${made.reduce((a,x)=>a+x.members.length,0)} people recorded.`),
  h(".row",{style:{justifyContent:"center"}}, h("button.btn.primary",{onclick:()=>nav("event",{id:e.id})},"Open the Event"), h("button.btn",{onclick:again},S.route.view==="check"?"Check another photo":"Back to Review photos")),
  h(".row.wrap",{style:{justifyContent:"center",marginTop:"18px"}}, e.members.map(m=>pchip(m.p))))))); }

SF.views.check=function(el, params, tb){ SF.onKey=null;
  if(S.checkDone){ const m=S.checkDone; S.checkDone=null; return doneScreen(el,m,()=>nav("check",{}, {replace:true})); }
  if(S.draft) return workspace(el,S.draft,tb,(discarded,made)=>{ if(made){S.checkDone=made} nav("check",{}, {replace:true}); });
  const start=s=>{ S.draft=mkSession("check",s.t,s.make()); SF.render(); };
  el.append(h(".page.narrow", h("h2.t-large",{style:{marginBottom:"4px"}},"Who is in this photo?"), h("p.muted",{style:{marginBottom:"18px"}},"Add one photo. SentriFace finds the faces and suggests who they might be. You decide."),
    h(".drop",{role:"button",tabindex:"0",onclick:()=>start(SAMPLES[0]),onkeydown:e=>{if(e.key==="Enter")start(SAMPLES[0])}}, h("div",{style:{color:"var(--text-3)",display:"grid",placeItems:"center",marginBottom:"10px"}},icon("upload",28)), h("div.t-head","Drop a photo here"), h("p.muted",{style:{margin:"4px 0 14px"}},"or"), h("button.btn.primary.lg",{type:"button",onclick:e=>{e.stopPropagation();start(SAMPLES[0])}},"Choose a photo…"), h("p.t-cap",{style:{marginTop:"14px"}},"JPEG or PNG. The photo stays on this computer.")),
    h(".section",{style:{marginTop:"26px"}}, h(".section-h",h("h3","Sample photos"),h("span.tag",icon("flask",11),"Prototype only")), h("p.t-cap",{style:{marginBottom:"4px"}},"In this prototype, choosing a file is simulated. Pick a sample to walk through the review."),
      h(".samples", SAMPLES.map(s=>{const p=s.make()[0]; return h("button.sample",{type:"button",onclick:()=>start(s)}, h("img",{src:IMG+p.img,alt:""}), h("div",{style:{fontWeight:600,fontSize:"13px"}},s.t), h(".t-cap",s.s))}))),
    can("add")&&SF.unfinished()?h(".section", note("info",h("span",`${SF.unfinished()} faces from earlier photos are still waiting for a decision. `,h("a",{onclick:()=>nav("review")},"Continue in Review photos")),"clock")):null));
};
SF.views.review=function(el, params, tb){ SF.onKey=null;
  if(S.reviewDone){ const m=S.reviewDone; S.reviewDone=null; return doneScreen(el,m,()=>nav("review",{}, {replace:true})); }
  if(!can("add")){ el.append(h(".page.narrow", empty("lock","Review photos is for Operators","Your account can look people up and check a single photo, but cannot review batches or record decisions. Ask an Administrator if you need this.", h("button.btn",{onclick:()=>nav("check")},"Go to Check a photo")))); return; }
  const b=params.batch&&S.batches.find(x=>x.id===params.batch);
  if(b) return workspace(el,b,tb,(discarded,made)=>{ if(made)S.reviewDone=made; nav("review",{}, {replace:true}); });
  tb.append(h("button.btn.primary",{onclick:add},icon("plus",14),"Add photos"));
  function add(){ sheet({title:"Add photos to review",sub:"Choose several photos, or a whole folder. In this prototype a sample set is used.",body:h("div", h(".row",{style:{gap:"10px"}}, h("button.btn.lg.grow",{onclick:()=>go()},icon("photo",14),"Choose photos…"), h("button.btn.lg.grow",{onclick:()=>go()},icon("folder",14),"Choose a folder…")), h("p.t-cap",{style:{marginTop:"12px"}},"Photos that are already part of a finished Event are recognised and left out automatically.")),actions:[{label:"Cancel"}]});
    function go(){ document.querySelector(".scrim")&&document.querySelector(".scrim .btn.ghost.icon").click(); const s=mkSession("batch","Main Lobby, afternoon",[SAMPLES[0].make()[0],SAMPLES[2].make()[0],SAMPLES[3].make()[0]]); s.added="Just now"; S.batches.unshift(s); nav("review",{batch:s.id}); } }
  const open=S.batches.filter(x=>!x.done);
  el.append(h(".page.narrow", h("h2.t-large",{style:{marginBottom:"4px"}},"Review photos"), h("p.muted",{style:{marginBottom:"18px"}},"Work through several photos at once. You can stop at any point and come back; nothing is saved to People or Events until you finish a batch."),
    h(".section", h(".section-h",h("h3","Unfinished"),h("span.t-cap",open.length?`${open.length} batch${open.length>1?"es":""}`:"")),
      open.length?h(".rows", open.map(x=>{ const fs=x.faces, dn=fs.filter(decided).length; return h(".r.click",{onclick:()=>nav("review",{batch:x.id})}, h(".faces-row", x.photos.slice(0,3).map(p=>h("img.face.sq",{src:IMG+p.faces[0].src,width:34,height:34,alt:"",style:{height:"34px"}}))),
        h(".grow", h("div",{style:{fontWeight:600}},x.name, x.target?h("span.tag",{style:{marginLeft:"8px"}},"Adding to an Event"):null), h(".t-cap",`${x.photos.length} photo${x.photos.length>1?"s":""} · ${dn} of ${fs.length} faces decided · added ${x.added||"today"}`), h(".progress",{style:{marginTop:"6px",maxWidth:"260px"}},h("i",{style:{width:(fs.length?dn/fs.length*100:0)+"%"}}))),
        h("button.btn.primary",{onclick:e=>{e.stopPropagation();nav("review",{batch:x.id})}},"Continue")); }))
      : h(".card", empty("stack","Nothing waiting","Add photos to start a new batch. Unfinished batches appear here so you can pick up where you left off.", h("button.btn.primary",{onclick:add},icon("plus",14),"Add photos")))),
    h(".section", h(".section-h",h("h3","Recently finished")), h(".rows", S.finished.map(f=>h(".r.click",{onclick:()=>evById[f.ev]&&nav("event",{id:f.ev})}, h("span",{style:{color:"var(--pos)"}},icon("check")), h(".grow",h("div",f.name),h(".t-cap",`${f.n} faces · finished ${f.when}`)), icon("chevR",12)))))));
};
})();

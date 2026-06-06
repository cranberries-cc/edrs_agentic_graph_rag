"use strict";
const DEFAULT_DEMO={meta:{case_excerpt:"54 岁男性，终末期肾病，维持性血液透析。合并 2 型糖尿病、高血压、肾性贫血。透前 SBP 153 mmHg，透后 123；干体重 58.5 kg；Hb 100 g/L，血磷 1.81；低分子量肝素钠 2000 IU 抗凝。",pubmed_entity_count:20,pdf_entity_count:17,high_risk_count:1,task_count:6,raw_pubmed:47,raw_pdf:48,llm_active:false,model:"deepseek-v4-pro"},
facts:[{group:"诊断",items:[{k:"",v:"终末期肾病"},{k:"",v:"2型糖尿病"},{k:"",v:"肾性贫血"}]},{group:"化验",items:[{k:"Hb",v:"100 g/L"},{k:"血磷",v:"1.81"}]},{group:"透析",items:[{k:"透前SBP",v:"153"},{k:"干体重",v:"58.5kg"}]},{group:"用药",items:[{k:"",v:"低分子量肝素钠 2000IU"}]}],
entities:{links:[{case_term:"肾性贫血",pubmed:"anemia",pdf:"肾性贫血"},{case_term:"慢性肾脏病",pubmed:"chronic kidney disease",pdf:"慢性肾脏病"},{case_term:"血磷",pubmed:"phosphate",pdf:"血清磷"},{case_term:"肾性高血压",pubmed:"hypertension",pdf:"高血压"},{case_term:"2型糖尿病",pubmed:"diabetes mellitus",pdf:"糖尿病"},{case_term:"人促红素",pubmed:null,pdf:"促红细胞生成素"},{case_term:"低分子量肝素钠",pubmed:null,pdf:"低分子量肝素钠"}],pubmed:["end-stage renal disease","hemodialysis","anemia","hypertension","diabetes mellitus"],pdf:["促红细胞生成素","低分子量肝素钠","骨化三醇","血磷"]},
tasks:[{task_id:"t1",title:"容量/血压",question:"透析处方与血压控制是否合适？",focus:["hemodialysis","hypertension"],issue:"容量/血压与透析处方",risk:"中",risk_key:"medium",representative:true,pubmed_recall:12,pdf_recall:8,pubmed_edges:[{s:"hemodialysis",p:"TREATS",o:"hypertension",tier:"core"},{s:"dialysis",p:"REDUCES",o:"mortality",tier:"supporting"}],pdf_edges:[{s:"血液透析",p:"REQUIRES",o:"血压监测",tier:"core"}]},
{task_id:"t2",title:"贫血/ESA",question:"肾性贫血如何评估处理？",focus:["anemia","erythropoietin"],issue:"贫血与ESA",risk:"中",risk_key:"medium",representative:true,pubmed_recall:6,pdf_recall:9,pubmed_edges:[{s:"erythropoietin",p:"TREATS",o:"anemia",tier:"core"}],pdf_edges:[{s:"促红细胞生成素",p:"TREATS",o:"肾性贫血",tier:"core"}]},
{task_id:"t5",title:"抗凝/用药",question:"透析抗凝剂量是否适宜？",focus:["heparin"],issue:"抗凝与用药安全",risk:"高",risk_key:"high",representative:true,pubmed_recall:0,pdf_recall:4,pubmed_edges:[],pdf_edges:[{s:"低分子量肝素钠",p:"REQUIRES",o:"剂量监测",tier:"supporting"}]},
{task_id:"t3",title:"钾钙磷",question:"CKD-MBD？",focus:["phosphate"],issue:"钾钙磷与CKD-MBD",risk:"中",risk_key:"medium",representative:false,pubmed_recall:5,pdf_recall:7,pubmed_edges:[],pdf_edges:[]},
{task_id:"t4",title:"血管通路",question:"内瘘？",focus:["fistula"],issue:"血管通路",risk:"低",risk_key:"low",representative:false,pubmed_recall:12,pdf_recall:8,pubmed_edges:[],pdf_edges:[]},
{task_id:"t6",title:"合并症",question:"糖尿病风险？",focus:["diabetes"],issue:"糖尿病/合并症",risk:"中",risk_key:"medium",representative:false,pubmed_recall:12,pdf_recall:12,pubmed_edges:[],pdf_edges:[]}],
board:[{task_id:"t1",issue:"容量/血压与透析处方",fact:"透前SBP153/透后123，干体重58.5kg",judgment:"本次达干体重附近，未见明显透后低血压；是否调整看连续趋势。",risk:"中",risk_key:"medium",pubmed_count:2,pdf_count:1,top_evidence:[{source:"PubMed",triple:"hemodialysis TREATS hypertension"},{source:"说明书",triple:"血液透析 REQUIRES 血压监测"}],missing:"透析间期体重增长；血压趋势"},
{task_id:"t2",issue:"贫血与ESA",fact:"Hb 100 g/L",judgment:"Hb 偏低，结合 ESA/铁代谢评估。",risk:"中",risk_key:"medium",pubmed_count:1,pdf_count:2,top_evidence:[{source:"PubMed",triple:"erythropoietin TREATS anemia"},{source:"说明书",triple:"促红细胞生成素 TREATS 肾性贫血"}],missing:"铁代谢；网织红"},
{task_id:"t5",issue:"抗凝与用药安全",fact:"低分子量肝素钠 2000IU",judgment:"未召回直接剂量证据，不能判断剂量适宜性。",risk:"高",risk_key:"high",pubmed_count:0,pdf_count:1,top_evidence:[{source:"说明书",triple:"低分子量肝素钠 REQUIRES 剂量监测"}],missing:"透析抗凝剂量直接证据"},
{task_id:"t3",issue:"钾钙磷与CKD-MBD",fact:"血磷1.81",judgment:"血磷偏高，关注 CKD-MBD。",risk:"中",risk_key:"medium",pubmed_count:1,pdf_count:1,top_evidence:[],missing:"PTH；血钙"},
{task_id:"t4",issue:"血管通路",fact:"自体内瘘",judgment:"维持内瘘功能监测。",risk:"低",risk_key:"low",pubmed_count:1,pdf_count:1,top_evidence:[],missing:"内瘘血流量"},
{task_id:"t6",issue:"糖尿病/合并症",fact:"2型糖尿病",judgment:"心血管风险升高，综合管理。",risk:"中",risk_key:"medium",pubmed_count:2,pdf_count:1,top_evidence:[],missing:"血糖谱"}]};

let FLOW;
try{const raw=document.getElementById('flow-data').textContent.trim();const p=raw?JSON.parse(raw):null;FLOW=(p&&p.tasks&&p.tasks.length)?p:DEFAULT_DEMO;}catch(e){FLOW=DEFAULT_DEMO;}
if(!FLOW||!FLOW.tasks||!FLOW.tasks.length)FLOW=DEFAULT_DEMO;

const $=id=>document.getElementById(id);
const esc=s=>String(s==null?'':s).replace(/[&<>"]/g,c=>({'&':'&amp;','<':'&lt;','>':'&gt;','"':'&quot;'}[c]));
const cut=(s,n)=>{s=String(s==null?'':s);return s.length<=n?s:s.slice(0,n-1)+'…';};
const reps=()=>FLOW.tasks.filter(t=>t.representative).slice(0,3);

const AGENTS=[
 {nm:'病例解析',en:'Clinical Parser',doing:'从透析前病历里抽取诊断、化验、透析参数与用药',dwell:5200},
 {nm:'实体链接',en:'Entity Linker',doing:'把病例概念对齐到 PubMed 与说明书两套异构图谱',dwell:5000},
 {nm:'Query 规划',en:'Query Planner',doing:'把链接到的实体按临床主题组织成 6 个可检索问题',dwell:5000},
 {nm:'证据检索',en:'Evidence Retriever',doing:'每个问题在两套图谱里分别游走、召回证据',dwell:9000},
 {nm:'证据融合',en:'Fusion Agent',doing:'把两套图谱的证据按问题汇流、合并，形成决策依据',dwell:9000},
 {nm:'决策板',en:'Decision Board',doing:'对齐患者事实、判断、来源、缺失与风险，输出决策板',dwell:6500},
];
const N=AGENTS.length;

/* ---------- 静态构建 ---------- */
function fillHeader(){
  $('m-pm').textContent=FLOW.meta.pubmed_entity_count;
  $('m-pd').textContent=FLOW.meta.pdf_entity_count;
  $('m-hi').textContent=FLOW.meta.high_risk_count;
  if(FLOW.meta.llm_active){$('llm').classList.add('on');$('llm-t').textContent='LLM 已启用 · '+esc(FLOW.meta.model);}
  // pipeline
  const pl=$('pipeline');pl.innerHTML='';
  AGENTS.forEach((a,i)=>{const d=document.createElement('div');d.className='ag';d.id='ag'+i;
    d.innerHTML='<div class="num"><i>'+(i+1)+'</i></div><div class="nm"><b>'+esc(a.nm)+'</b><span>'+esc(a.en)+'</span></div>';
    pl.appendChild(d);});
  // captions
  for(let i=0;i<N;i++){const c=$('cap'+i+'d');if(c)c.textContent='正在做：'+AGENTS[i].doing;}
  // scenebar
  const sb=$('scenebar');sb.innerHTML='';
  AGENTS.forEach((a,i)=>{const s=document.createElement('div');s.className='seg';s.dataset.i=i;
    s.innerHTML='<div class="tk"><div class="fl"></div></div><div class="lb">0'+(i+1)+' '+esc(a.nm)+'</div>';
    s.addEventListener('click',()=>{setPlay(false);go(i);});sb.appendChild(s);});
}

/* L1 病例解析：原文高亮 + 事实卡 */
let l1marks=[],l1items=[];
function buildL1(){
  // facts
  const fb=$('facts');fb.innerHTML='';l1items=[];
  (FLOW.facts||[]).forEach(g=>{
    if(!g.items||!g.items.length)return;
    const w=document.createElement('div');w.className='fgrp reveal';
    let h='<div class="gl">'+esc(g.group)+'</div>';
    g.items.forEach(it=>{const num=it.k&&/[0-9]/.test(String(it.v));
      h+='<span class="fitem">'+(it.k?'<span class="k">'+esc(it.k)+'</span>':'')+'<span class="v'+(num?' num':'')+'">'+esc(it.v)+'</span></span>';});
    w.innerHTML=h;fb.appendChild(w);l1items.push(w);
  });
  // paper with marks: 高亮 facts 的 value 在原文里的出现
  const txt=String(FLOW.meta.case_excerpt||'');
  const vals=[];(FLOW.facts||[]).forEach(g=>(g.items||[]).forEach(it=>{const v=String(it.v).replace(/\s*[a-zA-Z/%]+$/,'').trim();if(v&&v.length>=1)vals.push(String(it.v).trim());if(v&&v!==String(it.v).trim())vals.push(v);}));
  let html='',i=0;
  while(i<txt.length){
    let hit=null;
    for(const v of vals){if(v&&txt.substr(i,v.length)===v){if(!hit||v.length>hit.length)hit=v;}}
    if(hit){html+='<mark>'+esc(hit)+'</mark>';i+=hit.length;}
    else{html+=esc(txt[i]);i++;}
  }
  $('paper-body').innerHTML=html;
  l1marks=Array.from($('paper-body').querySelectorAll('mark'));
}
function enterL1(){
  l1items.forEach((w,i)=>w.classList.remove('in'));
  l1marks.forEach(m=>m.classList.remove('hot'));
  l1items.forEach((w,i)=>setTimeout(()=>w.classList.add('in'),200+i*420));
  l1marks.forEach((m,i)=>setTimeout(()=>m.classList.add('hot'),400+i*260));
}

/* L2 实体链接 */
let l2nodes={mids:[],sides:[],wires:[]};
function buildL2(){
  const host=$('l2');Array.from(host.querySelectorAll('.ent')).forEach(e=>e.remove());
  const sv=$('link-wires');sv.innerHTML='';
  const links=(FLOW.entities.links||[]).slice(0,8);
  const node=(name,xPct,yPct,cls)=>{const d=document.createElement('div');d.className='ent '+cls;d.style.left=xPct+'%';d.style.top=yPct+'%';
    d.innerHTML='<div class="chip">'+esc(cut(name,18))+'</div>';host.appendChild(d);return {el:d,xPct,yPct,name};};
  const wire=(a,b,cls)=>{const ln=document.createElementNS('http://www.w3.org/2000/svg','line');ln.setAttribute('class',cls);sv.appendChild(ln);return {ln,a,b};};
  const mids=[],sides=[],wires=[];const n=links.length;
  // 每行一个病例概念：中央=case_term，左=它的 PubMed 节点，右=它的说明书节点；只连真实对应。
  links.forEach((lk,i)=>{
    const y=15 + (n<=1?32:64*i/(n-1));
    const m=node(lk.case_term,50,y,'mid');mids.push(m);
    if(lk.pubmed){const l=node(lk.pubmed,16,y,'pm');sides.push(l);wires.push(wire(m,l,'pm'));}
    if(lk.pdf){const r=node(lk.pdf,84,y,'pd');sides.push(r);wires.push(wire(m,r,'pd'));}
  });
  l2nodes={mids,sides,wires};
}
function placeL2wires(){
  const host=$('l2');const W=host.clientWidth,H=host.clientHeight;
  (l2nodes.wires||[]).forEach(({ln,a,b})=>{const x1=a.xPct/100*W,y1=a.yPct/100*H,x2=b.xPct/100*W,y2=b.yPct/100*H;
    ln.setAttribute('x1',x1);ln.setAttribute('y1',y1);ln.setAttribute('x2',x2);ln.setAttribute('y2',y2);
    const len=Math.hypot(x2-x1,y2-y1);ln.style.strokeDasharray=len;ln.style.strokeDashoffset=len;});
}
function enterL2(){
  placeL2wires();
  const mids=l2nodes.mids||[],sides=l2nodes.sides||[],wires=l2nodes.wires||[];
  [...mids,...sides].forEach(o=>o.el.classList.remove('in'));
  wires.forEach(w=>w.ln.classList.remove('in'));
  // 病例概念逐个出现，然后向两侧图谱连线、点亮对应节点
  mids.forEach((o,i)=>setTimeout(()=>o.el.classList.add('in'),120+i*150));
  setTimeout(()=>{
    sides.forEach((o,i)=>setTimeout(()=>o.el.classList.add('in'),i*110));
    wires.forEach((w,i)=>setTimeout(()=>w.ln.classList.add('in'),i*110));
  },Math.max(1,mids.length)*150+300);
}

/* L3 Query 规划 */
let l3cards=[];
function buildL3(){
  const g=$('qgrid');g.innerHTML='';l3cards=[];
  FLOW.tasks.forEach((t,i)=>{const c=document.createElement('div');c.className='qcard reveal'+(t.representative?' rep':'');
    c.innerHTML='<div class="qn">QUERY '+(i+1)+(t.representative?' · 重点':'')+'</div><h4>'+esc(t.title||t.issue)+'</h4>'+
      '<div class="q">'+esc(cut(t.question,46))+'</div><div class="foci">'+(t.focus||[]).slice(0,4).map(f=>'<span>'+esc(cut(f,18))+'</span>').join('')+'</div>';
    g.appendChild(c);l3cards.push(c);});
}
function enterL3(){l3cards.forEach(c=>c.classList.remove('in'));l3cards.forEach((c,i)=>setTimeout(()=>c.classList.add('in'),120+i*200));}

/* L4 双图谱检索：子步进 representative */
function radialPlace(svgPane, centerName, edges, side){
  const pane=svgPane;const W=pane.clientWidth,H=pane.clientHeight;const cx=side<0?W*0.66:W*0.34,cy=H*0.5;
  const sv=pane.querySelector('svg');sv.innerHTML='';Array.from(pane.querySelectorAll('.gnode')).forEach(n=>n.remove());
  const mk=(x,y,name,cls,rel)=>{const d=document.createElement('div');d.className='gnode '+cls;d.style.left=x+'px';d.style.top=y+'px';
    d.innerHTML=(rel?'<div class="rel">'+esc(rel)+'</div>':'')+'<div class="dot"></div><div class="nl">'+esc(cut(name,16))+'</div>';pane.appendChild(d);return d;};
  const center=mk(cx,cy,centerName,'center',null);
  const items=edges.slice(0,5);const nodes=[center];const lines=[];
  const R=Math.min(W*0.52,H*0.42);
  const baseAng=side<0?Math.PI:0, spread=Math.PI*0.95;
  items.forEach((e,i)=>{
    const ang=baseAng + ((items.length<=1?0:(i/(items.length-1)-0.5))*spread)*(side<0?-1:1);
    const x=cx+R*Math.cos(ang), y=cy+R*Math.sin(ang);
    const node=mk(x,y,e.o||e.s||'',cls(side),e.p);
    const ln=document.createElementNS('http://www.w3.org/2000/svg','line');
    ln.setAttribute('x1',cx);ln.setAttribute('y1',cy);ln.setAttribute('x2',x);ln.setAttribute('y2',y);
    const len=Math.hypot(x-cx,y-cy);ln.style.strokeDasharray=len;ln.style.strokeDashoffset=len;sv.appendChild(ln);
    nodes.push(node);lines.push(ln);});
  function cls(s){return '';}
  // reveal
  setTimeout(()=>center.classList.add('in'),60);
  nodes.slice(1).forEach((nd,i)=>setTimeout(()=>nd.classList.add('in'),360+i*220));
  lines.forEach((ln,i)=>setTimeout(()=>ln.classList.add('in'),420+i*220));
  if(!items.length){const d=mk(cx,cy+R*0.7,'本图谱未召回直接证据','',null);d.querySelector('.dot').style.borderStyle='dashed';setTimeout(()=>d.classList.add('in'),360);}
}
function showL4(idx){
  const rs=reps();if(!rs.length)return;const t=rs[idx%rs.length];
  $('l4q').textContent=t.title+'　'+cut(t.question,30);
  const center=(t.focus&&t.focus[0])||t.title;
  radialPlace($('pane-pm'),center,t.pubmed_edges||[],-1);
  radialPlace($('pane-pd'),center,t.pdf_edges||[],1);
  const otherP=FLOW.meta.raw_pubmed, otherD=FLOW.meta.raw_pdf;
  $('l4others').innerHTML='两套图谱原始召回合计　PubMed <b>'+otherP+'</b> 条 · 说明书/指南 <b>'+otherD+'</b> 条　（动画聚焦 '+rs.length+' 个代表问题演示）';
}

/* L5 融合汇流：子步进 */
function showL5(idx){
  const rs=reps();if(!rs.length)return;const t=rs[idx%rs.length];
  const row=(FLOW.board||[]).find(b=>b.task_id===t.task_id)||{};
  $('l5q').textContent=t.title+'　'+cut(t.question,30);
  const railPM=$('rail-pm'),railPD=$('rail-pd');
  railPM.querySelectorAll('.ecard').forEach(e=>e.remove());
  railPD.querySelectorAll('.ecard').forEach(e=>e.remove());
  const pmE=(t.pubmed_edges||[]).slice(0,3), pdE=(t.pdf_edges||[]).slice(0,3);
  function card(rail,e){const d=document.createElement('div');d.className='ecard';
    d.innerHTML='<div class="tri">'+esc(cut((e.s||'')+' '+(e.p||'')+' '+(e.o||''),40))+'</div><div class="src">'+esc(e.tier||'')+'</div>';rail.appendChild(d);return d;}
  const pmCards=pmE.map(e=>card(railPM,e)), pdCards=pdE.map(e=>card(railPD,e));
  if(!pmE.length){const d=document.createElement('div');d.className='ecard';d.innerHTML='<div class="tri" style="color:var(--muted)">本路未召回直接证据</div>';railPM.appendChild(d);pmCards.push(d);}
  if(!pdE.length){const d=document.createElement('div');d.className='ecard';d.innerHTML='<div class="tri" style="color:var(--muted)">本路未召回直接证据</div>';railPD.appendChild(d);pdCards.push(d);}
  // hub
  const hub=$('fhub');const rk=row.risk_key||t.risk_key||'info';
  const merged=(row.top_evidence||[]).slice(0,4);
  hub.innerHTML='<div class="risk risk-'+rk+'">风险 '+esc(row.risk||t.risk||'—')+'</div>'+
    '<div class="judge">'+esc(cut(row.judgment||t.question,160))+'</div>'+
    '<div class="merged" id="merged"></div>';
  const mh=$('merged');
  merged.forEach(e=>{const isPdf=/pdf|说明书|guideline|label|指南/i.test(e.source||'');
    const m=document.createElement('div');m.className='m';m.innerHTML='<i class="'+(isPdf?'pd':'pm')+'"></i><span>'+esc(cut(e.triple,42))+'</span>';mh.appendChild(m);});
  if(!merged.length){const m=document.createElement('div');m.className='m';m.innerHTML='<span style="color:var(--muted)">本问题以缺失信息与安全边界为主，未强行给出代表证据。</span>';mh.appendChild(m);}
  // animate
  setTimeout(()=>{pmCards.forEach((c,i)=>setTimeout(()=>c.classList.add('in'),i*260));
                  pdCards.forEach((c,i)=>setTimeout(()=>c.classList.add('in'),i*260));},120);
  setTimeout(()=>{mh.querySelectorAll('.m').forEach((m,i)=>setTimeout(()=>m.classList.add('in'),i*300));},Math.max(pmCards.length,pdCards.length)*260+500);
}

/* L6 决策板 */
let l6rows=[];
function buildL6(){
  const host=$('l6');host.innerHTML='';l6rows=[];
  (FLOW.board||[]).forEach(r=>{const d=document.createElement('div');d.className='drow risk-'+(r.risk_key||'info');
    d.innerHTML='<div class="issue">'+esc(r.issue)+'</div>'+
      '<div class="fact">'+esc(cut(r.fact,60))+'</div>'+
      '<div class="judge">'+esc(cut(r.judgment,90))+'</div>'+
      '<div class="src"><span class="s pm">PubMed '+(r.pubmed_count||0)+'</span><span class="s pd">说明书 '+(r.pdf_count||0)+'</span></div>'+
      '<div class="rb risk-'+(r.risk_key||'info')+'">'+esc(r.risk||'—')+'</div>';
    d.style.opacity='0';d.style.transform='translateY(10px)';d.style.transition='opacity .5s,transform .5s';
    host.appendChild(d);l6rows.push(d);});
}
function enterL6(){l6rows.forEach(d=>{d.style.opacity='0';d.style.transform='translateY(10px)';});
  l6rows.forEach((d,i)=>setTimeout(()=>{d.style.opacity='1';d.style.transform='none';},150+i*230));}

/* ---------- 场景切换 + 计时 ---------- */
let state={s:0,playing:true,t0:0,sub:-1};
function setPipeline(s){for(let i=0;i<N;i++){const el=$('ag'+i);if(!el)continue;el.classList.toggle('active',i===s);el.classList.toggle('done',i<s);}}
function go(i,auto){
  state.s=Math.max(0,Math.min(N-1,i));state.t0=performance.now();state.sub=-1;
  document.querySelectorAll('.layer').forEach(l=>l.classList.toggle('on',+l.dataset.s===state.s));
  setPipeline(state.s);
  document.querySelectorAll('.seg').forEach((sg,k)=>{sg.classList.toggle('active',k===state.s);sg.classList.toggle('done',k<state.s);sg.querySelector('.fl').style.width=k<state.s?'100%':'0';});
  const s=state.s;
  if(s===0)enterL1();else if(s===1)enterL2();else if(s===2)enterL3();
  else if(s===3){showL4(0);state.sub=0;}
  else if(s===4){showL5(0);state.sub=0;}
  else if(s===5)enterL6();
}
function subCount(s){return (s===3||s===4)?Math.max(1,reps().length):1;}
function tick(now){
  if(state.playing){
    const dw=AGENTS[state.s].dwell;const el=now-state.t0;
    const seg=document.querySelectorAll('.seg')[state.s];if(seg)seg.querySelector('.fl').style.width=Math.min(100,el/dw*100)+'%';
    const sc=subCount(state.s);
    if(sc>1){const si=Math.min(sc-1,Math.floor(el/(dw/sc)));if(si!==state.sub){state.sub=si;if(state.s===3)showL4(si);else if(state.s===4)showL5(si);}}
    if(el>=dw){if(state.s<N-1)go(state.s+1,true);else{state.playing=false;pb();}}
  }
  requestAnimationFrame(tick);
}
function setPlay(p){state.playing=p;if(p){if(state.s===N-1)go(0);state.t0=performance.now();}pb();}
function pb(){$('b-play').textContent=state.playing?'❚❚':'▶';}

function relayout(){placeL2wires();if(state.s===3)showL4(Math.max(0,state.sub));}

function init(){
  fillHeader();buildL1();buildL2();buildL3();buildL6();
  const hp=new URLSearchParams((location.hash||'').replace(/^#/,''));
  if(hp.get('still')==='1'){const st=document.createElement('style');st.textContent='*{transition-duration:0s !important;animation-duration:0s !important;}';document.head.appendChild(st);}
  const ss=Math.max(0,Math.min(N-1,parseInt(hp.get('scene')||'0',10)||0));
  go(ss);
  if(hp.get('autoplay')==='0')state.playing=false;
  $('b-play').addEventListener('click',()=>setPlay(!state.playing));
  $('b-next').addEventListener('click',()=>{setPlay(false);go(state.s+1);});
  $('b-prev').addEventListener('click',()=>{setPlay(false);go(state.s-1);});
  $('b-restart').addEventListener('click',()=>{go(0);setPlay(true);});
  document.addEventListener('keydown',e=>{if(e.code==='Space'){e.preventDefault();setPlay(!state.playing);}else if(e.code==='ArrowRight'){setPlay(false);go(state.s+1);}else if(e.code==='ArrowLeft'){setPlay(false);go(state.s-1);}});
  let rt;window.addEventListener('resize',()=>{clearTimeout(rt);rt=setTimeout(relayout,160);});
  state.t0=performance.now();requestAnimationFrame(tick);pb();
}
window.addEventListener('load',init);


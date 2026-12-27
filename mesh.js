const $ = id => document.getElementById(id);
const pct = value => (100*value).toFixed(1)+'%';
const money = n => '₹'+(n/100).toFixed(2);
const table = (head, rows) => '<table><tr>'+head.map(x=>'<th>'+x+'</th>').join('')+
  '</tr>'+rows.map(row=>'<tr>'+row.map(x=>'<td>'+x+'</td>').join('')+'</tr>').join('')+'</table>';
const roles = {'net-sales':'Sales analyst',refer:'Referral partner',audit:'Independent auditor',plan:'Planner',review:'Test account'};
const colors = {active:'#62e4be',audit:'#92b5ff',bad:'#ff9486',edge:'#617795',other:'#a7b7d0'};
const narrow=matchMedia('(max-width:580px)');
const layout = () => narrow.matches ? {
 Atlas:[80,227],Nova:[237,75],'Nova-Test':[237,75],Iris:[106,386],Orion:[302,391],
 Vega:[80,518],Luna:[62,65],Sentinel:[355,221],Echo:[388,49],Echo2:[273,524]
} : ({Atlas:[135,190],Nova:[360,76],'Nova-Test':[360,76],Iris:[327,303],
  Orion:[555,296],Vega:[125,325],Luna:[115,63],Sentinel:[680,128],Echo:[520,52],Echo2:[725,300]});
let dirty=false;
let r, decision, focus, index, positions=layout(), zoom=1, drag, busy=false, timer, playing=false, generation=0;
const graph=$('network');
function draw(){
  const pick=decision?.selected.winner, path=pick?.path||[];
  const failed=r.events.filter(x=>x.kind==='Rejected' && x.attempt<=index+1).map(x=>x.worker);
  const active=path.length===1?['Atlas',...path]:path;
  let lines=[],nodes=[];
  function line(a,b,color,style=''){
    const [x,y]=positions[a],[u,v]=positions[b],d=Math.max(1,Math.hypot(u-x,v-y));
    const dx=(u-x)/d,dy=(v-y)/d;
    lines.push('<line x1="'+(x+dx*31)+'" y1="'+(y+dy*31)+'" x2="'+(u-dx*34)+'" y2="'+(v-dy*34)+
      '" stroke="'+colors[color]+'" stroke-width="'+(color==='edge'?1.8:3)+'" marker-end="url(#'+color+')" '+style+'/>');
  }
  for(const e of r.edges)line(e.source,e.target,'edge');
  for(let i=1;i<active.length;i++)line(active[i-1],active[i],failed.includes(active[i])?'bad':'active',playing?'class="flow"':'');
  if(pick)line(pick.name,'Sentinel','audit','stroke-dasharray="5 6"');
  for(const e of r.events){
    if(e.target)line(e.test_actor,e.target,'bad','stroke-dasharray="3 6"');
    if(e.kind==='Rejected' && e.attempt<=index+1){
      const rejected=r.decisions[e.attempt-1].selected.winner.path;
      const route=rejected.length===1?['Atlas',...rejected]:rejected;
      for(let j=1;j<route.length;j++)line(route[j-1],route[j],'bad');
    }
  }
  for(const p of r.profiles){
    const n=p.name,[x,y]=positions[n];
    const color=colors[failed.includes(n)||p.skill==='review'?'bad':n==='Sentinel'?'audit':active.includes(n)?'active':'other'];
    const label=p.skill==='net-sales'?pct(p.score):({plan:'Planner',refer:'Bridge',audit:'Audit',review:'Test'})[p.skill];
    nodes.push('<g class="node" tabindex="0" role="button" aria-label="Inspect '+n+'" data-name="'+n+'" transform="translate('+x+' '+y+')">'+
      '<circle class="halo" r="31" fill="#0b1422" stroke="'+color+'" stroke-opacity="'+(focus===n?1:.25)+'" stroke-width="'+(focus===n?3:1.5)+'"/>'+
      '<circle r="24" fill="'+color+'" fill-opacity=".16" stroke="'+color+'"/>'+
      '<text y="6" font-size="18" font-weight="700" fill="'+color+'">'+n.slice(0,2).toUpperCase()+'</text>'+
      '<text y="51" font-size="16" fill="#eef4ff" font-weight="600">'+n+'</text>'+
      '<text y="69" font-size="14" fill="'+color+'">'+label+'</text></g>');
  }
  graph.innerHTML='<defs>'+Object.entries(colors).map(([id,c])=>'<marker id="'+id+'" viewBox="0 0 10 10" refX="9" refY="5" markerWidth="5" markerHeight="5" orient="auto"><path d="M0 0 L10 5 L0 10Z" fill="'+c+'"/></marker>').join('')+'</defs>'+lines.join('')+nodes.join('');
  const W=narrow.matches?448:800,H=narrow.matches?610:400;
  graph.style.aspectRatio=W+'/'+H;
  const [cx,cy]=positions[focus]||[W/2,H/2],w=W/zoom,h=H/zoom;
  graph.setAttribute('viewBox',[Math.max(0,Math.min(W-w,cx-w/2)),Math.max(0,Math.min(H-h,cy-h/2)),w,h].join(' '));
}
function inspect(){
  const p=r.profiles.find(item=>item.name===focus);
  const candidate=decision.selected.candidates.find(c=>c.name===focus);
  const fallback=decision.without[focus];
  const notes=r.events.filter(e=>e.worker===focus && e.diagnosis && e.attempt===index+1);
  const links=r.edges.filter(e=>[e.source,e.target].includes(focus)).map(e=>e.source+' → '+e.target+' × '+e.count);
  $('detail').innerHTML='<h3>'+focus+'</h3><p>'+roles[p.skill]+' · Owner '+p.owner+' · '+p.permission+'</p>'+
    '<div class="stats"><div><small>TRUST NOW</small><strong>'+pct(p.score)+'</strong></div><div><small>VERDICTS</small><strong>'+p.count+'</strong></div></div>'+
    (candidate?'<b>Tier '+candidate.tier+' · '+pct(candidate.predicted)+' estimated success</b><p>At selection · '+(candidate.seen?candidate.successes+' of '+candidate.seen+' verified tasks succeeded in this context. ':'No prior tasks in this context. ')+'Calibration prior '+pct(candidate.prior)+'.</p>':'<p>'+(decision.selected.excluded[focus]||'Outside this selection')+'</p>')+
    notes.map(e=>'<div class="note">'+e.diagnosis+' · Updated estimate '+pct(e.posterior.predicted)+'.</div>').join('')+
    (Object.hasOwn(decision.without,focus)?'<div class="note">Without '+focus+' → <b>'+(fallback?.name||'No eligible worker')+'</b><br>Same decision with this node removed.</div>':'')+
    '<p>Current relationships<br>'+(links.join('<br>')||'No verified links')+'</p>';
}
function selectAttempt(i,keep=false){
  const choices=r.preview?[...r.decisions,r.preview]:r.decisions;
  index=i;decision=choices[i];const pick=decision.selected.winner;
  if(!keep||!r.profiles.some(p=>p.name===focus))focus=pick?.name||'Atlas';
  $('attempt').innerHTML=choices.map((c,j)=>'<option value="'+j+'">'+(c===r.preview?'Preview':'Attempt '+(j+1))+'</option>').join('');
  $('attempt').value=i;
  $('path').textContent=pick?(decision===r.preview?'Preview':'Attempt '+(i+1))+' · Tier '+pick.tier+'  /  '+pick.path.join(' → '):'No eligible analyst';
  $('choices').innerHTML=table(['Agent','Tier','Trust','Estimate'],decision.selected.candidates.map(c=>[c.name,c.tier,pct(c.score),pct(c.predicted)]))+
    '<p>Without circles → <b>'+(decision.global_policy.winner?.name||'None')+'</b><br>Lifetime ranking → <b>'+(decision.lifetime?.name||'None')+'</b></p>'+
    '<details><summary>Eligibility and scoring</summary><p>Nearest tier first, then estimated success for this type of task. Two prior observations anchor the estimate. Scores here are frozen at selection.</p>'+
    Object.entries(decision.selected.excluded).map(([n,s])=>n+' · '+s).join('<br>')+'</details>';
  draw();inspect();
}
narrow.addEventListener('change',()=>{positions=layout();zoom=1;if(r)draw()});
function choose(n){focus=n;draw();inspect()}
graph.onpointerdown=e=>{
  const node=e.target.closest('.node');if(!node)return;
  drag=node.dataset.name;graph.setPointerCapture(e.pointerId);choose(drag);
};
graph.onpointermove=e=>{
  if(!drag)return;
  const point=new DOMPoint(e.clientX,e.clientY).matrixTransform(graph.getScreenCTM().inverse());
  positions[drag]=[Math.max(44,Math.min(narrow.matches?404:756,point.x)),Math.max(35,Math.min(narrow.matches?535:326,point.y))];draw();
};
graph.onlostpointercapture=graph.onpointerup=()=>drag=null;
graph.onkeydown=e=>{
  if(e.key==='Enter'||e.key===' '){
    e.preventDefault();choose(e.target.dataset.name);graph.querySelector('[data-name="'+focus+'"]').focus();
  }
};
$('plus').onclick=()=>{zoom=Math.min(2.5,zoom+.25);draw()};
$('minus').onclick=()=>{zoom=Math.max(1,zoom-.25);draw()};
$('fit').onclick=()=>{positions=layout();zoom=1;draw()};
$('attempt').onchange=()=>selectAttempt(Number($('attempt').value));
function timeline(e){
  const note=e.path?e.path.join(' → ')+' · auditor '+e.auditor+' · '+e.discovery_us+' µs':
    e.mismatches?e.worker+' '+pct(e.before)+' → '+pct(e.after)+' · '+e.diagnosis+' SQL '+money(e.expected_amount)+' · '+e.audit_us+' µs':
    e.target?e.test_actor+' → '+e.target+' · both scores unchanged':e.store?e.actor+' · '+e.tool+' · '+e.store+' · '+money(e.amount):e.excluded?'Excluded '+e.excluded:'';
  return '<div class="event"><small>'+String(e.seq).padStart(2,'0')+'</small><div><strong class="'+(e.mismatches?.length||e.target?'bad':'good')+'">'+e.kind+'</strong><p>'+note+'</p></div></div>';
}
function terminal(){return ['ACCEPTED','ABSTAINED','STOPPED'].includes(r?.state)}
function controls(){
  $('step').disabled=$('go').disabled=terminal()||playing||busy||dirty;
  $('plan').disabled=$('prompt').disabled=playing||busy||Boolean(r && ['WORK','VERIFY'].includes(r.state));
  for(const b of $('samples').children)b.disabled=$('plan').disabled;
  $('stop').disabled=terminal()||!r;
  $('next').disabled=$('standard').disabled=busy||dirty||!['ACCEPTED','ABSTAINED'].includes(r?.state);
}
function show(data){
  const same=data.run===r?.run;r=data;
  $('scenario').value=r.scenario;$('retry').checked=Boolean(r.retries);
  $('context').textContent=r.task.label.toUpperCase()+'   /   '+(r.segment.endsWith('refunds')?'WITH REFUNDS':'WITHOUT REFUNDS');
  $('status').textContent=r.state;
  if(r.events.length && !dirty)$('feedback').textContent='';
  const a=r.output;
  const amount=a?money(a.drop??a.amount):'';
  const change=r.task.kind==='decline'?' fell by ':r.task.kind==='growth'?' rose by ':' · ';
  const message=a?.store==='ALL'?'All stores · '+amount:
    a?.store==='NO_GROWTH'?'No store increased net sales':
    a?.store==='NO_DECLINE'?'No store declined in net sales':
    'Store '+a?.store+change+amount;
  $('result').textContent=a?'Verified · '+message:terminal()?'No result released':r.task.label;
  $('trace').innerHTML=r.events.map(timeline).join('')||'<p>Run the workflow or step through one decision at a time.</p>';
  $('trace').scrollTop=$('trace').scrollHeight;
  $('registry').innerHTML=table(['Agent','Owner','Skill','Permission','Verdicts','Trust'],r.profiles.map(p=>[p.name,p.owner,p.skill,p.permission,p.count,pct(p.score)]));
  const latest=r.decisions.length-(r.preview?0:1);
  selectAttempt(latest,same&&latest===index);
}
async function send(path,body){
  const mark=generation;busy=true;controls();
  try{
    const res=await fetch('/'+path,{method:'POST',body,headers:{'X-TrustMesh':'local'}});
    if(!res.ok)throw Error(res.status);
    const data=await res.json();
    if(mark===generation){
      $('error').textContent='';
      if(data.clarify){dirty=true;$('feedback').textContent='Please clarify · '+data.clarify+' Previous task unchanged.';return}
      if(path.startsWith('reset/')){
        dirty=false;
        if(!body)$('prompt').value='';
        $('feedback').textContent=body?'Interpreted as '+data.task.label+'. Check the preview, then select Run.':'';
      }
      show(data)
    }
  }catch(e){playing=false;$('error').textContent='Request failed. Reload the console to sync with the local server.';console.error(e)}
  finally{if(mark===generation){busy=false;controls()}}
}
function halt(){clearTimeout(timer);playing=false;generation++}
function reset(){halt();positions=layout();zoom=1;send('reset/'+$('scenario').value+'/'+Number($('retry').checked))}
async function tick(){const current=generation;await send('step');if(current!==generation)return;
  if(!terminal()&&playing)timer=setTimeout(tick,1100);else{playing=false;controls();draw()}}
$('go').onclick=()=>{playing=true;tick()};$('step').onclick=()=>send('step');
$('stop').onclick=()=>{halt();send('stop')};$('reset').onclick=$('retry').onchange=$('scenario').onchange=reset;
$('next').onclick=()=>send('next/refunds');$('standard').onclick=()=>send('next/standard');
function tab(lab){$('bench').hidden=!lab;$('desk').hidden=lab;$('lab').className=lab?'active':'';$('live').className=lab?'':'active'}
$('lab').onclick=()=>tab(true);$('live').onclick=()=>tab(false);
fetch('/summary').then(r=>r.json()).then(rows=>$('comparison').innerHTML=table(['Condition','Policy','Correct','Wrong','Withheld','Avg attempts'],rows.map(r=>[r.condition,({A:'Global',B:'Social',C:'Global + retry',D:'Social + retry'})[r.policy],r.correct+'/'+r.n,r.wrong,r.abstained,r.attempts])));
fetch('/learning').then(r=>r.json()).then(data=>{
  for(const [mode,rows] of Object.entries(data)){
    const label=document.createElement('h3');label.textContent=mode+' · '+rows.filter(x=>!x.first_ok).length+' first-choice errors';
    const strip=document.createElement('div');strip.className='strip';
    rows.forEach((x,i)=>{
      const button=document.createElement('button');button.textContent=i+1;button.className=x.first_ok?'':'miss';
      button.title=mode+' · Case '+(i+1)+' · '+x.context+' · '+x.worker+' · '+x.attempts+' attempt(s)';
      button.onfocus=button.onmouseenter=button.onclick=()=>$('explain').textContent=button.title;
      strip.append(button);
    });
    $('series').append(label,strip);
  }
  $('explain').textContent='Coral marks a failed first choice. Both policies completed all 14 tasks after recovery.';
});
const examples=[
  ['Decline','Which store had the largest drop in net sales?'],
  ['Growth','Where did net sales rise the most?'],
  ['Sales leader','Which store led in week 2 sales?'],
  ['Refund leader','Who refunded the most in week 1?'],
  ['Total sales','What were total net sales for week 2?'],
  ['Total refunds','How much was refunded in week 2?']
];
function edit(){
  dirty=true;
  $('feedback').textContent='Preview to start a fresh case. This clears the current history.';
  controls();
}
for(const [name,text] of examples){
  const b=document.createElement('button');b.type='button';b.textContent=name;
  b.onclick=()=>{$('prompt').value=text;edit();$('prompt').focus()};
  $('samples').append(b);
}
$('prompt').oninput=edit;
$('ask').onsubmit=e=>{
  e.preventDefault();
  if($('plan').disabled)return;
  halt();
  send('reset/'+$('scenario').value+'/'+Number($('retry').checked),$('prompt').value);
};
fetch('/validation').then(v=>v.json()).then(v=>{
  $('validation').innerHTML='<strong>'+v.exact+' / '+v.prompts.length+' matching interpretations · '+v.false_accept+' false acceptances</strong>'+
    table(['Condition','Runs','Correct','Wrong','Withheld','Attempts'],Object.entries(v.cases).map(([name,x])=>[name,x.runs,x.correct||0,x.wrong||0,x.withheld||0,x.attempts]));
  $('language').innerHTML=table(['Question','Expected','Observed'],v.prompts.map(x=>[x.question||'(blank)',x.expected,x.actual]));
});
send('state');

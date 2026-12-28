// Simple view shares the live run, step timer and Stop action with the graph.
const attackNames={'impersonation':'Impersonation','fake-reviews':'Fake reviews','bad-work':'Bad work'};
const rupees=value=>(value/100).toLocaleString('en-IN',{maximumFractionDigits:2});
const cells=()=>[...$('entries').querySelectorAll('input')];
let edited=false,thinking=false;
function displayAnswer(output){
  if(output.drop!==undefined)return output.drop===0?'No store lost sales':'Store '+output.store+' lost ₹'+rupees(output.drop);
  if(output.store==='NO_GROWTH')return 'No store grew';
  const who=output.store==='ALL'?'All stores':'Store '+output.store;
  return who+(r.task.kind==='growth'?' gained ':' · ')+'₹'+rupees(output.amount);
}
function fillLedger(rows){
  $('entries').innerHTML=rows.map(([,store,week,gross,refund])=>{
    const field=(label,n)=>'<td><input type="number" inputmode="decimal" required min="0" max="999999.99" step="0.01" aria-label="Store '+store+' week '+week+' '+label+'" value="'+n/100+'"></td>';
    return '<tr><th>'+store+'</th><td>'+week+'</td>'+field('sales',gross)+field('refunds',refund)+'<td>'+rupees(gross-refund)+'</td></tr>';
  }).join('');
  edited=false;
}
function simpleControls(){
  const locked=busy||playing||!r;
  for(const b of document.querySelectorAll('#sheet input,#calculate,#restore,[data-case],#advanced,#backSimple'))b.disabled=locked;
  $('openCSV').disabled=locked;
  $('request').disabled=locked||!$('useModel').checked;
  $('cancelRun').disabled=!r||(!playing&&(terminal()||edited||!r.events.length));
}
function simpleReport(){
  if(!r)return;
  $('askLocal').hidden=!r.model;
  $('easy').querySelector('h1').textContent=r.model&&$('useModel').checked?'Ask about your sales ledger':'Which store lost the most sales?';
  $('localName').textContent=r.model||'';
  $('basicNotice').hidden=Boolean(r.model);
  if(!r.inference&&r.task.kind!=='decline'){
    $('desk').classList.remove('simple');
    return;
  }
  if(!edited)fillLedger(r.rows);
  const events=edited?[]:r.events;
  const first=events.find(e=>e.kind==='Partner selected');
  const proposed=events.filter(e=>e.kind==='Proposed result').at(-1);
  const checked=events.filter(e=>e.mismatches).at(-1);
  const rejected=events.find(e=>e.kind==='Rejected');
  const blocked=events.filter(e=>e.target);
  const output=edited?null:r.output;
  renderLedgerPreview(output);
  const state=edited?'DISCOVER':r.state;
  const active=r.decisions.at(-1)?.selected.winner;
  const name=edited?'Analyst':active?.name||r.preview?.selected.winner?.name||'Analyst';
  const mode=thinking?'Asking Qwen':!edited&&r.inference?'Local model':
    !edited&&attackNames[r.scenario]?'Scripted test':!edited&&r.events.length?'Rules only':
    r.model&&$('useModel').checked?'Qwen enabled':'Rules only';
  $('caseTitle').textContent=(!edited&&attackNames[r.scenario]||'Sales analysis')+'  ·  '+mode;
  $('outcome').textContent=output?displayAnswer(output):
    ({DISCOVER:rejected?'Finding a replacement…':playing?'Choosing an analyst…':'Ready to check the numbers',WORK:name+' is calculating…',VERIFY:'Checking the answer…',STOPPED:'Stopped · no result released',ABSTAINED:'No verified answer'})[state];
  $('decisionText').textContent=!edited&&r.inference?
      r.task.label+' · '+(r.inference.method==='split'?'Separate books + reconciliation':'Direct calculation')+
      ' · '+r.inference.model+' · '+(r.inference.elapsed_ms/1000).toFixed(1)+'s':'';
  $('callReport').textContent=!edited&&r.inference?.calls?
    r.inference.calls.map(c=>c.role+' → '+c.output.replaceAll('_',' ')+' ('+c.elapsed_ms+' ms)').join('   ·   '):'';
  const lines=[
    ['Atlas',first?'Chose '+first.name+' from '+['','previous partners','referrals','vetted analysts','the wider network'][first.tier]+'.':'Finds a qualified analyst using verified history.'],
    [name,proposed&&proposed.actor===name?'Reported ₹'+rupees(proposed.amount)+'.':(!edited&&r.inference?'Computes the selected metric.':'Subtracts refunds and compares both weeks.')],
    ['Sentinel',output?'Confirmed the result independently in SQL.':checked?.mismatches.length?'Rejected the calculation. '+checked.diagnosis:'Checks the original rows independently in SQL.']
  ];
  $('agents').innerHTML=lines.map(([actor,action],i)=>'<div><strong>'+actor+'</strong><span>'+action+'</span></div>').join('');
  const notes=[];
  if(blocked.length){
    const e=blocked[0];
    notes.push((e.kind==='Identity mismatch'?'Echo tried to act as '+e.target+'. The signature failed.':'Echo and Echo2 sent reviews for Luna, owned by the same group. Both lacked verified work.')+
      ' '+e.target+' stayed at '+pct(e.after)+' at refusal. '+blocked.map(a=>a.test_actor).join(' and ')+' gained no trust.');
  }
  if(rejected)notes.push(rejected.worker+' reported ₹'+rupees(events.find(e=>e.kind==='Proposed result').amount)+'. '+rejected.diagnosis+' Trust fell from '+pct(rejected.before)+' to '+pct(rejected.after)+'. '+(r.decisions.length>1?'Retry path: '+active.path.join(' → ')+'.':''));
  if(output)notes.push(checked.worker+' trust '+pct(checked.before)+' → '+pct(checked.after)+'.');
  $('verdict').textContent=notes.join(' ');
  $('breakdown').innerHTML=output?table([r.task.kind.startsWith('refund')?'Refunds':'Net sales','Week 1','Week 2','Change'],Object.entries(output.totals).sort().map(([s,[a,b]])=>[s,'₹'+rupees(a),'₹'+rupees(b),(b>a?'+':'')+rupees(b-a)])):'';
  $('download').hidden=edited||!events.length;
  $('people').innerHTML=table(['Name','Role','Owner','Allowed','Trust'],r.profiles.map(p=>[p.name,roles[p.skill],p.owner,p.permission,pct(p.score)]));
  $('editNote').textContent=edited?'Run analysis to check your changes.':terminal()?'Run finished. Edit a number or try a safeguard below.':playing?'Running locally. Stop before verification to cancel.':'Use sample data only. Each run starts with fresh history.';
}
$('entries').oninput=e=>{
  edited=true;
  const row=e.target.closest('tr');
  const [a,b]=[...row.querySelectorAll('input')].map(x=>x.valueAsNumber);
  row.lastChild.textContent=Number.isFinite(a-b)?rupees(Math.round((a-b)*100)):'—';
  simpleReport();simpleControls();
};
async function launchCase(scenario,start,values){
  if(busy||playing)return;
  $('request').value='Which store lost the most sales?';
  halt();edited=false;playing=start;positions=layout();zoom=1;
  const mark=generation;
  const ok=await send('reset/'+scenario+'/1',values||examples[0][1]);
  if(!ok||generation!==mark||!start)return;
  if(matchMedia('(max-width:900px)').matches)document.querySelector('.report').scrollIntoView({block:'center'});
  tick();
}
$('sheet').onsubmit=e=>{
  e.preventDefault();
  const fields=cells().map(x=>Math.round(x.valueAsNumber*100));
  if(r.model&&$('useModel').checked)return askModel(fields);
  launchCase('normal',true,fields);
};
$('restore').onclick=()=>launchCase('normal',false);
$('cancelRun').onclick=()=>{
  if(!thinking)return $('stop').click();
  halt();thinking=false;edited=true;
  send('stop').then(()=>{$('outcome').textContent='Planning cancelled';});
};
for(const b of document.querySelectorAll('[data-case]'))b.onclick=()=>launchCase(b.dataset.case,true);
$('advanced').onclick=()=>{
  $('desk').classList.remove('simple');
  workspaceView('live');
  $('prompt').value='';
  if(edited)$('feedback').textContent='This view shows the last run. Your edits are waiting in Simple view.';
  draw();
};
$('backSimple').onclick=()=>{
  $('desk').classList.add('simple');
  workspaceView('live');
  if((!r.inference&&r.task.kind!=='decline')||dirty||!['normal',...Object.keys(attackNames)].includes(r.scenario))launchCase('normal',false);
  else simpleReport();
};
$('request').oninput=$('useModel').onchange=()=>{
  edited=true;simpleReport();simpleControls();
};
async function askModel(fields){
  if(playing||busy)return;
  halt();const mark=generation;
  thinking=playing=edited=true;
  simpleReport();controls();
  $('outcome').textContent='Atlas is reading your question…';
  $('editNote').textContent='Local model working. Stop cancels the plan.';
  if(matchMedia('(max-width:900px)').matches)document.querySelector('.report').scrollIntoView({block:'center'});
  async function post(path,body){
    const response=await fetch(path,{method:'POST',headers:{'X-TrustMesh':'local','Content-Type':'application/json'},body});
    if(!response.ok)throw Error();
    return response.json();
  }
  try{
    const job=await post('/think',JSON.stringify({question:$('request').value,fields}));
    while(generation===mark){
      await new Promise(resolve=>setTimeout(resolve,180));
      if(generation!==mark)return;
      const data=await post('/apply/'+job.id);
      if(generation!==mark)return;
      if(data.pending)continue;
      thinking=false;
      if(data.clarify){
        playing=false;simpleReport();controls();
        $('outcome').textContent=data.clarify;
        return;
      }
      edited=dirty=false;positions=layout();zoom=1;
      show(data);controls();tick();return;
    }
  }catch{
    if(generation!==mark)return;
    thinking=playing=false;simpleReport();controls();
    $('outcome').textContent='Could not plan. Turn off Qwen or restart the app.';
  }
}

for(const btn of document.querySelectorAll('[data-proof]'))btn.onclick=async()=>{
  const out=$('proofRows'), buttons=document.querySelectorAll('[data-proof]');
  buttons.forEach(b=>b.disabled=true);
  out.textContent='Checking…';
  try{
    const resp=await fetch('/proof/'+btn.dataset.proof,{method:'POST',headers:{'X-TrustMesh':'local'}});
    const data=await resp.json();
    out.replaceChildren();
    for(const pair of data){
      const row=out.insertRow();
      for(const value of pair)row.insertCell().textContent=value;
    }
  }catch{out.textContent='Check failed. No result.'}
  finally{buttons.forEach(b=>b.disabled=false)}
};

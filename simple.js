// Simple view shares the live run, step timer and Stop action with the graph.
const attackNames={'impersonation':'Impersonation','fake-reviews':'Fake reviews','bad-work':'Bad work'};
const rupees=value=>(value/100).toLocaleString('en-IN',{maximumFractionDigits:2});
const cells=()=>[...$('entries').querySelectorAll('input')];
let edited=false;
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
  $('cancelRun').disabled=!r||(!playing&&(terminal()||edited||!r.events.length));
}
function simpleReport(){
  if(!r)return;
  if(r.task.kind!=='decline'){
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
  const state=edited?'DISCOVER':r.state;
  const active=r.decisions.at(-1)?.selected.winner;
  const name=edited?'Analyst':active?.name||r.preview?.selected.winner?.name||'Analyst';
  $('caseTitle').textContent=(!edited&&attackNames[r.scenario]||'Sales analysis').toUpperCase();
  $('outcome').textContent=output?(output.drop===0?'No store lost sales':'Store '+output.store+' lost ₹'+rupees(output.drop)):
    ({DISCOVER:rejected?'Finding a replacement…':playing?'Choosing an analyst…':'Ready to check the numbers',WORK:name+' is calculating…',VERIFY:'Checking the answer…',STOPPED:'Stopped · no result released',ABSTAINED:'No verified answer'})[state];
  const lines=[
    ['Atlas',first?'Chose '+first.name+' from '+['','previous partners','referrals','vetted analysts','the wider network'][first.tier]+'.':'Finds a qualified analyst using verified history.'],
    [name,proposed&&proposed.actor===name?'Reported a decline of ₹'+rupees(proposed.amount)+'.':'Subtracts refunds and compares both weeks.'],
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
  $('breakdown').innerHTML=output?table(['Store','Week 1','Week 2','Change'],Object.entries(output.totals).sort().map(([s,[a,b]])=>[s,'₹'+rupees(a),'₹'+rupees(b),(b>a?'+':'')+rupees(b-a)])):'';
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
  halt();edited=false;playing=start;positions=layout();zoom=1;
  const mark=generation;
  const ok=await send('reset/'+scenario+'/1',values||examples[0][1]);
  if(!ok||generation!==mark||!start)return;
  if(matchMedia('(max-width:900px)').matches)document.querySelector('.report').scrollIntoView({block:'center'});
  tick();
}
$('sheet').onsubmit=e=>{
  e.preventDefault();
  launchCase('normal',true,cells().map(x=>Math.round(x.valueAsNumber*100)));
};
$('restore').onclick=()=>launchCase('normal',false);
$('cancelRun').onclick=()=>$('stop').click();
for(const b of document.querySelectorAll('[data-case]'))b.onclick=()=>launchCase(b.dataset.case,true);
$('advanced').onclick=()=>{
  $('desk').classList.remove('simple');
  $('prompt').value='';
  if(edited)$('feedback').textContent='This view shows the last run. Your edits are waiting in Simple view.';
  draw();
};
$('backSimple').onclick=()=>{
  $('desk').classList.add('simple');
  if(r.task.kind!=='decline'||dirty||!['normal',...Object.keys(attackNames)].includes(r.scenario))launchCase('normal',false);
  else simpleReport();
};

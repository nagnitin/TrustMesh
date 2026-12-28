// Live tour. Each scene uses an isolated real Run, never a prefilled answer.
const scenes = [
  ['normal','Teamwork','Atlas discovers an analyst and an independent auditor.'],
  ['impersonation','Impersonation','Echo claims Nova’s assignment using a different signing key.'],
  ['fake-reviews','Fake reviews','Luna’s owner uses Echo and Echo2 to submit unsupported positive reviews.'],
  ['bad-work','Bad work','A familiar analyst omits refunds. Watch how Atlas responds to the verdict.'],
  ['all-fail','Safe failure','Both calculations are wrong. The network has one retry.']
];
let tour=null;
const isTour=()=>tour!==null;
function narrate(){
  if(!tour)return;
  const [key,title,opening]=scenes[tour.scene];
  const events=r.events, current=events.at(-1);
  const blocked=events.filter(e=>e.target);
  const rejected=events.find(e=>e.kind==='Rejected');
  let text=opening;
  if(current?.kind==='Partner selected'){
    text=current.path.join(' → ')+' · '+current.auditor+' independently checks the result. '+r.plan.reason;
  }
  if(current?.kind==='Proposed result'){
    text=current.actor+' proposes '+money(current.amount)+' for store '+current.store+'. Waiting for independent verification.';
  }
  if(blocked.length){
    const e=blocked[0];
    text=(key==='fake-reviews'?'Both reviews refused. No verified task backs either claim. ':'Signature mismatch. Echo cannot use Nova’s identity. ')+
      e.target+' stays at '+pct(e.before)+' at refusal. No attacker receives credit.';
    if(r.output)text+=' The legitimate task then succeeds.';
  }else if(current?.kind==='Reassign failed step'){
    text=rejected.worker+' rejected · '+pct(rejected.before)+' → '+pct(rejected.after)+'. '+rejected.diagnosis+' Atlas requests separate ledgers.';
  }else if(r.state==='ACCEPTED'){
    text=(rejected?'Recovered via '+r.decisions.at(-1).selected.winner.path.join(' → ')+'. ':'')+
      current.actor+' verified '+money(r.output.drop)+'. '+current.worker+' trust '+pct(current.before)+' → '+pct(current.after)+'.';
  }else if(r.state==='ABSTAINED'){
    text='Retry budget exhausted. No unverified result released.';
  }
  $('scene').textContent=(tour.scene+1)+' / '+scenes.length+'   ·   '+title;
  $('caption').textContent=text;
  $('progress').innerHTML=scenes.map((s,i)=>'<span class="'+(i<tour.scene?'past':i===tour.scene?'now':'')+'">'+s[1]+'</span>').join('');
}
function tourEnd(note){
  halt();tour=null;
  $('desk').classList.remove('touring');
  $('tourMessage').textContent=note;
  $('pause').textContent='Pause';
  controls();draw();
}
function scheduleTour(){
  if(!tour||tour.paused)return;
  const delay=terminal()?3700:r.events.length===0?2750:2300;
  timer=setTimeout(advanceTour,delay/Number($('speed').value));
}
async function advanceTour(){
  const session=tour;
  if(!session||session.paused||busy)return;
  if(session.start || terminal()){
    if(!session.start)session.scene++;
    if(session.scene===scenes.length){
      tourEnd('Tour complete · Five live scenarios finished. Inspect the final trace or replay.');
      return;
    }
    session.start=false;
    await send('reset/'+scenes[session.scene][0]+'/1',examples[0][1]);
  }else await send('step');
  if(tour!==session)return;
  if(!playing||r.scenario!==scenes[session.scene][0]||r.state==='STOPPED'){
    tourEnd('Playback interrupted. Check the local session.');return;
  }
  narrate();scheduleTour();
}
$('tour').onclick=()=>{
  if(busy||tour)return;
  halt();playing=true;positions=layout();zoom=1;
  tour={scene:0,start:true,paused:false};
  $('desk').classList.add('touring');
  $('tourMessage').textContent='';
  workspaceView("live");
  advanceTour();
};
$('pause').onclick=()=>{
  if(!tour)return;
  clearTimeout(timer);
  tour.paused=!tour.paused;
  $('pause').textContent=tour.paused?'Resume':'Pause';
  if(!tour.paused&&!busy)scheduleTour();
};
$('endTour').onclick=async()=>{
  if(!tour)return;
  tourEnd('Playback stopped. No further scenario will start.');
  await send('stop');
};

// Use committed evidence for all chart values and denominators.
const metrics = {
  first_errors:['First-choice errors','Lower is better'],
  correct:['Verified completions','Higher is better'],
  withheld:['Withheld answers','No answer released'],
  attempts:['Worker attempts','Includes retries']
};
const names={uniform:'Equal risk',specialists:'Stable specialties',reversal:'Specialties switch'};
function renderPolicies(data){
  const key=$('metric').value;
  const [title,hint]=metrics[key];
  $('hint').textContent=hint+' · 600 tasks per policy in each condition';
  const max=key==='attempts'?1200:600;
  $('policies').innerHTML=Object.entries(data).map(([id,row])=>{
    const baseline=row.lifetime[key], current=row.adaptive[key],delta=current-baseline;
    const bars=[['Lifetime',baseline],['Adaptive',current]].map(([label,value])=>
      '<div class="barrow"><span>'+label+'</span><div><i style="width:'+100*value/max+'%"></i></div><strong>'+value+'</strong></div>').join('');
    return '<section class="pair"><div class="row"><strong>'+names[id]+'</strong><small>'+'Change '+(delta>0?'+':'')+delta+'</small></div>'+bars+'</section>';
  }).join('');
  const sample=data[$('condition').value];
  $('seedRows').innerHTML=table(['Seed','Lifetime','Adaptive','Change'],sample.pairs.map(p=>[p.seed,p.lifetime[key],p.adaptive[key],p.adaptive[key]-p.lifetime[key]]));
  $('uncertainty').innerHTML=table(['Condition','Error reduction','Paired SE'],Object.entries(data).map(([id,x])=>[names[id],x.improvement_pp.toFixed(2)+' pp',x.paired_se_pp.toFixed(2)+' pp']));
}
function summaryCard(label,value,note){
  return '<div><small>'+label+'</small><strong>'+value+'</strong><span>'+note+'</span></div>';
}
async function loadLab(){
  const [streams, checks, summary, learning] = await Promise.all(['streams','validation','summary','learning'].map(async name=>{
    const res=await fetch('/'+name);if(!res.ok)throw Error(name);return res.json();
  }));
  $('condition').onchange=$('metric').onchange=()=>renderPolicies(streams);
  renderPolicies(streams);
  const cases=Object.values(checks.cases),sum=key=>cases.reduce((t,c)=>t+(c[key]||0),0);
  const byPolicy=p=>summary.filter(x=>x.policy===p).reduce((a,x)=>a+x.correct,0);
  const n=summary.filter(x=>x.policy==='D').reduce((a,x)=>a+x.n,0);
  $('cards').innerHTML=summaryCard('PROMPT CHECKS',checks.exact+' / '+checks.prompts.length,'Authored regression examples')+
    summaryCard('WRONG RELEASES',sum('wrong')+' / '+sum('runs'),sum('withheld')+' withheld in task checks')+
    summaryCard('RECOVERY LIFT','+'+Math.round((byPolicy('D')-byPolicy('B'))*100/n)+' pp','Social routing · retry on vs off');
  $('validation').innerHTML=table(['Condition','Runs','Correct','Wrong','Withheld','Attempts'],Object.entries(checks.cases).map(([name,x])=>[name,x.runs,x.correct||0,x.wrong||0,x.withheld||0,x.attempts]));
  $('language').innerHTML=table(['Question','Expected','Observed'],checks.prompts.map(x=>[x.question||'(blank)',x.expected,x.actual]));
  $('comparison').innerHTML=table(['Condition','Policy','Correct','Wrong','Withheld','Avg attempts'],summary.map(x=>[x.condition,({A:'Global',B:'Social',C:'Global + retry',D:'Social + retry'})[x.policy],x.correct+'/'+x.n,x.wrong,x.abstained,x.attempts]));
  for(const [mode,rows] of Object.entries(learning)){
    const label=document.createElement('h3');label.textContent=mode+' · '+rows.filter(x=>!x.first_ok).length+' first-choice errors';
    const strip=document.createElement('div');strip.className='strip';
    rows.forEach((x,i)=>{
      const b=document.createElement('button');b.textContent=i+1;b.className=x.first_ok?'':'miss';
      b.title=mode+' · Case '+(i+1)+' · '+x.context+' · '+x.worker+' · '+x.attempts+' attempt(s)';
      b.onfocus=b.onmouseenter=b.onclick=()=>$('explain').textContent=b.title;
      strip.append(b);
    });
    $('series').append(label,strip);
  }
}
loadLab().catch(()=>{$('labError').textContent='Could not load the evidence files. Check the local server and reload.'});
$('runTrial').onsubmit=async e=>{
  e.preventDefault();
  const button=$('doTrial'), result=$('trialResult');
  const regime=$('trialMode').value, seed=Number($('seed').value);
  button.disabled=true;
  result.textContent='Running both policies on the same ledgers…';
  try{
    const response=await fetch('/trial/'+regime+'/'+seed,{method:'POST',headers:{'X-TrustMesh':'local'}});
    if(!response.ok)throw Error();
    const data=await response.json();
    result.innerHTML=table([names[data.condition]+' · Seed '+data.seed,'First errors','Verified','Withheld','Wrong','Attempts'],
      [['Lifetime',data.lifetime],['Adaptive',data.adaptive]].map(([name,row])=>
      [name,row.first_errors,row.correct+' / '+data.tasks,row.withheld,row.wrong,row.attempts]));
    const link=document.createElement('a');
    link.download='trial-'+data.seed+'.json';
    link.href='data:application/json;charset=utf-8,'+encodeURIComponent(JSON.stringify(data,null,2));
    link.textContent='Save this comparison ↓';
    result.append(link);
  }catch{
    result.textContent='Could not run the comparison. Check the local server and try again.';
  }finally{button.disabled=false}
};

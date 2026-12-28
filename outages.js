(() => {
  const offline=window.recordedCases;
  const asFile=value=>URL.createObjectURL(new Blob([JSON.stringify(value,null,2)],{type:'application/json'}));
  async function read(path){
    const res=await fetch(path);
    if(!res.ok)throw Error();
    return res.json();
  }
  const names = ['Nova','Orion','Vega','Luna'];
  let layout='AABB', fault='A', version=0, data;
  const label = key => ['A','B'].includes(key) ? 'Feed '+key :
    [...key.replace('~','')].map(c=>names.find(n=>n.startsWith(c))).join(' + ')+(key.startsWith('~')?' · omitted refunds':'');
  function track(title,run){
    const attempts=run.events.filter(e=>e.kind==='Proposed result');
    const steps=attempts.map((e,i)=>{
      const d=run.decisions[i], verdict=run.events.find(v=>v.attempt===i+1 && v.mismatches);
      const ok=!verdict.mismatches.length;
      return '<div class="ticket '+(ok?'pass':'fail')+'"><small>0'+(i+1)+' / FEED '+d.feed+'</small>'+
        '<strong>'+e.actor+' · ₹'+e.amount/100+'</strong><span>'+(ok?'✓ Verified':'× Rejected')+'</span></div>';
    });
    return '<section><div><small>'+title+'</small><h2>'+(run.output?run.output.store+' · ₹'+run.output.drop/100:'Withheld')+'</h2></div>'+
      steps.join('<i>→</i>')+'</section>';
  }
  async function show(next, key){
    layout=next;fault=key;
    const current=++version;
    $('failure').value=key;
    const feed=['A','B'].includes(key);
    $('cause').textContent=feed?'Feed '+key+' omits refunds. Store C appears to fall from ₹800 to ₹500. Its actual week 2 net is ₹300.':
      key.startsWith('~')?label(key)+'. Both feeds work. The same mistake looks like a shared fault.':label(key)+' · individual calculation error of +₹1. Both feeds work.';
    [...$('wire').children].forEach((b,i)=>{
      b.innerHTML=names[i]+'<span>Feed '+layout[i]+' ⇄</span>';
      b.className=layout[i]===key||(!feed&&key.includes(names[i][0]))?'broken':'';
    });
    document.querySelectorAll('#matrix button').forEach(b=>b.setAttribute('aria-pressed',b.dataset.id===layout+key));
    $('cellNote').textContent='Selected · '+layout+' / '+label(key);
    $('tracks').textContent=offline?'Loading recording…':'Running three policies…';
    $('proof').hidden=true;
    $('explain').textContent='';
    try{
      const path='/replay/'+layout+'/'+key;
      const runs=offline?offline[layout+key]:await read(path);
      const {owner,diverse,diagnosed}=runs;
      if(current!==version)return;
      $('tracks').innerHTML=track('CHANGE OWNER',owner)+track('PREFER NEW FEED',diverse)+track('USE DIAGNOSIS',diagnosed);
      const a=owner.decisions[1], b=diagnosed.decisions[1];
      $('explain').textContent=!a?'First choice verified. No retry needed.':
        !b.avoid_feed?'No refund signal. Keep the social ranking and retry with Orion.':
        a.selected.winner.name===b.selected.winner.name?
          (a.feed===layout[0]?'No other feed available. Both try the same fallback.':'The social route already switches feeds.'):
          'Atlas bypasses Orion for '+b.selected.winner.name+' on feed '+b.feed+'. '+
          (owner.output&&!diagnosed.output?'The skipped analyst was healthy.':!owner.output&&diagnosed.output?'That saves this task.':'Both routes verify.');
      if(offline && $('proof').href)URL.revokeObjectURL($('proof').href);
      $('proof').href=offline?asFile(runs):path;
      $('proof').hidden=false;
    }catch{if(current===version)$('tracks').textContent='Replay unavailable. Check the local server.'}
  }
  const captions={both:'Both feeds omit refunds',clean:'Clean reference',duplicate:'Extra transaction',full:'All refunds missing',local:'Only Nova omits refunds',partial:'Week 2 refunds missing',rounding:'Gross rounded down',week:'Weeks swapped'};
  async function challenge(){
    const panel=$('challengePanel');
    panel.hidden=!panel.hidden;
    $('faultLab').classList.toggle('reviewing',!panel.hidden);
    $('challenge').textContent=panel.hidden?'New tests':'Back to replay';
    if(panel.hidden)return;
    try{
      const study=offline?window.newTests:await read('/holdout');
      function render(){
        const rows=[...Object.entries(study[$('split').value]),['All cases',study.overall]];
        $('challengeRows').innerHTML='<div><strong>Verified / cases</strong><strong>Owner only</strong><strong>Prefer new feed</strong><strong>Diagnosis rule</strong></div>'+
          rows.map(([id,item])=>'<div><span>'+(captions[id]||id)+'</span>'+['owner','diverse','diagnosed'].map(k=>
            '<span style="--fill:'+item[k]*100/item.cases+'%">'+item[k]+' / '+item.cases+'</span>').join('')+'</div>').join('');
      }
      $('split').onchange=render;
      render();
    }catch{$('challengeRows').textContent='Study unavailable.'}
  }
  $('challenge').onclick=challenge;
  function build(){
    names.forEach((name,i)=>{
      const button=document.createElement('button');
      button.onclick=()=>show(layout.slice(0,i)+(layout[i]==='A'?'B':'A')+layout.slice(i+1),fault);
      $('wire').append(button);
    });
    for(const [type,group] of Object.entries(data)){
      const title={feed:'Missing refunds',single:'One analyst error',double:'Two analyst errors',mimic:'Two refund omissions'}[type];
      const {owner,diverse,diagnosed,cases,gains,losses}=group;
      $('rates').insertAdjacentHTML('beforeend','<div><small>'+title+'</small><strong>'+owner+' → '+diverse+' → '+diagnosed+' / '+cases+'</strong>'+gains+' saved · '+losses+' lost</div>');
      for(const row of group.rows){
        const {layout:l,fault:k}=row;
        if(!$('matrix').lastChild || $('matrix').lastChild.dataset.key!==k){
          const strip=document.createElement('div');
          strip.dataset.key=k;
          strip.textContent=k;
          strip.title=label(k);
          $('matrix').append(strip);
          $('failure').add(new Option(label(k),k));
        }
        const button=document.createElement('button');
        const a=row.owner.accepted,b=row.diagnosed.accepted;
        button.className=a===b?(a?'both':'neither'):b?'gain':'loss';
        button.textContent=({both:'✓',neither:'×',gain:'+',loss:'−'})[button.className];
        button.dataset.id=l+k;
        button.title=l+' / '+label(k)+' / '+button.className;
        button.setAttribute('aria-label',button.title);
        button.onclick=()=>show(l,k);
        $('matrix').lastChild.append(button);
      }
    }
    $('failure').onchange=e=>show(layout,e.target.value);
    $('example').onclick=()=>show('AABB','A');
    $('loss').onclick=()=>show('AABB','~NV');
  }
  $('stress').onclick=async()=>{
    if(!offline)workspaceView('stress');
    $('desk').hidden=$('bench').hidden=true;
    $('live').className=$('lab').className='';
    $('stress').className='active';
    $('faultLab').hidden=false;
    if(!data){
      try{
        const result=offline?window.recordedGrid:await read('/outages');
        if(data)return;
        data=result;
        if(offline)document.querySelector('#faultLab a[href="/outages"]').href=asFile(data);
        build();
        show(layout,fault);
      }catch{$('tracks').textContent='Could not load the experiment.'}
    }
  };
  if(offline||location.hash==='#stress')$('stress').click();
})();

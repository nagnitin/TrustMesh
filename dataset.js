// The selected File stays in this dialog. Each request has its own disposable result.
(()=>{
  const panel=$('csvPanel'), file=$('csvFile'), form=$('csvAsk'), field=$('csvQuestion');
  const status=$('csvStatus'), answer=$('csvAnswer'), preview=$('csvPreview'), toggle=$('csvModel');
  let source=null, token=null, session=null;
  const network=$('csvRoute');
  const pct=n=>(n*100).toFixed(1)+'%';
  function showNetwork(trace){
    const events=trace.events;
    const tests={
      'bad-work':'Bad work · The first analyst added 1 to a result.',
      'impersonation':'Impersonation · Echo signed as the selected analyst.',
      'fake-reviews':'Fake reviews · Two accounts praised Luna without an assignment.'
    };
    network.append(element('strong',tests[trace.scenario]||'Agent network'));
    const altered=events.find(e=>e.kind==='Inflated first aggregate');
    if(altered){
      const label=altered.group?' for '+altered.group:'';
      const proposed=Number(altered.submitted);
      const shown=altered.submitted.includes('.')&&altered.submitted.split('.')[1].length>5&&Math.abs(proposed)<1e10?
        '≈ '+proposed.toFixed(4):altered.submitted;
      network.append(element('p','First submission'+label+' · '+shown));
    }
    const blocked=events.filter(e=>e.test_actor);
    if(blocked.length){
      const target=blocked[0].target;
      network.append(element('p',trace.scenario==='fake-reviews'?
        blocked.length+' reviews blocked. '+target+' stayed at '+pct(blocked[0].after)+'. Reviewers earned nothing.':
        'Signature rejected. Echo earned no trust. Only verified work counts for '+target+'.'));
    }
    for(const e of events.filter(e=>['Rejected','Verified'].includes(e.kind))){
      const item=trace.decisions[e.attempt-1].selected.winner;
      const line=element('div','');
      line.className='csvHop '+(e.kind==='Verified'?'passed':'failed');
      const path=item.path.length===1?['Atlas',item.name]:item.path;
      line.append(element('b',[...path,e.actor].join(' → ')),
        element('span',e.kind+' · '+e.worker+' '+pct(e.before)+' → '+pct(e.after)));
      network.append(line);
    }
    if(trace.decisions.length>1)network.append(element('p',trace.state==='ACCEPTED'?
      'Recovered on retry. Atlas excluded the first owner and assigned the original rows to another analyst.':
      'Both attempts failed. No result released.'));
    const detail=element('details','');
    detail.append(element('summary','Why these agents?'));
    for(const {selected} of trace.decisions){
      if(!selected.winner)continue;
      const pick=selected.winner;
      if(selected.fallback)detail.append(element('p',selected.fallback));
      detail.append(element('p',pick.name+' ranked first among '+selected.candidates.length+
        ' eligible analysts. '+['','Prior partner','Referral','Vetted analyst','Open network'][pick.tier]+
        ' · '+pct(pick.predicted)+' estimated success on this kind of question.'));
    }
    detail.append(element('p','Trust for this file · '+Object.entries(trace.scores).map(([n,s])=>n+' '+pct(s)).join(' · ')),
      element('small','Initial history is seeded. Verified outcomes, including tests, update trust until you close or replace this file.'));
    network.append(detail);
  }
  function element(tag,text){
    const e=document.createElement(tag);
    e.textContent=text;
    return e;
  }
  function table(headers,rows){
    const t=document.createElement('table');
    for(const [i,row] of [headers,...rows].entries()){
      const tr=t.insertRow();
      for(const value of row)tr.append(element(i?'td':'th',value===''?'(blank)':value));
    }
    return t;
  }
  function clear(){
    answer.replaceChildren();network.replaceChildren();
    status.textContent='';
  }
  function lock(on){
    $('csvStop').hidden=!on;
    for(const b of form.querySelectorAll('input,button'))b.disabled=on;
  }
  function post(path,id,extra={},body){
    return fetch('/csv'+path,{method:'POST',headers:{'X-TrustMesh':'local','X-CSV-ID':id,...extra},body});
  }
  function cancel(){
    if(token)post('/cancel',token).catch(()=>{});
    token=null;
    lock(false);
    clear();
  }
  function reset(){
    cancel();if(session)post('/close',session).catch(()=>{});session=null;source=null;field.value='';
    form.hidden=preview.hidden=true;
    $('csvInfo').textContent='';
    preview.querySelector('div').replaceChildren();
    $('csvIdeas').replaceChildren();
  }
  function showFile(data){
    $('csvInfo').textContent=source.name+' · '+data.rows.toLocaleString()+' rows · '+data.columns.length+' columns';
    const change=element('button','Replace CSV');
    change.onclick=()=>{file.value='';file.click()};
    $('csvInfo').append(change);
    preview.querySelector('div').replaceChildren(table(data.columns,data.sample));
    form.hidden=preview.hidden=false;
    preview.open=true;
    for(const text of data.questions){
      const b=element('button',text);
      b.type='button';
      b.onclick=()=>{field.value=text;form.requestSubmit()};
      $('csvIdeas').append(b);
    }
    field.value=data.questions[0];
    field.focus();field.select();
  }
  function showAnswer(data){
    preview.open=false;
    const {operation,column,group,matched,skipped,inference,results}=data;
    const readable=value=>operation==='average'&&/\.\d{5}/.test(value)&&Math.abs(Number(value))>=0.0001&&Math.abs(Number(value))<1e10?
      '≈ '+Number(value).toFixed(4):value;
    const title=operation+' of '+column+(group?' by '+group:'')+(data.filter?' where '+data.filter.join(' = '):'');
    answer.append(element('strong',title));
    if(group){
      const box=element('div','');box.className='csvScroll';
      box.append(table([group,operation,'Values used'],results));
      const peak=Math.max(...results.map(row=>Math.abs(Number(row[1]))));
      for(const [i,cell] of [...box.querySelectorAll('td:nth-child(2)')].entries()){
        const value=results[i][1];
        cell.title=value;
        cell.textContent=readable(value);
        cell.style.setProperty('--share',(peak?100*Math.abs(Number(value))/peak:0)+'%');
      }
      answer.append(box);
    }else answer.append(element('h2',readable(results[0][1])));
    answer.append(element('p',matched+' rows matched · '+skipped+' missing values skipped · Python and SQLite agree'));
    const route=inference?'Qwen suggested '+inference.choice+' in '+inference.elapsed_ms+' ms'+
      (inference.choice!==operation?' · Explicit wording took priority':''):'Column rules';
    answer.append(element('small',route+' · File-specific trust history'));
    const save=element('button','Save answer & agent trace ↓');
    save.onclick=()=>{
      const link=document.createElement('a');
      link.href=URL.createObjectURL(new Blob([JSON.stringify({question:field.value,...data},null,2)],{type:'application/json'}));
      link.download='trustmesh-answer.json';link.click();
      setTimeout(()=>URL.revokeObjectURL(link.href),1000);
    };
    answer.append(save);
    network.scrollIntoView({block:'nearest'});
  }
  async function run(question,scenario='normal'){
    cancel();
    const id=token=crypto.randomUUID().replaceAll('-','');
    if(question===undefined)session=id;
    const extra=question===undefined?{}:{'X-CSV-Session':session,'X-Scenario':scenario,'X-Question':encodeURIComponent(question),'X-Model':toggle.checked?'yes':'no'};
    lock(true);
    status.textContent=question===undefined?'Reading columns…':'Interpreting and checking your answer…';
    if(question!==undefined){
      preview.open=false;
      $('csvStop').scrollIntoView({block:'nearest'});
    }
    try{
      let response=await post('',id,extra,source);
      while(token===id){
        if(!response.ok)throw Error();
        const data=await response.json();
        if(token!==id)return;
        if(!data.pending){
          status.textContent=data.error||'';
          if(data.network)showNetwork(data.network);
          if(!data.error)question===undefined?showFile(data):showAnswer(data);
          return;
        }
        if(data.progress)status.textContent=data.progress+'…';
        await new Promise(done=>setTimeout(done,question===undefined?130:270));
        if(token===id)response=await post('/status',id);
      }
    }catch{
      if(token===id)status.textContent='Could not finish. Check the local server and reopen the file.';
    }finally{
      if(token===id){token=null;lock(false)}
    }
  }
  function load(f){
    if(!f)return;
    reset();
    if(!f.size||f.size>5242880){status.textContent='Choose a non-empty CSV up to 5 MB.';return}
    source=f;run();
  }
  $('openCSV').onclick=()=>{
    $('csvToggle').hidden=!r?.model;
    toggle.checked=Boolean(r?.model);
    panel.showModal();
  };
  file.onchange=()=>load(file.files[0]);
  $('csvDrop').ondragover=e=>e.preventDefault();
  $('csvDrop').ondrop=e=>{e.preventDefault();file.value='';load(e.dataTransfer.files[0])};
  panel.onclose=()=>{reset();file.value=''};
  $('csvStop').onclick=()=>{cancel();status.textContent='Stopped. No answer released.'};
  field.oninput=toggle.onchange=clear;
  for(const button of form.querySelectorAll('[data-csv-case]')){
    button.onclick=()=>{
      if(source&&!token&&form.reportValidity())run(field.value.trim(),button.dataset.csvCase);
    };
  }
  form.onsubmit=e=>{e.preventDefault();if(source&&!token)run(field.value.trim())};
})();

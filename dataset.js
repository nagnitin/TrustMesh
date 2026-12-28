// The selected File stays in this dialog. Each request has its own disposable result.
(()=>{
  const panel=$('csvPanel'), file=$('csvFile'), form=$('csvAsk'), field=$('csvQuestion');
  const status=$('csvStatus'), answer=$('csvAnswer'), preview=$('csvPreview'), toggle=$('csvModel');
  let source=null, token=null;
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
    answer.replaceChildren();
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
    cancel();source=null;field.value='';
    form.hidden=preview.hidden=true;
    $('csvInfo').textContent='';
    preview.querySelector('div').replaceChildren();
    $('csvIdeas').replaceChildren();
  }
  function showFile(data){
    $('csvInfo').textContent=source.name+' · '+data.rows.toLocaleString()+' rows · '+data.columns.length+' columns';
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
    answer.append(element('small',route+' · CSV analysis is separate from sample trust scores.'));
    const save=element('button','Save answer ↓');
    save.onclick=()=>{
      const link=document.createElement('a');
      link.href=URL.createObjectURL(new Blob([JSON.stringify({question:field.value,...data},null,2)],{type:'application/json'}));
      link.download='trustmesh-answer.json';link.click();
      setTimeout(()=>URL.revokeObjectURL(link.href),1000);
    };
    answer.append(save);
    answer.scrollIntoView({block:'nearest'});
  }
  async function run(question){
    cancel();
    const id=token=crypto.randomUUID().replaceAll('-','');
    const extra=question===undefined?{}:{'X-Question':encodeURIComponent(question),'X-Model':toggle.checked?'yes':'no'};
    lock(true);
    status.textContent=question===undefined?'Reading columns…':'Interpreting and checking your answer…';
    try{
      let response=await post('',id,extra,source);
      while(token===id){
        if(!response.ok)throw Error();
        const data=await response.json();
        if(token!==id)return;
        if(!data.pending){
          status.textContent=data.error||'';
          if(!data.error)question===undefined?showFile(data):showAnswer(data);
          return;
        }
        await new Promise(done=>setTimeout(done,130));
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
  form.onsubmit=e=>{e.preventDefault();if(source&&!token)run(field.value.trim())};
})();

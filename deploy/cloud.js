// Each tab sends its own bounded input history. No database or shared agent state.
const cloudAPI=path=>'/api/index?route='+encodeURIComponent(path);
const cloudHeaders={'X-TrustMesh':'local'};
let historySales=[], traceLink;
async function salesRequest(path,body,mark){
  const events=path.startsWith('reset/')?[]:historySales.slice();
  if(path!=='state')events.push([path,body]);
  const response=await fetch(cloudAPI('/sales'),{method:'POST',headers:cloudHeaders,body:JSON.stringify(events)});
  if(!response.ok)throw Error(response.status);
  const data=await response.json();
  if(data.error)throw Error(data.error);
  if(mark===generation&&!data.clarify){
    historySales=events;
    if(traceLink)URL.revokeObjectURL(traceLink);
    traceLink=URL.createObjectURL(new Blob([JSON.stringify(data,null,2)],{type:'application/json'}));
    document.querySelectorAll('a[download$=".json"]').forEach(a=>{
      if(a.getAttribute('href')==='/trace'||a.dataset.sales){a.dataset.sales='yes';a.href=traceLink}
    });
  }
  return data;
}
let fileHistory=[],activeFile;
async function fileRequest(path,id,extra={},body){
  if(path==='/cancel'||path==='/close'){
    if(activeFile)activeFile.abort.abort();
    activeFile=null;
    if(path==='/close')fileHistory=[];
    return;
  }
  if(!path){
    const question=extra['X-Question'];
    if(question===undefined)fileHistory=[];
    const questions=question===undefined?[]:[...fileHistory,[decodeURIComponent(question),extra['X-Scenario']]];
    activeFile={id,body,questions,steps:0,abort:new AbortController()};
  }
  const file=activeFile;
  if(!file||file.id!==id)throw Error();
  const response=await fetch(cloudAPI('/csv'),{method:'POST',headers:cloudHeaders,signal:file.abort.signal,
    body:new Blob([JSON.stringify([file.questions,file.steps++]),'\n',file.body])});
  if(response.ok){
    const data=await response.clone().json();
    if(file===activeFile&&!data.pending&&!data.error)fileHistory=file.questions;
  }
  return response;
}

async function hostedDownload(path){
  const a=document.createElement('a');
  if(path==='trace'){
    if(!traceLink)return;
    a.href=traceLink;
  }else{
    const result=await fetch('/'+path);
    if(!result.ok)throw Error(result.status);
    a.href=URL.createObjectURL(await result.blob());
    setTimeout(()=>URL.revokeObjectURL(a.href),30000);
  }
  a.download='trustmesh-'+path+'.json';
  a.click();
}

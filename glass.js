// Shared workspace chrome, adapted to the live Python-backed views.
let viewId='live';
const tabs=['live','stress','lab'];
function syncNavigation(){
  $('mobileStop').hidden=!playing;
  for(const id of tabs){
    const b=$(id),side=document.querySelector('[data-for="'+id+'"]');
    side.disabled=b.disabled;
    for(const item of [b,side]){
      if(id===viewId)item.setAttribute('aria-current','page');
      else item.removeAttribute('aria-current');
    }
  }
}
function workspaceView(id){
  viewId=id;
  $('workspace').scrollTop=0;
  window.scrollTo(0,0);
  syncNavigation();
  if(!matchMedia('(prefers-reduced-motion: reduce)').matches){
    $('workspace').animate([{opacity:.55,transform:'translateY(4px)'},{opacity:1,transform:'none'}],{duration:220});
  }
}
for(const button of document.querySelectorAll('[data-for]'))button.onclick=()=>$(button.dataset.for).click();
function applyTheme(value){
  document.body.dataset.theme=value;
  $('theme').setAttribute('aria-label',value==='light'?'Use dark theme':'Use light theme');
  try{localStorage.setItem('trustmesh-theme',value)}catch{}
}
try{applyTheme(localStorage.getItem('trustmesh-theme')==='dark'?'dark':'light')}catch{}
$('theme').onclick=()=>applyTheme(document.body.dataset.theme==='light'?'dark':'light');
$('mobileStop').onclick=()=>$(isTour()?'endTour':$('desk').classList.contains('simple')?'cancelRun':'stop').click();
$('guide').onclick=()=>$('guidePanel').showModal();
$('exportView').onclick=()=>{
  const a=document.createElement('a');
  const path=viewId==='live'?'trace':viewId==='lab'?'streams':$('challengePanel').hidden?'outages':'holdout';
  a.href='/'+path;a.download='trustmesh-'+path+'.json';a.click();
};
for(const dialog of document.querySelectorAll('dialog')){
  dialog.querySelector('.dismiss').onclick=()=>dialog.close();
  dialog.onclick=e=>{
    if(e.target!==dialog)return;
    const rect=dialog.getBoundingClientRect();
    if(e.clientX<rect.left||e.clientX>rect.right||e.clientY<rect.top||e.clientY>rect.bottom)dialog.close();
  };
}
function listActions(){
  const items=[['Network','live'],['Break a feed','stress'],['Evaluation lab','lab'],
    ['Switch theme','theme'],['Download saved data for this view','exportView'],['How to use TrustMesh','guide']];
  if(viewId==='live')items.push($('desk').classList.contains('simple')?['Explore network','advanced']:['Simple view','backSimple']);
  if(viewId==='live'&&$('desk').classList.contains('simple'))items.push(['Upload CSV','openCSV']);
  if(viewId==='stress')items.push([$('challenge').textContent,'challenge']);
  $('matches').replaceChildren();
  for(const [title,id] of items){
    if(!title.toLowerCase().includes($('findAction').value.toLowerCase().trim()))continue;
    const b=document.createElement('button');
    b.textContent=title;b.disabled=$(id).disabled;
    b.onclick=()=>{$('finder').close();$(id).click()};
    $('matches').append(b);
  }
  if(!$('matches').children.length)$('matches').textContent='No matching actions';
}
$('quick').onclick=()=>{$('findAction').value='';listActions();$('finder').showModal();$('findAction').focus()};
$('findAction').oninput=listActions;
$('findAction').onkeydown=e=>{if(e.key==='Enter')$('matches').querySelector('button:enabled')?.click()};
document.addEventListener('keydown',e=>{
  if((e.ctrlKey||e.metaKey)&&e.key.toLowerCase()==='k'){
    e.preventDefault();
    if($('csvPanel').open)return;
    if($('finder').open)$('finder').close();
    else if(!$('guidePanel').open)$('quick').click();
  }
});
function renderLedgerPreview(output){
  const fields=cells();
  const valid=fields.length===12&&fields.every(x=>x.validity.valid);
  const numbers=fields.map(x=>Math.round(x.valueAsNumber*100));
  const weekly=[0,0],stores=[[],[],[]];
  let refunds=0;
  for(let i=0;i<6;i++){
    const net=numbers[2*i]-numbers[2*i+1];
    stores[Math.floor(i/2)].push(net);
    weekly[i%2]+=net;
    refunds+=numbers[2*i+1];
  }
  const stats=[...weekly,weekly[1]-weekly[0],refunds];
  document.querySelectorAll('#snapshot .gd-metric-value').forEach((el,i)=>{
    const n=stats[i];
    el.textContent=valid?(n<0?'−':i===2&&n>0?'+':'')+'₹'+rupees(Math.abs(n)):'—';
    el.title=el.textContent;
  });
  $('storeChart').hidden=Boolean(output)||!valid;
  if(output||!valid)return;
  const min=Math.min(0,...stores.flat()),max=Math.max(0,...stores.flat());
  const scale=n=>100*(n-min)/(max-min||1);
  $('storeChart').innerHTML='<div class="head"><strong>Net sales preview</strong><span class="chartKey">Week 1 <i></i> Week 2</span></div>'+
    stores.map((pair,i)=>'<div class="chartRow"><b>Store '+('ABC'[i])+'</b><div>'+pair.map((n,j)=>
      '<div class="track"><i style="left:'+Math.min(scale(0),scale(n))+'%;width:'+Math.abs(scale(n)-scale(0))+'%"></i></div>').join('')+
      '</div><span>'+pair.map(n=>'₹'+rupees(n)).join('<br>')+'</span></div>').join('');
}
syncNavigation();

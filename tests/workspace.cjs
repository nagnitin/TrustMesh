// Navigation, appearance, data exports and ledger preview on a fresh instance.
const {chromium}=require('playwright');
const assert=require('node:assert/strict');
(async()=>{
 const browser=await chromium.launch({channel:'chrome'});
 try{
  const p=await browser.newPage({viewport:{width:1440,height:960}});
  p.setDefaultTimeout(5000);
  const errors=[];
  p.on('pageerror',e=>errors.push(e.message));
  await p.goto(process.env.CONSOLE_URL||'http://127.0.0.1:8768/');
  await p.waitForSelector('#entries input');
  await p.evaluate(()=>document.fonts.ready);
  assert(await p.evaluate(()=>document.querySelector('.gd-background').naturalWidth>0));
  await p.waitForTimeout(850);
  if(process.env.CAPTURE)await p.screenshot({path:'docs/network.jpg',type:"jpeg",quality:91,fullPage:false,timeout:10000,animations:'disabled'});
  await p.fill('[aria-label="Store A week 2 sales"]','100.25');
  assert.match(await p.innerText('#snapshot'),/1,150.25/);
  await p.keyboard.press('Control+k');
  await p.fill('#findAction','break');
  await p.keyboard.press('Enter');
  await p.waitForSelector('.ticket');
  await p.click('#theme');
  await p.reload();
  assert.equal(await p.getAttribute('body','data-theme'),'dark');
  await p.click('[data-for="lab"]');
  await p.waitForSelector('.pair');
  const download=p.waitForEvent('download');
  await p.click('#exportView');
  assert.equal((await download).suggestedFilename(),'trustmesh-streams.json');
  await p.click('#guide');
  await p.keyboard.press('Escape');
  assert(await p.isHidden('#guidePanel'));
  await p.setViewportSize({width:390,height:844});
  for(const id of ['stress','lab','live']){
    await p.click('#'+id);
    assert.equal(await p.getAttribute('#'+id,'aria-current'),'page');
    assert(await p.evaluate(()=>document.body.scrollWidth<=innerWidth));
  }
  await p.click('#calculate');
  await p.click('#mobileStop');
  await p.waitForFunction(()=>!document.querySelector('#calculate').disabled);
  assert(await p.isHidden('#mobileStop'));
  assert.deepEqual(errors,[]);
  console.log('Workspace checks passed');
 }finally{await browser.close()}
})().catch(e=>{console.error(e);process.exitCode=1});

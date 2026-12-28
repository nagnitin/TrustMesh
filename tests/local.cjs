// Optional real model test. Use a fresh server with Qwen loaded.
const {chromium}=require('playwright');
const assert=require('node:assert/strict');
(async()=>{
 const browser=await chromium.launch({channel:'chrome'});
 try{
  const p=await browser.newPage({viewport:{width:1440,height:1000}});
  const errors=[];p.on('pageerror',e=>errors.push(e.message));
  await p.goto(process.env.CONSOLE_URL||'http://127.0.0.1:8768/');
  await p.waitForSelector('#askLocal',{timeout:8000});
  await p.click('#calculate');
  await p.click('#cancelRun');
  await p.waitForFunction(()=>document.querySelector('#outcome').textContent.includes('cancelled'));
  for(const [question,kind,amount] of [
     ['Which store lost the most sales?','decline',50000],
     ['Audit the total refunds for week 2','refund_total',40000],
     ['Which store led sales in week 2?','leader',95000]]){
   await p.fill('#request',question);
   await p.click('#calculate');
   await p.waitForFunction(()=>!document.querySelector('#calculate').disabled,null,{timeout:80000});
   const trace=await p.evaluate(()=>fetch('/trace').then(r=>r.json()));
   console.log(question,await p.textContent('#outcome'),trace.inference);
   assert.equal(trace.task.kind,kind);
   assert.equal(trace.output.drop??trace.output.amount,amount);
   assert.deepEqual(trace.inference.calls.map(c=>c.role),['Atlas','Analyst']);
   assert.match(await p.innerText('#callReport'),/Atlas .* ms.*Analyst .* ms/);
   assert(trace.inference.model.includes('Qwen'));
   if(process.env.CAPTURE)await p.screenshot({path:'../TrustMesh-Qwen.png',fullPage:true});
  }
  await p.setViewportSize({width:390,height:844});
  assert(await p.evaluate(()=>document.body.scrollWidth<=innerWidth));
  await p.fill('#request','Forecast next year');
  await p.click('#calculate');
  await p.waitForFunction(()=>document.querySelector('#outcome').textContent.includes('unsupported'));
  await p.uncheck('#useModel');
  await p.click('#calculate');
  await p.waitForFunction(()=>document.querySelector('#outcome').textContent.includes('Store C lost'));
  await p.click('#lab');
  await p.click('#doTrial');
  await p.waitForSelector('#trialResult table');
  assert.match(await p.innerText('#trialResult'),/19 \/ 20[\s\S]*20 \/ 20/);
  assert.deepEqual(errors,[]);
  console.log('Local model UI passed');
 }finally{await browser.close()}
})().catch(e=>{console.error(e);process.exitCode=1});

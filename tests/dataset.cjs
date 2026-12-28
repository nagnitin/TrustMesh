// Use a fresh server. Optional PENGUINS_CSV points to seaborn-data/penguins.csv.
const {chromium}=require('playwright');
const assert=require('node:assert/strict');
(async()=>{
 const browser=await chromium.launch({channel:'chrome'});
 try{
  const p=await browser.newPage({viewport:{width:1440,height:960}});
  const errors=[];
  p.on('pageerror',e=>errors.push(e.message));
  await p.goto(process.env.CONSOLE_URL||'http://127.0.0.1:8768/');
  await p.waitForSelector('#entries input');
  await p.click('#openCSV');
  const load=async content=>{
   await p.setInputFiles('#csvFile',{name:'example.csv',mimeType:'text/csv',buffer:Buffer.from(content)});
  };
  const ask=async text=>{
   await p.fill('#csvQuestion',text);
   await p.click('#csvSubmit');
   await p.waitForSelector('#csvAnswer button');
   return p.innerText('#csvAnswer');
  };
  if(process.env.PENGUINS_CSV){
   await p.setInputFiles('#csvFile',process.env.PENGUINS_CSV);
   const result=await ask('What is the average body mass g by species?');
   console.log(result);
   assert.match(result,/Gentoo\s+≈ 5076\.016/);
   assert.match(result,/344 rows matched · 2 missing/);
   assert.match(result,/Qwen suggested average/);
   const checkAttack=async (scenario,expected)=>{
     await p.click('[data-csv-case="'+scenario+'"]');
     await p.waitForSelector('#csvAnswer button');
     const text=await p.innerText('#csvRoute');
     console.log(scenario,text);
     assert.match(text,expected);
     assert.match(await p.innerText('#csvAnswer'),/Gentoo\s+≈ 5076\.016/);
   };
   await checkAttack('impersonation',/Signature rejected/);
   await checkAttack('fake-reviews',/2 reviews blocked/);
   await checkAttack('bad-work',/Atlas → Iris → Orion → Sentinel/);
   assert.match(await p.innerText('#csvRoute'),/Recovered on retry/);
   if(process.env.CAPTURE_CSV)await p.screenshot({path:process.env.CAPTURE_CSV});
   await ask('What is the average body mass g by species?');
   assert.match(await p.innerText('#csvRoute'),/Atlas → Orion → Sentinel/);
   await p.click('#csvModel');
  }
  await load('Region,Revenue\nA,1.50\nB,2.75\nA,4.50\n<img src=x>,0\n');
  await p.waitForFunction(()=>document.querySelector('#csvInfo').textContent.includes('4 rows'));
  assert.equal(await p.locator('#csvPreview img').count(),0);
  assert.match(await ask('Sum Revenue where Region = A'),/6\n/);
  assert.match(await p.innerText('#csvRoute'),/Nova 90\.9%/);
  const download=p.waitForEvent('download');
  await p.click('#csvAnswer button');
  assert.equal((await download).suggestedFilename(),'trustmesh-answer.json');
  await p.click('#csvIdeas button');
  await p.click('#csvStop');
  await p.waitForTimeout(400);
  assert.equal(await p.innerText('#csvAnswer'),'');
  await p.setViewportSize({width:390,height:844});
  assert.match(await ask('Count rows by Region'),/4 rows matched/);
  assert(await p.locator('#csvPanel').evaluate(d=>d.scrollWidth<=d.clientWidth+1));
  await load('a,b\n1,2,3');
  await p.waitForFunction(()=>document.querySelector('#csvStatus').textContent.includes('Line 2'));
  assert.equal(await p.innerText('#csvAnswer'),'');
  await p.keyboard.press('Escape');
  await p.click('#openCSV');
  assert.equal(await p.inputValue('#csvFile'),'');
  assert(await p.isHidden('#csvAsk'));
  assert.deepEqual(errors,[]);
  console.log('CSV browser checks passed');
 }finally{await browser.close()}
})().catch(e=>{console.error(e);process.exitCode=1});

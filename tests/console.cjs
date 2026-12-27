// Optional browser smoke test. Run on an idle local instance with Playwright and Chrome.
const { chromium } = require("playwright");
const assert = require("node:assert/strict");

(async () => {
  const browser = await chromium.launch({channel: "chrome"});
  try {
    const page = await browser.newPage({viewport: {width:1440, height:1050}});
    const errors = [];
    page.on("pageerror", e => errors.push(e.message));
    page.setDefaultTimeout(5000);
    await page.goto(process.env.CONSOLE_URL || "http://127.0.0.1:8768/");
    await page.click("#calculate");
    await page.waitForFunction(()=>document.querySelector("#outcome").textContent.includes("Store C lost ₹500"));
    await page.fill('[aria-label="Store A week 2 sales"]',"100.25");
    await page.click("#calculate");
    await page.waitForFunction(()=>document.querySelector("#outcome").textContent.includes("Store A lost ₹999.75"));
    if(process.env.CAPTURE)await page.screenshot({path:"../TrustMesh-Simple.png",fullPage:true});
    await page.click("#calculate");
    await page.waitForFunction(()=>document.querySelector("#status").textContent==="WORK");
    await page.click("#cancelRun");
    await page.waitForFunction(()=>document.querySelector("#outcome").textContent.includes("Stopped"));
    for(const [key,note] of [["impersonation","signature failed"],["fake-reviews","Both lacked verified work"],["bad-work","83.3%"]]){
      await page.click('[data-case="'+key+'"]');
      await page.waitForFunction(()=>!document.querySelector("#calculate").disabled && document.querySelector("#status").textContent==="ACCEPTED",null,{timeout:9000});
      assert((await page.textContent("#verdict")).includes(note));
      console.log(key,await page.textContent("#verdict"));
    }
    await page.setViewportSize({width:390,height:844});
    assert(await page.evaluate(()=>document.body.scrollWidth<=innerWidth));
    await page.setViewportSize({width:1440,height:1050});
    await page.click("#advanced");
    await page.waitForSelector(".node");
    await page.click("#reset");
    await page.click("#stop");
    await page.waitForFunction(()=>document.querySelector("#status").textContent==="STOPPED");
    await page.click("#tour");
    await page.waitForSelector("#stage");
    await page.click("#pause");
    const paused = await page.textContent("#caption");
    await page.waitForTimeout(3000);
    assert.equal(await page.textContent("#caption"), paused);
    await page.click("#pause");
    await page.waitForFunction(()=>document.querySelector("#status").textContent==="WORK");
    await page.click("#endTour");
    await page.waitForTimeout(350);
    assert.equal(await page.textContent("#status"), "STOPPED");
    await page.selectOption("#speed", "4", {force:true});
    await page.click("#tour");
    const titles = ["Teamwork","Impersonation","Fake reviews","Bad work","Safe failure"];
    for (let i=0; i<titles.length; i++) {
      await page.waitForFunction(t=>document.querySelector("#scene").textContent.includes(t), titles[i], {timeout:12000});
      await page.waitForFunction(()=>["ACCEPTED","ABSTAINED"].includes(document.querySelector("#status").textContent), null, {timeout:10000});
      console.log(titles[i], await page.textContent("#caption"));
      assert.equal(await page.textContent("#status"),i===4?"ABSTAINED":"ACCEPTED");
      if(i===3) {
        assert.match(await page.textContent("#workPlan"),/split-ledgers/);
        if(process.env.CAPTURE)await page.screenshot({path:"../TrustMesh-Playback.png"});
      }
    }
    await page.waitForFunction(()=>document.querySelector("#tourMessage").textContent.startsWith("Tour complete"));
    await page.click("#lab");
    assert.equal(await page.locator(".pair").count(),3);
    if(process.env.CAPTURE)await page.screenshot({path:"../TrustMesh-Lab.png"});
    for (const key of ["correct","withheld","attempts","first_errors"]) {
      await page.selectOption("#metric", key);
      assert.equal(await page.locator(".barrow").count(),6);
    }
    await page.click(".study summary");
    await page.selectOption("#condition","reversal");
    assert.equal(await page.locator("#seedRows tr").count(),31);
    await page.setViewportSize({width:390,height:844});
    assert(await page.evaluate(()=>document.body.scrollWidth<=innerWidth));
    await page.click("#live");
    await page.selectOption("#scenario","tool-gap");
    await page.waitForFunction(()=>document.querySelector("#path").textContent.includes("Orion"));
    await page.click("#stress");
    await page.waitForSelector(".ticket");
    assert.equal(await page.locator("#matrix button").count(),288);
    assert(await page.evaluate(()=>document.body.scrollWidth<=innerWidth));
    await page.click("#challenge");
    await page.waitForSelector("#challengeRows span");
    assert.match(await page.textContent("#challengeRows"), /3084/);
    for (const [key,count] of [["fault",10],["profile",8],["task",12]]) {
      await page.selectOption("#split",key);
      assert.equal(await page.locator("#challengeRows>div").count(),count);
      assert(await page.evaluate(()=>document.body.scrollWidth<=innerWidth));
    }
    await page.click("#challenge");
    await page.click("#loss");
    await page.waitForSelector("#tracks section:last-child .fail:nth-last-child(1)");
    await page.selectOption("#failure","NV");
    await page.waitForSelector("#tracks section:last-child .pass");
    await page.click("#matrix button[data-id=AABBA]");
    await page.waitForFunction(()=>document.querySelector("#explain").textContent.includes("saves"));
    await page.click("#wire button");
    await page.waitForFunction(()=>document.querySelector("#explain").textContent.includes("First choice"));
    await page.click("#live");
    assert(await page.isHidden("#faultLab"));
    assert.deepEqual(errors,[]);
    console.log("Console smoke checks passed");
  } finally {await browser.close();}
})().catch(e=>{console.error(e);process.exitCode=1});

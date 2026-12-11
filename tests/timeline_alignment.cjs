const fs=require('node:fs'),path=require('node:path'),assert=require('node:assert/strict');
const pw=require('playwright');
(async()=>{
 const browser=await pw.chromium.launch({...(process.env.BROWSER_EXECUTABLE_PATH?{executablePath:process.env.BROWSER_EXECUTABLE_PATH}:{}),headless:true,args:['--enable-webgl','--ignore-gpu-blocklist']});const page=await browser.newPage(),checks=[],errors=[];page.on('pageerror',e=>errors.push(String(e)));
 await page.goto('http://127.0.0.1:7866');await page.waitForFunction(()=>window.studioState?.id==='E1_nominal',null,{timeout:60000});
 for(const id of ['E1_nominal','E2_withdrawal_failure','E3_sensor_fault']){
  await page.evaluate(id=>studio.load(id,'contact',0),id);
  for(const viewport of [{width:1920,height:1080},{width:1600,height:900},{width:1366,height:768},{width:1024,height:768}])for(const presentation of [false,true]){
   await page.setViewportSize(viewport);await page.evaluate(p=>document.body.classList.toggle('presentation',p),presentation);
   const geometry=await page.evaluate(()=>{let input=document.querySelector('#timeline'),r=input.getBoundingClientRect(),bar=document.querySelector('#stage-timeline').getBoundingClientRect(),radius=parseFloat(getComputedStyle(input).getPropertyValue('--thumb-size'))/2,duration=studio.clock.duration;return {range:{left:r.left,right:r.right,top:r.top,height:r.height},leftError:Math.abs(bar.left-r.left-radius),rightError:Math.abs(bar.right-r.right+radius),boundaries:[...document.querySelectorAll('.stage-segment')].map(s=>({time:+s.dataset.start,left:s.getBoundingClientRect().left,expected:r.left+radius+(r.width-2*radius)*s.dataset.start/duration})),duration,overflow:document.documentElement.scrollWidth>innerWidth}});
   assert.ok(geometry.leftError<.1&&geometry.rightError<.1);assert.ok(geometry.boundaries.every(b=>Math.abs(b.left-b.expected)<.1));assert.ok(!geometry.overflow);
   // Drag the real thumb to the middle of Insert. This exercises the native
   // range's travel width, not just an assignment to its value property.
   const target=12,r=geometry.range,thumbX=r.left+8,track=r.right-r.left-16,targetX=thumbX+track*target/geometry.duration;
   await page.evaluate(()=>studio.seek(0));await page.mouse.move(thumbX,r.top+r.height/2);await page.mouse.down();await page.mouse.move(targetX,r.top+r.height/2,{steps:4});await page.mouse.up();
   const actual=await page.evaluate(()=>({time:studio.clock.time,active:[...document.querySelectorAll('.stage-segment.current')].map(x=>x.textContent)}));assert.ok(Math.abs(actual.time-target)<=geometry.duration/track+1/120,JSON.stringify({target,actual,viewport,id}));assert.deepEqual(actual.active,['Insert']);
   checks.push({id,viewport,presentation,status:'PASS',max_boundary_error_px:Math.max(...geometry.boundaries.map(b=>Math.abs(b.left-b.expected))),drag_time_error_s:Math.abs(actual.time-target)});
  }
 }
 await page.evaluate(()=>studio.load('E1_nominal','contact',11));assert.equal(await page.locator('.stage-segment.current').count(),1);assert.equal(await page.locator('.stage-segment.current').innerText(),'Insert');
 await page.setViewportSize({width:1600,height:900});await page.evaluate(()=>document.body.classList.remove('presentation'));await page.screenshot({path:path.resolve(__dirname,'../screenshots/20_Aligned_Playback_Stages.png')});assert.equal(errors.length,0);
 fs.writeFileSync(path.resolve(__dirname,'../reports/timeline_alignment.json'),JSON.stringify({status:'PASS',checks,exact_boundary_single_stage:'PASS',errors},null,2));await browser.close();console.log('TIMELINE',checks.length,'PASS');
})().catch(e=>{console.error(e);process.exit(1)});

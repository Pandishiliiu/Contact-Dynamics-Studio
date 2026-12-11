const fs=require('node:fs'),path=require('node:path'),assert=require('node:assert/strict');
const pw=require('playwright');
const root=path.resolve(__dirname,'..');
(async()=>{
 const browser=await pw.chromium.launch({...(process.env.BROWSER_EXECUTABLE_PATH?{executablePath:process.env.BROWSER_EXECUTABLE_PATH}:{}),headless:true,args:['--enable-webgl','--ignore-gpu-blocklist']});
 const page=await browser.newPage(),errors=[],checks=[];page.on('pageerror',e=>errors.push(String(e)));
 await page.goto('http://127.0.0.1:7866');await page.waitForFunction(()=>window.studioState?.id==='E1_nominal',null,{timeout:60000});
 for(const viewport of [{width:1920,height:1080},{width:1600,height:900},{width:1440,height:900},{width:1366,height:768},{width:1024,height:768},{width:1280,height:1024}]){
  await page.setViewportSize(viewport);
  for(const presentation of [false,true])for(const mode of ['scope','mixed','gauge']){
   await page.evaluate(({presentation,mode})=>{document.body.classList.toggle('presentation',presentation);studio.instruments.setDisplay(mode);studio.seek(16.77)}, {presentation,mode});await page.waitForTimeout(70);
   for(const end of [false,true]){
    await page.evaluate(end=>{let panel=document.querySelector('#instruments');panel.scrollTop=end?panel.scrollHeight:0},end);
    const geometry=await page.evaluate(()=>{
     const rect=el=>{let r=el.getBoundingClientRect();return {top:r.top,bottom:r.bottom,left:r.left,right:r.right,height:r.height}};
     let cards=[...document.querySelectorAll('.instrument-card')].map(rect),grid=rect(document.querySelector('.instrument-grid')),bars=rect(document.querySelector('#distal-bars'));
     return {grid,bars,lowestCard:Math.max(...cards.map(c=>c.bottom)),horizontalOverflow:document.documentElement.scrollWidth>innerWidth,canvases:[...document.querySelectorAll('.scope-canvas canvas')].map(c=>({canvas:rect(c),card:rect(c.closest('.instrument-card'))}))};
    });
    assert.ok(geometry.bars.top>=geometry.lowestCard-1,JSON.stringify({viewport,presentation,mode,end,geometry}));
    assert.ok(geometry.grid.bottom>=geometry.lowestCard-1,'Grid must contain all rows');assert.ok(!geometry.horizontalOverflow,'No horizontal page overflow');
    assert.ok(geometry.canvases.every(c=>c.canvas.top>=c.card.top&&c.canvas.bottom<=c.card.bottom+1),'Canvas remains inside own card');
    checks.push({viewport,presentation,mode,scrolledToEnd:end,status:'PASS',gap_px:geometry.bars.top-geometry.lowestCard});
   }
  }
 }
 // Reproduce reduced panel height caused by an existing analysis detail workspace.
 await page.setViewportSize({width:1600,height:900});await page.evaluate(()=>{document.body.classList.remove('presentation');return studio.switchWork('validity')});await page.evaluate(()=>{studio.instruments.setDisplay('scope');studio.seek(12.65)});await page.waitForTimeout(100);
 const detail=await page.evaluate(()=>({bars:document.querySelector('#distal-bars').getBoundingClientRect().top,last:document.querySelector('[data-slot="5"]').getBoundingClientRect().bottom}));assert.ok(detail.bars>=detail.last,'Analysis detail panel must not cause scope/bar overlap');
 checks.push({workspace:'validity',status:'PASS',gap_px:detail.bars-detail.last});
 await page.evaluate(()=>{let p=document.querySelector('#instruments');p.scrollTop=p.scrollHeight});await page.screenshot({path:path.join(root,'screenshots/18_Live_Scope_Overlap_Fixed.png')});
 // Verify that the CSS-only fix also preserves synchronized playback.
 await page.evaluate(()=>{studio.seek(2);studio.clock.toggle()});await page.waitForTimeout(400);const playing=await page.evaluate(()=>({clock:studio.clock.time,instruments:instrumentState.time,playing:studio.clock.playing}));assert.ok(playing.playing&&playing.clock>2&&Math.abs(playing.clock-playing.instruments)<.05,JSON.stringify(playing));await page.evaluate(()=>studio.clock.toggle());assert.ok(await page.evaluate(()=>studio.clock.time===instrumentState.time),'Pause freezes exact shared time');checks.push({name:'Playback remains synchronized',status:'PASS'});
 assert.equal(errors.length,0);fs.writeFileSync(path.join(root,'reports/instrumentation_layout.json'),JSON.stringify({status:'PASS',checks,errors},null,2));await browser.close();console.log('LAYOUT',checks.length,'PASS');
})().catch(e=>{console.error(e);process.exit(1)});

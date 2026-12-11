// Color the existing area geometry by its position relative to the actual zero
// baseline. Keep sensor samples, null gaps, tooltips and line colors untouched.
const POSITIVE='rgba(36,91,137,0.18)',NEGATIVE='rgba(184,60,54,0.18)';
export function installSignedAreaFill(chart){
 let previous='';
 const sync=()=>{
  if(chart.isDisposed()||!chart.getHeight())return;
  const series=chart.getOption().series??[];
  const baselines=series.map(s=>s.type==='line'?chart.convertToPixel({yAxisIndex:s.yAxisIndex??0},0):null);
  const signature=JSON.stringify([chart.getHeight(),baselines]);
  if(signature===previous)return;
  previous=signature;
  chart.setOption({series:series.map((s,i)=>{
   if(s.type!=='line'||!Number.isFinite(baselines[i]))return {};
   const zero=baselines[i];
   return {areaStyle:{origin:0,opacity:1,color:{type:'linear',x:0,y:zero-1,x2:0,y2:zero+1,global:true,colorStops:[
    {offset:0,color:POSITIVE},{offset:.5,color:POSITIVE},
    {offset:.5,color:NEGATIVE},{offset:1,color:NEGATIVE}
   ]}}};
  })},{silent:true});
 };
 // Lazy chart updates can render without emitting `finished`. Run after the
 // render stack has completed so range/zoom changes use the new axis geometry.
 let queued=false;
 chart.on('rendered',()=>{
  if(queued)return;
  queued=true;
  queueMicrotask(()=>{queued=false;sync()});
 });
 sync();
}

"use strict";
const $=id=>document.getElementById(id);
const colors={NO_DETECTION:"#a5b3bf",DETECTED:"#65dfbf",APPROACHING:"#f5ce77",HIGH:"#ff995b",IMMINENT:"#ff727c",FAULT:"#d8a0ff"};
const labels={NO_DETECTION:"No detection",DETECTED:"Detected",APPROACHING:"Approaching",HIGH:"High",IMMINENT:"Imminent",FAULT:"Fault"};
let data=null,index=0,timer=null,loading=false;
function stop(){clearInterval(timer);timer=null;$("play").textContent="Play";}
function enable(ok){for(const id of ["play","reset","seek","export"]) $(id).disabled=!ok;}
function drawRoad(s){
  const cv=$("road"),ctx=cv.getContext("2d"),w=cv.width,h=cv.height;
  ctx.clearRect(0,0,w,h);ctx.fillStyle="#202e38";ctx.fillRect(32,50,w-64,198);
  const x=d=>w-68-d/250*(w-124), y=l=>145-l*(data.scenario==="clutter"?2:18);
  const boundary=x(data.range_m);
  ctx.fillStyle="#65dfbf12";ctx.fillRect(boundary,50,w-32-boundary,198);
  ctx.strokeStyle="#51616e";ctx.setLineDash([12,12]);ctx.beginPath();ctx.moveTo(32,145);ctx.lineTo(w-32,145);ctx.stroke();
  ctx.setLineDash([4,5]);ctx.strokeStyle="#65dfbf";ctx.beginPath();ctx.moveTo(boundary,44);ctx.lineTo(boundary,254);ctx.stroke();ctx.setLineDash([]);
  ctx.font="12px system-ui";ctx.fillStyle="#65dfbf";ctx.textAlign="center";ctx.fillText(data.range_m+" m model limit",boundary,32);
  ctx.fillStyle="#e5edf4";ctx.beginPath();ctx.arc(x(0),y(0),9,0,Math.PI*2);ctx.fill();ctx.fillText("Cyclist",x(0),y(0)+28);
  for(const v of s.truth){
    if(v.gap_m>250)continue;
    ctx.fillStyle="#8192a0";ctx.beginPath();ctx.arc(x(v.gap_m),y(v.lateral_m),7,0,Math.PI*2);ctx.fill();
    ctx.fillStyle="#cbd5df";ctx.fillText("#"+v.id,x(v.gap_m),y(v.lateral_m)-16);
  }
  for(const v of s.frame?.targets||[]){
    const px=x(v.range_m),py=205;
    ctx.strokeStyle=s.assessment.state==="FAULT"?"#d8a0ff":"#65dfbf";ctx.lineWidth=2;ctx.beginPath();ctx.moveTo(px,py-8);ctx.lineTo(px+8,py);ctx.lineTo(px,py+8);ctx.lineTo(px-8,py);ctx.closePath();ctx.stroke();ctx.lineWidth=1;
    ctx.fillStyle=ctx.strokeStyle;ctx.fillText("#"+v.id,px,py+23);
  }
  ctx.fillStyle="#9cabb9";for(let d=0;d<=250;d+=50){ctx.fillText(d+" m",x(d),280);}
  ctx.textAlign="left";ctx.fillText("Truth: longitudinal gap",35,306);ctx.textAlign="right";ctx.fillText("Radar: slant range (separate row)",w-30,306);
}
function drawTimeline(){
  const cv=$("timeline"),c=cv.getContext("2d"),w=cv.width,h=cv.height,n=data.samples.length;
  c.clearRect(0,0,w,h);
  data.samples.forEach((s,i)=>{c.fillStyle=colors[s.assessment.state];c.fillRect(i*w/n,15,w/n+0.5,34);});
  const x=index*w/(n-1);c.fillStyle="#fff";c.fillRect(Math.min(w-2,x),6,2,53);c.font="14px system-ui";c.fillStyle="#a5b3bf";
  for(let t=0;t<=20;t+=5){c.textAlign=t===0?"left":t===20?"right":"center";c.fillText(t+"s",t/20*w,75);}
}
function render(){
  if(!data)return;
  const s=data.samples[index], a=s.assessment, f=s.frame;
  $("seek").value=index;$("time").textContent=(s.now_ms/1000).toFixed(1)+" s";$("progress").textContent=(index+1)+" / "+data.samples.length+" frames";
  $("alert").className="alert "+a.state.toLowerCase();$("state").textContent=labels[a.state];
  $("reason").textContent=a.state==="FAULT"?a.reason.replaceAll("_"," "):a.state==="NO_DETECTION"?"No qualifying closing target":"Synthetic closing target";
  $("ttc").textContent=a.time_s<0?"—":a.time_s.toFixed(2)+" s";
  $("count").textContent=a.state==="FAULT"?"—":a.closing_count;$("target").textContent=a.target_id?"#"+a.target_id:"—";
  $("reference").textContent=labels[s.truth_assessment.state];
  $("instant").textContent=labels[s.instant_assessment.state];
  $("age").textContent=f?s.now_ms-f.captured_ms+" ms":"—";
  $("frameInfo").textContent=!f?"No frame received":(f.healthy?"Sensor reports healthy":"Sensor reports unhealthy")+(s.dropout?" · no fresh frame":"");
  $("rows").replaceChildren();
  for(const t of f?.targets||[]){const row=document.createElement("tr");for(const val of ["#"+t.id,t.range_m.toFixed(2),t.closing_mps.toFixed(2),(t.closing_mps*3.6).toFixed(1)]){const cell=document.createElement("td");cell.textContent=val;row.append(cell);} $("rows").append(row);}
  if(!f?.targets.length){const r=document.createElement("tr"),c=document.createElement("td");c.colSpan=4;c.textContent="No measured targets";r.append(c);$("rows").append(r);}
  drawRoad(s);drawTimeline();
}
async function load(){
  if(loading)return;loading=true;stop();enable(false);$("run").disabled=true;$("runStatus").textContent="Running C++ engine…";
  try{const q=new URLSearchParams({scenario:$("scenario").value,range:$("range").value,profile:$("profile").value,noise:$("noise").checked?"1":"0"});const r=await fetch("/api/simulate?"+q);if(!r.ok)throw Error("Simulation unavailable");data=await r.json();index=0;$("seek").max=data.samples.length-1;render();enable(true);$("runStatus").textContent="Native engine · "+data.samples.length+" frames";}
  catch(e){$("runStatus").textContent=e.message;data=null;$("state").textContent="UNAVAILABLE";$("reason").textContent="Run make and restart the lab";$("alert").className="alert fault";for(const id of ["ttc","count","target","age","reference","instant"])$(id).textContent="—";$("rows").replaceChildren();$("frameInfo").textContent="No current simulation";for(const id of ["road","timeline"]){const c=$(id);c.getContext("2d").clearRect(0,0,c.width,c.height);}}
  finally{loading=false;$("run").disabled=false;}
}
$("run").onclick=load;
$("seek").oninput=e=>{stop();index=Number(e.target.value);render();};
$("reset").onclick=()=>{stop();index=0;render();};
$("play").onclick=()=>{if(timer){stop();return;}if(index>=data.samples.length-1)index=0;render();$("play").textContent="Pause";timer=setInterval(()=>{if(index>=data.samples.length-1){stop();return;}index++;render();},data.dt_ms);};
$("export").onclick=()=>{const url=URL.createObjectURL(new Blob([JSON.stringify(data,null,2)],{type:"application/json"}));const a=document.createElement("a");a.href=url;a.download="veloradar-"+data.scenario+".json";a.click();setTimeout(()=>URL.revokeObjectURL(url),1000);};
for(const [state,label] of Object.entries(labels)){const span=document.createElement("span");span.className=state.toLowerCase();span.textContent="● "+label;$("legend").append(span);}
load();

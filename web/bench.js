"use strict";
const el = id => document.getElementById(id);
const ctx = el("plot").getContext("2d");
let data, position = 0, index = -1, playing = false, started, received;
const timed = () => data.duration != null;

function render() {
  const live = data?.mode === "live";
  const e = live ? data.event : data?.events[index];
  const age = live ? data.age + performance.now() - received : position - e?.ms;
  let message = "Radar unavailable · waiting for a report";
  let targets = [];
  if (e?.kind === "report") {
    if ((live || timed()) && age > 500) {
      message = "Radar unavailable · stale report";
    } else {
      targets = e.targets;
      message = targets.length ? targets.length + " measured target(s)" : "Decoded report · zero targets";
    }
  } else if (e?.kind === "invalid") message = "Radar unavailable · " + e.reason;
  else if (e?.kind === "zero-length") message = "Radar unavailable · zero-length packet";
  if (!data) message = "Radar unavailable · dashboard disconnected";
  el("status").textContent = message;
  el("status").className = message.startsWith("Radar unavailable") ? "fault" : "observed";
  const limit = Number(el("scale").value);
  ctx.clearRect(0, 0, 900, 320);
  ctx.font = "15px system-ui";
  ctx.fillStyle = "#9cabb9";
  ctx.strokeStyle = "#344a56";
  for (let i = 0; i <= 5; i++) {
    const x = 70 + i * 155;
    ctx.fillText((i * limit / 5) + " m", x - 8, 307);
    ctx.beginPath(); ctx.moveTo(x, 25); ctx.lineTo(x, 280); ctx.stroke();
  }
  for (const angle of [-120, -60, 0, 60, 120]) {
    const y = 150 - angle;
    ctx.fillText(angle + "°", 8, y + 5);
    ctx.beginPath(); ctx.moveTo(65, y); ctx.lineTo(845, y); ctx.stroke();
  }
  el("rows").replaceChildren();
  targets.forEach((t, i) => {
    const row = el("rows").insertRow();
    for (const value of [i + 1, t.range_m + " m", t.angle_deg + "°", t.direction, t.closing_mps.toFixed(2) + " m/s"]) {
      row.insertCell().textContent = value;
    }
    if (t.range_m > limit) return;
    const x = 70 + t.range_m / limit * 775, y = 150 - t.angle_deg;
    ctx.fillStyle = "#65dfbf";
    ctx.beginPath(); ctx.arc(x, y, 6, 0, 2 * Math.PI); ctx.fill();
    ctx.fillText(String(i + 1), x + 10, y - 5);
  });
  if (data?.mode === "replay") {
    el("time").textContent = timed() ? (position / 1000).toFixed(2) + " s" : "Timing unknown";
    el("seek").value = timed() ? position : index;
    el("back").disabled = index <= 0;
    el("next").disabled = index >= data.events.length - 1;
  }
}

function atTime(ms) {
  position = ms;
  let lo = 0, hi = data.events.length;
  while (lo < hi) {
    const mid = Math.floor((lo + hi) / 2);
    if (data.events[mid].ms <= ms) lo = mid + 1;
    else hi = mid;
  }
  index = lo - 1;
}
function pause() {
  playing = false;
  el("play").textContent = "Play";
}
function step(n) {
  pause();
  index += n;
  position = data.events[index].ms ?? 0;
  render();
}
el("back").onclick = () => step(-1);
el("next").onclick = () => step(1);
el("seek").oninput = () => {
  pause();
  if (timed()) atTime(Number(el("seek").value));
  else index = Number(el("seek").value);
  render();
};
el("play").onclick = () => {
  if (playing) return pause();
  if (position >= data.duration) atTime(0);
  playing = true;
  started = performance.now() - position;
  el("play").textContent = "Pause";
};
el("scale").onchange = render;

async function refresh() {
  const controller = new AbortController();
  const timeout = setTimeout(() => controller.abort(), 1000);
  try {
    const response = await fetch("/api/bench", {signal: controller.signal});
    if (!response.ok) throw Error();
    data = await response.json();
    received = performance.now();
    const replay = data.mode === "replay";
    el("mode").textContent = replay ? "RECORDED CAPTURE" : (data.transport || "LIVE USB");
    el("source").textContent = data.source + " · " + data.mapping + " direction mapping";
    el("controls").hidden = !replay;
    if (replay) {
      el("seek").max = timed() ? data.duration : data.events.length - 1;
      el("play").disabled = !timed();
      if (timed()) atTime(0); else index = 0;
    }
  } catch {
    data = null;
    el("controls").hidden = true;
  } finally {
    clearTimeout(timeout);
  }
  render();
  if (data?.mode !== "replay") setTimeout(refresh, 100);
}
setInterval(() => {
  if (playing) {
    atTime(Math.min(data.duration, performance.now() - started));
    if (position >= data.duration) pause();
    render();
  } else if (data?.mode === "live" && data.event?.kind === "report" &&
             data.age + performance.now() - received > 500) render();
}, 50);
refresh();

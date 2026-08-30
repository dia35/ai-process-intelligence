"""
Faz 4b - HTML/SVG/JS Event-Log Replay Animasyonu (garanti teslimat #2,
bkz. Downloads/faz4-baslangic.md, gorsel revizyon: faz4-tasarim-iyilestirme.md).

Bu script veri hazirlar (event log CSV'leri + KPI ozeti + istasyon layout
sirasi + hacim) ve statik, tek dosyalik outputs/production/replay.html'i
uretir. Harici kutuphane YOK (vanilla SVG + JS, kullanici onayi geregi) -
dogrudan tarayicida acilir, GitHub reposunda calisir.

Tasarim kararlari (kullanici onayli):
  - Karsilastirma modu: dropdown ile tek senaryo secimi + yaninda KPI ozet
    paneli (yan yana iki panel DEGIL).
  - Teknoloji: saf SVG + vanilla JS, D3 yok.
  - Layout: 10 yuksek hacimli istasyon ana akista, 14 dusuk hacimli aktivite
    kucuk "yan dal" kutulari olarak ikinci sirada.
  - Kutu genisligi n_obs'a (Faz 1 activity_stats.csv) GORE LOGARITMIK
    olceklenir - "10 buyuk / 14 kucuk" ayrimi artik gorsel olarak da
    ayirt edilebiliyor (onceki versiyonda hepsi ayni boyuttaydi - elestiri
    bkz. faz4-tasarim-iyilestirme.md madde 1).
  - Vaka isaretleri istasyonlar arasi GERCEKTEN hareket ediyor (interpolasyonlu
    gecis animasyonu) - onceki versiyonda kutudan kutuya anlik geciyordu,
    bu duzeltildi (elestiri madde 2).
  - Estetik yon: "teknik sema / atolye gosterge paneli" - koyu blueprint
    lacivert zemin, mat amber/yesil durum lambalari, kondanse baslik +
    monospace veri tipografisi (bkz. faz4-tasarim-iyilestirme.md).
  - Turkce karakterler HTML ciktisinda DUZELTILDI (ASCII indirgeme sadece
    .py yorum satirlarindaki alsigkanliktan geliyordu, HTML zaten UTF-8
    encoding ile yaziliyor - teknik bir gerekce yoktu).

Dogrulama: bu surumde headless Chrome ile GERCEKTEN ekran goruntusu alinip
gorsel olarak kontrol edildi (onceki surumde sadece `node --check` yapilmis,
bu yetersiz bulunmustu).

Performans notu: her senaryo ~4109 event satiri iceriyor (CRN sayesinde
tum senaryolarda ayni), 77 gunluk ufuk - zaman penceresi sinirlamasina
gerek yok, tum veri tek seferde yuklenir.
"""
import json
from pathlib import Path

import pandas as pd

PROJECT_ROOT = Path(__file__).resolve().parents[2]
OUT_DIR = PROJECT_ROOT / "outputs" / "production"

SCENARIOS = [
    "baseline", "demand_+20pct", "demand_+40pct",
    "capacity_+1", "capacity_+2", "combined_+40pct_+2cap",
]
SCENARIO_LABELS = {
    "baseline": "Baseline",
    "demand_+20pct": "Talep +%20",
    "demand_+40pct": "Talep +%40",
    "capacity_+1": "Kapasite +1",
    "capacity_+2": "Kapasite +2",
    "combined_+40pct_+2cap": "Talep+%40 & Kapasite+2",
}

MAIN_STATIONS = [
    "Turning", "Turning & Milling", "Grinding Rework", "Turning & Milling Q.C.",
    "Packing", "Lapping", "Final Inspection Q.C.", "Laser Marking",
    "Flat Grinding", "Round Grinding",
]
SIDE_STATIONS = [
    "Rework Milling", "SETUP     Turning & Milling", "Change Version", "Milling",
    "Turning Rework", "Setup", "Round  Q.C.", "Nitration Q.C.",
    "Turn & Mill. & Screw Assem", "Final Inspection", "Stress Relief",
    "Milling Q.C.", "Turning Q.C.", "Fix",
]


def load_scenario_events(name: str) -> list:
    df = pd.read_csv(OUT_DIR / f"des_event_log_{name}.csv")
    df = df.sort_values(["case_id", "queue_start_min"])
    return df[["case_id", "activity", "queue_start_min", "service_start_min", "service_end_min"]].values.tolist()


def load_kpi_summary() -> dict:
    with open(OUT_DIR / "des_kpi_summary.json", encoding="utf-8") as f:
        return json.load(f)


def load_station_volume() -> dict:
    """Faz 1'in gercek gozlemlenen n_obs degerleri - kutu boyutlandirma icin
    yapisal (senaryo-bagimsiz) hacim referansi."""
    df = pd.read_csv(OUT_DIR / "activity_stats.csv")
    return dict(zip(df["activity"], df["n_obs"].astype(int)))


HTML_TEMPLATE = """<!doctype html>
<html lang="tr">
<head>
<meta charset="utf-8">
<title>Üretim Hattı Replay - Faz 4</title>
<style>
  :root {
    --ink: #14213D;        /* zemin - koyu blueprint lacivert */
    --panel: #1F2E4D;      /* kart zemini */
    --grid: #3A5075;       /* ince cizgiler, baglanti hatlari */
    --line: #DCE8F5;       /* kutu kenarligi, teknik cizim beyazi / birincil metin */
    --muted: #7E93B8;      /* ikincil/soluk metin */
    --warn: #E3A008;       /* bekliyor - atolye ikaz lambasi (amber) */
    --active: #4C9A6B;     /* isleniyor - makine calisiyor lambasi (mat yesil) */
    --font-display: "Barlow Condensed", "Archivo Condensed", "Arial Narrow", sans-serif;
    --font-mono: "JetBrains Mono", "IBM Plex Mono", ui-monospace, "Cascadia Code", Consolas, monospace;
    --font-body: system-ui, -apple-system, "Segoe UI", sans-serif;
  }
  * { box-sizing: border-box; }
  body {
    font-family: var(--font-body);
    background: var(--ink); color: var(--line); margin: 0; padding: 20px;
  }
  h1 {
    font-family: var(--font-display); font-weight: 600; text-transform: uppercase;
    letter-spacing: 0.08em; font-size: 24px; margin: 0 0 2px; color: var(--line);
  }
  .subtitle { color: var(--muted); font-size: 13px; margin-bottom: 16px; font-family: var(--font-mono); }
  .layout { display: flex; gap: 16px; align-items: flex-start; }
  .controls {
    display: flex; gap: 14px; align-items: center; flex-wrap: wrap;
    margin-bottom: 12px; font-size: 13px; font-family: var(--font-mono);
  }
  select, button {
    font-family: var(--font-mono); font-size: 12px; padding: 5px 10px;
    border: 1px solid var(--grid); border-radius: 3px;
    background: var(--panel); color: var(--line); cursor: pointer;
  }
  button:hover, select:hover { border-color: var(--muted); }
  #timeLabel { font-variant-numeric: tabular-nums; color: var(--muted); min-width: 170px; }
  .legend { display: flex; gap: 16px; font-size: 12px; color: var(--muted); margin-bottom: 10px; font-family: var(--font-mono); }
  .legend span { display: inline-flex; align-items: center; gap: 5px; }
  .lamp { width: 10px; height: 10px; border-radius: 50%; display: inline-block; box-shadow: 0 0 4px currentColor; }
  #stage { border: 1px solid var(--grid); border-radius: 4px; background: var(--ink); }
  .station-label { font-family: var(--font-mono); font-size: 9px; letter-spacing: 0.03em; fill: var(--line); text-transform: uppercase; }
  .station-label-side { font-size: 7px; }
  .station-sublabel { font-family: var(--font-mono); font-size: 8px; fill: var(--muted); }
  .station-box { fill: var(--panel); }
  .connector { stroke: var(--grid); stroke-width: 1.5; }
  .connector-tick { stroke: var(--grid); stroke-width: 1.5; }
  .util-track { fill: var(--ink); }
  .util-fill { fill: var(--active); }
  .kpi-panel {
    width: 250px; border: 1px solid var(--grid); border-radius: 4px;
    padding: 14px; background: var(--panel); flex-shrink: 0;
  }
  .kpi-panel h3 {
    font-family: var(--font-display); text-transform: uppercase; letter-spacing: 0.06em;
    font-size: 15px; margin: 0 0 12px; color: var(--line); font-weight: 600;
  }
  .kpi-card { padding: 8px 0; border-bottom: 1px solid var(--grid); }
  .kpi-card .label { font-size: 10px; color: var(--muted); text-transform: uppercase; letter-spacing: 0.04em; font-family: var(--font-mono); }
  .kpi-card .value { font-family: var(--font-mono); font-size: 22px; color: var(--line); font-variant-numeric: tabular-nums; line-height: 1.3; }
  .kpi-card .bar-track { height: 4px; background: var(--ink); border-radius: 2px; margin-top: 4px; overflow: hidden; }
  .kpi-card .bar-fill { height: 100%; background: var(--active); }
  .limitation-note { font-size: 10px; color: var(--muted); margin-top: 16px; line-height: 1.5; font-family: var(--font-body); opacity: 0.85; }
  .scroll-x { overflow-x: auto; }
</style>
</head>
<body>
  <h1>Üretim Hattı Replay</h1>
  <div class="subtitle">// Production.xes'ten kalibre edilmiş SimPy DES simülasyonu — senaryo bazlı replay</div>

  <div class="controls">
    <label>Senaryo:
      <select id="scenarioSelect"></select>
    </label>
    <button id="playBtn">▶ Oynat</button>
    <button id="resetBtn">⟲ Başa Sar</button>
    <label>Hız:
      <select id="speedSelect">
        <option value="360">6 sim-saat/sn</option>
        <option value="1440" selected>1 sim-gün/sn</option>
        <option value="4320">3 sim-gün/sn</option>
        <option value="14400">10 sim-gün/sn</option>
      </select>
    </label>
    <input type="range" id="scrubber" min="0" max="1000" value="0" style="width:220px">
    <span id="timeLabel">Gün 0.0 / 0.0</span>
  </div>

  <div class="legend">
    <span><span class="lamp" style="background:var(--warn); color:var(--warn)"></span> BEKLİYOR (kuyrukta)</span>
    <span><span class="lamp" style="background:var(--active); color:var(--active)"></span> İŞLENİYOR (aktif)</span>
  </div>

  <div class="layout">
    <div class="scroll-x">
      <svg id="stage"></svg>
    </div>
    <div class="kpi-panel">
      <h3 id="kpiTitle">KPI Özeti</h3>
      <div id="kpiBody"></div>
      <div class="limitation-note">
        Kapasite (max_concurrent) gözlemlenen maksimum eş-zamanlılıktan
        türetilen bir ALT SINIR tahminidir; gerçek kurulu kapasite daha
        yüksek olabilir. Süre/varış dağılımları büyük ölçüde ampirik
        (bootstrap) örneklemeye dayanır (bkz. project_charter.md).
      </div>
    </div>
  </div>

<script>
const DATA = __DATA_JSON__;

const svgNS = "http://www.w3.org/2000/svg";
const stage = document.getElementById("stage");
const scenarioSelect = document.getElementById("scenarioSelect");
const speedSelect = document.getElementById("speedSelect");
const playBtn = document.getElementById("playBtn");
const resetBtn = document.getElementById("resetBtn");
const scrubber = document.getElementById("scrubber");
const timeLabel = document.getElementById("timeLabel");
const kpiBody = document.getElementById("kpiBody");
const kpiTitle = document.getElementById("kpiTitle");

let currentScenario = DATA.scenarios_order[0];
let caseEventsMap = {};      // case_id -> [[activity,qs,ss,se], ...] sorted
let maxTime = 1;
let simTime = 0;
let playing = false;
let lastFrameMs = null;
const TRANSITION_MS = 280;   // gorsel gecis suresi (duvar-saati, sim zamanindan bagimsiz)

// caseId -> { x, y, activity, state } - bir onceki karede cizilen konum,
// gecis animasyonunun "baslangic" noktasi olarak kullanilir
let lastVisual = {};
// caseId -> { fromX, fromY, toX, toY, startMs } - devam eden gecis
let transitions = {};

function buildCaseMap(events) {
  const map = {};
  for (const [caseId, activity, qs, ss, se] of events) {
    if (!map[caseId]) map[caseId] = [];
    map[caseId].push([activity, qs, ss, se]);
  }
  for (const k in map) map[k].sort((a, b) => a[1] - b[1]);
  return map;
}

function boxWidth(nObs) { return 74 + Math.log(Math.max(nObs, 1)) * 20; }
function boxStroke(nObs) { return 1 + Math.min(2.5, Math.log(Math.max(nObs, 1)) / 3); }

function wrapLabel(name, maxCharsPerLine) {
  const words = name.trim().split(/\\s+/);
  const lines = [];
  let current = "";
  for (const w of words) {
    const candidate = current ? current + " " + w : w;
    if (candidate.length > maxCharsPerLine && current) {
      lines.push(current);
      current = w;
    } else {
      current = candidate;
    }
    if (lines.length === 1 && !current) break;
  }
  if (current) lines.push(current);
  if (lines.length > 2) {
    const kept = lines.slice(0, 2);
    kept[1] = kept[1].length > maxCharsPerLine - 1
      ? kept[1].slice(0, maxCharsPerLine - 1) + "…"
      : kept[1] + "…";
    return kept;
  }
  return lines;
}

function stationLayout() {
  const main = DATA.stations.main;
  const side = DATA.stations.side;
  const vol = DATA.station_volume;
  const boxes = {};

  const mainY = 78, mainH = 78, gap = 40;
  let cx = 30;
  main.forEach((name) => {
    const w = boxWidth(vol[name] || 1);
    boxes[name] = { x: cx, y: mainY, w, h: mainH, main: true, nObs: vol[name] || 1 };
    cx += w + gap;
  });
  const flowWidth = cx - gap + 30;

  const sideY = mainY + mainH + 80, sideGap = 34, sideH = 46;
  let sx = 30, sy = sideY, rowMaxH = 0;
  side.forEach((name) => {
    const w = Math.max(boxWidth(vol[name] || 1) * 0.72, 78);
    if (sx + w > flowWidth && sx > 30) { sx = 30; sy += rowMaxH + sideGap + 16; rowMaxH = 0; }
    boxes[name] = { x: sx, y: sy, w, h: sideH, main: false, nObs: vol[name] || 1 };
    sx += w + sideGap;
    rowMaxH = Math.max(rowMaxH, sideH);
  });

  const totalH = sy + rowMaxH + 30;
  return { boxes, width: Math.max(flowWidth, sx + 30), height: totalH };
}
const LAYOUT = stationLayout();
const BOXES = LAYOUT.boxes;

function anchorCenter(box) { return { x: box.x + box.w / 2, y: box.y + box.h / 2 }; }

function drawStaticLayout() {
  stage.setAttribute("width", LAYOUT.width);
  stage.setAttribute("height", LAYOUT.height);
  while (stage.firstChild) stage.removeChild(stage.firstChild);

  // baglanti hatlari (ana akis, olcum cizgisi/dimension-line stili) - kutulardan ONCE cizilir
  const main = DATA.stations.main;
  for (let i = 0; i < main.length - 1; i++) {
    const a = BOXES[main[i]], b = BOXES[main[i + 1]];
    const y = a.y + a.h / 2;
    const x1 = a.x + a.w, x2 = b.x;
    const line = document.createElementNS(svgNS, "line");
    line.setAttribute("x1", x1); line.setAttribute("y1", y);
    line.setAttribute("x2", x2); line.setAttribute("y2", y);
    line.setAttribute("class", "connector");
    stage.appendChild(line);
    [x1, x2].forEach((tx) => {
      const tick = document.createElementNS(svgNS, "line");
      tick.setAttribute("x1", tx); tick.setAttribute("y1", y - 5);
      tick.setAttribute("x2", tx); tick.setAttribute("y2", y + 5);
      tick.setAttribute("class", "connector-tick");
      stage.appendChild(tick);
    });
  }

  for (const name in BOXES) {
    const b = BOXES[name];
    const rect = document.createElementNS(svgNS, "rect");
    rect.setAttribute("x", b.x); rect.setAttribute("y", b.y);
    rect.setAttribute("width", b.w); rect.setAttribute("height", b.h);
    rect.setAttribute("rx", 3);
    rect.setAttribute("class", "station-box");
    rect.setAttribute("stroke", "var(--line)");
    rect.setAttribute("stroke-width", boxStroke(b.nObs));
    stage.appendChild(rect);

    const lines = b.main ? [name] : wrapLabel(name, 15);
    const text = document.createElementNS(svgNS, "text");
    text.setAttribute("x", b.x + b.w / 2);
    text.setAttribute("y", b.y - 8 - (lines.length - 1) * 9);
    text.setAttribute("text-anchor", "middle");
    text.setAttribute("class", b.main ? "station-label" : "station-label station-label-side");
    lines.forEach((line, li) => {
      const tspan = document.createElementNS(svgNS, "tspan");
      tspan.setAttribute("x", b.x + b.w / 2);
      tspan.setAttribute("dy", li === 0 ? 0 : 9);
      tspan.textContent = line;
      text.appendChild(tspan);
    });
    stage.appendChild(text);

    const sub = document.createElementNS(svgNS, "text");
    sub.setAttribute("x", b.x + b.w / 2);
    sub.setAttribute("y", b.y + b.h + 12);
    sub.setAttribute("text-anchor", "middle");
    sub.setAttribute("class", "station-sublabel");
    sub.textContent = "n=" + b.nObs;
    stage.appendChild(sub);

    // utilization gosterge cubugu (kutu altinda, senaryoya gore guncellenir)
    const trackH = 4, trackY = b.y + b.h - trackH - 3;
    const track = document.createElementNS(svgNS, "rect");
    track.setAttribute("x", b.x + 5); track.setAttribute("y", trackY);
    track.setAttribute("width", b.w - 10); track.setAttribute("height", trackH);
    track.setAttribute("class", "util-track");
    stage.appendChild(track);
    const fill = document.createElementNS(svgNS, "rect");
    fill.setAttribute("id", "util-" + name.replace(/[^a-zA-Z0-9]/g, "_"));
    fill.setAttribute("x", b.x + 5); fill.setAttribute("y", trackY);
    fill.setAttribute("width", 0); fill.setAttribute("height", trackH);
    fill.setAttribute("class", "util-fill");
    stage.appendChild(fill);
  }

  const markerLayer = document.createElementNS(svgNS, "g");
  markerLayer.setAttribute("id", "markerLayer");
  stage.appendChild(markerLayer);
}

function updateUtilizationBars() {
  const kpi = DATA.kpi_summary[currentScenario];
  for (const name in BOXES) {
    const b = BOXES[name];
    const el = document.getElementById("util-" + name.replace(/[^a-zA-Z0-9]/g, "_"));
    if (!el) continue;
    const st = kpi.station_kpis[name];
    const util = st ? st.utilization : 0;
    el.setAttribute("width", Math.max(0, (b.w - 10) * Math.min(1, util)));
  }
}

function findStatus(caseEvents, t) {
  for (const [activity, qs, ss, se] of caseEvents) {
    if (t < qs) return null;
    if (t >= qs && t < ss) return { activity, state: "queued" };
    if (t >= ss && t < se) return { activity, state: "processing" };
  }
  return null;
}

function targetPosition(activity, state, slotIndex) {
  const b = BOXES[activity];
  if (!b) return null;
  if (state === "processing") {
    const cellSize = 9, cols = Math.max(1, Math.floor((b.w - 10) / cellSize));
    const col = slotIndex % cols, row = Math.floor(slotIndex / cols);
    return { x: b.x + 8 + col * cellSize, y: b.y + 14 + row * cellSize };
  }
  // queued: kutunun soluna dikey istif
  const col = slotIndex % 3, row = Math.floor(slotIndex / 3);
  return { x: b.x - 10 - col * 7, y: b.y + 12 + row * 8 };
}

function render(nowMs) {
  const layer = document.getElementById("markerLayer");
  while (layer.firstChild) layer.removeChild(layer.firstChild);

  const queued = {}, processing = {};
  for (const name in BOXES) { queued[name] = []; processing[name] = []; }

  const statuses = {};
  for (const caseId in caseEventsMap) {
    const status = findStatus(caseEventsMap[caseId], simTime);
    if (!status || !BOXES[status.activity]) continue;
    statuses[caseId] = status;
    (status.state === "queued" ? queued : processing)[status.activity].push(caseId);
  }

  // her istasyon icin, o an oradaki vakalara slot indeksi ata ve cizim konumunu hesapla
  const overflowCounts = {};
  for (const name in BOXES) {
    processing[name].forEach((caseId, i) => {
      drawCaseMarker(layer, caseId, name, "processing", targetPosition(name, "processing", i), nowMs);
    });
    const q = queued[name];
    q.slice(0, 10).forEach((caseId, i) => {
      drawCaseMarker(layer, caseId, name, "queued", targetPosition(name, "queued", i), nowMs);
    });
    if (q.length > 10) overflowCounts[name] = q.length - 10;
  }

  for (const name in overflowCounts) {
    const b = BOXES[name];
    const t = document.createElementNS(svgNS, "text");
    t.setAttribute("x", b.x - 10); t.setAttribute("y", b.y + b.h + 24);
    t.setAttribute("font-size", "8"); t.setAttribute("font-family", "var(--font-mono)");
    t.setAttribute("fill", "var(--muted)");
    t.textContent = "+" + overflowCounts[name] + " kuyrukta";
    layer.appendChild(t);
  }

  // artik gorunmeyen vakalarin (tamamlanmis) gecis/konum kaydini temizle
  for (const caseId in lastVisual) {
    if (!statuses[caseId]) { delete lastVisual[caseId]; delete transitions[caseId]; }
  }

  const days = simTime / 1440, maxDays = maxTime / 1440;
  timeLabel.textContent = `Gün ${days.toFixed(1)} / ${maxDays.toFixed(1)}`;
  scrubber.value = Math.round((simTime / maxTime) * 1000);
}

function drawCaseMarker(layer, caseId, activity, state, target, nowMs) {
  if (!target) return;
  const key = activity + "|" + state;
  const prev = lastVisual[caseId];
  let pos = target;

  if (playing && prev && prev.key !== key) {
    // istasyon/durum degisti -> yeni bir gecis baslat (bir onceki cizilen
    // ekran konumundan yeni hedefe, duvar-saati suresince interpolasyon)
    transitions[caseId] = { fromX: prev.x, fromY: prev.y, toX: target.x, toY: target.y, startMs: nowMs };
  }
  const tr = transitions[caseId];
  if (tr) {
    const p = Math.min(1, (nowMs - tr.startMs) / TRANSITION_MS);
    pos = { x: tr.fromX + (tr.toX - tr.fromX) * p, y: tr.fromY + (tr.toY - tr.fromY) * p };
    if (p >= 1) delete transitions[caseId];
  }

  const c = document.createElementNS(svgNS, "circle");
  c.setAttribute("cx", pos.x); c.setAttribute("cy", pos.y);
  c.setAttribute("r", state === "processing" ? 3.4 : 3);
  c.setAttribute("fill", state === "processing" ? "var(--active)" : "var(--warn)");
  layer.appendChild(c);

  lastVisual[caseId] = { x: target.x, y: target.y, key };
}

function renderKpiPanel() {
  const kpi = DATA.kpi_summary[currentScenario];
  kpiTitle.textContent = DATA.scenario_labels[currentScenario];
  const tm = kpi.station_kpis["Turning & Milling"] || {};
  const cards = [
    { label: "Tamamlanan Vaka", value: kpi.n_completed + "/" + kpi.n_arrived, bar: null },
    { label: "Ort. Lead Time", value: kpi.mean_lead_time_min.toFixed(0) + " dk", bar: null },
    { label: "Throughput", value: kpi.throughput_per_day.toFixed(2) + " vaka/gün", bar: null },
    { label: "T&M Kullanım", value: (tm.utilization * 100).toFixed(1) + "%", bar: tm.utilization },
    { label: "T&M Kuyruk Bekleme", value: (tm.mean_queue_wait_min || 0).toFixed(2) + " dk", bar: null },
  ];
  kpiBody.innerHTML = cards.map((c) => `
    <div class="kpi-card">
      <div class="label">${c.label}</div>
      <div class="value">${c.value}</div>
      ${c.bar !== null ? `<div class="bar-track"><div class="bar-fill" style="width:${Math.min(100, c.bar * 100)}%"></div></div>` : ""}
    </div>
  `).join("");
}

function loadScenario(name) {
  currentScenario = name;
  const events = DATA.scenarios[name];
  caseEventsMap = buildCaseMap(events);
  maxTime = 0;
  for (const k in caseEventsMap) {
    const last = caseEventsMap[k][caseEventsMap[k].length - 1];
    maxTime = Math.max(maxTime, last[3]);
  }
  simTime = 0;
  lastVisual = {}; transitions = {};
  renderKpiPanel();
  updateUtilizationBars();
  render(performance.now());
}

function tick(nowMs) {
  if (!playing) { lastFrameMs = null; return; }
  if (lastFrameMs === null) lastFrameMs = nowMs;
  const dtSec = (nowMs - lastFrameMs) / 1000;
  lastFrameMs = nowMs;
  const speed = parseFloat(speedSelect.value);
  simTime = Math.min(maxTime, simTime + dtSec * speed);
  render(nowMs);
  if (simTime >= maxTime) { playing = false; playBtn.textContent = "▶ Oynat"; return; }
  requestAnimationFrame(tick);
}

scenarioSelect.addEventListener("change", () => loadScenario(scenarioSelect.value));
playBtn.addEventListener("click", () => {
  playing = !playing;
  playBtn.textContent = playing ? "⏸ Duraklat" : "▶ Oynat";
  if (playing) requestAnimationFrame(tick);
});
resetBtn.addEventListener("click", () => {
  simTime = 0; playing = false; playBtn.textContent = "▶ Oynat";
  lastVisual = {}; transitions = {};
  render(performance.now());
});
scrubber.addEventListener("input", () => {
  playing = false; playBtn.textContent = "▶ Oynat";
  simTime = (scrubber.value / 1000) * maxTime;
  lastVisual = {}; transitions = {};
  render(performance.now());
});

DATA.scenarios_order.forEach(name => {
  const opt = document.createElement("option");
  opt.value = name; opt.textContent = DATA.scenario_labels[name];
  scenarioSelect.appendChild(opt);
});

drawStaticLayout();
loadScenario(currentScenario);
</script>
</body>
</html>
"""


def main():
    scenarios_data = {name: load_scenario_events(name) for name in SCENARIOS}
    kpi_summary = load_kpi_summary()
    station_volume = load_station_volume()

    payload = {
        "scenarios_order": SCENARIOS,
        "scenario_labels": SCENARIO_LABELS,
        "scenarios": scenarios_data,
        "kpi_summary": kpi_summary,
        "stations": {"main": MAIN_STATIONS, "side": SIDE_STATIONS},
        "station_volume": station_volume,
    }

    html = HTML_TEMPLATE.replace("__DATA_JSON__", json.dumps(payload, ensure_ascii=False))

    out_path = OUT_DIR / "replay.html"
    with open(out_path, "w", encoding="utf-8") as f:
        f.write(html)

    size_mb = out_path.stat().st_size / (1024 * 1024)
    print(f"Yazildi: {out_path} ({size_mb:.2f} MB)")


if __name__ == "__main__":
    main()

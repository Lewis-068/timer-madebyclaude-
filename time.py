"""
자습 타이머 — 소리 없는 스탠드 불빛 타이머
실행:  streamlit run app.py
"""
import json

import streamlit as st
import streamlit.components.v1 as components

st.set_page_config(
    page_title="자습 타이머",
    page_icon="🕯️",
    layout="centered",
    initial_sidebar_state="collapsed",
)

# ───────────────────────── 설정 (사이드바) ─────────────────────────
DEFAULT = dict(focus=50, short=10, long=20, every=4, auto=False)
cfg = st.session_state.setdefault("cfg", DEFAULT.copy())

with st.sidebar:
    st.markdown("### 시간 설정")
    with st.form("settings"):
        focus = st.number_input("집중 (분)", 1, 180, cfg["focus"])
        short = st.number_input("짧은 휴식 (분)", 1, 60, cfg["short"])
        long_ = st.number_input("긴 휴식 (분)", 1, 120, cfg["long"])
        every = st.number_input("몇 번 집중하면 긴 휴식?", 2, 8, cfg["every"])
        auto = st.checkbox("끝나면 다음 타이머 자동 시작", cfg["auto"])
        if st.form_submit_button("적용"):
            st.session_state.cfg = dict(
                focus=focus, short=short, long=long_, every=every, auto=auto
            )
            st.rerun()
    st.caption("단축키: Space 시작/정지 · R 처음으로 · S 건너뛰기")

# Streamlit 기본 UI를 최대한 조용하게
st.markdown(
    """
    <style>
      #MainMenu, footer, [data-testid="stToolbar"], [data-testid="stDecoration"] {display:none !important;}
      header[data-testid="stHeader"] {background:transparent;}
      [data-testid="collapsedControl"], [data-testid="stSidebarCollapsedControl"] {opacity:.25;}
      [data-testid="collapsedControl"]:hover, [data-testid="stSidebarCollapsedControl"]:hover {opacity:1;}
      .block-container {padding-top:.5rem; padding-bottom:0; max-width:900px;}
      .stApp {background:#0F1724;}
    </style>
    """,
    unsafe_allow_html=True,
)

# ───────────────────────── 타이머 본체 (브라우저에서 실행) ─────────────────────────
# 카운트다운은 JS가 직접 돌려서 Streamlit이 매초 새로고침되지 않고, 깜빡임도 없음.
# 시각은 Date.now() 기준이라 탭이 백그라운드여도 안 밀림.
# 상태는 localStorage에 저장돼서 새로고침해도 이어짐.
HTML = r"""
<!doctype html>
<html lang="ko">
<head>
<meta charset="utf-8">
<meta name="viewport" content="width=device-width,initial-scale=1">
<link rel="preconnect" href="https://fonts.googleapis.com">
<link rel="preconnect" href="https://fonts.gstatic.com" crossorigin>
<link href="https://fonts.googleapis.com/css2?family=Big+Shoulders+Display:wght@200;300;500&family=Gowun+Dodum&display=swap" rel="stylesheet">
<style>
:root{--ink:#0F1724;--paper:#EDE6D6;--muted:#7A8599;--rgb:243,181,98;--accent:rgb(var(--rgb));--p:1}
body.rest{--rgb:134,183,166}
*{box-sizing:border-box;margin:0;padding:0}
html,body{height:100%}
body{
  background:var(--ink);color:var(--paper);
  font-family:'Gowun Dodum',system-ui,-apple-system,'Malgun Gothic',sans-serif;
  display:flex;align-items:center;justify-content:center;overflow:hidden;position:relative;
}

/* 스탠드 불빛: 시간이 줄어들수록 작아지고 어두워짐 */
.glow{
  position:absolute;left:50%;top:-14%;width:130vmin;height:130vmin;margin-left:-65vmin;border-radius:50%;
  background:radial-gradient(closest-side,rgba(var(--rgb),.5),rgba(var(--rgb),.14) 55%,transparent 72%);
  opacity:calc(.1 + .62 * var(--p));
  transform:scale(calc(.5 + .5 * var(--p)));
  transition:opacity 1s linear,transform 1s linear;
  pointer-events:none;
}
/* 끝났을 때: 소리 대신 불빛이 천천히 숨 쉼 (번쩍임 없음) */
@keyframes breathe{0%,100%{opacity:.3}50%{opacity:.95}}
body.pulse .glow{animation:breathe 2.6s ease-in-out infinite;transform:scale(1)}

main{position:relative;z-index:1;display:flex;flex-direction:column;align-items:center;text-align:center;width:100%;padding:0 12px}

.tabs{display:flex;gap:1.8rem;margin-bottom:.2rem}
.tabs button{
  background:none;border:0;border-bottom:1.5px solid transparent;color:var(--muted);
  font:inherit;font-size:1rem;padding:.3rem 0;cursor:pointer;transition:color .2s,border-color .2s,opacity .2s;
}
.tabs button.on{color:var(--paper);border-color:var(--accent)}
.tabs button:disabled{cursor:default}
body.running .tabs button:not(.on){opacity:.35}

.time{
  display:flex;justify-content:center;align-items:baseline;
  font-family:'Big Shoulders Display','Arial Narrow',sans-serif;font-weight:300;
  font-size:min(27vw,44vh);line-height:1.05;color:var(--paper);
  text-shadow:0 0 40px rgba(var(--rgb),.25);
}
.time .d{display:inline-block;width:.5em;text-align:center}
.time .c{display:inline-block;width:.22em;text-align:center;opacity:.5}

.track{width:min(72%,430px);height:2px;background:rgba(237,230,214,.12);border-radius:2px;overflow:hidden;margin:.4rem 0 1rem}
.track i{display:block;height:100%;width:100%;background:var(--accent);transform-origin:left center;transform:scaleX(var(--p));transition:transform 1s linear}

.status{color:var(--muted);font-size:1rem;min-height:1.5em}

.controls{display:flex;align-items:center;gap:.4rem;margin-top:1.2rem}
.main-btn{
  padding:.8rem 2.8rem;border-radius:999px;border:1.5px solid var(--accent);background:transparent;color:var(--accent);
  font:inherit;font-size:1.15rem;cursor:pointer;transition:background .2s,color .2s;
}
.main-btn:hover{background:var(--accent);color:var(--ink)}
.ghost{background:none;border:0;color:var(--muted);font:inherit;cursor:pointer;padding:.5rem .9rem;transition:color .2s}
.ghost:hover{color:var(--paper)}
button:focus-visible{outline:2px solid var(--accent);outline-offset:3px}

.dots{display:flex;gap:.65rem;margin-top:1.8rem}
.dots i{width:7px;height:7px;border-radius:50%;border:1px solid var(--muted);transition:background .3s,border-color .3s}
.dots i.f{background:var(--accent);border-color:var(--accent)}
.today{margin-top:.8rem;color:var(--muted);font-size:.9rem}

@media (prefers-reduced-motion:reduce){
  .glow,.track i{transition:none}
  body.pulse .glow{animation:none}
}
</style>
</head>
<body>
<div class="glow"></div>
<main>
  <nav class="tabs" id="tabs"></nav>
  <div class="time" id="time">00:00</div>
  <div class="track"><i></i></div>
  <p class="status" id="status"></p>
  <div class="controls">
    <button class="main-btn" id="main"></button>
    <button class="ghost" id="reset">처음으로</button>
    <button class="ghost" id="skip">건너뛰기</button>
  </div>
  <div class="dots" id="dots"></div>
  <p class="today" id="today"></p>
</main>

<script>
(function(){
  const CFG = __CFG__;
  const KEY = 'studytimer.v1', TKEY = 'studytimer.today';
  const MODES = {
    focus:{name:'집중',      min:CFG.focus, rest:false},
    short:{name:'짧은 휴식', min:CFG.short, rest:true},
    long: {name:'긴 휴식',   min:CFG.long,  rest:true}
  };
  const cfgKey = JSON.stringify([CFG.focus, CFG.short, CFG.long, CFG.every]);
  const $ = id => document.getElementById(id);
  const dur = m => Math.round(MODES[m].min * 60000);

  let S = {mode:'focus', running:false, endTs:0, remain:dur('focus'), cycle:0, finished:false, wasFocus:false, cfg:cfgKey};
  let T = {date:'', ms:0, done:0};
  let lastSec = -1, pulseTimer = null;

  const dateStr = () => { const d = new Date(); return d.getFullYear()+'-'+(d.getMonth()+1)+'-'+d.getDate(); };

  function load(){
    try{ const s = JSON.parse(localStorage.getItem(KEY)); if(s) S = Object.assign(S, s); }catch(e){}
    try{ const t = JSON.parse(localStorage.getItem(TKEY)); if(t) T = t; }catch(e){}
    if(T.date !== dateStr()) T = {date:dateStr(), ms:0, done:0};
  }
  function save(){
    try{
      S.cfg = cfgKey;
      localStorage.setItem(KEY, JSON.stringify(S));
      localStorage.setItem(TKEY, JSON.stringify(T));
    }catch(e){}
  }

  // ── 렌더 ──
  const fmt = ms => {
    const s = Math.ceil(ms/1000), m = Math.floor(s/60), r = s%60;
    return String(m).padStart(2,'0') + ':' + String(r).padStart(2,'0');
  };
  const fmtDur = ms => {
    const m = Math.floor(ms/60000), h = Math.floor(m/60);
    return h ? h+'시간 '+(m%60)+'분' : m+'분';
  };

  // 탭 / 점은 한 번만 만들고 클래스만 갱신
  Object.keys(MODES).forEach(k => {
    const b = document.createElement('button');
    b.dataset.m = k; b.textContent = MODES[k].name;
    $('tabs').appendChild(b);
  });
  for(let i=0;i<CFG.every;i++) $('dots').appendChild(document.createElement('i'));

  let prevTime = '';
  function render(){
    const total = dur(S.mode);
    const p = Math.max(0, Math.min(1, S.remain/total));
    const b = document.body;
    b.style.setProperty('--p', p);
    b.classList.toggle('rest', MODES[S.mode].rest);
    b.classList.toggle('running', S.running);

    const t = fmt(S.remain);
    if(t !== prevTime){
      prevTime = t;
      $('time').innerHTML = t.split('').map(ch =>
        ch === ':' ? '<span class="c">:</span>' : '<span class="d">'+ch+'</span>').join('');
    }

    [...$('tabs').children].forEach(btn => {
      btn.classList.toggle('on', btn.dataset.m === S.mode);
      btn.disabled = S.running;
    });
    [...$('dots').children].forEach((d,i) => d.classList.toggle('f', i < S.cycle));

    const started = S.remain < total;
    $('main').textContent = S.running ? '일시정지' : (started && !S.finished ? '이어서' : '시작');
    $('status').textContent =
      S.finished ? (S.wasFocus ? '한 세션 끝! 잠깐 쉬어요.' : '쉬는 시간 끝. 다시 앉아볼까요?')
      : S.running ? (MODES[S.mode].rest ? '눈 좀 쉬어요' : '지금은 집중 시간')
      : started ? '멈춤' : '준비되면 시작을 눌러요';
    $('today').textContent = '오늘 ' + fmtDur(T.ms) + ' 공부 · ' + T.done + '세션';

    let title = '자습 타이머';
    if(S.running) title = t + ' · ' + MODES[S.mode].name;
    else if(S.finished) title = '끝! · 자습 타이머';
    document.title = title;
    try{ window.parent.document.title = title; }catch(e){}
  }

  // ── 동작 ──
  function tick(){
    if(!S.running) return;
    const before = S.remain;
    S.remain = Math.max(0, S.endTs - Date.now());
    if(S.mode === 'focus') T.ms += Math.max(0, before - S.remain);
    if(S.remain <= 0){ complete(); return; }
    const sec = Math.ceil(S.remain/1000);
    if(sec !== lastSec){ lastSec = sec; render(); save(); }
  }
  function start(){
    if(S.running) return;
    if(S.remain <= 0) S.remain = dur(S.mode);
    S.endTs = Date.now() + S.remain;
    S.running = true; S.finished = false;
    stopPulse(); render(); save();
  }
  function pause(){
    if(!S.running) return;
    tick(); S.running = false; render(); save();
  }
  const toggle = () => S.running ? pause() : start();
  function reset(){
    S.running = false; S.remain = dur(S.mode); S.finished = false;
    stopPulse(); render(); save();
  }
  function setMode(m){
    if(S.running) return;
    S.mode = m; S.remain = dur(m); S.finished = false;
    stopPulse(); render(); save();
  }
  function advance(completed){
    const m = S.mode; let next;
    S.wasFocus = (m === 'focus');
    if(m === 'focus'){
      if(completed){ T.done++; S.cycle++; }
      next = (S.cycle >= CFG.every) ? 'long' : 'short';
    } else {
      if(m === 'long') S.cycle = 0;
      next = 'focus';
    }
    S.mode = next; S.remain = dur(next); S.running = false;
  }
  function complete(){
    advance(true);
    S.finished = true;
    startPulse(); render(); save();
    if(CFG.auto) setTimeout(start, 1500);
  }
  function skip(){
    if(S.running) pause();
    advance(false);
    S.finished = false;
    stopPulse(); render(); save();
  }
  function startPulse(){
    document.body.classList.add('pulse');
    clearTimeout(pulseTimer);
    pulseTimer = setTimeout(stopPulse, 15000);
  }
  function stopPulse(){ document.body.classList.remove('pulse'); clearTimeout(pulseTimer); }

  // ── 이벤트 ──
  const done = fn => () => { fn(); if(document.activeElement) document.activeElement.blur(); };
  $('main').addEventListener('click', done(toggle));
  $('reset').addEventListener('click', done(reset));
  $('skip').addEventListener('click', done(skip));
  $('tabs').addEventListener('click', e => {
    const b = e.target.closest('button'); if(b) done(() => setMode(b.dataset.m))();
  });

  function onKey(e){
    const tag = (e.target && e.target.tagName) || '';
    if(/INPUT|TEXTAREA|SELECT|BUTTON/.test(tag) || e.metaKey || e.ctrlKey || e.altKey) return;
    if(e.code === 'Space'){ e.preventDefault(); toggle(); }
    else if(e.key === 'r' || e.key === 'R') reset();
    else if(e.key === 's' || e.key === 'S') skip();
  }
  document.addEventListener('keydown', onKey);
  try{ // 부모 페이지에서도 단축키가 먹게 (재실행 시 중복 등록 방지)
    const P = window.parent;
    if(P.__studyKey) P.document.removeEventListener('keydown', P.__studyKey);
    P.__studyKey = onKey;
    P.document.addEventListener('keydown', onKey);
  }catch(e){}

  // ── 시작 ──
  load();
  if(S.cfg !== cfgKey && !S.running){ S.remain = dur(S.mode); S.finished = false; } // 설정이 바뀌면 새 시간으로
  if(S.running){
    S.remain = Math.max(0, S.endTs - Date.now());
    if(S.remain <= 0){ complete(); }
  }
  render(); save();
  setInterval(tick, 250);
  document.addEventListener('visibilitychange', tick);
})();
</script>
</body>
</html>
"""
[theme]
base = "dark"
primaryColor = "#F3B562"
backgroundColor = "#0F1724"
secondaryBackgroundColor = "#17223A"
textColor = "#EDE6D6"

[browser]
gatherUsageStats = false

components.html(HTML.replace("__CFG__", json.dumps(cfg)), height=640, scrolling=False)

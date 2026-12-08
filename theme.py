"""
theme.py
Look and animations: Swiss / monochrome editorial style.
Clash Display headlines, Satoshi body text, echo-stack titles, pill buttons,
hairline borders, dark footer and the TextPressure hero.
"""

from html import escape

import streamlit as st

CSS = """
<style>
@import url('https://api.fontshare.com/v2/css?f[]=clash-display@600,700&f[]=satoshi@400,500,700&display=swap');
@import url('https://fonts.googleapis.com/css2?family=Instrument+Serif:ital@1&display=swap');

:root{
  --bg:#f2f2f2; --ink:#111111; --line:rgba(30,30,30,.12); --muted:#5f5f5f;
  --high:#b3261e; --medium:#8a5a00; --low:#2f6b3a;
  --display:'Clash Display','Arial Black',system-ui,sans-serif;
  --body:'Satoshi',system-ui,-apple-system,'Segoe UI',sans-serif;
  --ease:cubic-bezier(.77,0,.175,1); --content:1180px;
}
.stApp{background:var(--bg);}
.stApp, .stApp p, .stApp li, .stApp label, .stApp button, .stApp input{font-family:var(--body);}
.stApp h1,.stApp h2,.stApp h3,.stApp h4{font-family:var(--display);letter-spacing:-.02em;}
.stMainBlockContainer{max-width:var(--content);padding-top:5rem;padding-bottom:0;}

/* fixed navigation bar (replaces Streamlit's own header) */
header[data-testid="stHeader"]{display:none;}
.st-key-nav{position:fixed;top:0;left:0;right:0;z-index:999;height:60px;align-items:center;
  flex-wrap:nowrap;gap:.4rem;padding:0 max(.8rem,calc(50vw - var(--content)/2 + 5rem));
  background:rgba(242,242,242,.9);backdrop-filter:blur(12px);-webkit-backdrop-filter:blur(12px);
  border-bottom:1px solid var(--line);}
.st-key-nav [data-testid="stPageLink-NavLink"]{border-radius:999px;border:1px solid transparent;
  padding:.35rem 1rem;transition:border-color .2s;}
.st-key-nav [data-testid="stPageLink-NavLink"] p{text-transform:uppercase;font-size:13px;
  font-weight:700;letter-spacing:.08em;white-space:nowrap;}
.st-key-nav [data-testid="stPageLink-NavLink"]:hover{border-color:#1e1e1e;background:transparent;}
.st-key-nav [class*="st-key-navon_"] [data-testid="stPageLink-NavLink"]{background:#111;}
.st-key-nav [class*="st-key-navon_"] p{color:#fff;}
.st-key-nav [class*="st-key-navon_"] [data-testid="stPageLink-NavLink"]:hover{background:#111;}

/* history rows: checkbox and card stay on one line on every screen */
[class*="st-key-row_"] [data-testid="stHorizontalBlock"]:not([data-testid="stExpander"] *){flex-wrap:nowrap;gap:.6rem;}
[class*="st-key-row_"] [data-testid="stColumn"]:not([data-testid="stExpander"] *):first-child{flex:0 0 28px!important;min-width:28px!important;width:28px!important;}
[class*="st-key-row_"] [data-testid="stColumn"]:not([data-testid="stExpander"] *):last-child{flex:1 1 0!important;min-width:0!important;width:auto!important;}

/* the animated title scales with the screen */
[data-testid="stIFrame"], [data-testid="stElementContainer"]:has(> [data-testid="stIFrame"]){
  height:clamp(110px,20vw,230px)!important;}
[data-testid="stElementContainer"]:has(> [data-testid="stIFrame"]){flex:0 0 auto!important;}

/* pill buttons */
.stApp [data-testid^="stBaseButton-secondary"], .stApp [data-testid="stBaseButton-primary"]{
  border-radius:999px;border:1px solid #1e1e1e;font-weight:700;letter-spacing:.03em;
  padding:.55rem 1.4rem;transition:background .25s,color .25s,transform .25s var(--ease);}
.stApp [data-testid^="stBaseButton-secondary"]{background:transparent;color:var(--ink);}
.stApp [data-testid^="stBaseButton-secondary"]:hover:not(:disabled){background:var(--ink);color:#fff;}
.stApp [data-testid="stBaseButton-primary"]{background:var(--ink);color:#fff;}
.stApp [data-testid="stBaseButton-primary"]:hover:not(:disabled){background:transparent;color:var(--ink);}
.stApp [data-testid^="stBaseButton"] p{color:inherit;}
.stApp [data-testid^="stBaseButton"]:hover:not(:disabled){transform:translateY(-2px);}
.stApp [data-testid^="stBaseButton"]:disabled{opacity:.35;}

[data-testid="stFileUploaderDropzone"]{background:#fff;border:1px dashed #1e1e1e;border-radius:4px;
  padding:2rem;transition:background .25s;}
[data-testid="stFileUploaderDropzone"]:hover{background:#fafafa;}
[data-testid="stExpander"] details{background:#fff;border:1px solid var(--line);border-radius:4px;}
[data-testid="stMetric"]{background:#fff;border:1px solid var(--line);border-radius:4px;padding:1rem;}
[data-testid="stMetricValue"]{font-family:var(--display);}

/* ---------- animations ---------- */
@keyframes rise{from{opacity:0;transform:translateY(28px)}to{opacity:1;transform:none}}
@keyframes reveal{from{clip-path:inset(0 0 100% 0)}to{clip-path:inset(-20% -5% -20% -5%)}}
@keyframes echo{from{transform:translate(0,0);opacity:0}to{opacity:1}}
@keyframes slide{to{transform:translateX(-50%)}}
@keyframes grow{from{height:0}to{height:64px}}
@keyframes scan{0%{left:-30%}100%{left:100%}}
.rise{animation:rise .7s var(--ease) both;animation-delay:var(--d,0s);}

.eyebrow{font-size:12px;font-weight:700;letter-spacing:.18em;text-transform:uppercase;color:var(--muted);}
.lead{font-size:1.1rem;color:var(--muted);max-width:56ch;margin:.5rem auto 0;text-align:center;}
.center{text-align:center;}

/* typographic echo stack */
.echo{position:relative;font-family:var(--display);font-weight:700;line-height:.9;
  letter-spacing:-.05em;font-size:clamp(3rem,10vw,8.5rem);text-transform:uppercase;
  width:max-content;max-width:100%;margin:.8rem auto .6rem;padding:.16em 0 0 .16em;
  white-space:nowrap;animation:reveal .8s var(--ease) both;}
.echo span{display:block;position:relative;z-index:5;color:var(--ink);}
.echo i{position:absolute;left:.16em;top:.16em;font-style:normal;pointer-events:none;
  user-select:none;animation:echo .8s var(--ease) both;animation-delay:.35s;}
.echo i:nth-of-type(1){z-index:4;color:#bfbfbf;translate:-.04em -.04em;}
.echo i:nth-of-type(2){z-index:3;color:#c9c9c9;translate:-.08em -.08em;}
.echo i:nth-of-type(3){z-index:2;color:#d1d1d1;translate:-.12em -.12em;}
.echo i:nth-of-type(4){z-index:1;color:#d9d9d9;translate:-.16em -.16em;}

.marquee{overflow:hidden;border-block:1px solid var(--line);padding:.8rem 0;margin:1.5rem 0;}
.marquee div{display:flex;width:max-content;animation:slide 28s linear infinite;}
.marquee span{font-family:var(--display);font-weight:600;font-size:1.1rem;text-transform:uppercase;
  padding-right:3rem;white-space:nowrap;}

.hairline{width:1px;height:64px;background:var(--line);margin:3rem auto 1.5rem;animation:grow 1s var(--ease);}
.quote{font-family:var(--display);font-weight:600;font-size:clamp(2rem,4.5vw,3.5rem);line-height:1.05;
  text-align:center;max-width:18ch;margin:0 auto 2rem;letter-spacing:-.03em;}
.quote em{font-family:'Instrument Serif',Georgia,serif;font-weight:400;}

.grid3{display:grid;grid-template-columns:repeat(3,1fr);gap:32px;margin:1rem 0;}
.grid4{display:grid;grid-template-columns:repeat(4,1fr);gap:16px;margin:1rem 0;}
.card{border:1px solid var(--line);border-radius:4px;padding:1.6rem;transition:background .3s,transform .4s var(--ease);}
.card:hover{background:#fff;transform:translateY(-4px);}
.card h3{margin:.8rem 0 .3rem;padding:0;font-size:1.4rem;}
.card p{color:var(--muted);margin:0;}
.shape{width:64px;height:64px;border:1px solid #1e1e1e;display:grid;place-items:center;transition:transform .4s var(--ease);}
.shape::after{content:"";width:22px;height:22px;background:var(--ink);}
.shape.circle{border-radius:50%;} .shape.circle::after{border-radius:50%;}
.shape.diamond::after{rotate:45deg;}
.card:hover .shape{transform:rotate(12deg);}

/* count-up numbers */
@property --n{syntax:'\\3C integer>';initial-value:0;inherits:false;}
@keyframes count{from{--n:0}to{--n:var(--to)}}
.count{--n:var(--to);counter-reset:n var(--n);animation:count 1.3s var(--ease);}
.count::after{content:counter(n);}
.stat{border-top:1px solid #1e1e1e;padding-top:.8rem;}
.stat b{display:block;font-family:var(--display);font-size:clamp(2.4rem,5vw,4rem);line-height:1;}

/* last prediction */
.last{display:grid;grid-template-columns:minmax(220px,340px) minmax(0,1fr);gap:24px;margin:1rem 0;}
.pill{background:#111;color:#f6f6f6;border-radius:999px;min-height:430px;display:flex;
  flex-direction:column;align-items:center;justify-content:center;gap:1.4rem;transition:transform .4s var(--ease);}
.pill:hover{transform:scale(1.02);}
@property --p{syntax:'\\3C number>';initial-value:0;inherits:false;}
@keyframes ring{from{--p:0}to{--p:var(--score)}}
.ring{--p:var(--score);width:180px;height:180px;border-radius:50%;display:grid;place-items:center;
  background:conic-gradient(#f6f6f6 calc(var(--p)*1%),#333 0);animation:ring 1.4s var(--ease);}
.ring div{width:156px;height:156px;border-radius:50%;background:#111;display:grid;place-items:center;
  font-family:var(--display);font-size:3.6rem;}
.panel{background:#fff;border:1px solid var(--line);border-radius:4px;padding:2rem;min-width:0;}
.panel h2{margin:.3rem 0;padding:0;overflow-wrap:anywhere;}
.finding{display:flex;gap:.8rem;border-top:1px solid var(--line);padding:.7rem 0;overflow-wrap:anywhere;}
.row{display:grid;grid-template-columns:1fr auto auto;gap:1.5rem;border-top:1px solid var(--line);
  padding:.9rem .4rem;transition:background .2s,padding .3s var(--ease);}
.row:hover{background:#fff;padding-inline:1rem;}
.row span:first-child{overflow-wrap:anywhere;font-weight:700;}
.meta{color:var(--muted);font-size:.9rem;}

.tag{display:inline-block;border:1px solid currentColor;border-radius:999px;padding:.05rem .6rem;
  font-size:11px;font-weight:700;letter-spacing:.08em;text-transform:uppercase;height:max-content;white-space:nowrap;}
.tag.high{color:var(--high);} .tag.medium{color:var(--medium);} .tag.low{color:var(--low);}
.tag.neutral{color:var(--muted);}

.scanner{background:#111;color:#f6f6f6;border-radius:4px;padding:1.4rem 1.6rem;position:relative;overflow:hidden;}
.scanner::after{content:"";position:absolute;bottom:0;left:-30%;width:30%;height:3px;background:#f6f6f6;
  animation:scan 1.3s var(--ease) infinite;}
.scanner b{font-family:var(--display);font-size:1.3rem;display:block;overflow-wrap:anywhere;}

.footer{background:#1e1e1e;color:rgba(246,246,246,.65);border-top:1px solid rgba(255,255,255,.05);
  margin:4rem calc(50% - 50vw) 0;padding:3rem max(1.5rem,calc(50vw - var(--content)/2 + 5rem));
  display:grid;grid-template-columns:2fr 1fr 1fr 1fr;gap:32px;font-size:.9rem;}
.footer b{display:block;color:#f6f6f6;font-family:var(--display);margin-bottom:.6rem;}
.stMain{overflow-x:hidden;}

@media (max-width:760px){
  .grid3,.last{grid-template-columns:1fr;} .grid4{grid-template-columns:1fr 1fr;}
  .footer{grid-template-columns:1fr 1fr;} .echo{font-size:13vw;}
  .pill{min-height:320px;} .row{grid-template-columns:1fr auto;} .row .meta{display:none;}
}
@media (max-width:640px){
  .stMainBlockContainer{padding-left:1rem;padding-right:1rem;}
  .st-key-cta [data-testid="stElementContainer"]{flex:1 1 100%!important;width:100%!important;max-width:100%!important;}
  .st-key-cta [data-testid="stElementContainer"] div, .st-key-cta button{width:100%!important;}
  .panel{padding:1.2rem;} .card{padding:1.2rem;} .finding{flex-direction:column;gap:.4rem;}
  .finding .tag{align-self:flex-start;}
  [data-testid="stFileUploaderDropzone"]{padding:1rem;}
}
@media (max-width:420px){
  .footer{grid-template-columns:1fr;}
  .st-key-nav{justify-content:space-between;}
  .st-key-nav [data-testid="stPageLink-NavLink"]{padding:.35rem .7rem;}
  .st-key-nav [data-testid="stPageLink-NavLink"] p{font-size:12px;letter-spacing:.04em;}
}
@media (min-width:1800px){
  html{font-size:18px;} :root{--content:1480px;}
}
@media (prefers-reduced-motion:reduce){
  .stApp *, .stApp *::before, .stApp *::after{animation:none!important;transition:none!important;}
}
</style>
"""

_PRESSURE = """
<!doctype html><html><head><meta charset="utf-8">
<link href="https://fonts.googleapis.com/css2?family=Roboto+Flex:opsz,slnt,wdth,wght@8..144,-10..0,25..151,100..1000&display=swap" rel="stylesheet">
<style>
html,body{margin:0;height:100%;overflow:hidden;background:#f2f2f2;touch-action:pan-y;}
#t{height:100%;display:flex;align-items:center;justify-content:center;white-space:nowrap;
  font-family:'Roboto Flex','Arial Narrow',Arial,sans-serif;font-optical-sizing:auto;
  color:#111;text-transform:uppercase;line-height:1;cursor:default;user-select:none;}
#t span{display:inline-block;white-space:pre;
  font-variation-settings:'wght' 600,'wdth' 80,'slnt' 0;
  animation:in .8s cubic-bezier(.77,0,.175,1) both;}
@keyframes in{from{opacity:0;transform:translateY(60%)}to{opacity:1;transform:none}}
@media (prefers-reduced-motion:reduce){#t span{animation:none}}
</style></head><body>
<div id="t" role="heading" aria-label="__TEXT__"></div>
<script>
const text="__TEXT__", box=document.getElementById('t');
const chars=[...text].map((c,i)=>{const s=document.createElement('span');
  s.textContent=c; s.setAttribute('aria-hidden','true'); s.style.animationDelay=(i*45)+'ms';
  box.appendChild(s); return s;});
function fit(){
  box.style.fontSize='100px';
  const w=chars.reduce((a,s)=>a+s.offsetWidth,0);
  if(w) box.style.fontSize=Math.min(100*box.clientWidth*0.84/w, box.clientHeight*0.9)+'px';
}
addEventListener('resize',fit); fit(); document.fonts.ready.then(fit);
let mouse=null;
addEventListener('pointermove',e=>mouse={x:e.clientX,y:e.clientY});
document.documentElement.addEventListener('pointerleave',()=>mouse=null);
const lerp=(a,b,t)=>a+(b-a)*t, level=chars.map(()=>0);
function frame(time){
  const radius=Math.max(innerWidth*0.28,140);
  // with no cursor, an invisible one sweeps across so the title keeps moving
  const p=mouse||{x:innerWidth*(0.5+0.55*Math.sin(time/1400)), y:innerHeight/2};
  const centres=chars.map(s=>{const r=s.getBoundingClientRect();
    return [r.left+r.width/2, r.top+r.height/2];});
  chars.forEach((s,i)=>{
    const d=Math.hypot(p.x-centres[i][0], p.y-centres[i][1]);
    level[i]=lerp(level[i], Math.max(0,1-d/radius), 0.18);
    const k=level[i];
    s.style.fontVariationSettings=
      `'wght' ${lerp(200,1000,k)}, 'wdth' ${lerp(55,115,k)}, 'slnt' ${lerp(0,-10,k)}`;
  });
  // shrink if the expanded letters would run past the edges
  const total=chars.reduce((a,s)=>a+s.offsetWidth,0);
  box.style.transform=`scale(${Math.min(1, box.clientWidth*0.96/total)})`;
  requestAnimationFrame(frame);
}
if(!matchMedia('(prefers-reduced-motion: reduce)').matches) requestAnimationFrame(frame);
</script></body></html>
"""


def inject() -> None:
    st.html(CSS)


def html(markup: str) -> None:
    st.html(markup)


def text_pressure(text: str, height: int = 230) -> None:
    safe = "".join(c for c in text if c.isalnum() or c == " ")
    st.iframe(_PRESSURE.replace("__TEXT__", safe), height=height)


def echo_title(word: str, eyebrow: str, lead: str) -> None:
    w = escape(word)
    layers = f'<i aria-hidden="true">{w}</i>' * 4
    st.html(
        f'<div class="center eyebrow rise">{escape(eyebrow)}</div>'
        f'<div class="echo" role="heading" aria-level="1">{layers}<span>{w}</span></div>'
        f'<p class="lead rise" style="--d:.3s">{escape(lead)}</p>'
    )


def tag(level: str, text: str | None = None) -> str:
    cls = level if level in ("high", "medium", "low") else "neutral"
    return f'<span class="tag {cls}">{escape(text or level)}</span>'


def score_level(score: int | None) -> str:
    """Colour of a score tag: good = green, middle = amber, poor = red."""
    if score is None:
        return "neutral"
    return "low" if score >= 80 else "medium" if score >= 60 else "high"


def scanner(file: str, step: str) -> str:
    return (
        f'<div class="scanner" role="status"><span class="eyebrow" style="color:#bfbfbf">'
        f'Analyzing {escape(step)}</span><b>{escape(file)}</b></div>'
    )


def footer(storage: str) -> None:
    st.html(
        '<div class="footer">'
        "<div><b>Smart Code Analyzer</b>Upload a project or a single file, find bugs and "
        "errors, and learn what each one can break in real use.</div>"
        "<div><b>Pages</b>Dashboard<br>Analyze<br>History</div>"
        f"<div><b>Your data</b>History is saved in {escape(storage)}.<br>"
        "</div>"
    )

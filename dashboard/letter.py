"""The brief as a paper letter. Click the letter and a pencil marks up what matters.

The words come straight from briefs/stakeholder-email.md, unchanged. The page is
self-contained (its own paper, pencil and script), and nothing else links to it.
"""
from __future__ import annotations

import html
import re
from pathlib import Path

import streamlit.components.v1 as components

BRIEF = Path(__file__).resolve().parent.parent / "briefs" / "stakeholder-email.md"
# Phrases the pencil underlines, besides the four questions.
KEY_PHRASES = [
    "get back into the top four and back into the Champions League",
    "one new forward, two midfielders, or a new back line",
    "Keep it easy and simple.",
]

_PAGE = """<!DOCTYPE html><html><head><meta charset="utf-8"><style>
html,body{margin:0;background:transparent}
.wrap{display:flex;justify-content:center;padding:18px 10px 40px}
.paper{position:relative;width:min(780px,100%);box-sizing:border-box;padding:56px 70px 64px;
  background:#FBF6E8 repeating-linear-gradient(180deg,transparent 0 33px,rgba(120,150,190,.16) 33px 34px);
  color:#2B2B2B;font-family:Georgia,'Times New Roman',serif;font-size:19px;line-height:34px;
  box-shadow:0 14px 34px rgba(0,0,0,.5),0 0 0 1px rgba(0,0,0,.08);border-radius:3px;
  transform:rotate(-.35deg);cursor:pointer;user-select:none}
.paper:before{content:"";position:absolute;left:46px;top:0;bottom:0;width:2px;background:rgba(200,16,46,.28)}
.hint{position:absolute;top:14px;right:22px;font:italic 14px/1 Georgia,serif;color:#8a7f66}
.meta{font:15px/28px 'Courier New',monospace;color:#444;border-bottom:2px solid #cfc6aa;
  margin-bottom:22px;padding-bottom:12px}
.meta b{letter-spacing:.06em}
p{margin:0 0 34px} ul{margin:0 0 34px;padding-left:26px} li{margin:0}
.mark{position:relative}
.ul{position:absolute;height:4px;background:#3b3b3b;opacity:.78;border-radius:3px;
  transform-origin:left center;transform:scaleX(0);pointer-events:none}
.pencil{position:absolute;left:0;top:0;width:120px;height:28px;pointer-events:none;
  transform-origin:0 50%;transform:rotate(-34deg);filter:drop-shadow(2px 4px 3px rgba(0,0,0,.35));
  transition:left .55s ease-in-out,top .55s ease-in-out;z-index:5}
.pencil.drawing{animation:scribble .18s ease-in-out infinite alternate}
@keyframes scribble{from{transform:rotate(-37deg)}to{transform:rotate(-31deg)}}
.pencil.rest{animation:float 2.4s ease-in-out infinite alternate}
@keyframes float{from{transform:rotate(-34deg) translateY(0)}to{transform:rotate(-30deg) translateY(-5px)}}
.fade{transition:opacity .35s;opacity:0}
@media (prefers-reduced-motion:reduce){.pencil,.ul{transition:none!important;animation:none!important}}
</style></head><body><div class="wrap"><div class="paper" id="paper">
<div class="hint">click the letter &#9998;</div>
__BODY__
<svg class="pencil rest" id="pencil" viewBox="0 0 120 28" xmlns="http://www.w3.org/2000/svg" aria-hidden="true">
<polygon points="0,14 22,4 22,24" fill="#E8C99B"/><polygon points="0,14 7,11 7,17" fill="#333"/>
<rect x="22" y="4" width="70" height="20" fill="#FFC20E"/><rect x="22" y="11" width="70" height="3" fill="#E0A800"/>
<rect x="92" y="4" width="10" height="20" fill="#B8BCC4"/><rect x="102" y="4" width="16" height="20" rx="4" fill="#E58BA0"/>
</svg></div></div>
<script>
const paper=document.getElementById('paper'),pencil=document.getElementById('pencil');
const sleep=ms=>new Promise(r=>setTimeout(r,ms));let busy=false;
const rel=r=>{const p=paper.getBoundingClientRect();return{x:r.left-p.left,y:r.top-p.top,w:r.width,h:r.height}};
function put(x,y){pencil.style.left=x+'px';pencil.style.top=(y-14)+'px'}
function rest(){pencil.classList.add('rest');pencil.classList.remove('drawing');
  put(paper.clientWidth-150,paper.clientHeight-30)}
async function clear(){const old=[...paper.querySelectorAll('.ul')];old.forEach(u=>u.classList.add('fade'));
  if(old.length){await sleep(380);old.forEach(u=>u.remove())}}
async function write(){
  busy=true;await clear();pencil.classList.remove('rest');
  for(const m of paper.querySelectorAll('.mark')){
    for(const r of [...m.getClientRects()].map(rel)){
      const y=r.y+r.h-3;pencil.classList.remove('drawing');put(r.x,y);await sleep(430);
      const u=document.createElement('span');u.className='ul';
      u.style.cssText='left:'+r.x+'px;top:'+(y-1)+'px;width:'+r.w+'px';paper.appendChild(u);
      const ms=Math.max(320,r.w*1.7);u.style.transition='transform '+ms+'ms linear';
      pencil.style.transition='left '+ms+'ms linear,top .55s ease-in-out';pencil.classList.add('drawing');
      requestAnimationFrame(()=>{u.style.transform='scaleX(1)';put(r.x+r.w,y)});await sleep(ms+80);
      pencil.style.transition='';}
  }
  rest();busy=false}
paper.addEventListener('click',()=>{if(!busy)write()});
window.addEventListener('load',rest);window.addEventListener('resize',()=>{if(!busy)rest()});
</script></body></html>"""


def _paragraphs(text: str) -> str:
    """The brief as HTML: header lines, paragraphs and bullets, words unchanged."""
    out, meta, bullets = [], [], []

    def flush_bullets() -> None:
        if bullets:
            out.append("<ul>" + "".join(f'<li><span class="mark">{b}</span></li>' for b in bullets) + "</ul>")
            bullets.clear()

    for raw in text.splitlines():
        line = raw.strip()
        header = re.match(r"\*\*(.+?):\*\*\s*(.*)", line)
        if header:
            meta.append(f"<div><b>{html.escape(header.group(1)).upper()}:</b> {html.escape(header.group(2))}</div>")
        elif line.startswith("- "):
            bullets.append(html.escape(line[2:]))
        elif line:
            flush_bullets()
            para = html.escape(line)
            for phrase in KEY_PHRASES:
                para = para.replace(html.escape(phrase), f'<span class="mark">{html.escape(phrase)}</span>')
            out.append(f"<p>{para}</p>")
        else:
            flush_bullets()
    flush_bullets()
    return f'<div class="meta">{"".join(meta)}</div>' + "".join(out)


def render() -> None:
    """Draw the letter. The only place the brief appears."""
    body = _paragraphs(BRIEF.read_text(encoding="utf-8"))
    components.html(_PAGE.replace("__BODY__", body), height=1180, scrolling=False)

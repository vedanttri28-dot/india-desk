"""The front page: two doors, nothing else. Each door is a drawn card with Streamlit's own page link stretched over it, so it opens without a reload."""
import base64

import streamlit as st

CSS = """<style>
@font-face{font-family:Overpass;src:url(app/static/overpass-latin.woff2) format("woff2");font-weight:100 900;font-display:swap}
@property --a{syntax:"\\3c angle\\3e ";inherits:false;initial-value:210deg}
html,body,.stApp{background:#080b10!important;color-scheme:dark}
header[data-testid="stHeader"],footer,[data-testid="stToolbar"],[data-testid="stDecoration"],[data-testid="stStatusWidget"]{display:none!important}
.stMainBlockContainer{max-width:1688px!important;min-height:100svh;display:flex;flex-direction:column;padding:28px clamp(18px,4vw,64px) clamp(18px,4vw,56px)!important}
.stMainBlockContainer>div,.stMainBlockContainer>div>.stVerticalBlock{flex:1;display:flex;flex-direction:column}
.brand{display:flex;align-items:center;gap:12px;font:600 17px Overpass,system-ui,sans-serif;color:#eef2f6;padding-bottom:clamp(4px,1.6vw,24px)}
.brand img{width:26px;height:26px}
.st-key-doors{flex:1!important;display:grid!important;grid-template-columns:1fr 1fr;gap:clamp(14px,1.8vw,28px)!important;width:100%}
.st-key-doors>div{height:100%;width:100%!important}
.st-key-eq,.st-key-sa{--c:95 224 183;position:relative;isolation:isolate;overflow:hidden;height:100%;min-height:max(300px,calc(100svh - 104px - clamp(18px,4vw,56px)));border-radius:26px;background:linear-gradient(168deg,#141b25,#0c1118 62%);
  transition:transform .45s cubic-bezier(.2,.8,.2,1),box-shadow .45s}
.st-key-sa{--c:244 178 102}
:is(.st-key-eq,.st-key-sa)::before{content:"";position:absolute;inset:0;z-index:-1;background:radial-gradient(90% 75% at 82% 0,rgb(var(--c)/.2),transparent 70%);opacity:.6;transition:opacity .45s}
:is(.st-key-eq,.st-key-sa)::after{content:"";position:absolute;inset:0;border-radius:inherit;padding:1.5px;pointer-events:none;
  background:conic-gradient(from var(--a),rgb(var(--c)/.95),rgb(255 255 255/.1) 22%,rgb(255 255 255/.07) 72%,rgb(var(--c)/.95));
  -webkit-mask:linear-gradient(#000 0 0) content-box,linear-gradient(#000 0 0);-webkit-mask-composite:xor;mask:linear-gradient(#000 0 0) content-box exclude,linear-gradient(#000 0 0);opacity:.55;transition:opacity .45s}
:is(.st-key-eq,.st-key-sa) :is([data-testid="stElementContainer"],[data-testid="stHtml"],[data-testid="stPageLink"]){position:static!important;width:100%}
.art{position:absolute;z-index:-1;left:0;top:0;width:100%;height:66%;transition:transform .7s cubic-bezier(.2,.8,.2,1);transform-origin:50% 100%}
.say{position:absolute;left:0;right:0;bottom:0;padding:clamp(24px,3.2vw,52px);font-family:Overpass,system-ui,sans-serif}
.say b{display:block;font-size:clamp(46px,6.4vw,104px);font-weight:700;line-height:.98;letter-spacing:-.04em;color:#eef2f6}
.say i{display:block;font-style:normal;margin-top:14px;max-width:30ch;min-height:2.9em;font-size:clamp(16.5px,1.35vw,21px);line-height:1.45;color:#a9b4c0;text-wrap:balance}
.go{position:absolute;right:clamp(22px,3vw,48px);bottom:clamp(26px,3.3vw,54px);width:clamp(44px,4vw,60px);aspect-ratio:1;border-radius:50%;display:grid;place-items:center;border:1px solid rgb(255 255 255/.16);
  color:#eef2f6;font:400 clamp(20px,1.7vw,26px)/1 Overpass,system-ui,sans-serif;transition:background .3s,color .3s,border-color .3s}
:is(.st-key-eq,.st-key-sa) [data-testid="stPageLink"] a{position:absolute!important;inset:0;width:100%;height:100%;z-index:5;opacity:0;cursor:pointer}
:is(.st-key-eq,.st-key-sa):has(a:focus-visible){outline:3px solid rgb(var(--c));outline-offset:5px}
@media (hover:hover){:is(.st-key-eq,.st-key-sa):hover{transform:translateY(-8px);box-shadow:0 30px 80px -24px rgb(var(--c)/.42),0 18px 40px -20px #000}:is(.st-key-eq,.st-key-sa):hover::after{animation:turn 5s linear infinite}}
:is(.st-key-eq,.st-key-sa):is(:hover,:has(a:focus-visible))::before,:is(.st-key-eq,.st-key-sa):is(:hover,:has(a:focus-visible))::after{opacity:1}
:is(.st-key-eq,.st-key-sa):is(:hover,:has(a:focus-visible)) .go{background:rgb(var(--c));border-color:transparent;color:#080b10}
:is(.st-key-eq,.st-key-sa):is(:hover,:has(a:focus-visible)) .art{transform:scaleY(1.07)}
:is(.st-key-eq,.st-key-sa):active{transform:scale(.988);transition-duration:.12s}
@keyframes turn{to{--a:570deg}}
@media (max-width:760px){.st-key-doors{grid-template-columns:1fr;grid-auto-rows:1fr}.st-key-eq,.st-key-sa{min-height:max(250px,calc((100svh - 112px)/2));border-radius:22px}.say i{max-width:23ch;margin-top:10px}.art{height:58%}}
@media (prefers-reduced-motion:reduce){:is(.st-key-eq,.st-key-sa),:is(.st-key-eq,.st-key-sa)::before,:is(.st-key-eq,.st-key-sa)::after,.art,.go{transition:none!important;animation:none!important;transform:none!important}}
</style>"""
LOGO = '''<svg viewBox="0 0 32 32"><rect width="32" height="32" rx="8" fill="#17202b"/><path d="M8 21l6-7 4 4 6-8" fill="none" stroke="#5fe0b7" stroke-width="3" stroke-linecap="round" stroke-linejoin="round"/></svg>'''
LINE = '''<svg viewBox="0 0 600 400" preserveAspectRatio="none"><defs><linearGradient id="g" x1="0" y1="0" x2="0" y2="1"><stop stop-color="currentColor" stop-opacity=".26"/><stop offset="1" stop-color="currentColor" stop-opacity="0"/></linearGradient></defs>
<g class="m"><path d="M0 330C70 322 92 268 150 276S232 330 288 262 372 176 424 190 520 120 600 62V400H0Z" fill="url(#g)"/><path d="M0 330C70 322 92 268 150 276S232 330 288 262 372 176 424 190 520 120 600 62" fill="none" stroke="currentColor" stroke-width="2.5" vector-effect="non-scaling-stroke"/></g></svg>'''
BARS = '''<svg viewBox="0 0 600 400" preserveAspectRatio="none"><defs><linearGradient id="b" x1="0" y1="0" x2="0" y2="1"><stop stop-color="currentColor" stop-opacity=".62"/><stop offset="1" stop-color="currentColor" stop-opacity="0"/></linearGradient></defs>
<g class="m" fill="url(#b)"><path d="M36 262h52v138H36zM116 214h52v186h-52zM196 246h52v154h-52zM276 158h52v242h-52zM356 190h52v210h-52zM436 104h52v296h-52zM516 60h52v340h-52z"/></g></svg>'''


def img(svg, css, colour=""):
    svg = svg.replace("<svg ", '<svg xmlns="http://www.w3.org/2000/svg" ', 1).replace("currentColor", colour)
    return f'<img class="{css}" alt="" src="data:image/svg+xml;base64,{base64.b64encode(svg.encode()).decode()}">'


def page(equities, sales):
    st.set_page_config(page_title="India Equity Desk", page_icon=":material/show_chart:", layout="wide", initial_sidebar_state="collapsed")
    st.html(CSS)
    st.html(f'<div class="brand">{img(LOGO, "")}India Equity Desk</div>')
    with st.container(key="doors"):
        for key, to, name, line, art, colour in (("eq", equities, "Equities", "Research and valuation for fund managers", LINE, "#5fe0b7"),
                                                 ("sa", sales, "Sales", "Fund holdings and call lists for institutional desks", BARS, "#f4b266")):
            with st.container(key=key):
                st.html(f'{img(art, "art", colour)}<div class="say"><b>{name}</b><i>{line}</i></div><span class="go">↗</span>')
                st.page_link(to, label=f"{name}. {line}")

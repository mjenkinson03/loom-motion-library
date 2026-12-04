# Writes the small per-animation pages in items/ (each plays one Lottie file, or is a self-contained canvas/WebGL page).
BAR=".bar{position:absolute;left:50%;top:73.5%;width:58vh;height:2vh;min-height:3px;transform:translateX(-50%);background:#1e1e20;overflow:hidden}.bar i{display:block;height:100%;width:0;background:#1b6ae0;@@}"
LOOPBAR="animation:load 5s linear infinite}@keyframes load{from{width:0}to{width:100%}"
CSS={
 "std":"#a{position:absolute;inset:0 0 auto 0;height:84%;display:grid;place-items:center}#a svg{height:36%!important;width:auto!important;overflow:visible!important}",
 "wide":"#a{position:absolute;inset:0 0 auto 0;height:84%;display:grid;place-items:center}#a svg{height:66%!important;width:auto!important;overflow:visible!important}",
 "reel":"#a{position:absolute;inset:0 0 auto 0;height:84%;display:grid;place-items:center}#a svg{height:58%!important;width:auto!important;overflow:visible!important}",
 "full":"#a{position:absolute;inset:0}#a svg{width:100%!important;height:100%!important}",
}
LOAD='''const FIX=new URLSearchParams(location.search).get('t');
new Response(new Blob([Uint8Array.from(atob(window.LOADER_GZ),c=>c.charCodeAt(0))]).stream().pipeThrough(new DecompressionStream('gzip'))).json()
 .then(data=>{const a=lottie.loadAnimation({container:document.getElementById('a'),renderer:'svg',loop:true,autoplay:FIX===null,animationData:data});@@
   if(FIX!==null)a.addEventListener('DOMLoaded',()=>a.goToAndStop(+FIX*1000,false));});'''
def page(name,title,kind,player="lottie_light.min.js"):
    return f'''<!doctype html><html><head><meta charset="utf-8"><title>{title}</title>
<style>html,body{{margin:0;height:100%;background:#0b0b0c;overflow:hidden}}{CSS[kind]}
{BAR.replace('@@',LOOPBAR)}</style></head>
<body><div id="a"></div><div class="bar"><i></i></div>
<script src="{player}"></script><script src="{name}.gz.js"></script>
<script>
{LOAD.replace('@@','')}
</script></body></html>'''
def outro(name,title,bar_full):
    """Like page(), but the blue bar is driven by the animation: it fills as the logo loads and is full when the success beat starts."""
    return f'''<!doctype html><html><head><meta charset="utf-8"><title>{title}</title>
<style>html,body{{margin:0;height:100%;background:#0b0b0c;overflow:hidden}}{CSS["std"]}
{BAR.replace('@@','')}</style></head>
<body><div id="a"></div><div class="bar"><i></i></div>
<script src="lottie_light.min.js"></script><script src="{name}.gz.js"></script>
<script>
const BAR_FULL={bar_full};
const setBar=s=>document.querySelector('.bar i').style.width=(Math.min(1,s/BAR_FULL)*100)+'%';
{LOAD.replace('@@',"a.addEventListener('enterFrame',e=>setBar(e.currentTime/60));")}
</script></body></html>'''
# a busy background behind the mid-video previews: a screenshot of this page's own spec text, shared by every preview that uses it (index.html carries it once as parent.__BG;
# opened on its own, an item page falls back to midvideo-bg.jpg next to it)
BGIMG="<script>(function(){var u=(window.parent&&parent.__BG)||'midvideo-bg.jpg',b='#FAFAFA url('+u+') center / auto no-repeat';document.documentElement.style.background=b;document.body.style.background='transparent'})()</script>"
# the dark twin: the same screenshot inverted (white text on near-black, #FAFAFA becomes #050505), on a layer behind the logo
BGDARK="<script>(function(){var u=(window.parent&&parent.__BG)||'midvideo-bg.jpg',d=document.createElement('div');d.style.cssText='position:absolute;inset:0;filter:invert(1);background:#FAFAFA url('+u+') center / auto no-repeat';document.body.style.background='transparent';document.body.insertBefore(d,document.body.firstChild)})()</script>"
def preview(name,bg="#0b0b0c",player="lottie_light.min.js",height="68.1%",gz=None,bgimg=False,dark=False):
    """A bare looping page for one building block, big logo, no bar (shown small beside the file in the Recommendation section)."""
    gz=gz or f"blk-{name}.gz.js"
    return f'''<!doctype html><html><head><meta charset="utf-8"><title>{name}</title>
<style>html,body{{margin:0;height:100%;background:{bg};overflow:hidden}}#a{{position:absolute;inset:0}}#a svg{{position:absolute;left:50%;top:50%;translate:-50% -50%;height:{height}!important;width:auto!important;overflow:visible!important}}</style></head>
<body>{BGDARK if dark else BGIMG if bgimg else ""}<div id="a"></div><script src="{player}"></script><script src="{gz}"></script>
<script>
{LOAD.replace('@@',"a.addEventListener('DOMLoaded',()=>{if(FIX!==null)return;a.pause();const N=a.totalFrames,fps=a.frameRate||60,t0=performance.now();(function tick(){a.goToAndStop(((performance.now()-t0)/1000*fps)%N,true);requestAnimationFrame(tick)})()});")}   // drive the frame from the clock ourselves: the preview repeats forever whatever the player's own loop does
</script></body></html>'''
def arrival():
    return f'''<!doctype html><html><head><meta charset="utf-8"><title>Arrival</title>
<style>html,body{{margin:0;height:100%;background:#0a0a0c;overflow:hidden}}#a{{position:absolute;inset:0;transform:scale(.75);transform-origin:50% 42%}}#a svg{{width:100%!important;height:100%!important}}
.vig{{position:absolute;inset:0;pointer-events:none;background:radial-gradient(ellipse at 50% 42%,rgba(0,0,0,0) 35%,rgba(0,0,0,.55) 100%)}}
{BAR.replace('@@','')}</style></head>
<body><div id="a"></div><div class="vig"></div><div class="bar"><i></i></div>
<script src="lottie_light.min.js"></script><script src="arrival.gz.js"></script>
<script>
const BAR_FULL=5.4;                       // the blue bar is driven by the animation: it starts with the entrance and is ~94% full when the exit begins (5.1s)
const setBar=s=>document.querySelector('.bar i').style.width=(Math.min(1,s/BAR_FULL)*100)+'%';
{LOAD.replace('@@',"a.addEventListener('enterFrame',e=>setBar(e.currentTime/60));")}
</script></body></html>'''
PAGES={
 "movie-reel":page("movie-reel","Movie reel","reel"),
 "shutter":page("shutter","Shutter","std"),
 "tracking":page("tracking","Tracking","wide"),
 "arrival":arrival(),
 "dof":page("dof","Depth of field","wide","lottie.min.js"),     # blur effect needs the full player
 "surfacing":page("surfacing","Surfacing","std"),
 "unfold":page("unfold","Unfold","std"),
 "tunnel":page("tunnel","Tunnel","full"),
 "assemble":page("assemble","Assemble","full"),
 "outro-bounce":outro("outro-bounce","Bounce check",2.4).replace("</style>","#a{display:block}#a svg{position:absolute;left:50%;top:50%;translate:-50% -50%;height:218%!important;width:auto!important}</style>"),   # comp is 1500 tall (logo falls off screen): same on-screen scale as the 248-tall comps
 "outro-cartwheel":outro("outro-cartwheel","Cartwheel",2.4),
 "outro-drop":outro("outro-drop","Drop",2.4).replace("</style>","#a{display:block}#a svg{position:absolute;left:50%;top:50%;translate:-50% -50%;height:218%!important;width:auto!important}</style>"),   # 1500-tall comp, same on-screen scale
 "outro-fan":outro("outro-fan","Fan",2.4),
 "outro-check":outro("outro-check","Morph",2.1),
 "carousel":page("carousel","Icon carousel","full").replace("</style>","#a{transform:translateY(-9%)}.bar{top:64.5%}</style>"),   # small tile: tile + bar centred as a pair
}

for secs in (6,3,1,15):   # recommendation row: same page as the bounce outro; the blue bar takes exactly `secs` seconds to fill (BAR_FULL)
    PAGES[f"rec-{secs}"]=outro(f"rec-{secs}",f"Recommendation {secs}s",secs).replace("</style>","#a{display:block}#a svg{position:absolute;left:50%;top:50%;translate:-50% -50%;height:218%!important;width:auto!important}</style>")
for blk in ("shutter-cycle","still","gray","check-outro"): PAGES[f"blk-{blk}"]=preview(blk)
BG="#FAFAFA"        # the mid-video previews sit on a screenshot of busy text (bgimg=True), so the logo and its shadow can be judged on a busy background
for nm in ("midvideo-shutter-cycle","midvideo-still"): PAGES[nm]=preview(nm,BG,"lottie.min.js","82.4%",nm+".gz.js",True)   # full player: the Drop Shadow effect; 82.4% of 300 = the same logo size as the block previews
PAGES["midvideo-dark"]=preview("midvideo-dark",BG,"lottie.min.js","36.1%","midvideo.gz.js",True,True)   # the same card on a dark screen
PAGES["midvideo"]=preview("midvideo",BG,"lottie.min.js","36.1%","midvideo.gz.js",True)   # the Recommendation card; measured: 58px logo in a 240px card, the same as cards A-D
if __name__=="__main__":
    for k,v in PAGES.items(): open(f"items/{k}.html","w").write(v)
    print("wrote",len(PAGES),"pages")

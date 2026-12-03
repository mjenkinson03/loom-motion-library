# Recommendation row: the same sequence at three total lengths (6s, 3s, 1s). It is the Bounce outro (shutter plays through to start, the
# bounce closes) built once by make_outro_bounce_lottie.py, then every keyframe time is scaled uniformly so the whole loop lasts 6, 3 or 1 second.
import sys,types,copy,runpy,os
import emit as real
captured={}
fake=types.ModuleType("emit"); fake.emit=lambda name,lot,export: captured.update(lot=lot); sys.modules["emit"]=fake
runpy.run_path(os.path.join(os.path.dirname(os.path.abspath(__file__)),"make_outro_bounce_lottie.py"))
sys.modules["emit"]=real
base=captured["lot"]; MASTER=base["op"]/base["fr"]          # seconds in the master timeline
def scale(o,K):
    if isinstance(o,dict):
        if "t" in o and "s" in o and isinstance(o["t"],(int,float)): o["t"]=round(o["t"]*K,3)
        for k,v in o.items():
            if k in ("op","ip","st") and isinstance(v,(int,float)): o[k]=round(v*K,3)
            else: scale(v,K)
    elif isinstance(o,list):
        for x in o: scale(x,K)
def cut_start(o,T,fps):
    """Drop the first T seconds (the loading hold) of every animated property and shift everything else earlier: the shutter then starts at 0 at its natural speed."""
    if isinstance(o,dict):
        for k,v in list(o.items()):
            if k=="k" and isinstance(v,list) and v and isinstance(v[0],dict) and "t" in v[0] and "s" in v[0]:
                keep=[dict(x) for x in v if x["t"]>=T*fps-1e-6]
                for x in keep: x["t"]=round(x["t"]-T*fps,3)
                if keep[0]["t"]>0: keep.insert(0,{**keep[0],"t":0})
                o[k]=keep
            elif k in ("op",) and isinstance(v,(int,float)): o[k]=round(v-T*fps,3)
            else: cut_start(v,T,fps)
    elif isinstance(o,list):
        for x in o: cut_start(x,T,fps)
def retime(o,delta,t0,fps):
    """Shift every keyframe at or after t0 (seconds) by delta seconds (positive = a longer loading hold before the shutter)."""
    if isinstance(o,dict):
        for k,v in list(o.items()):
            if k=="k" and isinstance(v,list) and v and isinstance(v[0],dict) and "t" in v[0] and "s" in v[0]:
                for x in v:
                    if x["t"]>=t0*fps-1e-6: x["t"]=round(x["t"]+delta*fps,3)
            elif k=="op" and isinstance(v,(int,float)): o[k]=round(v+delta*fps,3)
            else: retime(v,delta,t0,fps)
    elif isinstance(o,list):
        for x in o: retime(x,delta,t0,fps)
# Even it out: in this row the shutter lasts exactly 1.0s (it is 1.1s in the master) and the outro (nudge, drop, check, fade) exactly 1.0s (1.7s
# in the master). The loop reset after the check (beams opening again, 1.05s) keeps its normal speed. Done by warping the master timeline piecewise.
def warp_t(t):
    if t<=1.3: return t
    if t<=2.4: return 1.3+(t-1.3)*(1.0/1.1)          # shutter 1.1s -> 1.0s
    if t<=4.1: return 2.3+(t-2.4)*(1.0/1.7)          # outro 1.7s -> 1.0s
    return 3.3+(t-4.1)                                  # reset unchanged
def warp(o,fps):
    if isinstance(o,dict):
        for k,v in list(o.items()):
            if k=="k" and isinstance(v,list) and v and isinstance(v[0],dict) and "t" in v[0] and "s" in v[0]:
                for x in v: x["t"]=round(warp_t(x["t"]/fps)*fps,3)
            elif k=="op" and isinstance(v,(int,float)): o[k]=round(warp_t(v/fps)*fps,3)
            else: warp(v,fps)
    elif isinstance(o,list):
        for x in o: warp(x,fps)
warp(base,base["fr"])


import shutterkit
def compose(lot,secs,pauses,fill_keys=None):
    """The loading phase (0 .. secs) is the simple-structure shutter from shutterkit (loops reliably and shows the rest ripple); the master-based layer
    (bounce outro, which needs the per-beam rotation) only appears from `secs` on, where it starts on the same full logo."""
    S=shutterkit.build(pauses,total=secs,ripple=False,fill_keys=fill_keys,aid="s_hole_logo")
    s_layer=S["layers"][0]; s_layer["ind"]=2; s_layer["op"]=round(secs*base["fr"])
    lot["assets"]=lot.get("assets",[])+S["assets"]
    lot["layers"][0]["ip"]=round(secs*base["fr"])
    lot["layers"]=[s_layer]+lot["layers"]
# The number in each card is how long the blue bar takes to load. The shutter plays at the END of the loading (it lasts 1.1s: 1.3s-2.4s in the master
# timeline) and the bounce outro follows at its normal speed. Nothing is sped up: only the loading hold before the shutter is longer or shorter.
SHUTTER_START,SHUTTER_LEN=1.3,1.0
def repeat_shutter(o,n,L,pause,D,fps):
    """The shutter (the first L seconds of every animated property) plays n times, each followed by a pause; the rest (the outro) starts at D."""
    C=L+pause; shift=D-L
    if isinstance(o,dict):
        for k,v in list(o.items()):
            if k=="k" and isinstance(v,list) and v and isinstance(v[0],dict) and "t" in v[0] and "s" in v[0]:
                pre=[x for x in v if x["t"]<L*fps-1e-6]; post=[x for x in v if x["t"]>=L*fps-1e-6]
                out=[]
                for c in range(n):
                    for x in pre: y=copy.deepcopy(x); y["t"]=round(x["t"]+c*C*fps,3); out.append(y)
                    if pause>0 and (c*C+L)<D-1e-6:                 # hold the resting state through the pause (not when that lands on the outro's start: the keys would collide)
                        y=copy.deepcopy(pre[0]); y["t"]=round((c*C+L)*fps,3); out.append(y)
                for x in post: y=copy.deepcopy(x); y["t"]=round(x["t"]+shift*fps,3); out.append(y)
                o[k]=out
            elif k=="op" and isinstance(v,(int,float)): o[k]=round(v+shift*fps,3)
            else: repeat_shutter(v,n,L,pause,D,fps)
    elif isinstance(o,list):
        for x in o: repeat_shutter(x,n,L,pause,D,fps)
# Loading is filled with the shutter: it keeps cycling (1.0s shutter + 1.0s still hold per cycle, see HOLD) until the bar is full, then the 1.0s outro runs. 6s = 3 cycles, 3s = a cycle and a shutter, 1s = 1 shutter.
cut=copy.deepcopy(base); cut_start(cut,SHUTTER_START,base["fr"])
HOLD=1.0                                                  # the still logo (blocks/still.json) held between shutter cycles: 1.0s, shortened or left out where the loading time runs out
def hold_pauses(secs):
    """Shutter (1.0s), hold, shutter, hold ... until `secs` is filled: [1.0, 1.0, 0.0] means shutter+hold, shutter+hold, shutter (the last one ends the loading)."""
    out=[]; t=0.0
    while t+SHUTTER_LEN<=secs+1e-6:
        rest=min(HOLD,secs-t-SHUTTER_LEN); out.append(round(max(rest,0.0),3)); t+=SHUTTER_LEN+out[-1]
    return out
for secs in (6,3,1):
    pauses=hold_pauses(secs); n=len(pauses); pause=HOLD
    lot=copy.deepcopy(cut); repeat_shutter(lot,n,SHUTTER_LEN,pause,secs,base["fr"])
    compose(lot,secs,pauses)
    lot["nm"]=f"Recommendation {secs}s loading"
    real.emit(f"rec-{secs}",lot,f"recommendation-{secs}s")

# ---- 15 seconds ("error"): the shutter cycles, then (from 7s) the logo dips white -> dark gray -> white every 2s
# until the 15s load finishes; then the white logo of the check outro fades in over it (0.15s, like check-outro.json) and the 1s outro plays.
DARK=[0.15,0.15,0.17,1]; LIGHT=[0.50,0.50,0.53,1]; WHITE=[1,1,1,1]       # the logo never goes back to white while it waits: dark gray <-> light gray
T_FADE0,T_FADE1=7.5,8.3          # the fade starts the moment the last shutter has rested (no dead air) and lands on the dark gray by about 8s
def colour_keys(fps):
    # from 7.0s (the last shutter has just finished) the logo dips white -> dark gray -> white every 2.0s; four cycles end on white exactly at 15.0s
    pts=[(0,WHITE),(7.0,WHITE)]
    for c in range(4): pts+=[(7.0+2*c+1.0,DARK),(7.0+2*c+2.0,WHITE)]
    pts+=[(40,WHITE)]
    ks=[]
    for i,(t,c) in enumerate(pts):
        d={"t":round(t*fps,3),"s":c}
        if i<len(pts)-1: d.update({"o":{"x":[0.45],"y":[0]},"i":{"x":[0.55],"y":[1]}})
        ks.append(d)
    return {"a":1,"k":ks}
def recolour(o,fps):
    if isinstance(o,dict):
        if o.get("td"): return                              # leave the hole's matte layer alone (it only supplies a shape)
        if o.get("ty")=="fl": o["c"]=colour_keys(fps)
        for v in o.values(): recolour(v,fps)
    elif isinstance(o,list):
        for x in o: recolour(x,fps)
lot=copy.deepcopy(cut); repeat_shutter(lot,4,SHUTTER_LEN,HOLD,15,base["fr"])     # 4 shutters with a 1s still hold between = 7s, then the gray dips take over
recolour(lot,base["fr"]); lot["nm"]="Recommendation 15s (error)"
compose(lot,15,[HOLD,HOLD,HOLD,0.0],fill_keys=colour_keys(base["fr"])["k"])
real.emit("rec-15",lot,"recommendation-15s")

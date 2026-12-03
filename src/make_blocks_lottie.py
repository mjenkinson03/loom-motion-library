# Stitchable building blocks for the recommendation sequences, written to lottie/blocks/. All use the same canvas (261 x 248, logo centred at
# 130.5, 124) and the same logo, so they can be placed one after another:
#   shutter-cycle.json  1.5s   the 1.0s shutter, then a 0.5s rest on the full white logo with a little ripple (each beam dips a touch, clockwise from the top). Starts and ends on the full logo: just set it to loop
#   still.json          1.0s   the full white logo, no animation at all: the hold between shutter cycles (use it for as long as you need, or leave it out to end the cycle sooner)
#   gray.json           2.0s   one gray cycle: white -> dark gray -> white (1.0s down, 1.0s up). Starts and ends on the full white logo: just set it to loop.
#   check-outro.json    0.95s  a white full logo fades in (0.15s) over whatever is on screen, then it nudges, drops and the check rises and settles.
#                              Layer it over the loader at the moment loading ends and remove the loader: it works from any point.
# Slow load: shutter-cycle x N -> gray (looping) -> check-outro.   Fast load: shutter-cycle x N -> check-outro.
import copy,json,os
import make_rec_lottie as R               # builds the recommendation files and gives us the master timeline: R.cut = shutter 0-1.0s, outro 1.0-2.0s, reset 2.0-3.05s
cut=R.cut; fps=cut["fr"]
def window(o,t0,t1):
    """Keep only the keyframes between t0 and t1 (seconds), shifted to start at 0. Where a property has no key exactly at t0 the value in force there is copied in."""
    if isinstance(o,dict):
        for k,v in list(o.items()):
            if k=="k" and isinstance(v,list) and v and isinstance(v[0],dict) and "t" in v[0] and "s" in v[0]:
                a,b=t0*fps,t1*fps; before=[x for x in v if x["t"]<a-1e-6]; inside=[x for x in v if a-1e-6<=x["t"]<=b+1e-6]
                if (not inside or inside[0]["t"]>a+1e-6) and before:
                    y=copy.deepcopy(before[-1]); y["t"]=a; inside.insert(0,y)
                if not inside: inside=[copy.deepcopy(v[-1])]; inside[0]["t"]=a
                if inside[-1]["t"]<b-1e-6:
                    y=copy.deepcopy(inside[-1]); y["t"]=b; y.pop("o",None); y.pop("i",None); inside.append(y)
                for x in inside: x["t"]=round(x["t"]-a,3)
                inside[-1].pop("o",None); inside[-1].pop("i",None)
                o[k]=inside
            elif k in ("op",) and isinstance(v,(int,float)): o[k]=round((t1-t0)*fps,3)
            else: window(v,t0,t1)
    elif isinstance(o,list):
        for x in o: window(x,t0,t1)
def freeze(o):
    """Turn every animated property into its first value (a still logo)."""
    if isinstance(o,dict):
        for k,v in list(o.items()):
            if k=="k" and isinstance(v,list) and v and isinstance(v[0],dict) and "t" in v[0] and "s" in v[0]:
                s=v[0]["s"]; o[k]=s[0] if len(s)==1 else s; o["a"]=0
            else: freeze(v)
    elif isinstance(o,list):
        for x in o: freeze(x)
def colour(lot,keys):
    def go(o):
        if isinstance(o,dict):
            if o.get("td"): return
            if o.get("ty")=="fl":
                ks=[]
                for i,(t,c) in enumerate(keys):
                    d={"t":round(t*fps,3),"s":c}
                    if i<len(keys)-1: d.update({"o":{"x":[0.45],"y":[0]},"i":{"x":[0.55],"y":[1]}})
                    ks.append(d)
                o["c"]={"a":1,"k":ks}
            for v in o.values(): go(v)
        elif isinstance(o,list):
            for x in o: go(x)
    go(lot)
W,L,D=R.WHITE,R.LIGHT,R.DARK
from emit import emit
CANVAS_H=248   # engineering canvas: 261 x 248, logo centred at (130.5, 124). Only the root layer's position moves; nothing inside the precomp is moved or scaled.
def num(v): v=round(v,3); return int(v) if v==int(v) else v   # 124 not 124.0: keeps the file from growing
def crop(lot,H=CANVAS_H):
    """Shrink the composition from 261 x 1500 to 261 x H, keeping the logo's centre in the middle of the canvas (same framing, same motion)."""
    dy=lot["h"]/2-H/2; lot["h"]=H   # root layer shifts up by dy (626)
    for l in lot["layers"]:
        p=l["ks"]["p"]
        if p.get("a"):
            for kf in p["k"]:
                assert "to" not in kf and "ti" not in kf, "spatial tangents would need shifting too"
                kf["s"][1]=num(kf["s"][1]-dy)
        else: p["k"][1]=num(p["k"][1]-dy)
def bez(x1,y1,x2,y2):
    """CSS-style cubic-bezier easing: returns (progress(u), time(u)) for u in 0..1 so we can find the time at which a given progress is reached."""
    f=lambda a,b,u:3*(1-u)**2*u*a+3*(1-u)*u*u*b+u**3
    return (lambda u:f(y1,y2,u)),(lambda u:f(x1,x2,u))
def time_at(kf,nxt,pos,axis=1):
    """Time (frames) at which the position keyframe kf -> nxt reaches value `pos` on the given axis, following that segment's easing."""
    a,b=kf["s"][axis],nxt["s"][axis]; prog,tm=bez(kf["o"]["x"][0],kf["o"]["y"][0],kf["i"]["x"][0],kf["i"]["y"][0]); want=(pos-a)/(b-a)
    lo,hi=0.0,1.0
    for _ in range(60):
        m=(lo+hi)/2
        if prog(m)<want: lo=m
        else: hi=m
    return round(kf["t"]+tm((lo+hi)/2)*(nxt["t"]-kf["t"]),3)
# check-outro has to stay inside the 261 x 248 canvas, which leaves only ~23 units above and below the 201-unit logo:
NUDGE_Y=101        # the little lift before the drop: was 98 (26 up), now 23 up so the top of the logo stays on the canvas (centre 124 - 100.5 half height = 23.5 spare)
DROP_GONE_Y=145    # the logo is fully faded out by the time its centre gets here (its bottom edge is then 245.5, still inside 248)
RISE_SHOWN_Y=190   # the check stays invisible until its centre is up here (its bottom edge, centre + 55, is then 245), then fades in as it rises
def fit_check_outro(lot):
    """Keep check-outro's position keyframes (timing and easing as designed) but make the drop and the check's rise happen in the dark: the logo's opacity reaches 0 before it can cross the bottom edge, and the check only starts to fade in once it is wholly inside."""
    r=lot["layers"][0]; pk=r["ks"]["p"]["k"]; ok=r["ks"]["o"]["k"]
    for kf in pk:
        if kf["t"]>19 and kf["t"]<20: kf["s"][1]=NUDGE_Y         # top of the nudge
    P={round(k["t"],3):k for k in pk}; O={round(k["t"],3):k for k in ok}
    ta=time_at(P[19.588],P[26.647],DROP_GONE_Y)                 # drop: when the logo's centre reaches DROP_GONE_Y
    tb=time_at(P[27.353],P[37.235],RISE_SHOWN_Y)                # rise: when the check's centre reaches RISE_SHOWN_Y
    o_in=copy.deepcopy(O[19.588]); O[19.588].update({"o":{"x":[0.33],"y":[0]},"i":{"x":[0.67],"y":[1]}})   # 100 -> 0 as an ease in-out so it lands softly on 0
    gone={"t":ta,"s":[0],"o":{"x":[0.33],"y":[0]},"i":{"x":[0.67],"y":[1]}}
    shown={"t":tb,"s":[0],"o":O[27.353]["o"],"i":O[27.353]["i"]}                                            # the original fade-in easing, now starting later
    ok.insert(ok.index(O[19.588])+1,gone); ok.insert(ok.index(O[27.353])+1,shown)
    O[27.353].update({"o":{"x":[0.33],"y":[0]},"i":{"x":[0.67],"y":[1]}})                                   # 0 -> 0, easing is irrelevant
    assert ok[-1]["t"]==57.0 and [k["t"] for k in ok]==sorted(k["t"] for k in ok)
def finish(lot,name,secs):
    lot["op"]=round(secs*fps,3); lot["nm"]=name
    crop(lot)
    if name=="check-outro": fit_check_outro(lot)
    for l in lot["layers"]: l["op"]=lot["op"]
    for a in lot.get("assets",[]):
        for l in a.get("layers",[]): l["op"]=lot["op"]
    os.makedirs("../lottie/blocks",exist_ok=True)
    emit(f"blk-{name}",lot,f"blocks/{name}")        # also writes the small copy the page's previews play
# shutter: the first second of the master (starts and ends on the full logo)
import shutterkit
def shutter_cycle(): return shutterkit.build([0.5],name="shutter-cycle")
finish(shutter_cycle(),"shutter-cycle",1.5)
# still logo for the gray block
still=copy.deepcopy(cut); window(still,0,0.0); freeze(still)
finish(copy.deepcopy(still),"still",1.0)         # the full white logo held perfectly still (no keyframes at all): the hold to put between shutter cycles; trim or loop it to any length
b=copy.deepcopy(still); colour(b,[(0,W),(1.0,D),(2.0,W)])
finish(b,"gray",2.0)
# check outro with a 0.15s lead-in: a white full logo fades in over whatever is under it (the loader can be stopped at any moment), then the outro plays
LEAD=0.15
def lead_in(o,secs):
    if isinstance(o,dict):
        for k,v in list(o.items()):
            if k=="k" and isinstance(v,list) and v and isinstance(v[0],dict) and "t" in v[0] and "s" in v[0]:
                for x in v: x["t"]=round(x["t"]+secs*fps,3)
                first=copy.deepcopy(v[0]); first["t"]=0; first.pop("h",None)
                v.insert(0,first)
            elif k=="op" and isinstance(v,(int,float)): o[k]=round(v+secs*fps,3)
            else: lead_in(v,secs)
    elif isinstance(o,list):
        for x in o: lead_in(x,secs)
b=copy.deepcopy(cut); window(b,1.0,1.8); lead_in(b,LEAD)
ok=b["layers"][0]["ks"]["o"]["k"]; ok[0]["s"]=[0]; ok[0].update({"o":{"x":[0.2],"y":[0.6]},"i":{"x":[0.4],"y":[1]}})
finish(b,"check-outro",round(0.8+LEAD,2))

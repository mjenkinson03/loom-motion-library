# Mid-video loading: the loader that shows on top of the video when it buffers (for example after jumping ahead in a long video before it is ready).
# It is built from the same two pieces as the stitchable blocks, so it stitches the same way (shutter cycle, then the still hold, repeat):
#   mid-video-shutter-cycle.json   1.5s  the 1.0s shutter + a 0.5s rest with the little ripple  (loops)
#   mid-video-still.json           1.0s  the full logo, perfectly still: the pause moment between cycles (trim or loop it, or leave it out)
# The logo is white and both pieces carry an ADS shadow so it shows on bright video (light-mode token; a 1px border was tried and taken out again):
#   border  color.border = #091E4224, 1px, on the inside edge of the shape (see add_inner_border)
#   shadow  the dark-mode elevation.shadow.overlay = "0px 8px 12px #0304045C, 0px 0px 1px #03040480" (the dark-mode token also has a 1px #39424A ring and a 1px spread, left out)
#           -> two Drop Shadow effects (see drop_shadow). The light-mode token (0 8px 12px #091E4226, 0 0 1px #091E424F) is about half as dark.
#           Darker still: the dark-mode elevation.shadow.overflow, "0 0 12px #030404 at 56%, 0 0 1px #030404 at 50%": a halo with no offset.
# Lottie's Drop Shadow effect takes: direction (180 = straight down), distance, softness (= 2 x the CSS blur radius: lottie-web uses softness/4 as the Gaussian
# standard deviation and CSS blur radius = 2 x standard deviation) and opacity on a 0-255 scale. The effect is rendered by lottie-web's full player (not lottie_light).
# Canvas 261 x 300 (taller than the blocks, which are 261 x 248, so the shadow is never clipped); the logo is the same size, centred at (130.5, 150).
# Also writes the preview-only "mid-video loading" card sequence: shutter cycle + 1.0s still, looped (no JSON export for it; it is just the two files stitched).
import copy,json,gzip,base64,os
import shutterkit
from emit import emit
ADS_OVERLAY=[(8,12,0x5C),(0,1,0x80)]            # (y offset, blur radius, alpha 0-255) of the DARK-mode elevation.shadow.overlay (36% and 50%; the light-mode one is 0x26 = 15% and 0x4F = 31%)
ADS_NAVY=[0x03/255,0x04/255,0x04/255,1]         # #030404, the colour of the dark-mode shadows (the light-mode ones are #091E42)
W,H,CX,CY=261,300,130.5,150
from holefix import R_HOLE_FIGMA as R_HOLE      # 30.4: the round hole, as in the Figma logo
BORDER=[0x09/255,0x1E/255,0x42/255]; BORDER_ALPHA=0x24/255          # ADS color.border = #091E4224
RIM=[round(1-BORDER_ALPHA+c*BORDER_ALPHA,4) for c in BORDER]+[1]    # that border over the white logo, as one opaque colour (= #DCDFE4, ADS Neutral 300): how a CSS 1px inside border looks on a white shape
LOGO_GRAY=[1,1,1,1]       # the logo is white (it was tried in dark gray #44546F and in the lightest gray #F7F8F9)
def drop_shadow(ix,dist,blur,alpha):
    f=lambda n,ix_,k,ty=0:{"ty":ty,"nm":n,"mn":"ADBE Drop Shadow-000%d"%ix_,"ix":ix_,"v":{"a":0,"k":k}}
    # "fs" = the effect's filter region (lottie-web reads it). lottie-web's SVG renderer defaults to exactly the layer's own bounding box, which cuts the shadow off at the
    # edge of the logo; -25% / 150% gives 25% of the logo's size to spare on every side (about 50 units: the shadow only reaches about 26).
    return {"ty":25,"nm":"ADS shadow %d"%ix,"np":8,"mn":"ADBE Drop Shadow","ix":ix,"en":1,"fs":{"x":"-25%","y":"-25%","width":"150%","height":"150%"},"ef":[
        f("Shadow Color",1,ADS_NAVY,2),f("Opacity",2,alpha),f("Direction",3,180),f("Distance",4,dist),f("Softness",5,2*blur)]}
def recolour(lot,rgba):
    """Paint every beam this colour (the hole's matte layer is left alone: it only supplies a shape)."""
    for a in lot["assets"]:
        for l in a["layers"]:
            if l.get("td"): continue
            for g in l.get("shapes",[]):
                for x in g["it"]:
                    if x["ty"]=="fl": x["c"]={"a":0,"k":rgba}
def add_inner_border(lot):
    """A 1px border on the INSIDE edge of the shape (ADS color.border over white = RIM). Two copies of the beams: underneath, the full-size beams in the rim colour with the
    round hole at R_HOLE; on top, the white beams made 1px smaller on every side (22 wide, 1px shorter at the outer end) with the hole made 1px bigger, so what is left of the
    bottom copy is a 1px rim round the whole shape, including round the hole, and none inside the solid middle where the beams overlap. The shadow follows the full-size shape."""
    L=lot["assets"][0]["layers"]; matte,white=L[0],L[1]
    rim=copy.deepcopy(white); rim["nm"]="Beams rim"
    for g in rim["shapes"]:
        for x in g["it"]:
            if x["ty"]=="fl": x["c"]={"a":0,"k":RIM}
    def shrink(prop,f):       # apply f to every value of a (possibly keyframed) property
        if prop["a"]:
            for kf in prop["k"]: kf["s"]=f(kf["s"])
        else: prop["k"]=f(prop["k"])
    seen=set()          # the beams may share size / position objects: shrink each object only once
    for g in white["shapes"]:
        rc=next(x for x in g["it"] if x["ty"]=="rc")
        for key,f in (("s",lambda v:[round(v[0]-2,3),round(v[1]-1,3)]),("p",lambda v:[v[0],round(v[1]+0.5,3)])):
            if id(rc[key]) not in seen: seen.add(id(rc[key])); shrink(rc[key],f)
    matte_w=copy.deepcopy(matte)
    for g in matte_w["shapes"]:
        for x in g["it"]:
            if x["ty"]=="el": shrink(x["s"],lambda v:[round(2*(R_HOLE+1),3)]*2)
    for i,l in enumerate([matte_w,white,matte,rim]): l["ind"]=i+1
    L[:]=[matte_w,white,matte,rim]
def freeze(o):
    """Turn every animated property into its first value (a still logo)."""
    if isinstance(o,dict):
        for k,v in list(o.items()):
            if k=="k" and isinstance(v,list) and v and isinstance(v[0],dict) and "t" in v[0] and "s" in v[0]:
                s=v[0]["s"]; o[k]=s[0] if len(s)==1 else s; o["a"]=0
            else: freeze(v)
    elif isinstance(o,list):
        for x in o: freeze(x)
def finish(lot,name,secs=None):
    if secs is not None:
        lot["op"]=round(secs*60,3)
        for l in lot["layers"]: l["op"]=lot["op"]
        for a in lot["assets"]:
            for l in a["layers"]: l["op"]=lot["op"]
    lot["nm"]=name; recolour(lot,LOGO_GRAY); add_inner_border(lot); lot["layers"][0]["ef"]=[drop_shadow(i+1,d,b,a) for i,(d,b,a) in enumerate(ADS_OVERLAY)]
    return lot
mk=lambda pauses,name:shutterkit.build(pauses,name=name,w=W,h=H,cx=CX,cy=CY)
emit("midvideo-shutter-cycle",finish(mk([0.5],"mid-video-shutter-cycle"),"mid-video-shutter-cycle"),"mid-video-shutter-cycle")     # the 1.0s shutter + 0.5s rest with the ripple
st=mk([1.0],"mid-video-still"); freeze(st)
emit("midvideo-still",finish(st,"mid-video-still",1.0),"mid-video-still")
# the card: shutter cycle + 1.0s still, looped (preview only)
seq=finish(mk([1.5],"mid-video-loading"),"mid-video-loading")
open("items/midvideo.gz.js","w").write('window.LOADER_GZ="'+base64.b64encode(gzip.compress(json.dumps(seq,separators=(",",":")).encode(),9)).decode()+'";')
print("mid-video-loading (card preview): 2.5s loop")

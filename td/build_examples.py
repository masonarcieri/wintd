from pathlib import Path

REPO = Path(REPO)
EX = REPO / "examples"
ZONE_COLORS = [
    (0.85, 0.33, 0.31), (0.89, 0.51, 0.23), (0.85, 0.70, 0.23), (0.37, 0.68, 0.35),
    (0.25, 0.64, 0.66), (0.30, 0.50, 0.82), (0.54, 0.39, 0.82), (0.76, 0.34, 0.61),
]


def at(o, x, y):
    o.nodeX, o.nodeY = x * 170, -y * 130
    return o


def wire(dst, *srcs):
    for i, s in enumerate(srcs):
        dst.inputConnectors[i].connect(s)
    return dst


def fresh():
    root = op("/project1")
    for c in list(root.children):
        if c.name != "builder":
            c.destroy()
    return root


def tracker(root, **pars):
    w = root.loadTox(str(REPO / "wintd.tox"))
    w.name = "wintd"
    at(w, 0, 0)
    for k, v in pars.items():
        setattr(w.par, k, v)
    w.par.Active = True
    return w


def glsl(root, name, code, x, y, res=(1280, 720)):
    d = at(root.create(textDAT, name + "_frag"), x, y + 1)
    d.text = code
    g = at(root.create(glslTOP, name), x, y)
    g.par.pixeldat = d.name
    g.par.outputresolution = "custom"
    g.par.resolutionw, g.par.resolutionh = res
    return g


def uniform(g, i, name, *exprs):
    setattr(g.par, f"vec{i}name", name)
    for comp, e in zip("xyzw", exprs):
        getattr(g.par, f"vec{i}value{comp}").expr = e


def save(name):
    folder = EX / name
    folder.mkdir(parents=True, exist_ok=True)
    project.save(str(folder / f"{name}.toe"))
    print("saved", folder / f"{name}.toe")


BRUSH = """uniform vec4 uSeg;
uniform vec4 uCol;
uniform float uRad;
out vec4 fragColor;
void main(){
    vec2 res = uTDOutputInfo.res.zw;
    vec2 p = vUV.st * res;
    vec2 a = uSeg.xy * res;
    vec2 b = uSeg.zw * res;
    vec2 pa = p - a, ba = b - a;
    float h = clamp(dot(pa, ba) / max(dot(ba, ba), 1e-4), 0.0, 1.0);
    float d = length(pa - ba * h);
    float r = uRad * res.y;
    float m = smoothstep(r, r - 1.5, d) * uCol.a;
    fragColor = TDOutputSwizzle(vec4(uCol.rgb * m, m));
}
"""

RING = """uniform vec2 uPos;
uniform vec4 uCol;
uniform float uOn;
out vec4 fragColor;
void main(){
    vec2 res = uTDOutputInfo.res.zw;
    vec2 p = vUV.st * res;
    float d = length(p - uPos * res);
    float r = 0.035 * res.y;
    float ring = smoothstep(2.5, 0.5, abs(d - r)) * uOn;
    float dot_ = smoothstep(r * 0.55, r * 0.5, d) * uOn;
    vec2 sw = p - vec2(res.x - 70.0, res.y - 70.0);
    float box = step(max(abs(sw.x), abs(sw.y)), 44.0);
    float edge = step(max(abs(sw.x), abs(sw.y)), 46.0) - box;
    vec4 c = vec4(uCol.rgb, 1.0) * max(dot_, box) + vec4(1.0) * max(ring, edge);
    fragColor = TDOutputSwizzle(vec4(c.rgb, max(c.a, max(ring, edge))));
}
"""


def paint():
    root = fresh()
    w = tracker(root, Overlay=False, Numhands=2)
    ch = "op('wintd')"
    vid = at(root.create(nullTOP, "video"), 2, 0)
    vid.inputConnectors[0].connect(w.outputConnectors[1])

    crop = at(root.create(cropTOP, "eyedrop_area"), 2, 3)
    crop.inputConnectors[0].connect(vid)
    for side, e in (("cropleft", "-0.004"), ("cropright", "0.004"), ("cropbottom", "-0.007"), ("croptop", "0.007")):
        axis = "x" if side in ("cropleft", "cropright") else "y"
        getattr(crop.par, side).expr = f"{ch}['h0_index_tip_{axis}'] + {e}"
    avg = at(root.create(resolutionTOP, "eyedrop_avg"), 3, 3)
    avg.inputConnectors[0].connect(crop)
    avg.par.outputresolution = "custom"
    avg.par.resolutionw, avg.par.resolutionh = 1, 1
    sample = at(root.create(topToCHOP, "eyedrop_rgb"), 4, 3)
    sample.par.top = avg.name
    picking = at(root.create(selectCHOP, "picking"), 4, 4)
    picking.par.chop = "wintd"
    picking.par.channames = "h0_pinch"
    hold = at(root.create(holdCHOP, "color"), 5, 3)
    wire(hold, sample, picking)

    prev = at(root.create(selectCHOP, "tip"), 2, 6)
    prev.par.chop = "wintd"
    prev.par.channames = "h1_pinch_x h1_pinch_y h1_pinch h1_fist h0_fist"
    last = at(root.create(delayCHOP, "tip_last"), 3, 6)
    last.par.delay = 1
    last.par.delayunit = "frames"
    last.inputConnectors[0].connect(prev)

    brush = glsl(root, "brush", BRUSH, 2, 8)
    uniform(brush, 0, "uSeg", "op('tip_last')['h1_pinch_x']", "op('tip_last')['h1_pinch_y']", "op('tip')['h1_pinch_x']", "op('tip')['h1_pinch_y']")
    uniform(brush, 1, "uCol", "op('color')['r']", "op('color')['g']", "op('color')['b']", "op('tip')['h1_pinch'] * op('tip_last')['h1_pinch']")
    brush.par.vec2name = "uRad"
    brush.par.vec2valuex = 0.008

    fb = at(root.create(feedbackTOP, "canvas_fb"), 4, 8)
    comp = at(root.create(overTOP, "canvas"), 5, 8)
    wire(comp, brush, fb)
    fb.par.top = comp.name
    fb.inputConnectors[0].connect(brush)
    fb.par.reset.expr = "int(op('tip')['h1_fist'] and op('tip')['h0_fist'])"

    ring = glsl(root, "picker", RING, 4, 11)
    uniform(ring, 0, "uPos", f"{ch}['h0_index_tip_x']", f"{ch}['h0_index_tip_y']")
    uniform(ring, 1, "uCol", "op('color')['r']", "op('color')['g']", "op('color')['b']", "1")
    ring.par.vec2name = "uOn"
    ring.par.vec2valuex.expr = f"{ch}['h0_present']"

    stack = at(root.create(compositeTOP, "out_comp"), 7, 8)
    stack.par.operand = "over"
    wire(stack, ring, comp, vid)
    out = at(root.create(nullTOP, "OUT"), 8, 8)
    out.inputConnectors[0].connect(stack)
    out.viewer = True
    out.display = True
    save("01_paint")


SYNTH_ZONES = """uniform float uZone;
uniform float uOn;
uniform vec3 uC[8];
out vec4 fragColor;
void main(){
    vec2 uv = vUV.st;
    float band = clamp(floor(uv.y * 8.0), 0.0, 7.0);
    int i = int(band);
    vec3 c = uC[i];
    float strip = step(0.94, uv.x);
    float active = float(i + 1 == int(uZone + 0.5));
    float lines = step(fract(uv.y * 8.0), 0.004);
    float a = strip * (0.55 + 0.45 * active) + active * (0.10 + 0.25 * uOn) * (1.0 - strip) + lines * 0.25;
    fragColor = TDOutputSwizzle(vec4(c * a, a));
}
"""


def synth():
    root = fresh()
    w = tracker(root, Overlay=True, Numhands=2)
    ch = "op('wintd')"
    vid = at(root.create(nullTOP, "video"), 2, 0)
    vid.inputConnectors[0].connect(w.outputConnectors[1])

    ctl = at(root.create(baseCOMP, "synth"), 0, 3)
    pg = ctl.appendCustomPage("Synth")
    key = pg.appendMenu("Key", label="Key")[0]
    names = ["C", "C#", "D", "D#", "E", "F", "F#", "G", "G#", "A", "A#", "B"]
    key.menuNames = names
    key.menuLabels = names
    sc = pg.appendMenu("Scale", label="Scale")[0]
    sc.menuNames = ["major", "minor", "pentatonic"]
    sc.menuLabels = ["Major", "Minor", "Pentatonic"]
    pg.appendPulse("Opensheet", label="Open Note Sheet")
    pe = at(root.create(parameterexecuteDAT, "sheet_button"), 0, 4)
    pe.par.op = "synth"
    pe.par.pars = "Opensheet"
    pe.par.onpulse = True
    pe.text = "def onPulse(par):\n    ui.viewFile(project.folder + '/sheet.html')\n"

    notes = at(root.create(textDAT, "notes"), 0, 5)
    notes.text = (
        "SCALES = {'major': [0, 2, 4, 5, 7, 9, 11, 12], 'minor': [0, 2, 3, 5, 7, 8, 10, 12], 'pentatonic': [0, 2, 4, 7, 9, 12, 14, 16]}\n"
        "CHORDS = {0: [0], 1: [0], 2: [0, 7], 3: [0, 4, 7], 4: [0, 3, 7], 5: [0, 4, 7, 10]}\n"
        "\n"
        "def zone(y):\n"
        "    return int(min(7, max(0, y * 8))) + 1\n"
        "\n"
        "def freq(z, voice, fingers, keyi, scale):\n"
        "    root = 60 + keyi + SCALES[scale][z - 1]\n"
        "    iv = CHORDS.get(int(fingers), [0])\n"
        "    if voice >= len(iv):\n"
        "        return 0.0\n"
        "    return 440.0 * 2 ** ((root + iv[voice] - 69) / 12)\n"
    )

    sel = at(root.create(selectCHOP, "hands"), 2, 3)
    sel.par.chop = "wintd"
    sel.par.channames = "h1_palm_y h1_pinch h1_present h0_fingers h0_present h0_palm_x"
    gate = at(root.create(triggerCHOP, "envelope"), 3, 4)
    gsel = at(root.create(selectCHOP, "pinch"), 2, 4)
    gsel.par.chop = "hands"
    gsel.par.channames = "h1_pinch"
    gate.inputConnectors[0].connect(gsel)
    gate.par.attack = 0.01
    gate.par.decay = 0.25
    gate.par.sustain = 0.6
    gate.par.release = 0.4
    gate.par.rate = 44100

    mix = at(root.create(mathCHOP, "voices"), 5, 3)
    mix.par.chopop = "add"
    for v in range(4):
        o = at(root.create(audiooscillatorCHOP, f"osc{v}"), 4, 2 + v)
        o.par.wavetype = "triangle" if v == 0 else "sine"
        o.par.frequency.expr = (
            f"mod('notes').freq(mod('notes').zone(op('hands')['h1_palm_y']), {v}, "
            f"op('hands')['h0_fingers'] if op('hands')['h0_present'] else 1, "
            f"op('synth').par.Key.menuIndex, op('synth').par.Scale.eval())"
        )
        o.par.amp = 0.22
        mix.inputConnectors[v].connect(o)
    env = at(root.create(mathCHOP, "shape"), 6, 3)
    env.par.chopop = "multiply"
    wire(env, mix, gate)
    filt = at(root.create(audiofilterCHOP, "tone"), 7, 3)
    filt.inputConnectors[0].connect(env)
    filt.par.filter = "lowpass"
    filt.par.cutofffrequency.expr = "200 + 6000 * (op('hands')['h0_palm_x'] if op('hands')['h0_present'] else 0.6) ** 2"
    outa = at(root.create(audiodeviceoutCHOP, "speakers"), 8, 3)
    outa.inputConnectors[0].connect(filt)

    zones = glsl(root, "zones", SYNTH_ZONES, 2, 7)
    uniform(zones, 0, "uZone", "mod('notes').zone(op('hands')['h1_palm_y']) if op('hands')['h1_present'] else 0")
    uniform(zones, 1, "uOn", "op('hands')['h1_pinch']")
    zones.par.array0name = "uC"
    arr = at(root.create(tableDAT, "zone_colors"), 2, 9)
    arr.clear()
    for c in ZONE_COLORS:
        arr.appendRow([c[0], c[1], c[2], 1])
    zones.par.array0dat = arr.name
    zones.par.array0type = "vec3"

    labels = []
    for i in range(8):
        t = at(root.create(textTOP, f"num{i + 1}"), 4 + (i % 4) * 0.8, 7 + (i // 4))
        t.par.outputresolution = "custom"
        t.par.resolutionw, t.par.resolutionh = 1280, 720
        t.par.text = str(i + 1)
        t.par.fontsizex = 30
        t.par.alignx = "right"
        t.par.aligny = "center"
        t.par.positionx = -24
        t.par.positiony = int((i + 0.5) / 8 * 720 - 360)
        t.par.bgalpha = 0
        labels.append(t)
    nums = at(root.create(compositeTOP, "numbers"), 6, 8)
    nums.par.operand = "over"
    wire(nums, *labels)
    stack = at(root.create(compositeTOP, "out_comp"), 7, 7)
    stack.par.operand = "over"
    wire(stack, nums, zones, vid)
    out = at(root.create(nullTOP, "OUT"), 8, 7)
    out.inputConnectors[0].connect(stack)
    out.viewer = True
    out.display = True
    save("02_synth")


POINTS = """uniform float uDepth;
out vec4 fragColor;
void main(){
    vec2 uv = vUV.st;
    float d = texture(sTD2DInputs[0], uv).r;
    float asp = uTDOutputInfo.res.z / uTDOutputInfo.res.w;
    vec3 p = vec3((uv.x - 0.5) * asp, uv.y - 0.5, (d - 0.5) * uDepth);
    fragColor = TDOutputSwizzle(vec4(p, d > 0.02 ? 1.0 : 0.0));
}
"""


def pointcloud():
    root = fresh()
    w = tracker(root, Overlay=False, Depth=True, Numhands=2)
    vid = at(root.create(nullTOP, "video"), 2, 0)
    vid.inputConnectors[0].connect(w.outputConnectors[1])
    dep = at(root.create(nullTOP, "depth"), 2, 1)
    dep.inputConnectors[0].connect(w.outputConnectors[3])
    small = at(root.create(resolutionTOP, "depth_small"), 3, 1)
    small.inputConnectors[0].connect(dep)
    small.par.outputresolution = "custom"
    small.par.resolutionw, small.par.resolutionh = 256, 144
    small.par.format = "rgba32float"
    pos = glsl(root, "positions", POINTS, 4, 1, (256, 144))
    pos.inputConnectors[0].connect(small)
    pos.par.format = "rgba32float"
    pos.par.vec0name = "uDepth"
    pos.par.vec0valuex = 0.9
    col = at(root.create(resolutionTOP, "colors"), 3, 0)
    col.inputConnectors[0].connect(vid)
    col.par.outputresolution = "custom"
    col.par.resolutionw, col.par.resolutionh = 256, 144

    hands = at(root.create(selectCHOP, "hands"), 2, 4)
    hands.par.chop = "wintd"
    hands.par.channames = "hands_angle hands_dist hands_count"
    lag = at(root.create(lagCHOP, "smooth"), 3, 4)
    lag.inputConnectors[0].connect(hands)
    lag.par.lag1 = 0.25
    lag.par.lag2 = 0.25

    geo = at(root.create(geometryCOMP, "cloud"), 5, 2)
    for c in list(geo.children):
        c.destroy()
    pt = geo.create(rectangleSOP, "dot")
    pt.par.sizex = 0.0045
    pt.par.sizey = 0.0045
    pt.render = True
    pt.display = True
    mat = at(root.create(constantMAT, "dot_mat"), 5, 3.5)
    geo.par.material = mat.name
    geo.par.instancing = True
    geo.par.instanceop = pos.name
    geo.par.instancetx = "r"
    geo.par.instancety = "g"
    geo.par.instancetz = "b"
    geo.par.instancecolorop = col.name
    geo.par.instancer = "r"
    geo.par.instanceg = "g"
    geo.par.instanceb = "b"

    pivot = at(root.create(nullCOMP, "pivot"), 5, 0.5)
    pivot.par.ry.expr = "op('smooth')['hands_angle'] * 1.5 if op('smooth')['hands_count'] > 1.5 else absTime.seconds * 8"
    cam = at(root.create(cameraCOMP, "cam"), 6, 0.5)
    cam.inputCOMPConnectors[0].connect(pivot)
    cam.par.tz.expr = "0.6 + (1.6 - min(1.2, op('smooth')['hands_dist'] * 1.6) if op('smooth')['hands_count'] > 1.5 else 0.9)"
    cam.par.fov = 50

    ren = at(root.create(renderTOP, "render"), 7, 2)
    ren.par.camera = cam.name
    ren.par.geometry = geo.name
    ren.par.outputresolution = "custom"
    ren.par.resolutionw, ren.par.resolutionh = 1280, 720
    ren.par.bgcolorr = ren.par.bgcolorg = ren.par.bgcolorb = 0.03
    ren.par.bgcolora = 1
    out = at(root.create(nullTOP, "OUT"), 8, 2)
    out.inputConnectors[0].connect(ren)
    out.viewer = True
    out.display = True
    save("03_pointcloud")


def portal():
    root = fresh()
    w = tracker(root, Overlay=False, Coordsworld=True, Numhands=2)
    vid = at(root.create(nullTOP, "null_video"), 2, 0)
    vid.inputConnectors[0].connect(w.outputConnectors[1])
    sel = at(root.create(selectCHOP, "select1"), 2, 3)
    sel.par.chop = "wintd"
    sel.par.channames = "*index*tip*tx *thumb*tip*tx *index*tip*ty *thumb*tip*ty"
    sh = at(root.create(shuffleCHOP, "shuffle1"), 3, 3)
    sh.inputConnectors[0].connect(sel)
    sh.par.method = "seqnchan"
    sh.par.nval = 4
    c2t = at(root.create(chopToTOP, "chopto1"), 4, 3)
    c2t.par.chop = sh.name
    c2t.par.dataformat = "rg"
    c2t.par.layout = "square"
    c2t.par.format = "rgba32float"
    geo = at(root.create(geometryCOMP, "geo1"), 5, 3)
    for c in list(geo.children):
        c.destroy()
    t2p = geo.create(topToPOP, "topto1")
    t2p.par.top = "../chopto1"
    t2p.render = True
    t2p.display = True
    mat = at(root.create(constantMAT, "constant1"), 5, 4.5)
    geo.par.material = mat.name
    cam = at(root.create(cameraCOMP, "cam1"), 5, 1.5)
    cam.par.projection = "ortho"
    cam.par.orthowidth = 1
    ren = at(root.create(renderTOP, "render1"), 6, 3)
    ren.par.camera = cam.name
    ren.par.geometry = geo.name
    ren.par.outputresolution = "custom"
    ren.par.resolutionw, ren.par.resolutionh = 1280, 720
    noise = at(root.create(noiseTOP, "noise1"), 3, 6)
    noise.par.outputresolution = "custom"
    noise.par.resolutionw, noise.par.resolutionh = 1280, 720
    noise.par.mono = False
    noise.par.tz.expr = "absTime.seconds"
    look = at(root.create(lookupTOP, "lookup1"), 4, 6)
    wire(look, vid, noise)
    mul = at(root.create(multiplyTOP, "multiply1"), 6, 5)
    wire(mul, ren, look)
    over = at(root.create(overTOP, "over1"), 7, 5)
    wire(over, mul, vid)
    over.viewer = True
    over.display = True
    save("04_color_portal")

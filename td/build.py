from pathlib import Path

REPO = Path(REPO)
TD = REPO / "td"


def src(name):
    return (TD / name).read_text(encoding="utf-8")


def place(o, x, y):
    o.nodeX = x * 180
    o.nodeY = -y * 140
    return o


def build(parent_op):
    old = parent_op.op("wintd")
    if old:
        old.destroy()
    c = parent_op.create(containerCOMP, "wintd")
    c.par.w = 300
    c.par.h = 110
    c.color = (0.29, 0.52, 0.85)

    pkg = place(c.create(baseCOMP, "pkg"), 0, 6)
    for i, f in enumerate(sorted((REPO / "wintd").glob("*.py"))):
        d = pkg.create(textDAT, "m_" + f.stem)
        d.text = f.read_text(encoding="utf-8")
        d.nodeX, d.nodeY = (i % 6) * 160, -(i // 6) * 120

    ext = place(c.create(textDAT, "ext"), 0, 0)
    ext.text = src("ext.py")
    pe = place(c.create(parameterexecuteDAT, "parexec"), 0, 1)
    pe.text = src("parexec.py")
    pe.par.op = ".."
    pe.par.pars = "*"
    pe.par.valuechange = True
    pe.par.onpulse = True
    ex = place(c.create(executeDAT, "execute"), 0, 2)
    ex.text = src("execute.py")
    ex.par.start = True
    ex.par.exit = True

    page = c.appendCustomPage("wintd")
    page.appendPulse("Install", label="Install")
    st = page.appendStr("Installstate", label="Install State")[0]
    st.readOnly = True
    page.appendToggle("Active", label="Active")
    ov = page.appendToggle("Overlay", label="Overlay")[0]
    ov.default = True
    ov.val = True
    cam = page.appendMenu("Camera", label="Camera")[0]
    cam.menuNames = ["0", "1", "2", "3"]
    cam.menuLabels = ["Camera 0", "Camera 1", "Camera 2", "Camera 3"]
    page.appendPulse("Refreshcameras", label="Refresh Cameras")
    res = page.appendMenu("Resolution", label="Resolution")[0]
    res.menuNames = ["640x480", "1280x720", "1920x1080"]
    res.menuLabels = ["640 x 480", "1280 x 720", "1920 x 1080"]
    res.default = "1280x720"
    res.val = "1280x720"
    fps = page.appendMenu("Fps", label="FPS")[0]
    fps.menuNames = ["30", "60"]
    fps.menuLabels = ["30", "60"]
    fps.default = "60"
    fps.val = "60"
    mir = page.appendToggle("Mirror", label="Mirror")[0]
    mir.default = True
    mir.val = True

    sp = c.appendCustomPage("Streams")
    h = sp.appendToggle("Hands", label="Hands")[0]
    h.default = True
    h.val = True
    nh = sp.appendInt("Numhands", label="Max Hands")[0]
    nh.min, nh.max, nh.clampMin, nh.clampMax = 1, 4, True, True
    nh.normMin, nh.normMax = 1, 4
    nh.default = 2
    nh.val = 2
    sp.appendToggle("Face", label="Face")
    sp.appendToggle("Pose", label="Pose")
    pm = sp.appendMenu("Posemodel", label="Pose Model")[0]
    pm.menuNames = ["lite", "full"]
    pm.menuLabels = ["Lite (fast)", "Full (accurate)"]
    sp.appendToggle("Segment", label="Body Mask")
    sp.appendToggle("Depth", label="Depth")
    sm = sp.appendFloat("Smoothing", label="Smoothing")[0]
    sm.normMin, sm.normMax, sm.min, sm.max, sm.clampMin, sm.clampMax = 0, 1, 0, 1, True, True
    sm.default = 0.5
    sm.val = 0.5
    sp.appendToggle("Coordsworld", label="World Coords")
    sp.appendToggle("Coordspixel", label="Pixel Coords")

    rp = c.appendCustomPage("Record")
    rp.appendToggle("Record", label="Record")
    rp.appendFolder("Recordfolder", label="Record Folder")
    rp.appendToggle("Replay", label="Replay")
    rp.appendFolder("Replayfolder", label="Replay Folder")
    rp.appendToggle("Synthetic", label="Fake Hands")

    ap = c.appendCustomPage("Advanced")
    ap.appendFolder("Installroot", label="Install Folder")
    ap.appendFile("Sidecarpython", label="Python Override")
    port = ap.appendInt("Port", label="OSC Port")[0]
    port.default = 7400
    port.val = 7400
    port.normMin, port.normMax = 1024, 65000
    tr = ap.appendMenu("Transport", label="Image Transport")[0]
    tr.menuNames = ["auto", "spout", "shm"]
    tr.menuLabels = ["Auto", "Spout", "Shared Memory"]
    ap.appendPulse("Restart", label="Restart")
    ap.appendPulse("Openlog", label="Open Log")
    ver = ap.appendStr("Version", label="Version")[0]
    ver.readOnly = True

    def osc(name, off, y):
        o = place(c.create(oscinCHOP, name), 2, y)
        o.par.port.expr = f"parent().par.Port + {off}"
        return o

    oh = osc("oscin_hands", 0, 0)
    op_ = osc("oscin_pose", 1, 1)
    of = osc("oscin_face", 2, 2)
    osc("oscin_status", 3, 4)
    merge = place(c.create(mergeCHOP, "merge_chans"), 3, 1)
    for i, o in enumerate((oh, op_, of)):
        merge.inputConnectors[i].connect(o)
    ren = place(c.create(renameCHOP, "strip_slash"), 4, 1)
    ren.par.renamefrom = "/*"
    ren.par.renameto = "*"
    ren.inputConnectors[0].connect(merge)
    nul = place(c.create(nullCHOP, "chans"), 5, 1)
    nul.inputConnectors[0].connect(ren)
    out1 = place(c.create(outCHOP, "out1"), 6, 1)
    out1.inputConnectors[0].connect(nul)

    cb = src("scripttop.py")

    def shm_top(name, slot, x, y):
        s = place(c.create(scriptTOP, name), x, y)
        cbd = c.op(name + "_callbacks")
        if cbd is None:
            cbd = c.create(textDAT, name + "_callbacks")
            s.par.callbacks = cbd.name
        cbd.text = cb
        place(cbd, x, y + 0.6)
        s.par.setuppulse.pulse()
        s.par.Slot = slot
        return s

    def spout(name, sender, x, y):
        s = place(c.create(syphonspoutinTOP, name), x, y)
        s.par.sendername = sender
        return s

    sv = spout("spout_video", "wintd_video", 2, 7)
    mv = shm_top("shm_video", "wintd_video", 2, 8)
    swv = place(c.create(switchTOP, "pick_video"), 3, 7.5)
    swv.inputConnectors[0].connect(mv)
    swv.inputConnectors[1].connect(sv)
    swv.par.index.expr = "int(parent().Flag('spout_video'))"

    so = spout("spout_overlay", "wintd_overlay", 2, 10)
    mo = shm_top("shm_overlay", "wintd_overlay", 2, 11)
    swo = place(c.create(switchTOP, "pick_overlay"), 3, 10.5)
    swo.inputConnectors[0].connect(mo)
    swo.inputConnectors[1].connect(so)
    swo.par.index.expr = "int(parent().Flag('spout_overlay'))"

    over = place(c.create(overTOP, "composite"), 4, 9)
    over.inputConnectors[0].connect(swo)
    over.inputConnectors[1].connect(swv)
    over.par.outputresolution = "input2"
    sw = place(c.create(switchTOP, "overlay_on"), 5, 8)
    sw.inputConnectors[0].connect(swv)
    sw.inputConnectors[1].connect(over)
    sw.par.index.expr = "int(parent().par.Overlay)"
    outv = place(c.create(outTOP, "video"), 6, 8)
    outv.inputConnectors[0].connect(sw)
    outo = place(c.create(outTOP, "overlay"), 6, 10.5)
    outo.inputConnectors[0].connect(swo)

    for i, (name, slot) in enumerate((("mask", "wintd_mask"), ("depth", "wintd_depth"), ("facemesh", "wintd_facemesh"))):
        s = shm_top("shm_" + name, slot, 2, 13 + i * 1.6)
        o = place(c.create(outTOP, name), 6, 13 + i * 1.6)
        o.inputConnectors[0].connect(s)

    face = place(c.create(textTOP, "face"), 8, 0)
    face.par.resolutionw = 600
    face.par.resolutionh = 220
    face.par.outputresolution = "custom"
    face.par.text.expr = "('OVERLAY ON' if parent().par.Overlay else 'OVERLAY OFF') + '\\n' + parent().par.Installstate.eval()[:40]"
    face.par.fontsizex = 34
    face.par.alignx = "center"
    face.par.aligny = "center"
    face.par.bgalpha = 1
    face.par.bgcolorr.expr = "0.20 if parent().par.Overlay else 0.12"
    face.par.bgcolorg.expr = "0.36 if parent().par.Overlay else 0.12"
    face.par.bgcolorb.expr = "0.58 if parent().par.Overlay else 0.13"
    c.par.top = "face"
    pn = place(c.create(panelexecuteDAT, "panel"), 8, 1.5)
    pn.text = src("panel.py")
    pn.par.panels = ".."
    pn.par.select = True

    c.par.extension1 = "op('./ext').module.WintdExt(me)"
    c.par.promoteextension1 = True
    c.initializeExtensions()
    c.par.Version = c.Version()
    c.CheckInstall()
    return c


comp = build(op("/project1"))
comp.save(str(REPO / "wintd.tox"))
print("built", comp, "->", REPO / "wintd.tox")

"""Write the Hyperframes overlay composition from plan.json + preset + timing.json.
usage: build_overlay.py <job_dir> <preset.json>
writes job/build/overlay/index.html (a copy of the template's overlay project)

Every graphic is anchored to SPOKEN PHRASES, never to seconds, so the same plan survives re-edits.
  "from": "after reviews"                          -> starts when that phrase starts
  "to":   "meanwhile"                              -> ends when that phrase starts
  "to":   {"phrase": "like this", "edge": "end"}   -> ends when that phrase ends
"""
import html, json, os, shutil, sys
sys.path.insert(0, os.path.dirname(__file__))
from common import load, t_of

job, preset_path = sys.argv[1], sys.argv[2]
HERE = os.path.dirname(os.path.abspath(__file__))
B = os.path.join(job, "build")
OUT = os.path.join(B, "overlay")
if os.path.exists(OUT):
    shutil.rmtree(OUT)
shutil.copytree(os.path.join(HERE, "..", "overlay"), OUT)

T = load(os.path.join(B, "timing.json"))
P = load(preset_path)
plan = load(os.path.join(job, "plan.json"))
W, DUR = T["words"], round(T["duration"], 3)
C = P["colors"]
esc = html.escape


def rich(t):
    """*word* -> emphasis colour"""
    parts = t.split("*")
    return "".join(f"<em>{esc(p)}</em>" if i % 2 else esc(p) for i, p in enumerate(parts))


def tf(a, after=0.0, default_edge="start", off=0.0):
    if isinstance(a, (int, float)):
        return float(a)
    return t_of(W, a, after=after, edge=default_edge) + off


blocks, js, n = [], [], [0]
HIDE = []          # full-screen card windows: no captions while a card covers the picture


def word_times(text, s, e, strict=False):
    """time each word of a card line to when it is spoken (inside s..e), else a gentle stagger"""
    from common import norm
    out, cur, k = [], s, 0
    for tok in text.replace("*", "").split():
        t = None
        for w in W:
            if cur - 0.05 <= w["s"] <= e and norm(w["w"]) == norm(tok):
                t = w["s"]; break
        if t is None:
            t = (out[-1] + 0.14) if out else s + 0.05
        out.append(max(t, s + 0.02)); cur = out[-1] + 0.01
    if strict:
        return out
    # never leave a card empty or half-built: first word lands right away, all words are up >= 0.9s before the cut
    n_ = len(out)
    for i in range(n_):
        early = s + 0.12 + 0.11 * i
        late = e - 0.9 - 0.11 * (n_ - 1 - i)
        out[i] = max(early if i == 0 else out[i - 1] + 0.08, min(out[i], late, early + 0.9))
    return out


CB = P.get("card_brand", {})


def brand_bits(eyebrow=""):
    b = ""
    if CB.get("mono"):
        b += f'<div class="cbm">{esc(CB["mono"])}</div>'
    if eyebrow:
        b += f'<div class="cbe">{esc(eyebrow)}</div>'
    if CB.get("handle"):
        b += f'<div class="cbh">{esc(CB["handle"])}</div>'
    return b


def card_words(cid, lines, s, e, cls="sl"):
    html_, i = [], 0
    for li, line in enumerate(lines):
        st = "it" if line.startswith("~") else ""
        line = line.lstrip("~")
        ts = word_times(line, s, e)
        ws = []
        for wi, (tok, t) in enumerate(zip(line.split(), ts)):
            ws.append(f'<span class="wd" id="{cid}w{i}">{rich(tok)}</span>')
            js.append(f'tl.fromTo("#{cid}w{i}",{{opacity:0,y:18}},{{opacity:1,y:0,duration:0.22,ease:"power2.out"}},{t:.3f});')
            i += 1
        html_.append(f'<div class="{cls} {st}">{" ".join(ws)}</div>')
    return "".join(html_)


def uid(p):
    n[0] += 1
    return f"{p}{n[0]}"


def clip(cid, s, e, inner, cls=""):
    blocks.append(f'<div id="{cid}" class="clip {cls}" data-start="{s:.3f}" data-duration="{max(0.1, e - s):.3f}" data-track-index="2">{inner}</div>')


def span(g, default_from=0.0):
    s = tf(g["from"], off=-0.05) if "from" in g else default_from
    e = tf(g["to"], after=s + 0.05, off=-0.05) if "to" in g else DUR
    return max(0, s), min(DUR, e)


for g in plan.get("graphics", []):
    k = g["type"]
    if k == "hook":
        s, e = span(g, 0.0)
        cid = uid("hook")
        lines = "".join(f'<div class="hk {l.get("style", "caps")}" id="{cid}_{i}">{rich(l["text"])}</div>' for i, l in enumerate(g["lines"]))
        clip(cid, s, e, f'<div class="panel">{lines}</div>', "hook")
        for i, l in enumerate(g["lines"]):
            st = l.get("style", "caps")
            frm = '{scale:1.5,opacity:0}' if st == "big" else '{y:-36,opacity:0}'
            js.append(f'tl.fromTo("#{cid}_{i}",{frm},{{scale:1,y:0,opacity:1,duration:0.26,ease:"back.out(1.8)"}},{s + 0.04 + i * 0.2:.3f});')
        js.append(f'tl.to("#{cid}",{{opacity:0,y:-30,duration:0.25,ease:"power2.in"}},{e - 0.25:.3f});')
    elif k == "header":
        s, e = span(g)
        cid = uid("hdr")
        clip(cid, s, e, f'<span>{rich(g["text"])}</span>', "hdr")
        js.append(f'tl.fromTo("#{cid}",{{x:-80,opacity:0}},{{x:0,opacity:1,duration:0.22,ease:"power3.out"}},{s:.3f});')
        js.append(f'tl.to("#{cid}",{{opacity:0,duration:0.18}},{e - 0.18:.3f});')
    elif k == "reminder":
        s, e = span(g); s -= 0.1
        cid = uid("rem")
        rows = "".join(f'<div class="rrow" id="{cid}_{i}"><span class="rdot"></span><span class="rtxt">{esc(r["text"])}</span><span class="snz">{esc(r.get("tag", "Snoozed"))}</span></div>' for i, r in enumerate(g["rows"]))
        clip(cid, s, e, f'<div class="chead"><span class="clock"><i></i></span><div><div class="capp">{esc(g.get("app", "REMINDER"))}</div><div class="ctitle">{esc(g["title"])}</div></div></div>{rows}', "card")
        js.append(f'tl.fromTo("#{cid}",{{y:-140,opacity:0}},{{y:0,opacity:1,duration:0.3,ease:"back.out(1.6)"}},{s:.3f});')
        for i, r in enumerate(g["rows"]):
            t = tf(r["at"], after=s - 0.2)
            js.append(f'tl.fromTo("#{cid}_{i}",{{x:60,opacity:0}},{{x:0,opacity:1,duration:0.2,ease:"power3.out"}},{t:.3f});')
            js.append(f'tl.fromTo("#{cid}_{i} .snz",{{scale:0}},{{scale:1,duration:0.2,ease:"back.out(3)"}},{t + 0.25:.3f});')
        js.append(f'tl.to("#{cid}",{{y:-120,opacity:0,duration:0.22,ease:"power2.in"}},{e - 0.22:.3f});')
    elif k == "notifications":
        s, e = span(g)
        cid = uid("nt")
        items = "".join(f'<div class="note" id="{cid}_{i}"><span class="nicon">&#10003;</span><div class="nbody"><div class="ntop"><b>{esc(it.get("app", "TASKS"))}</b><span>now</span></div><div class="ntitle">{esc(it["title"])}</div><div class="nsub">{esc(it.get("sub", ""))}</div></div></div>' for i, it in enumerate(g["items"]))
        clip(cid, s, e, items, "notes")
        for i, it in enumerate(g["items"]):
            t = tf(it["at"], after=s - 0.2, off=-0.05)
            js.append(f'tl.fromTo("#{cid}_{i}",{{y:-120,opacity:0,scale:0.92}},{{y:0,opacity:1,scale:1,duration:0.26,ease:"back.out(1.8)"}},{t:.3f});')
        js.append(f'tl.to("#{cid}",{{y:-140,opacity:0,duration:0.22,ease:"power2.in"}},{e - 0.22:.3f});')
    elif k == "callout":
        s, e = span(g)
        cid = uid("co")
        clip(cid, s, e, f'<div class="panel"><div class="co1">{rich(g["top"])}</div><div class="co2">{rich(g["big"])}</div></div>', "callout")
        js.append(f'tl.fromTo("#{cid} .co1",{{y:-30,opacity:0}},{{y:0,opacity:1,duration:0.16}},{s:.3f});')
        js.append(f'tl.fromTo("#{cid} .co2",{{scale:1.8,opacity:0}},{{scale:1,opacity:1,duration:0.22,ease:"back.out(2.2)"}},{s + 0.08:.3f});')
    elif k == "notes":
        s, e = span(g)
        cid = uid("ins")
        body = ""
        for pi, pr in enumerate(g["prompts"]):
            cc, chars = 0, []
            for word in pr["text"].split(" "):
                chars.append('<span class="wd">' + "".join(f'<span class="ch" id="{cid}_{pi}_{cc + q}">{esc(c)}</span>' for q, c in enumerate(word)) + "</span>")
                cc += len(word) + 1
            body += f'<div class="prompt"><span class="num">{pi + 1}</span><div class="ptxt">{" ".join(chars)}</div></div><div class="line"></div><div class="line"></div>'
            a = tf(pr["from"], after=s - 0.2)
            b = tf(pr["to"], after=a, default_edge="end") + 0.15
            for q, c in enumerate(pr["text"]):
                if c != " ":
                    js.append(f'tl.set("#{cid}_{pi}_{q}",{{opacity:1}},{a + (b - a) * q / len(pr["text"]):.3f});')
        clip(cid, s, e, f'<div class="paper"><div class="pt1">{esc(g.get("title1", "write it"))}</div><div class="pt2">{esc(g.get("title2", "down."))}</div>{body}</div>', "inset")
        js.append(f'tl.fromTo("#{cid}",{{scale:0.82,opacity:0,y:80}},{{scale:1,opacity:1,y:0,duration:0.32,ease:"back.out(1.5)"}},{s:.3f});')
        js.append(f'tl.fromTo("#{cid} .pt1, #{cid} .pt2",{{opacity:0,x:-30}},{{opacity:1,x:0,duration:0.25,stagger:0.12}},{s + 0.2:.3f});')
        js.append(f'tl.to("#{cid}",{{scale:0.9,opacity:0,y:60,duration:0.22,ease:"power2.in"}},{e - 0.22:.3f});')
    elif k == "slate":
        # full-screen textured paper card; words appear as they are spoken (reference: kinetic serif title cards)
        s, e = span(g); e += g.get("hold", 0.25); e = min(e, DUR)
        cid = uid("sl"); HIDE.append((s, e))
        inner = card_words(cid, g["lines"], s, e)
        rule = '<div class="cbr"></div>' if CB.get("rule") else ""
        eb = f'<div class="cbe2">{esc(g["eyebrow"])}</div>' if g.get("eyebrow") else ""
        clip(cid, s, e, f'<div class="paperbg"></div>{brand_bits()}<div class="slbox {g.get("align", "")}">{eb}{inner}{rule}</div>', "slate")
        js.append(f'tl.fromTo("#{cid} .paperbg",{{opacity:0}},{{opacity:1,duration:0.08}},{s:.3f});')
        js.append(f'tl.to("#{cid}",{{opacity:0,duration:0.1}},{e - 0.1:.3f});')
    elif k == "path":
        # paper card with a dotted line that draws from one label down to another
        s, e = span(g); e += g.get("hold", 0.3); e = min(e, DUR)
        cid = uid("pa"); HIDE.append((s, e))
        t2 = tf(g["at2"]) if "at2" in g else s + (e - s) * 0.7
        svg = ('<svg class="pth" viewBox="0 0 300 900"><path d="M40 10 C 260 180, 280 330, 160 450 S 20 720, 230 890" '
               'fill="none" stroke="currentColor" stroke-width="7" stroke-linecap="round" stroke-dasharray="0.1 22"/></svg>')
        clip(cid, s, e, f'<div class="paperbg"></div>{brand_bits(g.get("eyebrow", ""))}<div class="pl1">{rich(g["labels"][0])}</div>{svg}<div class="pl2">{rich(g["labels"][1])}</div>', "slate")
        js.append(f'tl.fromTo("#{cid} .paperbg",{{opacity:0}},{{opacity:1,duration:0.08}},{s:.3f});')
        js.append(f'tl.fromTo("#{cid} .pl1",{{opacity:0,y:14}},{{opacity:1,y:0,duration:0.25}},{s + 0.05:.3f});')
        js.append(f'tl.fromTo("#{cid} .pth",{{clipPath:"inset(0 0 100% 0)"}},{{clipPath:"inset(0 0 0% 0)",duration:{max(0.4, t2 - s - 0.2):.3f},ease:"none"}},{s + 0.15:.3f});')
        js.append(f'tl.fromTo("#{cid} .pl2",{{opacity:0,y:14}},{{opacity:1,y:0,duration:0.25}},{t2:.3f});')
        js.append(f'tl.to("#{cid}",{{opacity:0,duration:0.1}},{e - 0.1:.3f});')
    elif k == "labels":
        # paper card collage: tiles pop in, zig-zag, each when its phrase is spoken (reference: B-roll photo collage + labels)
        s, e = span(g); e += g.get("hold", 0.3); e = min(e, DUR)
        cid = uid("lb"); HIDE.append((s, e))
        tiles = []
        for i, it in enumerate(g["items"]):
            side = "L" if i % 2 == 0 else "R"
            tiles.append(f'<div class="tile t{side}" id="{cid}t{i}" style="top:{g.get("top", 330) + i * g.get("step", 300)}px">'
                         f'<div class="tnum">{i + 1:02d}</div><div class="ttx">{rich(it["text"])}</div></div>')
            js.append(f'tl.fromTo("#{cid}t{i}",{{opacity:0,scale:0.85,y:30}},{{opacity:1,scale:1,y:0,rotation:{(-1 if side == "L" else 1) * P.get("tile_tilt", 0)},duration:0.3,ease:"back.out(1.6)"}},{max(s + 0.1, tf(it["at"], after=s - 0.05) - 0.05):.3f});')
        head = f'<div class="lbh">{rich(g.get("title", ""))}</div>' if g.get("title") else ""
        clip(cid, s, e, f'<div class="paperbg"></div>{brand_bits(g.get("eyebrow", ""))}{head}{"".join(tiles)}', "slate")
        js.append(f'tl.fromTo("#{cid} .paperbg, #{cid} .lbh",{{opacity:0}},{{opacity:1,duration:0.1}},{s:.3f});')
        js.append(f'tl.to("#{cid}",{{opacity:0,duration:0.1}},{e - 0.1:.3f});')
    elif k == "type":
        # editorial kinetic type over the speaker: mixed serif / script / caps / small lines, each word lands as it's spoken
        s, e = span(g); e = min(DUR, e + g.get("hold", 0.35))
        cid = uid("ty"); HIDE.append((s, e))
        rows, i = [], 0
        for li, ln in enumerate(g["lines"]):
            ts = word_times(ln["text"], s, e, strict=True)
            ws = []
            for tok, t in zip(ln["text"].split(), ts):
                ws.append(f'<span class="wd" id="{cid}w{i}">{rich(tok)}</span>')
                st = ln.get("style", "serif")
                frm = "{opacity:0,y:24,filter:'blur(6px)'}" if st != "script" else "{opacity:0,x:-30,filter:'blur(4px)'}"
                js.append(f'tl.fromTo("#{cid}w{i}",{frm},{{opacity:1,y:0,x:0,filter:"blur(0px)",duration:0.28,ease:"power2.out"}},{t:.3f});')
                i += 1
            rows.append(f'<div class="tyl {ln.get("style", "serif")}">{" ".join(ws)}</div>')
        clip(cid, s, e, "".join(rows), "ty")
        js.append(f'tl.to("#{cid}",{{opacity:0,filter:"blur(6px)",duration:0.22}},{e - 0.22:.3f});')
    elif k == "lockup":
        # small persistent series lockup (brand bug): top line, rule + mark, bottom line
        s, e = span(g)
        cid = uid("lk")
        clip(cid, s, e, f'<div class="lk1">{esc(g["lines"][0])}</div><div class="lkr"><i></i><b class="x"></b><i></i></div>'
             f'<div class="lk2">{esc(g["lines"][1])}</div>', "lockup")
        js.append(f'tl.fromTo("#{cid}",{{opacity:0}},{{opacity:1,duration:0.4}},{s:.3f});')
    elif k == "cta":
        s, e = span(g)
        cid = uid("cta")
        clip(cid, s, e, '<div class="panel">' + "".join(f'<div class="cta{i + 1}">{rich(l)}</div>' for i, l in enumerate(g["lines"][:2])) + "</div>", "cta")
        js.append(f'tl.fromTo("#{cid} .cta1, #{cid} .cta2",{{y:-40,opacity:0}},{{y:0,opacity:1,duration:0.24,stagger:0.1,ease:"power3.out"}},{s:.3f});')
    else:
        raise SystemExit(f"unknown graphic type: {k}")

# ---------- captions ----------
cap = {**P.get("captions", {}), **plan.get("captions", {})}
maxw = cap.get("max_words", 3)
chunks, cur = [], []
for i, w in enumerate(W):
    cur.append(w)
    nxt = W[i + 1] if i + 1 < len(W) else None
    if w["w"][-1] in ".,?!" or nxt is None or nxt["s"] - w["e"] > 0.28 or len(cur) >= maxw:
        chunks.append(cur); cur = []
if HIDE:
    chunks = [ch for ch in chunks if not any(a - 0.05 <= ch[0]["s"] < b for a, b in HIDE)]
for ci, ch in enumerate(chunks):
    s = ch[0]["s"]
    nxt_s = chunks[ci + 1][0]["s"] if ci + 1 < len(chunks) else DUR
    e = min(nxt_s, ch[-1]["e"] + 0.45, DUR)
    for a_, b_ in HIDE:                       # a caption never runs into a full-screen card / type moment
        if s < a_ < e:
            e = a_
    spans = []
    for wi, w in enumerate(ch):
        spans.append(f'<span id="w{ci}_{wi}">{esc(w["w"].strip(".,"))}</span>')
        gi = W.index(w)
        off = W[gi + 1]["s"] if gi + 1 < len(W) else w["e"] + 0.3
        off = min(off, w["e"] + 0.35) if off - w["s"] > 0.6 else off
        js.append(f'tl.set("#w{ci}_{wi}",{{color:"{C["highlight"]}"}},{w["s"]:.3f});')
        js.append(f'tl.set("#w{ci}_{wi}",{{color:"{C["caption"]}"}},{max(off, w["s"] + 0.08):.3f});')
    blocks.append(f'<div id="c{ci}" class="clip cap" data-start="{s:.3f}" data-duration="{max(0.1, e - s):.3f}" data-track-index="9">{" ".join(spans)}</div>')
    if cap.get("pop", True):
        js.append(f'tl.fromTo("#c{ci}",{{scale:0.86,y:14,opacity:0}},{{scale:1,y:0,opacity:1,duration:0.14,ease:"back.out(2.4)"}},{s:.3f});')

# ---------- CSS ----------
F = P["fonts"]
fontfaces = "".join(f"@font-face{{font-family:'{f['family']}';font-weight:{f['weight']};font-style:{f.get('style', 'normal')};src:url(assets/{f['file']})}}" for f in P["font_files"])
vars_ = ";".join(f"--{k}:{v}" for k, v in C.items())
L = {**P.get("layout", {}), **plan.get("layout", {})}   # a plan can nudge placement for one video
CSS = f"""{fontfaces}
:root{{{vars_};--sh:0 3px 0 rgba(0,0,0,.28),0 6px 22px rgba(0,0,0,.5)}}
*{{margin:0;padding:0;box-sizing:border-box}}
html,body{{width:1080px;height:1920px;overflow:hidden;background:transparent}}
#root{{position:relative;width:1080px;height:1920px}}
.clip{{position:absolute}}
em{{font-style:inherit;color:var(--accent)}}
.hook{{left:0;top:{L.get('top', 215)}px;width:1080px;text-align:center}}
.hk.caps{{font:{F['display']};color:var(--ink);text-shadow:var(--shadow)}}
.hk.big{{font:{F['big']};color:var(--big);text-shadow:var(--shadow);line-height:1.04}}
.hk.script{{font:{F['script']};color:var(--ink);text-shadow:0 3px 14px rgba(0,0,0,.5);margin-top:6px;transform:rotate(-3deg)}}
.hk.serif{{font:{F['serif']};color:var(--ink);text-shadow:var(--shadow);margin-top:4px}}
.cap{{left:60px;width:960px;top:{cap.get('y', 1400)}px;text-align:center;font:{F['caption']};color:var(--caption);
  -webkit-text-stroke:{cap.get('stroke', 9)}px var(--stroke);paint-order:stroke fill;text-shadow:0 4px 16px rgba(0,0,0,.5);z-index:20}}
.hdr{{left:0;width:1080px;top:{L.get('header_top', 250)}px;text-align:center}}
.hdr span{{display:inline-block;font:{F['header']};color:var(--header);text-shadow:var(--hshadow);background:var(--hbg);padding:var(--hpad);border-radius:60px}}
.card{{left:110px;top:{L.get('card_top', 205)}px;width:860px;background:rgba(255,255,255,.97);border-radius:34px;padding:30px 34px 22px;box-shadow:0 24px 60px rgba(0,0,0,.35);font-family:{F['ui']}}}
.chead{{display:flex;align-items:center;gap:22px;margin-bottom:14px}}
.clock{{width:70px;height:70px;border-radius:18px;background:var(--icon);position:relative;flex:none}}
.clock i{{position:absolute;left:15px;top:15px;width:40px;height:40px;border:5px solid #fff;border-radius:50%}}
.clock i:after{{content:"";position:absolute;left:14px;top:5px;width:5px;height:15px;background:#fff;border-radius:3px;box-shadow:6px 10px 0 -1px #fff}}
.capp{{font-size:24px;font-weight:800;color:#8a8f98;letter-spacing:2px}}
.ctitle{{font-size:44px;font-weight:800;color:#111}}
.rrow{{display:flex;align-items:center;gap:18px;padding:18px 6px;border-top:2px solid #eee}}
.rdot{{width:18px;height:18px;border-radius:50%;border:3px solid #bbb;flex:none}}
.rtxt{{font-size:40px;font-weight:600;color:#222;flex:1}}
.snz{{font-size:26px;font-weight:800;color:var(--tagink);background:var(--tagbg);padding:8px 18px;border-radius:40px;display:inline-block}}
.notes{{left:70px;top:{L.get('card_top', 205)}px;width:940px}}
.note{{display:flex;gap:22px;align-items:center;background:rgba(250,250,252,.96);border-radius:32px;padding:24px 28px;margin-bottom:16px;box-shadow:0 18px 44px rgba(0,0,0,.3);font-family:{F['ui']}}}
.nicon{{width:74px;height:74px;border-radius:20px;background:var(--icon2);color:#fff;font-size:46px;font-weight:800;line-height:74px;text-align:center;flex:none}}
.nbody{{flex:1}}.ntop{{display:flex;justify-content:space-between;font-size:22px;font-weight:600;color:#8a8f98;letter-spacing:1px}}
.ntitle{{font-size:36px;font-weight:800;color:#111;margin-top:2px}}.nsub{{font-size:30px;font-weight:600;color:#444}}
.callout{{left:0;width:1080px;top:{L.get('top', 215) - 30}px;text-align:center}}
.co1{{font:{F['display']};color:var(--ink);text-shadow:var(--shadow)}}
.co2{{font:{F['callout']};color:var(--big);text-shadow:var(--shadow);line-height:1}}
.inset{{left:110px;top:230px;width:860px;height:1300px}}
.paper{{width:100%;height:100%;border-radius:26px;background:var(--paper);padding:80px 70px;box-shadow:0 30px 80px rgba(0,0,0,.45),0 0 0 10px rgba(255,255,255,.9);
  background-image:repeating-linear-gradient(transparent 0 78px,rgba(70,110,140,.13) 78px 80px)}}
.pt1{{font:{F['paper_title']};color:var(--paperink)}}
.pt2{{font:{F['paper_title2']};color:var(--paperaccent);margin:0 0 50px 160px}}
.prompt{{display:flex;gap:22px;align-items:flex-start;margin-top:34px}}
.num{{flex:none;width:66px;height:66px;border-radius:50%;background:var(--paperaccent);color:#fff;font-size:40px;font-weight:900;line-height:66px;text-align:center;font-family:{F['ui']}}}
.ptxt{{font:{F['paper_text']};color:#222}}.ch{{opacity:0}}.wd{{display:inline-block}}
.line{{height:3px;background:rgba(0,0,0,.18);margin:62px 0 0 88px}}
.cta{{left:0;width:1080px;top:{L.get('header_top', 250) - 10}px;text-align:center}}
.cta1{{font:{F['cta1']};color:var(--ink);text-shadow:var(--shadow)}}
.lockup{{left:0;width:1080px;top:{L.get('lockup_top', 1640)}px;text-align:center;color:var(--lockup, #fff);text-shadow:0 2px 10px rgba(0,0,0,.45)}}
.lk1,.lk2{{font:{F.get('lockup', '600 26px/1.2 Mont')};letter-spacing:9px;padding-left:9px}}
.lkr{{display:flex;align-items:center;justify-content:center;gap:14px;margin:4px 0}}
.lkr i{{display:block;width:150px;height:2px;background:currentColor;opacity:.85}}.x{{position:relative;width:22px;height:34px}}.x:before{{content:'';position:absolute;left:9px;top:0;width:4px;height:34px;background:currentColor}}.x:after{{content:'';position:absolute;left:0;top:9px;width:22px;height:4px;background:currentColor}}
.cta2{{font:{F['cta2']};color:var(--big);text-shadow:var(--shadow)}}
.panel{{display:inline-block;background:var(--panel);border-radius:var(--panelr);padding:var(--panelpad);max-width:980px}}
.slate{{left:0;top:0;width:1080px;height:1920px;z-index:30;color:var(--slink, #F7F1E6)}}
.paperbg{{position:absolute;inset:0;background:url(assets/{P.get('paper', 'paper-green.jpg')}) center/cover}}
.slbox{{position:absolute;left:90px;right:90px;top:0;bottom:0;display:flex;flex-direction:column;justify-content:center;text-align:center}}
.slbox.left{{text-align:left;left:150px}}
.sl{{font:{F.get('slate', '600 150px/0.92 Corm')};letter-spacing:{P.get('slate_tracking', '-4px')}}}
.sl.it{{font:{F.get('slate_it', 'italic 600 150px/0.92 Corm')}}}
.sl em{{color:var(--slaccent, inherit);font-style:italic}}
.pl1,.pl2{{position:absolute;left:0;width:1080px;text-align:center;font:{F.get('label', '600 46px/1.1 Inter')};letter-spacing:-1px}}
.pl1{{top:520px}}.pl2{{top:1500px}}
.pth{{position:absolute;left:400px;top:600px;width:300px;height:900px}}
.lbh{{position:absolute;top:200px;width:1080px;text-align:center;font:{F.get('label', '600 46px/1.1 Inter')};letter-spacing:-1px}}
.tile{{position:absolute;width:560px;padding:34px 40px;background:var(--tile, #F7F1E6);color:var(--tileink, #1F3A2E);box-shadow:0 18px 40px rgba(0,0,0,.35)}}
.tL{{left:90px}}.tR{{right:90px}}
.tnum{{font:{F.get('tnum', '700 34px/1 Inter')};opacity:.55;margin-bottom:10px}}
.ttx{{font:{F.get('tile', 'italic 700 74px/0.98 Corm')}}}
.cbm{{position:absolute;top:120px;width:1080px;text-align:center;font:{F.get('mono', 'italic 600 54px/1 Corm')};color:var(--mono, currentColor)}}
.cbe,.cbe2{{font:{F.get('eyebrow', '600 28px/1.2 Mont')};letter-spacing:9px;text-transform:uppercase}}
.cbe{{position:absolute;top:215px;width:1080px;text-align:center}}.cbe2{{margin-bottom:34px}}
.cbr{{width:90px;height:3px;background:currentColor;margin:46px auto 0;opacity:.9}}
.cbh{{position:absolute;bottom:120px;width:1080px;text-align:center;font:{F.get('eyebrow', '600 28px/1.2 Mont')};font-size:24px;letter-spacing:7px;opacity:.85}}
.ty{{left:0;width:1080px;top:{L.get('type_top', 1080)}px;text-align:center;color:var(--tyink, #fff);z-index:25;text-shadow:0 2px 24px rgba(0,0,0,.35)}}
.tyl.small{{font:{F.get('ty_small', 'italic 600 46px/1.1 Corm')}}}
.tyl.serif{{font:{F.get('ty_serif', '600 92px/0.95 Corm')}}}
.tyl.huge{{font:{F.get('ty_huge', '600 200px/0.82 Corm')};letter-spacing:-4px}}
.tyl.script{{font:{F.get('ty_script', '400 150px/0.85 Allura')};margin:-6px 0 -10px}}
.tyl.caps{{font:{F.get('ty_caps', '600 60px/1.1 Corm')};letter-spacing:6px;text-transform:uppercase}}
{P.get('extra_css', '')}
"""
doc = f"""<!doctype html>
<html lang="en" data-resolution="portrait"><head><meta charset="UTF-8"/><meta name="viewport" content="width=1080, height=1920"/>
<script src="assets/gsap.min.js"></script><style>{CSS}</style></head><body>
<div id="root" data-composition-id="main" data-start="0" data-duration="{DUR}" data-width="1080" data-height="1920">
{chr(10).join(blocks)}
</div>
<script>
const tl = gsap.timeline({{ paused: true }});
{chr(10).join(js)}
window.__timelines = window.__timelines || {{}};
window.__timelines["main"] = tl;
tl.seek(0);
</script></body></html>"""
open(os.path.join(OUT, "index.html"), "w").write(doc)
print(f"overlay: {len(plan.get('graphics', []))} graphics, {len(chunks)} caption chunks, {DUR}s")

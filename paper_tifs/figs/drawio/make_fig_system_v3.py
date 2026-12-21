"""FairPoC one-round workflow, redrawn in draw.io: three framed stages left to right (clients, aggregator off-chain,
contract on-chain), the score fork drawn as two branches (model / payment), one flat icon set (draw.io mxgraph.networks
shapes), a legend strip, and the trust caveat inside the figure. Canvas is 2x print size: 500 px wide -> 250 pt column,
so fontSize 14 prints at 7 pt. Writes fig_system_v3.drawio and exports PDF + PNG with the draw.io desktop CLI."""
import subprocess, os, sys
from xml.sax.saxutils import escape

DRAWIO = r"C:\Users\Dspike\AppData\Local\Programs\draw.io\draw.io.exe"
OUT = sys.argv[1] if len(sys.argv) > 1 else os.path.dirname(os.path.abspath(__file__))
BLUE, ORANGE, RED, INK, GREY = "#1F5FA8", "#C8591A", "#B0222B", "#3A3A3A", "#8A8A8A"
FONT = "Helvetica"
cells, nid = [], [10]


def new_id():
    nid[0] += 1
    return "n%d" % nid[0]


def vertex(x, y, w, h, style, value=""):
    i = new_id()
    cells.append('<mxCell id="%s" value="%s" style="%s" vertex="1" parent="1"><mxGeometry x="%g" y="%g" width="%g" '
                 'height="%g" as="geometry"/></mxCell>' % (i, escape(value, {'"': "&quot;"}), style, x, y, w, h))
    return i


def text(x, y, w, h, html, size=14, color=INK, align="center", bold=False, valign="middle"):
    return vertex(x, y, w, h, "text;html=1;whiteSpace=wrap;align=%s;verticalAlign=%s;fontSize=%g;fontColor=%s;"
                  "fontStyle=%d;fontFamily=%s;spacing=0;" % (align, valign, size, color, 1 if bold else 0, FONT), html)


def box(x, y, w, h, html, color, size=14, fill="#FFFFFF", fontcolor=INK):
    return vertex(x, y, w, h, "rounded=1;arcSize=8;absoluteArcSize=1;whiteSpace=wrap;html=1;fillColor=%s;strokeColor=%s;"
                  "strokeWidth=1.4;fontSize=%g;fontColor=%s;fontFamily=%s;spacing=2;" % (fill, color, size, fontcolor, FONT), html)


def panel(x, y, w, h, color, fill):
    return vertex(x, y, w, h, "rounded=1;arcSize=10;absoluteArcSize=1;html=1;fillColor=%s;strokeColor=%s;strokeWidth=1.6;"
                  % (fill, color))


def step(cx, cy, n, color):
    return vertex(cx - 10, cy - 10, 20, 20, "ellipse;html=1;fillColor=#FFFFFF;strokeColor=%s;strokeWidth=1.4;fontSize=13;"
                  "fontStyle=1;fontColor=%s;fontFamily=%s;spacing=0;" % (color, color, FONT), str(n))


def shape(x, y, w, h, name, stroke, fill="#FFFFFF"):
    return vertex(x, y, w, h, "shape=%s;html=1;fillColor=%s;strokeColor=%s;strokeWidth=1.5;" % (name, fill, stroke))


def cylinder(x, y, w, h, stroke):
    return vertex(x, y, w, h, "shape=cylinder3;whiteSpace=wrap;html=1;boundedLbl=1;size=4;fillColor=#E4E4E4;"
                  "strokeColor=%s;strokeWidth=1.5;" % stroke)


def arrow(points, color, width=1.5):
    i = new_id(); (x0, y0), (x1, y1) = points[0], points[-1]
    mids = "".join('<mxPoint x="%g" y="%g"/>' % p for p in points[1:-1])
    cells.append('<mxCell id="%s" style="edgeStyle=none;html=1;endArrow=block;endFill=1;endSize=4;strokeColor=%s;'
                 'strokeWidth=%g;rounded=0;" edge="1" parent="1"><mxGeometry relative="1" as="geometry">'
                 '<mxPoint x="%g" y="%g" as="sourcePoint"/><mxPoint x="%g" y="%g" as="targetPoint"/>'
                 '<Array as="points">%s</Array></mxGeometry></mxCell>' % (i, color, width, x0, y0, x1, y1, mids))


I = lambda s: "<i>%s</i>" % s

# ------------------------------------------------------------------ panels and titles
panel(0, 30, 84, 275, INK, "#F7F7F7")
panel(124, 30, 160, 250, BLUE, "#F2F6FC")
panel(352, 30, 148, 275, ORANGE, "#FDF3EC")
text(0, 36, 84, 18, "Clients", 16, INK, bold=True)
text(148, 36, 136, 18, "Aggregator", 16, BLUE, bold=True)
text(148, 54, 136, 15, "off-chain", 13, BLUE)
shape(131, 37, 22, 32, "mxgraph.networks.server", BLUE, "#D3E0F4")
text(380, 36, 120, 18, "Contract", 16, ORANGE, bold=True)
text(380, 54, 120, 15, "on-chain", 13, ORANGE)
for k in range(3):
    shape(359 + 13 * k, 38, 12, 30, "mxgraph.networks.server", ORANGE, "#F6D5BE")

# ------------------------------------------------------------------ clients
for y, lab in ((76, "Client 1"), (140, "Client 2"), (214, "Client " + I("n"))):
    shape(10, y, 34, 30, "mxgraph.networks.pc", INK, "#E4E4E4")
    cylinder(52, y + 4, 20, 24, INK)
    text(0, y + 32, 84, 16, "<b>%s</b>" % lab, 13, INK)
text(0, 186, 84, 20, "&#8942;", 16, INK)
text(0, 268, 84, 16, "private data", 12, GREY)

# ------------------------------------------------------------------ aggregator
box(134, 82, 140, 50, "<b>Score</b><br>%s = 0.7 ValAcc%s<br>+ 0.3 GradNorm%s"
    % (I("s<sub>i</sub>"), "<sub><i>i</i></sub>", "<sub><i>i</i></sub>"), BLUE, 13)
step(134, 82, 4, BLUE)
box(134, 166, 140, 24, "<b>Filter</b>&nbsp; %s &#8805; %s &#8722; 2%s"
    % (I("s<sub>i</sub>"), I("&#956;<sub>s</sub>"), I("&#963;<sub>s</sub>")), BLUE, 13)
step(134, 166, 5, BLUE)
box(134, 208, 140, 36, "<b>Aggregate</b> updates,<br>clipped to median norm", BLUE, 13)
step(134, 208, 7, BLUE)
arrow([(204, 132), (204, 166)], BLUE)
text(208, 140, 66, 16, "aggregation", 12, BLUE, "left")
arrow([(204, 190), (204, 208)], BLUE)
arrow([(204, 244), (204, 262)], BLUE)
text(210, 246, 72, 30, I("&#952;") + "<sup>(<i>t</i>)</sup><br>next round", 11, BLUE, "left")

# ------------------------------------------------------------------ contract
box(366, 82, 124, 38, "<b>Settle</b><br>share below %s/%s?" % (I("&#964;<sub>s</sub>"), I("n")), ORANGE, 13)
step(366, 82, 6, ORANGE)
box(362, 150, 58, 40, "slash,<br>blacklist", RED, 13, fontcolor=RED)
box(432, 150, 58, 40, "pay<br>%s &#8733; %s" % (I("r<sub>i</sub>"), I("s<sub>i</sub>")), ORANGE, 13)
arrow([(391, 120), (391, 150)], RED);    text(362, 127, 26, 16, "yes", 12, RED, "right")
arrow([(461, 120), (461, 150)], ORANGE); text(465, 127, 24, 16, "no", 12, ORANGE, "left")
arrow([(420, 170), (432, 170)], ORANGE)
box(366, 236, 124, 24, "escrow stakes " + I("&#948;"), ORANGE, 13)
arrow([(391, 236), (391, 190)], ORANGE)   # confiscated
arrow([(461, 236), (461, 190)], ORANGE)   # returned
text(395, 205, 40, 14, "forfeit", 11, ORANGE, "left")
text(465, 205, 34, 14, "return", 11, ORANGE, "left")

# ------------------------------------------------------------------ between stages
arrow([(124, 64), (84, 64)], BLUE)                           # (2) global model
text(84, 31, 40, 32, "model<br>" + I("&#952;") + "<sup>(<i>t</i>&#8722;1)</sup>", 11, BLUE)
step(104, 80, 2, BLUE)
arrow([(84, 118), (136, 118)], BLUE)                         # (3) update
text(84, 120, 40, 32, "update<br>&#916;" + I("w<sub>i</sub>"), 11, BLUE)
step(104, 166, 3, BLUE)
arrow([(274, 101), (366, 101)], INK)                         # (6) scores and hashes, payment branch
text(286, 84, 64, 16, "<b>s</b>, hashes", 13, INK)
text(286, 104, 64, 16, "payment", 13, INK)
arrow([(84, 292), (428, 292), (428, 260)], ORANGE)           # (1) stake
step(160, 292, 1, ORANGE)
text(174, 295, 60, 14, "stake " + I("&#948;"), 13, ORANGE, "left")
arrow([(490, 170), (496, 170), (496, 14), (42, 14), (42, 30)], ORANGE)   # rewards back
text(120, 0, 220, 13, "rewards and returned stakes", 13, ORANGE)

# ------------------------------------------------------------------ legend
vertex(0, 318, 500, 46, "rounded=1;arcSize=6;absoluteArcSize=1;html=1;fillColor=none;strokeColor=#BBBBBB;strokeWidth=1;")
for x0, col, lab in ((8, BLUE, "model and updates"), (178, INK, "scores and hashes"), (348, ORANGE, "tokens")):
    arrow([(x0, 332), (x0 + 24, 332)], col)
    text(x0 + 30, 324, 130, 16, lab, 13, INK, "left")
text(8, 344, 480, 16, "The aggregator computes the scores; the contract settles them.", 13, GREY, "left")

xml = ('<mxfile><diagram name="fig_system"><mxGraphModel dx="800" dy="600" grid="0" page="0"><root>'
       '<mxCell id="0"/><mxCell id="1" parent="0"/>' + "".join(cells) + "</root></mxGraphModel></diagram></mxfile>")
src = os.path.join(OUT, "fig_system_v3.drawio")
open(src, "w", encoding="utf-8").write(xml)
for fmt, out in (("pdf", os.path.join(OUT, "fig_system_v3.pdf")), ("png", os.path.join(OUT, "fig_system_v3.png"))):
    subprocess.run([DRAWIO, "--export", "--format", fmt, "--crop", "--border", "2"] + (["--scale", "3"] if fmt == "png" else [])
                   + ["--output", out, src], check=True, capture_output=True)
print("exported", src)

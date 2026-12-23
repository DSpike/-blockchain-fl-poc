"""Writes fig_system_arch.drawio (FairPoC system architecture; fixed version of fig_system.drawio: one step 6,
token bus to every client, tokens in orange, client names in ink) and exports it to fig_system_arch.pdf with the draw.io desktop CLI.
The .drawio file can be opened and edited by hand in draw.io; re-export with the command at the bottom."""
import subprocess, os
from xml.sax.saxutils import escape

DRAWIO = r"C:\Users\Dspike\AppData\Local\Programs\draw.io\draw.io.exe"
import sys
HERE = sys.argv[1] if len(sys.argv) > 1 else os.path.dirname(os.path.abspath(__file__))
BLUE, ORANGE, RED, INK = "#1F5FA8", "#C8591A", "#B0222B", "#333333"
cells, nid = [], [10]


def new_id():
    nid[0] += 1
    return "n%d" % nid[0]


def vertex(x, y, w, h, style, value=""):
    i = new_id()
    cells.append('<mxCell id="%s" value="%s" style="%s" vertex="1" parent="1"><mxGeometry x="%g" y="%g" width="%g" '
                 'height="%g" as="geometry"/></mxCell>' % (i, escape(value, {'"': "&quot;"}), style, x, y, w, h))
    return i


def icon(x, y, w, h, img):
    return vertex(x, y, w, h, "image;html=1;image=%s;imageAspect=1;" % img)


def text(x, y, w, h, html, size=11, color=INK, align="left", bold=False):
    return vertex(x, y, w, h, "text;html=1;whiteSpace=wrap;align=%s;verticalAlign=middle;fontSize=%d;fontColor=%s;"
                  "fontStyle=%d;fontFamily=Helvetica;spacing=0;" % (align, size, color, 1 if bold else 0), html)


def step(cx, cy, n, color=INK):
    return vertex(cx - 8, cy - 8, 16, 16, "ellipse;html=1;fillColor=#FFFFFF;strokeColor=%s;fontSize=9;fontStyle=1;"
                  "fontColor=%s;spacing=0;" % (color, color), str(n))


def arrow(points, color, width=1.6, dashed=False, head=True):
    i = new_id(); (x0, y0), (x1, y1) = points[0], points[-1]
    mids = "".join('<mxPoint x="%g" y="%g"/>' % p for p in points[1:-1])
    cells.append('<mxCell id="%s" style="edgeStyle=none;html=1;endArrow=%s;endFill=1;endSize=5;strokeColor=%s;'
                 'strokeWidth=%g;%s" edge="1" parent="1"><mxGeometry relative="1" as="geometry">'
                 '<mxPoint x="%g" y="%g" as="sourcePoint"/><mxPoint x="%g" y="%g" as="targetPoint"/>'
                 '<Array as="points">%s</Array></mxGeometry></mxCell>'
                 % (i, "block" if head else "none", color, width, "dashed=1;" if dashed else "", x0, y0, x1, y1, mids))


# ---------------- aggregator layer (cloud)
vertex(90, -8, 355, 140, "shape=cloud;whiteSpace=wrap;html=1;fillColor=#E8F0FB;strokeColor=%s;strokeWidth=1.3;" % BLUE)
text(160, 22, 215, 16, "Aggregator (task owner), off-chain", 10.5, BLUE, "center", True)
icon(140, 44, 38, 58, "img/lib/clip_art/computers/Server_Rack_128x128.png")
for k, (n, html) in enumerate([(4, "score <i>s<sub>i</sub></i> = 0.7 ValAcc<sub><i>i</i></sub> + 0.3 GradNorm<sub><i>i</i></sub>"),
                               (5, "filter: which updates are aggregated"),
                               (7, "aggregate updates clipped to the median norm")]):
    y = 52 + 19 * k
    step(196, y, n, BLUE); text(208, y - 8, 232, 16, html, 9.5)

# ---------------- blockchain layer
vertex(8, 150, 492, 104, "rounded=1;arcSize=6;whiteSpace=wrap;html=1;dashed=1;fillColor=#FDF1E8;strokeColor=%s;"
       "strokeWidth=1.3;" % ORANGE)
text(16, 153, 300, 16, "Consortium blockchain", 11, ORANGE, "left", True)
for k, x in enumerate((22, 62, 102)):
    icon(x, 176, 30, 40, "img/lib/clip_art/computers/Server_Tower_128x128.png")
    if k < 2: arrow([(x + 31, 196), (x + 40, 196)], ORANGE, 1.4)
vertex(52, 220, 50, 22, "sketch=0;html=1;shape=mxgraph.aws4.blockchain_resource;fillColor=%s;strokeColor=none;" % ORANGE)
text(18, 243, 130, 10, "QBFT validators", 8.5, ORANGE, "center")
icon(168, 178, 30, 40, "img/lib/azure2/general/File.svg")
text(204, 168, 290, 16, "<b><font face=\"Courier New\">FairPoCERC20.sol</font></b>", 10.5, INK)
text(204, 182, 290, 48, "escrow the pool and stakes; log scores and hashes<br>slash and blacklist zero or low-share clients<br>"
     "return the others' stakes and pay <i>r<sub>i</sub></i> &#8733; <i>s<sub>i</sub></i>", 9.5, INK)

# ---------------- clients
CL = [(26, "img/lib/clip_art/buildings/Office_Building_128x128.png", "Client 1"),
      (176, "img/lib/clip_art/computers/Laptop_128x128.png", "Client 2"),
      (366, "img/lib/clip_art/computers/Workstation_128x128.png", "Client <i>n</i>")]
for x, img, name in CL:
    if "Office" in img:
        vertex(x, 306, 40, 46, "sketch=0;html=1;shape=mxgraph.cisco.buildings.generic_building;fillColor=%s;"
               "strokeColor=#ffffff;" % BLUE)
    else:
        icon(x, 306, 44, 46, img)
    icon(x + 48, 318, 24, 32, "img/lib/clip_art/computers/Database_128x128.png")
    text(x - 10, 356, 92, 14, name, 11, INK, "center", True)
text(268, 318, 60, 16, "&#8943;", 16, INK, "center")
text(244, 356, 110, 14, "local training on private data", 8.5, "#666666", "center")

# ---------------- workflow arrows
arrow([(110, 62), (0, 62), (0, 330), (22, 330)], BLUE)                    # (2) global model
step(0, 110, 2, BLUE); text(4, 122, 46, 16, "<i>&#952;</i><sup>(<i>t</i>&#8722;1)</sup>", 10, BLUE)
arrow([(442, 330), (514, 330), (514, 64), (432, 64)], INK)                # (3) upload update
step(514, 110, 3); text(474, 122, 36, 16, "&#916;<i>w<sub>i</sub></i>", 10, INK, "right")
arrow([(30, 286), (420, 286)], ORANGE, 1.4, head=False)                 # token bus to every client
for x in (46, 198, 388):
    arrow([(x, 286), (x, 304)], ORANGE, 1.4, head=False)
arrow([(240, 286), (240, 256)], ORANGE)                                   # (1) stake
step(240, 271, 1, ORANGE); text(250, 263, 50, 16, "stake <i>&#948;</i>", 9.5, ORANGE)
arrow([(300, 126), (300, 168)], BLUE)                                     # (6) scores and hashes
step(300, 140, 6, BLUE); text(232, 132, 58, 16, "<b>s</b>, hashes", 9.5, BLUE, "right")
arrow([(420, 256), (420, 286)], ORANGE)                                   # rewards and returned stakes
icon(428, 262, 16, 16, "img/lib/clip_art/finance/Coins_128x128.png")
text(447, 259, 66, 24, "rewards, returned stakes", 8.5, ORANGE)

xml = ('<mxfile><diagram name="fig_system"><mxGraphModel dx="800" dy="600" grid="0" page="0"><root>'
       '<mxCell id="0"/><mxCell id="1" parent="0"/>' + "".join(cells) + "</root></mxGraphModel></diagram></mxfile>")
src = os.path.join(HERE, "fig_system_arch.drawio")
open(src, "w", encoding="utf-8").write(xml)
for fmt, out in (("pdf", os.path.join(HERE, "fig_system_arch.pdf")), ("png", os.path.join(HERE, "fig_system_arch.png"))):
    subprocess.run([DRAWIO, "--export", "--format", fmt, "--crop", "--border", "4"] + (["--scale", "3"] if fmt == "png" else [])
                   + ["--output", out, src], check=True, capture_output=True)
print("exported")

#!/usr/bin/env python3
"""Render the shared Accelerant diagram layout (miro_layout.DIAGRAMS) as NATIVE,
EDITABLE Miro objects (shapes + connectors + text labels) via the Miro REST API v2.

The exact same layout is rendered to PNG by miro_preview.py for visual QA, so what
you inspect locally is what the board gets.

Usage:
  export MIRO_TOKEN=...                 # OAuth token (boards:read, boards:write)
  python3 miro_build.py --smoke        # tiny test board + one shape
  python3 miro_build.py                 # create a new board with the 3 diagrams
  python3 miro_build.py --board <id>    # add the diagrams to an existing board
  python3 miro_build.py --team <id>     # create the board in a specific team
The token is read from the environment only and never written to disk.
"""
import os, sys, json, time, urllib.request, urllib.error
import miro_layout as L

API = "https://api.miro.com/v2"
TOKEN = os.environ.get("MIRO_TOKEN", "")

def req(method, path, body=None):
    data = json.dumps(body).encode() if body is not None else None
    r = urllib.request.Request(API + path, data=data, method=method, headers={
        "Authorization": "Bearer " + TOKEN, "Content-Type": "application/json",
        "Accept": "application/json"})
    try:
        with urllib.request.urlopen(r, timeout=40) as resp:
            return json.load(resp)
    except urllib.error.HTTPError as e:
        print("HTTP", e.code, method, path, "->", e.read().decode()[:400]); raise

def esc(s):
    return s.replace("&", "&amp;").replace("<", "&lt;").replace(">", "&gt;")

def content_of(box):
    lines = box["lines"]
    if not lines:
        return ""
    if box["bold_title"]:
        head = "<b>%s</b>" % esc(lines[0])
        body = "".join("<br>" + esc(l) for l in lines[1:])
        return head + body
    return "<br>".join(esc(l) for l in lines)

def create_board(name, team=None):
    body = {"name": name, "description": "Accelerant Anypoint Platform architecture diagrams (generated, editable)."}
    if team:
        body["teamId"] = team
    b = req("POST", "/boards", body)
    print("board:", b["id"], b.get("viewLink"))
    return b["id"]

def create_frame(board, title, w, h):
    body = {"data": {"title": title, "format": "custom", "type": "freeform"},
            "position": {"x": w / 2, "y": h / 2, "origin": "center"},
            "geometry": {"width": w, "height": h}, "style": {"fillColor": "#ffffff"}}
    return req("POST", "/boards/%s/frames" % board, body)["id"]

def add_shape(board, frame, box):
    align = "left" if box["align"] == "tl" else "center"
    valign = "top" if box["align"] == "tl" else "middle"
    body = {
        "data": {"shape": "round_rectangle", "content": content_of(box)},
        "position": {"x": box["x"] + box["w"] / 2, "y": box["y"] + box["h"] / 2, "origin": "center"},
        "geometry": {"width": box["w"], "height": box["h"]},
        "parent": {"id": frame},
        "style": {"fillColor": box["fill"], "borderColor": box["border"], "borderWidth": "2",
                  "color": box["tcolor"], "fontSize": str(box["fs"]),
                  "textAlign": align, "textAlignVertical": valign, "borderStyle": "normal"},
    }
    return req("POST", "/boards/%s/shapes" % board, body)["id"]

def add_connector(board, a_id, b_id, color, width, dashed):
    style = {"strokeColor": color, "strokeWidth": str(width),
             "startStrokeCap": "none", "endStrokeCap": "stealth"}
    if dashed:
        style["strokeStyle"] = "dashed"
    body = {"startItem": {"id": a_id}, "endItem": {"id": b_id}, "shape": "straight", "style": style}
    return req("POST", "/boards/%s/connectors" % board, body)

def add_label(board, frame, lb):
    """A colored text label placed beside an arrow (transparent background)."""
    body = {
        "data": {"content": "<b>%s</b>" % esc(lb["text"])},
        "position": {"x": lb["cx"], "y": lb["cy"], "origin": "center"},
        "geometry": {"width": lb["w"]},
        "parent": {"id": frame},
        "style": {"color": lb["color"], "fontSize": str(lb["fs"]), "textAlign": "center"},
    }
    return req("POST", "/boards/%s/texts" % board, body)

def render_diagram(board, d):
    frame = create_frame(board, d["title"], d["w"], d["h"])
    ids = {}
    for key, box in d["boxes"].items():
        ids[key] = add_shape(board, frame, box)
    for a, b, color, width, dashed in d["arrows"]:
        add_connector(board, ids[a], ids[b], color, width, dashed)
    for lb in d["labels"]:
        add_label(board, frame, lb)
    return frame

def main():
    if not TOKEN:
        print("ERROR: set MIRO_TOKEN in the environment first."); sys.exit(1)
    args = sys.argv[1:]
    team = args[args.index("--team") + 1] if "--team" in args else None
    board = args[args.index("--board") + 1] if "--board" in args else None

    if "--smoke" in args:
        b = create_board("Accelerant Diagrams (smoke test)", team)
        f = create_frame(b, "smoke", 600, 400)
        add_shape(b, f, L.box(50, 50, 300, 100, ["Hello from the API"], fill=L.BLUE_L, border=L.BLUE))
        print("SMOKE OK:", b); return

    if not board:
        board = create_board("Accelerant - Anypoint Platform Architecture", team)
    OFFSETS = [0, 2000, 4000]  # spread the 3 frames horizontally
    # frames are created at absolute (offset) by shifting their position; children
    # use frame-relative coords, so we offset the frame only.
    for i, d in enumerate(L.DIAGRAMS):
        # place each frame at its own x-offset by translating the frame position
        frame = _create_frame_at(board, d["title"], d["w"], d["h"], OFFSETS[i])
        ids = {}
        for key, box in d["boxes"].items():
            ids[key] = add_shape(board, frame, box)
        for a, b, color, width, dashed in d["arrows"]:
            add_connector(board, ids[a], ids[b], color, width, dashed)
        for lb in d["labels"]:
            add_label(board, frame, lb)
        time.sleep(0.3)
    print("DONE. Board:", board)

def _create_frame_at(board, title, w, h, xoff):
    body = {"data": {"title": title, "format": "custom", "type": "freeform"},
            "position": {"x": xoff + w / 2, "y": h / 2, "origin": "center"},
            "geometry": {"width": w, "height": h}, "style": {"fillColor": "#ffffff"}}
    return req("POST", "/boards/%s/frames" % board, body)["id"]

if __name__ == "__main__":
    main()

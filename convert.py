#!/usr/bin/env python3
"""Convert PojavLauncher / MojoLauncher / Hyper Launcher control layouts
to Zalith Launcher 2 format.

Usage:
    python3 convert.py mycontrols.json
    python3 convert.py mycontrols.json -o CrystalPvP.json --name "Crystal PvP"
    python3 convert.py mycontrols.json --width 914 --height 411

No dependencies. Python 3.8+.
"""
import argparse, copy, json, re, sys, uuid

# GLFW key codes (the numbers Pojav-style layouts store)
def _build_keys():
    keys = {}
    for i in range(26):                      # A-Z
        keys[65 + i] = "GLFW_KEY_" + chr(65 + i)
    for i in range(10):                      # 0-9
        keys[48 + i] = "GLFW_KEY_" + str(i)
    for i in range(1, 26):                   # F1-F25
        keys[289 + i] = "GLFW_KEY_F" + str(i)
    keys.update({
        32: "GLFW_KEY_SPACE", 39: "GLFW_KEY_APOSTROPHE", 44: "GLFW_KEY_COMMA",
        45: "GLFW_KEY_MINUS", 46: "GLFW_KEY_PERIOD", 47: "GLFW_KEY_SLASH",
        59: "GLFW_KEY_SEMICOLON", 61: "GLFW_KEY_EQUAL",
        91: "GLFW_KEY_LEFT_BRACKET", 92: "GLFW_KEY_BACKSLASH",
        93: "GLFW_KEY_RIGHT_BRACKET", 96: "GLFW_KEY_GRAVE_ACCENT",
        256: "GLFW_KEY_ESCAPE", 257: "GLFW_KEY_ENTER", 258: "GLFW_KEY_TAB",
        259: "GLFW_KEY_BACKSPACE", 260: "GLFW_KEY_INSERT", 261: "GLFW_KEY_DELETE",
        262: "GLFW_KEY_RIGHT", 263: "GLFW_KEY_LEFT", 264: "GLFW_KEY_DOWN",
        265: "GLFW_KEY_UP", 266: "GLFW_KEY_PAGE_UP", 267: "GLFW_KEY_PAGE_DOWN",
        268: "GLFW_KEY_HOME", 269: "GLFW_KEY_END", 280: "GLFW_KEY_CAPS_LOCK",
        281: "GLFW_KEY_SCROLL_LOCK", 282: "GLFW_KEY_NUM_LOCK",
        283: "GLFW_KEY_PRINT_SCREEN", 284: "GLFW_KEY_PAUSE",
        340: "GLFW_KEY_LEFT_SHIFT", 341: "GLFW_KEY_LEFT_CONTROL",
        342: "GLFW_KEY_LEFT_ALT", 343: "GLFW_KEY_LEFT_SUPER",
        344: "GLFW_KEY_RIGHT_SHIFT", 345: "GLFW_KEY_RIGHT_CONTROL",
        346: "GLFW_KEY_RIGHT_ALT", 347: "GLFW_KEY_RIGHT_SUPER",
        348: "GLFW_KEY_MENU",
    })
    return keys

KEYS = _build_keys()

# Negative codes are Pojav special buttons
SPECIAL = {
    -1: ("launcher_event", "launcher.event.switch_ime"),      # keyboard
    -2: ("launcher_event", "launcher.event.switch_menu"),     # menu (old)
    -3: ("launcher_event", "GLFW_MOUSE_BUTTON_LEFT"),         # primary / attack
    -4: ("launcher_event", "GLFW_MOUSE_BUTTON_RIGHT"),        # secondary / use
    -5: ("launcher_event", "launcher.event.switch_menu"),     # mouse toggle
    -6: ("launcher_event", "GLFW_MOUSE_BUTTON_MIDDLE"),
    -7: ("launcher_event", "launcher.event.scroll_up"),
    -8: ("launcher_event", "launcher.event.scroll_down"),
}


def uid(n=18):
    return uuid.uuid4().hex[:n]


def evaluate(expr, width, height, screen_w, screen_h):
    """Evaluate a Pojav dynamicX/dynamicY expression safely."""
    e = (expr.replace("${screen_width}", str(screen_w))
             .replace("${screen_height}", str(screen_h))
             .replace("${preferred_scale}", "100")
             .replace("${margin}", "6")
             .replace("${width}", str(width))
             .replace("${height}", str(height)))
    e = re.sub(r"px\(([\d.]+)\)", r"\1", e)
    if not re.fullmatch(r"[0-9.+\-*/() ]+", e):
        raise ValueError("Unsupported position expression: %r" % expr)
    return eval(e, {"__builtins__": {}}, {})


def make_style(name, opacity):
    alpha = max(0.0, min(1.0, float(opacity)))
    side = {
        "alpha": alpha, "pressedAlpha": min(1.0, alpha + 0.25),
        "backgroundColor": 0x66000000, "pressedBackgroundColor": 0x99000000,
        "contentColor": 0xFFFFFFFF, "pressedContentColor": 0xFFFFFFFF,
        "fontSize": 11, "pressedFontSize": 11,
        "borderWidth": 1, "pressedBorderWidth": 1,
        "borderColor": 0xFFFFFFFF, "pressedBorderColor": 0xFFFFFFFF,
        "borderRadius": {"topStart": 12.0, "topEnd": 12.0,
                         "bottomEnd": 12.0, "bottomStart": 12.0},
        "pressedBorderRadius": {"topStart": 12.0, "topEnd": 12.0,
                                "bottomEnd": 12.0, "bottomStart": 12.0},
    }
    return {"name": name, "uuid": uid(12), "animateSwap": False,
            "lightStyle": copy.deepcopy(side), "darkStyle": copy.deepcopy(side)}


def convert(src, name="Converted Controls", author="",
            screen_w=914.0, screen_h=411.0, description=""):
    styles, style_by_opacity = [], {}

    def style_for(opacity):
        key = round(float(opacity), 2)
        if key not in style_by_opacity:
            style = make_style("%s %d%%" % (name, int(key * 100)), key)
            styles.append(style)
            style_by_opacity[key] = style["uuid"]
        return style_by_opacity[key]

    buttons, warnings = [], []
    for c in src.get("mControlDataList", []):
        w, h = float(c["width"]), float(c["height"])
        left = evaluate(c["dynamicX"], w, h, screen_w, screen_h)
        top = evaluate(c["dynamicY"], w, h, screen_w, screen_h)
        left = max(0.0, min(left, screen_w - w))
        top = max(0.0, min(top, screen_h - h))
        x = int(round(left / (screen_w - w) * 10000)) if screen_w > w else 0
        y = int(round(top / (screen_h - h) * 10000)) if screen_h > h else 0

        events, seen = [], set()
        for code in c.get("keycodes", []):
            if code == 0 or code in seen:
                continue
            seen.add(code)
            if code in SPECIAL:
                events.append({"type": SPECIAL[code][0], "key": SPECIAL[code][1]})
            elif code in KEYS:
                events.append({"type": "key", "key": KEYS[code]})
            else:
                warnings.append("%s: unknown keycode %s skipped" % (c.get("name"), code))
        if not events:
            warnings.append("%s: no usable keycodes, button skipped" % c.get("name"))
            continue

        swipe = bool(c.get("isSwipeable")) or any(
            e["key"] in ("GLFW_MOUSE_BUTTON_LEFT", "GLFW_MOUSE_BUTTON_RIGHT",
                         "GLFW_KEY_SPACE") for e in events)
        buttons.append({
            "text": {"default": c.get("name", "Button"), "matchQueue": []},
            "uuid": uid(),
            "position": {"x": x, "y": y},
            "buttonSize": {
                "type": "percentage",
                "widthDp": max(w, 5), "heightDp": max(h, 5),
                "widthPercentage": max(100, min(10000, int(round(w / screen_h * 10000)))),
                "heightPercentage": max(100, min(10000, int(round(h / screen_h * 10000)))),
                "widthReference": "screen_height",
                "heightReference": "screen_height",
            },
            "buttonStyle": style_for(c.get("opacity", 0.5)),
            "textAlignment": "Center", "textBold": True,
            "visibilityType": "always",
            "clickEvents": events,
            "isSwipple": swipe,
            # Never penetrable: Zalith filters out penetrable+swipple buttons,
            # which silently kills right-click (SEC) buttons.
            "isPenetrable": False,
            "isToggleable": bool(c.get("isToggle")),
        })

    joysticks = []
    for j in src.get("mJoystickDataList", []):
        jw, jh = float(j["width"]), float(j["height"])
        jleft = max(0.0, evaluate(j["dynamicX"], jw, jh, screen_w, screen_h))
        jtop = max(0.0, min(evaluate(j["dynamicY"], jw, jh, screen_w, screen_h),
                            screen_h - jh))
        jsize = int(round(jh / screen_h * 10000))
        jpx = jsize / 10000 * screen_h
        jx = int(round(jleft / (screen_w - jpx) * 10000)) if screen_w > jpx else 0
        jy = int(round(jtop / (screen_h - jpx) * 10000)) if screen_h > jpx else 0
        jstyle = {
            "name": name + " Joystick", "uuid": uid(12),
            "lightStyle": {"alpha": 1.0, "backgroundColor": 0,
                           "joystickColor": 2164260863,
                           "joystickCanLockColor": 2601189120,
                           "joystickLockedColor": 2348744704,
                           "lockMarkColor": 4294967295, "borderWidthRatio": 1,
                           "borderColor": 4294967295, "backgroundShape": 40,
                           "joystickShape": 40, "joystickSize": 0.6},
            "darkStyle": {"alpha": 1.0, "backgroundColor": 2147483648,
                          "joystickColor": 2164260863,
                          "joystickCanLockColor": 2164260608,
                          "joystickLockedColor": 2147548928,
                          "lockMarkColor": 4294967295, "borderColor": 4294967295,
                          "backgroundShape": 50, "joystickShape": 50,
                          "joystickSize": 0.5},
        }
        directions = {
            "north": ["GLFW_KEY_W"], "north_east": ["GLFW_KEY_W", "GLFW_KEY_D"],
            "north_west": ["GLFW_KEY_W", "GLFW_KEY_A"], "south": ["GLFW_KEY_S"],
            "south_east": ["GLFW_KEY_S", "GLFW_KEY_D"],
            "south_west": ["GLFW_KEY_S", "GLFW_KEY_A"],
            "east": ["GLFW_KEY_D"], "west": ["GLFW_KEY_A"],
        }
        joysticks.append(({
            "uuid": uid(),
            "position": {"x": max(0, min(10000, jx)), "y": max(0, min(10000, jy))},
            "sizeType": "percentage", "sizeDp": float(round(jpx)),
            "sizePercentage": max(2000, jsize),
            "visibilityType": "always", "joystickStyleId": jstyle["uuid"],
            "deadZoneRatio": 0.5, "lockThreshold": 0.3,
            # Plain WASD joystick: no sprint-lock / forward-lock, ever.
            "canLock": False, "triggerMode": "drag",
            "directionEvents": {d: [{"type": "key", "key": k} for k in ks]
                                for d, ks in directions.items()},
            "lockEvents": [],
        }, jstyle))

    layout = {
        "info": {
            "name": {"default": name, "matchQueue": []},
            "author": {"default": author, "matchQueue": []},
            "description": {"default": description or
                            "Converted from a Pojav/Mojo/Hyper layout for Zalith Launcher 2.",
                            "matchQueue": []},
            "versionCode": 1, "versionName": "1.0",
        },
        "layers": [{
            "name": name, "uuid": uid(12), "hide": False,
            "visibilityType": "always",
            "normalButtons": buttons,
            "joystickButtons": [j for j, _ in joysticks],
        }],
        "styles": styles,
        "joystickStyles": [s for _, s in joysticks],
        "editorVersion": 12,
    }
    return layout, warnings


def main(argv=None):
    p = argparse.ArgumentParser(description=__doc__.splitlines()[0])
    p.add_argument("input", help="Pojav/Mojo/Hyper controls .json")
    p.add_argument("-o", "--output", help="output file (default: <name>-Zalith2.json)")
    p.add_argument("--name", default="Converted Controls", help="layout name in Zalith")
    p.add_argument("--author", default="", help="author name shown in Zalith")
    p.add_argument("--width", type=float, default=914.0,
                   help="landscape screen width in dp (default 914)")
    p.add_argument("--height", type=float, default=411.0,
                   help="landscape screen height in dp (default 411)")
    args = p.parse_args(argv)

    with open(args.input, encoding="utf-8") as f:
        src = json.load(f)
    if "mControlDataList" not in src:
        sys.exit("Not a Pojav-style layout: no mControlDataList found.")

    layout, warnings = convert(src, name=args.name, author=args.author,
                               screen_w=args.width, screen_h=args.height)
    out = args.output or (args.name.replace(" ", "-") + "-Zalith2.json")
    with open(out, "w", encoding="utf-8") as f:
        json.dump(layout, f, ensure_ascii=False, indent=2)

    n = len(layout["layers"][0]["normalButtons"])
    j = len(layout["layers"][0]["joystickButtons"])
    print("Wrote %s (%d buttons, %d joystick)" % (out, n, j))
    for w in warnings:
        print("warning:", w)
    return 0


if __name__ == "__main__":
    sys.exit(main())

"""Install the Voicemeeter page through PhoneBox's local, versioned settings API."""

import json
import subprocess
import sys
from pathlib import Path

PLUGIN = "voicemeeter-ai"  # Stable package ID for upgrades from 1.0 and 1.1.
TYPE = "plugin:voicemeeter-ai:mix"


def free_id(stem, used):
    value = stem
    suffix = 2
    while value in used:
        value = f"{stem}-{suffix}"
        suffix += 1
    return value


def widget(id_, kind, box, portrait, **options):
    x, y, w, h = box
    ux, uy, uw, uh = portrait
    return dict(id=id_, type=kind, x=x, y=y, w=w, h=h, options=options,
                upright=dict(x=ux, y=uy, w=uw, h=uh))


def provision(config, rows, dll, port=8765):
    pages = config["pages"]
    page = next((p for p in pages if any(w.get("id") == "vm-monitor" and w.get("type") == TYPE
                                         for w in p.get("widgets", []))), None)
    if page is None:
        pid = free_id("voicemeeter", {p["id"] for p in pages})
        page = dict(id=pid, title="Voicemeeter", enabled=True, upright=True, icon="🎚️",
                    widgets=[widget("vm-monitor", TYPE, (0, 0, 12, 6), (0, 0, 6, 12))])
        pages.append(page)
    if not dll or not rows:
        return page["id"]

    controls = config["controls"]
    actions = controls.setdefault("actions", [])
    used = {a["id"] for a in actions}
    # The released PhoneBox Agent is 64-bit, even if the bridge uses 32-bit Python.
    if not controls.get("mixerLibrary"):
        controls["mixerLibrary"] = str(Path(dll).with_name("VoicemeeterRemote64.dll"))
    widgets = page["widgets"]
    shortcuts = config.setdefault("shortcuts", [])
    for group, prefix, title, x, y in (("output", "Bus", "Výstupy", 0, 0), ("input", "Strip", "Vstupy", 6, 4)):
        wid = "vm-" + group
        existing = next((w for w in widgets if w["id"] == wid and w["type"] in ("external-mixer", "html")), None)
        previous_ids = existing.get("options", {}).get("ids", []) if existing else []
        ids = []
        bank = []
        old_keys = existing.get("options", {}).get("vmKeys", {}) if existing else {}
        keys = {}
        channels = [r for r in rows if r.get("group") == group]
        for index, row in enumerate(channels):
            name = row["slot"] if row["label"] == row["slot"] else f'{row["slot"]} · {row["label"]}'
            channel = dict(slot=row["slot"], label=name, key=f"vm-icon.{group}.{row['slot'].replace(' ', '-')}")
            for param, kind, label in (("Gain", "mixer", name), ("Mute", "mixer-mute", name + " · Mute")):
                target = f"{prefix}[{index}].{param}"
                action = next((a for a in actions if a.get("kind") == kind and a.get("target") == target), None)
                if action is None:
                    if len(actions) >= 512:
                        raise ValueError("Control Deck je plný. Uvolni místo pro ovladače mixu.")
                    aid = free_id(f"vm-{group}-{index}-{param.lower()}", used)
                    action = dict(id=aid, label=label, kind=kind, target=target, enabled=True)
                    actions.append(action)
                    used.add(aid)
                elif action["id"] in previous_ids and action["id"].startswith(f"vm-{group}-{index}-{param.lower()}"):
                    action["label"] = label
                ids.append(action["id"])
            for op, target, lo, hi in (("gain", ids[-2], -60, 12), ("mute", ids[-1], 0, 1),
                                       ("icon", channel["key"], 0, 11)):
                token = f"vm-bank-{group}-{index}-{op}"
                key = next((sc for sc in shortcuts if sc["id"] == old_keys.get(token)), None)
                if key is None:
                    key = {"id": free_id(token, {sc["id"] for sc in shortcuts})}
                    shortcuts.append(key)
                args = subprocess.list2cmdline([str(Path(__file__).with_name("bridge.py").resolve()),
                                                "--port", str(port), "--bank", op, target, "{value}"])
                key.update(label=f"{name} · {op}", cmd=sys.executable, args=args,
                           value={"min": lo, "max": hi, "step": 1})
                channel[op] = keys[token] = key["id"]
            bank.append(channel)
        if bank:
            data = json.dumps({"group": group, "channels": bank}, ensure_ascii=True).replace("<", r"\u003c")
            html = Path(__file__).with_name("bank.html").read_text(encoding="utf-8").replace("__BANK__", data)
            options = dict(html=html, ids=ids, vmKeys=keys)
            if existing:
                existing.update(type="html", options=options)
            else:
                widgets.append(widget(wid, "html", (x, 0, 6, 4), (0, y, 6, 4), **options))

    reset = next((w for w in widgets if w["id"] == "vm-restart" and w["type"] == "button"), None)
    shortcut = next((s for s in shortcuts if reset and s["id"] == reset.get("options", {}).get("id")), None)
    args = subprocess.list2cmdline([str(Path(__file__).with_name("bridge.py").resolve()),
                                    "--restart-engine", "--dll", str(dll)])
    if shortcut is None:
        sid = free_id("vm-restart-audio", {s["id"] for s in shortcuts})
        shortcut = dict(id=sid, label="Restart Audio Engine", icon="↻")
        shortcuts.append(shortcut)
    shortcut.update(cmd=sys.executable, args=args)
    if reset:
        reset["options"]["id"] = shortcut["id"]
    else:
        widgets.append(widget("vm-restart", "button", (9, 4, 3, 2), (0, 10, 6, 2), id=shortcut["id"]))
    monitor = next(w for w in widgets if w["id"] == "vm-monitor")
    if monitor.get("w") == 12 and monitor.get("h") == 6:
        monitor.update(x=0, y=4, w=9, h=2, upright=dict(x=0, y=8, w=6, h=2))
    return page["id"]

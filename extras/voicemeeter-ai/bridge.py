"""Connect the local PhoneBox panel to Voicemeeter."""

import argparse
import http.client
import json
import math
import os
import sys
import time

from panel_page import PLUGIN, provision
from voicemeeter_remote import RemoteMixer, ScanError

KEY = "voicemeeter-ai.mix"
POLL_SECONDS = 5
NETWORK_ERRORS = (OSError, http.client.HTTPException, ValueError)


def request(port, path, body=None, timeout=8, method=None, version=None, with_version=False):
    # Direct loopback connection, with no proxy or redirect handling.
    connection = http.client.HTTPConnection("127.0.0.1", port, timeout=timeout)
    try:
        payload = None if body is None else json.dumps(body).encode("utf-8")
        headers = {} if body is None else {"Content-Type": "application/json"}
        if version is not None:
            headers["X-Config-Version"] = version
        connection.request(method or ("GET" if body is None else "POST"), path, payload, headers)
        response = connection.getresponse()
        if not 200 <= response.status < 300:
            raise ValueError(f"{path}: HTTP {response.status}")
        raw = response.read(2_000_001)
        if len(raw) > 2_000_000:
            raise ValueError(f"{path}: odpověď je příliš velká")
        result = json.loads(raw) if raw else {}
        return (result, response.getheader("X-Config-Version")) if with_version else result
    finally:
        connection.close()


def mixer_rows(snapshot):
    if not isinstance(snapshot, dict) or not isinstance(snapshot.get("actions"), list):
        raise ValueError("Chybí seznam ovládacích prvků v odpovědi Control Decku")
    rows = []
    for item in snapshot["actions"]:
        if not isinstance(item, dict) or item.get("kind") not in ("mixer", "mixer-mute"):
            continue
        kind = "gain" if item["kind"] == "mixer" else "toggle"
        value = None
        if item.get("available") is True:
            try:
                number = float(item["state"])
                if math.isfinite(number) and (kind == "gain" or number in (0, 1)):
                    value = number
            except (KeyError, TypeError, ValueError, OverflowError):
                pass
        rows.append({"label": str(item.get("name") or item.get("id") or "?")[:100],
                     "kind": kind, "value": value})
        if len(rows) == 64:
            break
    return rows


def install_page(port, rows, dll):
    plugins = request(port, "/api/plugins")["plugins"]
    if not any(p["id"] == PLUGIN and p["status"] == "on" and
               int(p["plugin"]["version"].split(".")[0]) >= 2 for p in plugins):
        return False
    config, version = request(port, "/api/settings", with_version=True)
    if not version or not config.get("plugins", {}).get(PLUGIN, {}).get("enabled"):
        return False
    before = json.dumps(config, sort_keys=True)
    provision(config, rows, dll, port)
    if json.dumps(config, sort_keys=True) != before:
        request(port, "/api/settings", config, method="PUT", version=version)
    return True


def run(port, use_deck=False, dll=None):
    configured = None
    scanner = RemoteMixer(dll) if os.name == "nt" and not use_deck else None
    print(f"PhoneBox 127.0.0.1:{port} | Ctrl+C pro ukončení", flush=True)
    if scanner:
        print("Hledám vstupy a výstupy v běžícím Voicemeeteru…", flush=True)
    last_report = last_inventory = None
    try:
        while True:
            edition, rows = "", []
            try:
                if scanner:
                    edition, rows = scanner.scan()
                else:
                    rows = mixer_rows(request(port, "/api/controls/state"))
                status = "ready" if rows else "empty"
                details = "Mix je připojený." if rows else "Čekám na kanály."
            except ScanError as exc:
                status, details = exc.status, str(exc)
            except NETWORK_ERRORS as exc:
                status, details = "agentError", str(exc)

            if edition:
                inventory = [(r["group"], r["slot"], r["label"], r["device"]) for r in rows]
                if (edition, inventory) != last_inventory:
                    print(f"Voicemeeter {edition}", flush=True)
                    for group, title in (("input", "Vstupy"), ("output", "Výstupy")):
                        names = [slot if name == slot else f"{slot} ({name})"
                                 for direction, slot, name, device in inventory if direction == group]
                        print(f"{title} ({len(names)}): " + ", ".join(names), flush=True)
                    last_inventory = edition, inventory
            else:
                last_inventory = None
            try:
                request(port, f"/api/push/{KEY}?ttl=30",
                        {"edition": edition, "status": status, "rows": rows})
                layout = (edition, tuple((r.get("slot"), r.get("label")) for r in rows))
                if layout != configured:
                    path = scanner.lib._name if scanner and edition else None
                    if install_page(port, rows, path):
                        configured = layout
                        print("Stránka Voicemeeter je připravena v PhoneBox → Stránky.", flush=True)
                    else:
                        details = "Zapni plugin Voicemeeter v PhoneBox → Systém → Pluginy."
            except NETWORK_ERRORS as exc:
                details = f"PhoneBox na portu {port}: {exc}"
            if details != last_report:
                print(details, flush=True)
                last_report = details
            time.sleep(POLL_SECONDS)
    finally:
        if scanner:
            scanner.close()


if __name__ == "__main__":
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--port", type=int, default=8765, help="Local PhoneBox port (default 8765)")
    parser.add_argument("--restart-engine", action="store_true", help="Restart the running Voicemeeter audio engine once")
    parser.add_argument("--bank", nargs=3, metavar=("CONTROL", "TARGET", "VALUE"))
    mode = parser.add_mutually_exclusive_group()
    mode.add_argument("--control-deck", action="store_true", help="Use manually configured PhoneBox bindings")
    mode.add_argument("--dll", help="Optional installed Voicemeeter Remote DLL path on Windows")
    args = parser.parse_args()
    if args.dll and os.name != "nt":
        parser.error("--dll requires Windows")
    if not 1 <= args.port <= 65535:
        parser.error("--port must be between 1 and 65535")
    try:
        if args.bank:
            from urllib.parse import quote
            op, target, raw = args.bank
            value = int(raw)
            if op == "icon" and target.startswith("vm-icon.") and 0 <= value <= 11:
                request(args.port, "/api/push/" + quote(target, safe=""), value)
            elif (op == "gain" and -60 <= value <= 12) or (op == "mute" and value in (0, 1)):
                reply = request(args.port, "/api/controls/command/action?id=" + quote(target, safe="")
                                + "&value=" + str(value), method="POST")
                if not reply.get("ok"):
                    sys.exit(reply.get("error") or "Ovládání není dostupné.")
            else:
                parser.error("Neplatná hodnota ovladače")
        elif args.restart_engine:
            if os.name != "nt":
                parser.error("--restart-engine requires Windows")
            mixer = RemoteMixer(args.dll)
            try:
                mixer.restart_engine()
            finally:
                mixer.close()
        else:
            run(args.port, args.control_deck, args.dll)
    except ScanError as exc:
        sys.exit(str(exc))
    except KeyboardInterrupt:
        pass

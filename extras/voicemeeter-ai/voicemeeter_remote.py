"""Read the running mixer's input strips and output buses using the installed VB-Audio Remote API."""

import ctypes
import math
import os
from pathlib import Path


# GetVoicemeeterType reports the same layout for 32- and 64-bit editions.
# Values are (name, physical inputs, virtual inputs, hardware buses, virtual buses).
LAYOUTS = {1: ("Standard", 2, 1, 1, 1), 2: ("Banana", 3, 2, 3, 2), 3: ("Potato", 5, 3, 5, 3)}
UNINSTALL_KEY = r"SOFTWARE\Microsoft\Windows\CurrentVersion\Uninstall\VB:Voicemeeter {17359A74-1236-5467}"


class ScanError(Exception):
    def __init__(self, status, message):
        super().__init__(message)
        self.status = status


def install_folders():
    import winreg

    for view in (winreg.KEY_WOW64_32KEY, winreg.KEY_WOW64_64KEY):
        try:
            with winreg.OpenKey(winreg.HKEY_LOCAL_MACHINE, UNINSTALL_KEY, 0, winreg.KEY_READ | view) as key:
                command, _ = winreg.QueryValueEx(key, "UninstallString")
            # The installer registers its executable path, optionally quoted and followed by flags.
            path = os.path.expandvars(command).strip().lstrip('"')
            end = path.lower().rfind(".exe")
            if end >= 0:
                yield Path(path[:end + 4]).parent
        except OSError:
            pass
    for variable in ("ProgramFiles(x86)", "ProgramW6432", "ProgramFiles"):
        if os.environ.get(variable):
            yield Path(os.environ[variable]) / "VB" / "Voicemeeter"


def load_remote(path):
    dll_name = "VoicemeeterRemote64.dll" if ctypes.sizeof(ctypes.c_void_p) == 8 else "VoicemeeterRemote.dll"
    candidates = [Path(path).resolve()] if path else (folder / dll_name for folder in install_folders())
    installed = next((candidate for candidate in candidates if candidate.is_file()), None)
    if installed is None:
        raise ScanError("vmMissing", f"Chybí {dll_name}. Ověř instalaci Voicemeeteru nebo použij --dll CESTA.")
    try:
        lib = ctypes.WinDLL(str(installed))
        signatures = {
            "VBVMR_Login": [], "VBVMR_Logout": [], "VBVMR_IsParametersDirty": [],
            "VBVMR_SetParameterFloat": [ctypes.c_char_p, ctypes.c_float],
            "VBVMR_GetVoicemeeterType": [ctypes.POINTER(ctypes.c_long)],
            "VBVMR_GetParameterFloat": [ctypes.c_char_p, ctypes.POINTER(ctypes.c_float)],
            "VBVMR_GetParameterStringW": [ctypes.c_char_p, ctypes.POINTER(ctypes.c_wchar)],
        }
        for name, args in signatures.items():
            fn = getattr(lib, name)
            fn.argtypes = args
            fn.restype = ctypes.c_long
        return lib
    except (OSError, AttributeError) as exc:
        raise ScanError("vmLibrary", f"Nelze načíst {installed}: {exc}") from exc


def check_connection(code):
    if code == -2:
        raise ScanError("vmStopped", "Spusť Voicemeeter. Připojení se zopakuje automaticky.")
    if code == -1:
        raise ScanError("vmReadError", "Spojení s Voicemeeterem bylo přerušeno. Zkouším to znovu.")


class RemoteMixer:
    def __init__(self, path=None):
        self.path = path
        self.lib = None
        self.logged_in = False

    def close(self):
        if self.logged_in:
            self.lib.VBVMR_Logout()
            self.logged_in = False

    def number(self, key):
        value = ctypes.c_float()
        rc = self.lib.VBVMR_GetParameterFloat(key.encode("ascii"), ctypes.byref(value))
        check_connection(rc)
        if rc == 0 and math.isfinite(value.value):
            return round(value.value, 2)
        return None

    def string(self, key):
        value = ctypes.create_unicode_buffer(512)  # capacity required by GetParameterStringW
        rc = self.lib.VBVMR_GetParameterStringW(key.encode("ascii"), value)
        check_connection(rc)
        return value.value.strip()[:120] if rc == 0 else ""

    def channel(self, group, index, slot, hardware):
        prefix = f"{'Strip' if group == 'input' else 'Bus'}[{index}]"
        label = self.string(prefix + ".Label")
        device = self.string(prefix + ".Device.name") if hardware else ""
        name = label or device
        return {"group": group, "slot": slot, "label": name or slot,
                "device": device if device != name else "", "kind": "gain",
                "value": self.number(prefix + ".Gain"), "mute": self.number(prefix + ".Mute")}

    def restart_engine(self):
        self.scan()
        rc = self.lib.VBVMR_SetParameterFloat(b"Command.Restart", 1.0)
        if rc != 0:
            raise ScanError("vmReadError", f"Restart Audio Engine selhal ({rc}).")

    def scan(self):
        try:
            if self.lib is None:
                self.lib = load_remote(self.path)
            if not self.logged_in:
                rc = self.lib.VBVMR_Login()
                self.logged_in = rc in (0, 1)
                if rc == 1:
                    raise ScanError("vmStopped", "Spusť Voicemeeter. Až poběží, načtu kanály automaticky.")
                if not self.logged_in:
                    raise ScanError("vmReadError", f"Přihlášení do Voicemeeteru selhalo ({rc}).")
            check_connection(self.lib.VBVMR_IsParametersDirty())
            kind = ctypes.c_long()
            rc = self.lib.VBVMR_GetVoicemeeterType(ctypes.byref(kind))
            check_connection(rc)
            if rc != 0 or kind.value not in LAYOUTS:
                raise ScanError("vmUnknown", f"Nerozpoznaná edice Voicemeeteru ({kind.value}, kód {rc}).")
            edition, inputs, virtual_inputs, outputs, virtual_buses = LAYOUTS[kind.value]
            rows = []
            for i in range(inputs + virtual_inputs):
                slot = f"IN {i + 1}" if i < inputs else ("VAIO", "AUX", "VAIO3")[i - inputs]
                rows.append(self.channel("input", i, slot, i < inputs))
            for i in range(outputs + virtual_buses):
                bus = "A" if i < outputs else "B"
                if kind.value != 1:
                    bus += str(1 + (i if i < outputs else i - outputs))
                rows.append(self.channel("output", i, bus, i < outputs))
            return edition, rows
        except ScanError:
            self.close()
            raise

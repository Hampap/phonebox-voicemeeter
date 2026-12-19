"""Regression tests for reading SDK channel indices, missing names and reconnection."""

import ctypes
import unittest
from unittest.mock import Mock, patch

from panel_page import provision
from voicemeeter_remote import RemoteMixer, ScanError


class MixerTests(unittest.TestCase):
    def setUp(self):
        self.kind = 2
        self.labels = {b"Strip[0].Label": "Hlas", b"Strip[0].Device.name": "USB mikrofon",
                       b"Bus[0].Device.name": "Sluchátka"}
        self.api = Mock(spec=["VBVMR_Login", "VBVMR_Logout", "VBVMR_IsParametersDirty",
                              "VBVMR_GetVoicemeeterType", "VBVMR_GetParameterStringW",
                              "VBVMR_GetParameterFloat", "VBVMR_SetParameterFloat"])
        self.api.VBVMR_Login.return_value = 0
        self.api.VBVMR_IsParametersDirty.return_value = 0
        self.api.VBVMR_GetVoicemeeterType.side_effect = self.get_type
        self.api.VBVMR_GetParameterStringW.side_effect = self.get_label
        self.api.VBVMR_GetParameterFloat.side_effect = self.get_number
        self.mixer = RemoteMixer()
        loader = patch("voicemeeter_remote.load_remote", return_value=self.api)
        loader.start()
        self.addCleanup(loader.stop)
        self.addCleanup(self.mixer.close)

    def get_type(self, output):
        ctypes.cast(output, ctypes.POINTER(ctypes.c_long))[0] = self.kind
        return 0

    def get_label(self, name, output):
        if name not in self.labels:
            return -3
        output.value = self.labels[name]
        return 0

    def get_number(self, name, output):
        value = -8.5 if name.endswith(b".Gain") else 1
        ctypes.cast(output, ctypes.POINTER(ctypes.c_float))[0] = value
        return 0

    def test_strip_and_bus_indices_in_every_edition(self):
        for kind, count, buses in ((1, 3, ["A", "B"]), (2, 5, ["A1", "A2", "A3", "B1", "B2"]),
                                    (3, 8, ["A1", "A2", "A3", "A4", "A5", "B1", "B2", "B3"])):
            with self.subTest(kind=kind):
                self.kind = kind
                _, rows = self.mixer.scan()
                self.assertEqual(len([r for r in rows if r["group"] == "input"]), count)
                self.assertEqual([r["slot"] for r in rows if r["group"] == "output"], buses)
                self.assertEqual(rows[0]["label"], "Hlas")
                self.assertEqual(rows[0]["device"], "USB mikrofon")
                self.assertEqual(rows[0]["value"], -8.5)
                self.assertEqual(rows[0]["mute"], 1)
                self.assertEqual(rows[count]["label"], "Sluchátka")
                self.assertEqual(rows[-1]["label"], buses[-1])
        self.api.VBVMR_Login.assert_called_once()

    def test_scan_updates_names_and_recovers_after_restart(self):
        self.api.VBVMR_Login.side_effect = [1, 0, 0]
        with self.assertRaises(ScanError) as error:
            self.mixer.scan()
        self.assertEqual(error.exception.status, "vmStopped")
        self.api.VBVMR_Logout.assert_called_once()
        self.assertEqual(self.mixer.scan()[1][0]["label"], "Hlas")
        self.labels[b"Strip[0].Label"] = "Host"
        self.assertEqual(self.mixer.scan()[1][0]["label"], "Host")
        self.api.VBVMR_IsParametersDirty.return_value = -2
        with self.assertRaises(ScanError):
            self.mixer.scan()
        self.api.VBVMR_IsParametersDirty.return_value = 1
        self.kind = 3
        self.assertEqual(self.mixer.scan()[0], "Potato")

    def test_restart_is_explicit(self):
        self.mixer.scan()
        self.api.VBVMR_SetParameterFloat.assert_not_called()
        self.api.VBVMR_SetParameterFloat.return_value = 0
        self.mixer.restart_engine()
        self.api.VBVMR_SetParameterFloat.assert_called_once_with(b"Command.Restart", 1.0)

    def test_page_keeps_existing_controls_and_reuses_its_own_layout(self):
        import copy
        cfg = {"pages": [{"id": "voicemeeter", "widgets": []}], "shortcuts": [],
               "controls": {"actions": [{"id": "my-mute", "kind": "mixer-mute", "target": "Bus[0].Mute",
                                         "enabled": False}]}}
        _, rows = self.mixer.scan()
        page = provision(cfg, rows, "/vb/VoicemeeterRemote64.dll")
        self.assertEqual(page, "voicemeeter-2")
        self.assertEqual(len(cfg["controls"]["actions"]), 20)
        self.assertFalse(cfg["controls"]["actions"][0]["enabled"])
        before = copy.deepcopy(cfg)
        provision(cfg, rows, "/vb/VoicemeeterRemote64.dll")
        self.assertEqual(before, cfg)
        self.assertIn("--restart-engine", next(s["args"] for s in cfg["shortcuts"] if s["id"] == "vm-restart-audio"))

    def test_unknown_edition_reports_error_and_logs_out(self):
        self.kind = 99
        with self.assertRaises(ScanError) as error:
            self.mixer.scan()
        self.assertEqual(error.exception.status, "vmUnknown")
        self.api.VBVMR_Logout.assert_called_once()


if __name__ == "__main__":
    unittest.main()

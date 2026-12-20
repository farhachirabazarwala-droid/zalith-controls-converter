import json, os, sys, unittest
sys.path.insert(0, os.path.join(os.path.dirname(__file__), ".."))
from convert import convert

SAMPLE = os.path.join(os.path.dirname(__file__), "..",
                      "examples", "sample-pojav-layout.json")

class TestConvert(unittest.TestCase):
    def setUp(self):
        with open(SAMPLE, encoding="utf-8") as f:
            self.layout, self.warnings = convert(json.load(f), name="Sample")
        self.buttons = {b["text"]["default"]: b
                        for b in self.layout["layers"][0]["normalButtons"]}

    def test_all_buttons_converted(self):
        self.assertEqual(len(self.buttons), 5)
        self.assertEqual(self.warnings, [])

    def test_no_penetrable_buttons(self):
        # Penetrable+swipple buttons are filtered out by Zalith (dead SEC).
        for b in self.buttons.values():
            self.assertFalse(b["isPenetrable"])

    def test_multi_key_button(self):
        keys = [e["key"] for e in self.buttons["Crystal"]["clickEvents"]]
        self.assertEqual(keys, ["GLFW_KEY_6", "GLFW_MOUSE_BUTTON_RIGHT"])

    def test_toggle_preserved(self):
        self.assertTrue(self.buttons["Sneak"]["isToggleable"])

    def test_joystick_plain_wasd_no_lock(self):
        joy = self.layout["layers"][0]["joystickButtons"][0]
        self.assertFalse(joy["canLock"])
        self.assertEqual(joy["lockEvents"], [])
        north = [e["key"] for e in joy["directionEvents"]["north"]]
        self.assertEqual(north, ["GLFW_KEY_W"])

    def test_positions_in_range(self):
        for b in self.buttons.values():
            self.assertTrue(0 <= b["position"]["x"] <= 10000)
            self.assertTrue(0 <= b["position"]["y"] <= 10000)

if __name__ == "__main__":
    unittest.main()

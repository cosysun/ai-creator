import json
import tempfile
import unittest
from pathlib import Path
import sys

sys.path.insert(0, str(Path(__file__).resolve().parents[1]/"scripts"))
import motion_review as mr


class MotionPlanTests(unittest.TestCase):
    def test_contiguous_coverage_and_frame_clock(self):
        with tempfile.TemporaryDirectory() as tmp:
            p = Path(tmp)
            cues = [{"at": 3, "end": 30}, {"at": 35, "end": 60}, {"at": 64, "end": 95}]
            first = dict.fromkeys(mr.FIELDS, "具体变化")
            first.update(起始句=1, 截至句=2)
            second = dict(first, 起始句=3, 截至句=3)
            path = p / mr.NAME
            path.write_text(json.dumps([first, second]))
            plan = mr.load(p, cues, 100)
            self.assertEqual([(r["start_frame"], r["end_frame"]) for r in plan], [(0,64),(64,100)])
            self.assertEqual(len(mr.checks(plan)), 2)
            for value in ([first], [first, dict(second, 起始句=2)], [dict(first, 看点=""), second]):
                path.write_text(json.dumps(value))
                with self.assertRaises(ValueError):
                    mr.load(p, cues, 100)

    def test_tiny_cursor_does_not_hide_stillness(self):
        w, h = 48, 64
        tiny = []
        for i in range(16):
            frame = bytearray(w*h)
            frame[i] = 255
            tiny.append(frame)
        self.assertEqual(mr.intervals(b"".join(tiny)), [(0,3.75)])
        motion = b"".join(bytes([0 if i%2 else 255])*(w*h) for i in range(16))
        self.assertEqual(mr.intervals(motion), [])
        self.assertEqual(mr.intervals(bytes(w*h*5)), [])
        with self.assertRaises(ValueError):
            mr.intervals(b"x")

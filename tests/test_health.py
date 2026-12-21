import tempfile
import unittest
from pathlib import Path
from health import parse_meminfo, snapshot, evaluate

class HealthTests(unittest.TestCase):
    def test_kilobytes(self):
        self.assertEqual(parse_meminfo("MemTotal: 100 kB\nMemAvailable: 40 kB"), {"MemTotal":102400,"MemAvailable":40960})
    def test_empty(self):
        self.assertEqual(parse_meminfo(""), {})
    def test_snapshot(self):
        with tempfile.TemporaryDirectory() as temp:
            p = Path(temp)
            (p/"meminfo").write_text("MemTotal: 100 kB\nMemAvailable: 40 kB")
            (p/"uptime").write_text("123.45 1")
            d = snapshot(temp, p)
            self.assertEqual(d["memory_used_percent"], 60)
            self.assertEqual(d["uptime_seconds"], 123.5)
    def test_missing(self):
        with tempfile.TemporaryDirectory() as temp:
            with self.assertRaises(FileNotFoundError):
                snapshot(temp, Path(temp))
    def test_malformed(self):
        with tempfile.TemporaryDirectory() as temp:
            p=Path(temp); (p/"meminfo").write_text("MemTotal: 100 kB")
            with self.assertRaises(ValueError): snapshot(temp,p)
    def test_warning(self):
        d={"memory_used_percent": 90, "disk_used_percent": 85, "load_average":[4,0,0],"cpu_count":2}
        self.assertEqual(len(evaluate(d)),3)
        self.assertEqual(evaluate(d,99,99,3),[])

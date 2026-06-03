import unittest

from gpu_watch.collector import parse_gpu_csv, parse_process_csv


class CollectorTests(unittest.TestCase):
    def test_parse_gpu_csv(self):
        output = """0, GPU-abc, NVIDIA GeForce RTX 3090, 0, 1, 24576, 43
1, GPU-def, NVIDIA GeForce RTX 3090, 97, 11048, 24576, 71
"""
        rows = parse_gpu_csv(output)
        self.assertEqual(rows[0]["index"], 0)
        self.assertEqual(rows[0]["memory_used_mb"], 1)
        self.assertEqual(rows[1]["utilization_gpu_percent"], 97)

    def test_parse_process_csv(self):
        output = "GPU-abc, 1234, python, 4096\n"
        rows = parse_process_csv(output)
        self.assertEqual(rows[0]["gpu_uuid"], "GPU-abc")
        self.assertEqual(rows[0]["pid"], 1234)
        self.assertEqual(rows[0]["used_memory_mb"], 4096)


if __name__ == "__main__":
    unittest.main()

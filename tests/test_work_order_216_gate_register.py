import unittest
from pathlib import Path


class WorkOrder216PhysicalGateRegisterTests(unittest.TestCase):
    def test_all_37_physical_gate_rows_have_complete_columns(self):
        root = Path(__file__).resolve().parents[1]
        path = root / "docs" / "WORK_ORDER_216_PHYSICAL_GATE_REGISTER.md"
        lines = path.read_text(encoding="utf-8").splitlines()
        header = next(line for line in lines if line.startswith("| Gate ID |"))
        headers = [cell.strip() for cell in header.strip("|").split("|")]
        self.assertEqual(len(headers), 9)
        self.assertIn("Interlocks", headers)
        rows = [line for line in lines if line.startswith("| GATE-")]
        self.assertEqual(len(rows), 37)
        expected = [f"GATE-{number:04d}" for number in range(1, 38)]
        observed = []
        for line in rows:
            cells = [cell.strip() for cell in line.strip("|").split("|")]
            self.assertEqual(len(cells), len(headers), line)
            observed.append(cells[0])
            self.assertEqual(cells[-2], "UNMAPPED")
            self.assertTrue(cells[-1].startswith("OPEN"))
        self.assertEqual(observed, expected)

    def test_external_gate_is_separate_and_not_supervisor_operated(self):
        root = Path(__file__).resolve().parents[1]
        content = (root / "docs" / "WORK_ORDER_216_PHYSICAL_GATE_REGISTER.md").read_text(
            encoding="utf-8"
        )
        section = content.split("## Separate outside-in external gate", 1)[1]
        self.assertIn("internal Clone supervisor must never operate", section)
        self.assertIn("NOT RUNTIME-VERIFIED", section)


if __name__ == "__main__":
    unittest.main()

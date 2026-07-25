import unittest
from pathlib import Path


ROOT = Path(__file__).resolve().parents[1]
FORBIDDEN_SUFFIXES = {".avi", ".mat", ".npy", ".npz", ".pth", ".pt", ".parquet"}
FORBIDDEN_NAMES = {"accuracy_by_subject.csv", "subject_results.csv"}


class ReleaseBoundaryTest(unittest.TestCase):
    def test_no_data_weights_or_subject_tables(self):
        violations = []
        for path in ROOT.rglob("*"):
            if not path.is_file() or ".git" in path.parts or "__pycache__" in path.parts:
                continue
            if path.suffix.lower() in FORBIDDEN_SUFFIXES or path.name in FORBIDDEN_NAMES:
                violations.append(str(path.relative_to(ROOT)))
        self.assertEqual([], violations, "private artifacts found in release tree")


if __name__ == "__main__":
    unittest.main()

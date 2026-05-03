import unittest
from pathlib import Path

from quantaalpha_scale_eval.artifacts import reliability_rows, summarize_artifacts
from quantaalpha_scale_eval.registry import MODEL_REGISTRY


class ArtifactSummaryTests(unittest.TestCase):
    def test_registry_has_report_models(self):
        self.assertEqual(len(MODEL_REGISTRY), 7)

    def test_sample_artifacts_reproduce_reliability_table(self):
        rows = summarize_artifacts(Path("artifacts/sample"))
        table = {row["model"]: row for row in reliability_rows(rows)}
        self.assertEqual(table["Qwen3.5-122B-A10B"]["factors"], "10/18")
        self.assertEqual(table["Qwen3.5-122B-A10B"]["coverage"], "55.6%")
        self.assertEqual(table["Qwen3.5-122B-A10B"]["outcome"], "0.0444 / 0.0435 / 0.8601")
        self.assertEqual(table["Llama 3.3-70B"]["factors"], "5/12")
        self.assertEqual(table["Llama 3.3-70B"]["coverage"], "41.7%")
        self.assertEqual(table["Llama 3.3-70B"]["outcome"], "0.0379 / 0.0366 / 0.4986")
        self.assertEqual(table["Qwen3.5-35B-A3B"]["outcome"], "JSON/schema")
        self.assertEqual(table["Gemma 4-26B-A4B-IT"]["outcome"], "JSON/schema")


if __name__ == "__main__":
    unittest.main()


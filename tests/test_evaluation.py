"""End-to-end evaluation test verifying extraction accuracy, recall, and batch status metrics."""

from pathlib import Path

from src.evaluation import run_evaluation


def test_end_to_end_evaluation_meets_acceptance_criteria(tmp_path: Path):
    res = run_evaluation(db_path=tmp_path / "eval.sqlite")
    assert res["files_evaluated"] >= 20
    assert res["batches_total"] == 7
    assert res["extraction_accuracy_pct"] >= 85.0
    assert res["detection_recall_pct"] >= 85.0
    assert res["batch_status_accuracy_pct"] >= 85.0
    assert res["speedup_factor"] > 1.0


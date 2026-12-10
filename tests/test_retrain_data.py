import json

import pandas as pd

from src.monitoring.retrain_data import TARGET, build_datasets, feedback_rows, main
from src.monitoring.simulate import FEATURES


def make_features(base):
    return {name: base + 0.1 * index for index, name in enumerate(FEATURES)}


def make_frame(bases):
    return pd.DataFrame([{**make_features(base), TARGET: 1.0} for base in bases])


def make_logs(entries):
    predictions = [
        {"prediction_id": pid, "model_version": "1", "prediction": 1.0, "features": make_features(base)}
        for pid, base, _ in entries
    ]
    feedback = [{"prediction_id": pid, "actual_value": actual} for pid, _, actual in entries]
    return predictions, feedback


ENTRIES = [("val", 10, 2.0), ("tst", 20, 2.0), ("new", 30, 2.0), ("trn", 1, 2.0)]


def test_build_datasets_applies_all_guards():
    train, validation, test = make_frame(range(0, 5)), make_frame(range(10, 15)), make_frame(range(20, 25))
    predictions, feedback = make_logs(ENTRIES)
    new_train, new_validation, summary = build_datasets(
        feedback_rows(predictions, feedback), train, validation, test
    )
    assert summary["used_rows"] == 2
    assert summary["excluded_test_overlap"] == 1
    assert summary["excluded_train_overlap"] == 1
    assert summary["removed_from_validation"] == 1
    assert len(new_train) == 7
    assert len(new_validation) == 4
    assert list(new_train[TARGET].tail(2)) == [2.0, 2.0]
    assert summary["test_rows_untouched"] == 5


def test_feedback_rows_keeps_last_value_for_same_features():
    predictions, feedback = make_logs([("a", 10, 2.0), ("b", 10, 3.0)])
    frame = feedback_rows(predictions, feedback)
    assert len(frame) == 1
    assert frame[TARGET].iloc[0] == 3.0


def write_inputs(tmp_path):
    for name, bases in (("train", range(0, 5)), ("validation", range(10, 15)), ("test", range(20, 25))):
        make_frame(bases).to_csv(tmp_path / f"{name}.csv", index=False)
    predictions, feedback = make_logs(ENTRIES)
    (tmp_path / "predictions.jsonl").write_text("".join(json.dumps(r) + "\n" for r in predictions), encoding="utf-8")
    (tmp_path / "feedback.jsonl").write_text("".join(json.dumps(r) + "\n" for r in feedback), encoding="utf-8")


def args_for(tmp_path, *extra):
    return [
        "--predictions", str(tmp_path / "predictions.jsonl"),
        "--feedback", str(tmp_path / "feedback.jsonl"),
        "--train", str(tmp_path / "train.csv"),
        "--validation", str(tmp_path / "validation.csv"),
        "--test", str(tmp_path / "test.csv"),
        "--output-dir", str(tmp_path / "out"),
        "--summary", str(tmp_path / "summary.json"),
        *extra,
    ]


def test_main_writes_datasets_and_summary(tmp_path):
    write_inputs(tmp_path)
    assert main(args_for(tmp_path, "--min-rows", "1", "--min-validation", "1")) == 0
    assert len(pd.read_csv(tmp_path / "out" / "train.csv")) == 7
    assert len(pd.read_csv(tmp_path / "out" / "validation.csv")) == 4
    summary = json.loads((tmp_path / "summary.json").read_text(encoding="utf-8"))
    assert summary["used_rows"] == 2
    assert summary["train_sha256"]


def test_main_refuses_too_few_rows_and_respects_last(tmp_path):
    write_inputs(tmp_path)
    assert main(args_for(tmp_path, "--min-validation", "1")) == 2
    assert not (tmp_path / "out").exists()
    assert main(args_for(tmp_path, "--min-rows", "1", "--min-validation", "1", "--last", "1")) == 2

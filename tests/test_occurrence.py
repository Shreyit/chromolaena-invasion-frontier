import pandas as pd
import pytest

from chromolaena_sdm.occurrence import audit_occurrences


def audit(frame):
    return audit_occurrences(frame, "Chromolaena odorata", "species", "x", "y")


def test_bad_coordinates_and_duplicates_preserve_provenance():
    frame = pd.DataFrame({
        "species": [" Chromolaena odorata "] * 9 + ["Other species"],
        "x": [75, "75", None, "bad", 181, 0, float("inf"), " ", 76, 75],
        "y": [20, 20, 20, 20, 20, 0, 20, 20, 21, 20],
        "original_id": range(10),
    }, index=range(100, 110))
    audited, candidates, summary = audit(frame)
    assert summary["focal_records"] == 9
    assert summary["candidate_records"] == 2
    assert summary["excluded_records"] == 7
    assert summary["flag_counts"]["duplicate_coordinates"] == 1
    assert summary["flag_counts"]["missing_coordinates"] == 2
    assert summary["flag_counts"]["non_numeric_coordinates"] == 1
    assert summary["flag_counts"]["non_finite_coordinates"] == 1
    assert candidates["original_id"].tolist() == [0, 8]
    assert candidates["source_row"].tolist() == [2, 10]
    assert len(audited) == 9
    assert not summary["modelling_ready"]
    assert "source_row" not in frame  # Raw input has not been mutated.


def test_empty_focal_selection_is_reported():
    frame = pd.DataFrame({"species": ["Other"], "x": [75], "y": [20]})
    audited, candidates, summary = audit(frame)
    assert audited.empty and candidates.empty
    assert summary["focal_records"] == 0


def test_missing_schema_and_reserved_columns_fail():
    with pytest.raises(ValueError, match="Missing occurrence columns"):
        audit(pd.DataFrame({"species": []}))
    with pytest.raises(ValueError, match="reserved"):
        audit(pd.DataFrame({"species": [], "x": [], "y": [], "source_row": []}))


def test_csv_and_workbook_inputs_agree(tmp_path):
    from chromolaena_sdm.occurrence import read_occurrences

    frame = pd.DataFrame({"species": ["Chromolaena odorata"], "x": [75], "y": [20]})
    csv_path, xlsx_path = tmp_path / "points.csv", tmp_path / "points.xlsx"
    frame.to_csv(csv_path, index=False)
    frame.to_excel(xlsx_path, sheet_name="Sheet1", index=False)
    pd.testing.assert_frame_equal(read_occurrences(csv_path), read_occurrences(xlsx_path))

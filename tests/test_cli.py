import json
import sys

import pandas as pd
import pytest
import yaml

from chromolaena_sdm.cli import main, sha256


def test_audit_export_is_traceable_and_never_overwrites_input(tmp_path, monkeypatch):
    source = tmp_path / "observations.csv"
    pd.DataFrame({"species": ["Chromolaena odorata"] * 2, "x": [75, 75], "y": [20, 20]}).to_csv(source, index=False)
    before = source.read_bytes()
    config = tmp_path / "study.yaml"
    config.write_text(yaml.safe_dump({
        "species": "Chromolaena odorata",
        "occurrences": {
            "source": str(source), "species_column": "species",
            "longitude_column": "x", "latitude_column": "y", "source_crs": None,
        },
    }))
    output = tmp_path / "audit-001"
    monkeypatch.setattr(sys, "argv", ["chromolaena-sdm", "audit-occurrences", "--config", str(config), "--output-dir", str(output)])
    main()
    report = json.loads((output / "audit.json").read_text())
    assert report["source_sha256"] == sha256(source)
    assert report["config_sha256"] == sha256(config)
    assert report["candidate_records"] == 1
    assert report["focal_records"] == 2
    assert report["source_crs"] is None
    assert source.read_bytes() == before
    assert (output / "study_area.yaml").read_bytes() == config.read_bytes()
    first_report = (output / "audit.json").read_bytes()
    with pytest.raises(SystemExit, match="2"):
        main()
    assert (output / "audit.json").read_bytes() == first_report

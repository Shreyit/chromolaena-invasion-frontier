"""Small command-line entry point; run paths are resolved from the repository root."""

import argparse
import hashlib
import json
from datetime import datetime, timezone
from importlib.metadata import version
from pathlib import Path
import platform

import yaml

from chromolaena_sdm.occurrence import audit_occurrences, read_occurrences


def sha256(path: Path) -> str:
    digest = hashlib.sha256()
    with path.open("rb") as stream:
        for block in iter(lambda: stream.read(1024 * 1024), b""):
            digest.update(block)
    return digest.hexdigest()


def main() -> None:
    parser = argparse.ArgumentParser(description="Chromolaena SDM preparation tools")
    commands = parser.add_subparsers(dest="command", required=True)
    audit = commands.add_parser("audit-occurrences", help="Audit focal-species coordinates")
    audit.add_argument("--config", type=Path, default=Path("config/study_area.yaml"))
    audit.add_argument("--output-dir", type=Path, required=True, help="A new directory; existing runs are never overwritten")
    rasters = commands.add_parser("validate-rasters", help="Check prepared single-band predictors (requires [geo])")
    rasters.add_argument("paths", type=Path, nargs="+")
    args = parser.parse_args()
    if args.command == "validate-rasters":
        from chromolaena_sdm.raster_validation import validate_rasters

        validate_rasters(args.paths)
        print(f"Validated {len(args.paths)} aligned 30 arc-second predictors, including shared valid-cell masks.")
        return
    settings = yaml.safe_load(args.config.read_text())
    source_settings = settings["occurrences"]
    source = Path(source_settings["source"])
    # Check before reading or writing; output must be a fresh run directory.
    if args.output_dir.exists():
        parser.error(f"Output directory already exists: {args.output_dir}; choose a new run directory")
    source_hash = sha256(source)
    config_hash = sha256(args.config)
    audited, candidates, summary = audit_occurrences(
        read_occurrences(source, source_settings.get("sheet", "Sheet1")),
        settings["species"], source_settings["species_column"],
        source_settings["longitude_column"], source_settings["latitude_column"],
    )
    summary.update({
        "created_at_utc": datetime.now(timezone.utc).isoformat(),
        "python_version": platform.python_version(),
        "source": str(source), "source_sha256": source_hash,
        "config_sha256": config_hash,
        "source_crs": source_settings.get("source_crs"),
        "versions": {name: version(name) for name in ["chromolaena-sdm", "numpy", "pandas", "openpyxl", "PyYAML"]},
    })
    args.output_dir.mkdir(parents=True, exist_ok=False)
    audited.to_csv(args.output_dir / "occurrence_audit.csv", index=False)
    candidates.to_csv(args.output_dir / "candidate_occurrences.csv", index=False)
    (args.output_dir / "audit.json").write_text(json.dumps(summary, indent=2) + "\n")
    (args.output_dir / "study_area.yaml").write_bytes(args.config.read_bytes())
    print(json.dumps(summary, indent=2))

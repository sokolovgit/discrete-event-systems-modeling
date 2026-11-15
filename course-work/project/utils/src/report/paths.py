from pathlib import Path

PROJECT = Path(__file__).resolve().parents[3]
RESULTS = PROJECT / "analysis" / "results"
REPORT = PROJECT.parent / "docs" / "report"
GENERATED = REPORT / "generated"
MEDIA = REPORT / "media"

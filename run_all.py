"""One command: download data, build the model, analyse, and regenerate every output."""
import json
import sys
from pathlib import Path

sys.path.insert(0, str(Path(__file__).parent / "src"))
import build_dashboard, excel_report, pipeline, powerbi_export  # noqa: E402

t = pipeline.run()
build_dashboard.build(t)
excel_report.build(t)
powerbi_export.build(t)
summary = {k: t[k] for k in ("repeat", "yoy", "late_test")}
(pipeline.ROOT / "reports" / "metrics.json").write_text(json.dumps(summary, indent=2))
print(json.dumps(summary, indent=2))

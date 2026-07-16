# RAPTOR CLI JSON Schemas

The **contract** between RAPTOR (CLI) and RAPTOR Studio (GUI). The GUI depends on
these schemas, not on the CLI's internal implementation — CLI and GUI stay loosely
coupled. Consume the JSON output of a `--json` mode and validate it against the
matching schema here.

| Schema | Command | Status |
|--------|---------|--------|
| `doctor.schema.json` | `raptor.py doctor --json` | ✅ finalised |
| `scan.schema.json` | `raptor.py scan --json` | 🚧 draft (Phase 3) |
| `validate.schema.json` | `raptor.py validate --json` | 🚧 draft (Phase 3) |
| `agentic.schema.json` | `raptor.py agentic --json` | 🚧 draft (Phase 3) |
| `web.schema.json` | `raptor.py web --json` | 🚧 draft (Phase 3) |

Only `doctor.schema.json` is finalised and validated in tests/CI today. The others
are placeholders whose shape is fixed once each mode runs end-to-end on Windows.

Draft-07 JSON Schema. Validate with any standard validator, e.g.:

```python
import json, jsonschema
data = json.loads(open("report.json").read())
schema = json.load(open("docs/json-schema/doctor.schema.json"))
jsonschema.validate(data, schema)
```

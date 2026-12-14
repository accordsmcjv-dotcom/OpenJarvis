# Privacy Guardian

Privacy Guardian is a unified Python API over OpenJarvis' existing host privacy
checks, application data-boundary audit, and secret/PII scanners.

## Use

```python
from pathlib import Path
from openjarvis.core.config import load_config
from openjarvis.security.privacy_guardian import PrivacyGuardian

guardian = PrivacyGuardian()
text_report = guardian.scan_text("Review this text before sharing.")
print(text_report.to_dict())

config = load_config()
review = guardian.review(config=config, root=Path.home() / ".openjarvis")
print(review)
```

- `scan_text(text)` detects secrets and PII, returns sanitized text, and emits
  finding metadata without copying matched values into the report.
- `audit_configuration(config, root)` reuses the data-boundary audit. Absolute
  paths are redacted by default in serialized reports.
- `scan_host(quick=False)` reuses the platform-aware host checks from
  `jarvis scan`.
- `review(...)` combines the requested layers into schema-versioned,
  JSON-serializable output. Host checks can be omitted with
  `include_host=False`.

## Dependency safety

The project excludes upstream `orjson` because its currently published releases have unpatched security advisories. Transitive imports are temporarily redirected through Trail of Bits' `meteorjson[orjson]` compatibility extra, and the lockfile excludes the vulnerable upstream package. This is a temporary mitigation: Trail of Bits states that maintenance is committed through May 31, 2027, so the project must plan a further migration before then. See [meteorjson on PyPI](https://pypi.org/project/meteorjson/) and the [Trail of Bits advisory](https://blog.trailofbits.com/2026/12/10/unpatched-critical-vulnerabilities-in-orjson/).

## Safety and scope

The configuration audit inspects configuration, environment-variable presence,
and known file existence; it does not read private memory, trace, log, or
connector file contents. Text scanning only scans the string explicitly passed
to `scan_text`; it does not silently read files or intercept application traffic.

This is a local diagnostic, not a network monitor, legal privacy assessment,
provider-retention certification, or guarantee that data has not left the device.

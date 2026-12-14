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

## Safety and scope

The configuration audit inspects configuration, environment-variable presence,
and known file existence; it does not read private memory, trace, log, or
connector file contents. Text scanning only scans the string explicitly passed
to `scan_text`; it does not silently read files or intercept application traffic.

This is a local diagnostic, not a network monitor, legal privacy assessment,
provider-retention certification, or guarantee that data has not left the device.

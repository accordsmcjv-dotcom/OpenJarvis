# Smart Backup & Recovery

OpenJarvis provides an explicit, local-first backup manager for a user-selected
directory. It creates portable ZIP archives containing a SHA-256 manifest,
then verifies every file before a restore can begin.

## Python API

```python
from openjarvis.backup import BackupManager

manager = BackupManager()
created = manager.create("~/.openjarvis", "~/backups/openjarvis.zip")
verified = manager.verify(created.archive)

# Preview only: validates the archive and reports the planned restore.
preview = manager.restore(created.archive, "~/restore/openjarvis")

# Restore is opt-in and only writes to a destination that does not exist.
restored = manager.restore(
    created.archive, "~/restore/openjarvis", confirm=True
)
```

## Safety guarantees

- The source folder is selected explicitly; no background collection occurs.
- Archives are written atomically and verified before publication.
- A manifest records each relative path, byte count, file mode, and SHA-256 digest.
- Symbolic links and non-regular filesystem entries are rejected.
- Verification rejects duplicate, unlisted, missing, corrupt, and path-traversal entries.
- Restore validates the entire archive before writing, defaults to preview-only,
  stages files privately, and publishes the complete directory with one rename.
- Restore never merges into or overwrites an existing destination.

## Limitations

Archives are not encrypted. Store them in a location with appropriate access
controls and do not upload them to third-party services unless you choose to.
This first version backs up files only; it does not snapshot databases while
they are being written, capture OS settings, or guarantee application-level
consistency for live databases. Stop writers or use the application's own
consistent export before backing up live database files.

### Dependency security note

The optional DSPy/GEPA learning integrations historically pull in upstream `orjson`. That package has publicly disclosed critical vulnerabilities with no upstream fix. The project therefore installs the API-compatible `meteorjson` fork and excludes the vulnerable `orjson` distribution from uv resolution. This is a temporary compatibility bridge maintained by Trail of Bits through 2027-05-31; re-evaluate and migrate before that date.

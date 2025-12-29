[v0.9.1] – 2025‑12‑29
### Changed

- Update Zenodo data record IDs to new Versions

[v0.9.1] – 2025‑12‑27
### Changed

- Refactored Conda environment configuration to improve reproducibility and reduce dependency drift.
- Updated pandera dependency to a version compatible with the project’s current validation models.

### Added

- Setuptools package discovery for src/ layout, enabling proper packaging and editable installs via:

- Added [tool.setuptools.packages.find] with where = ["src"]
Ensures caa package is correctly located under src/caa

### Fixed

- Patched write_vos_map to enforce UTF‑8 output on Windows, preventing encoding issues under default Windows locales.

[v0.9.0] – previous release

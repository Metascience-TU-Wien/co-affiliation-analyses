[v1.0.0] – 2026-08-17

### Changed
- Migrated the project repository from GitLab to GitHub.

### Release
- First stable release corresponding to the final published version of the associated paper.

[v0.10.1] – 2026-03-11

### Added
- Added default `zinb` as default model type to config.

[v0.10.0] – 2026-03-11

### Added
- Added additional affiliation name aliases.
- Introduced `zero_inflation_model` and `dispersion_power` parameters to `ZNIBInput`.
- Added publication counting functionality for affiliations.
- Added tests for publication counting and gravity model assignment.
- Extended link test dataset with number of publications.

### Changed
- Renamed `znib` to `zinb` for consistency with standard terminology.
- Refactored model configuration and start parameter estimation.
- Refactored computation of start parameters.
- Refactored affiliation counting logic.
- Updated graph generation to use ungrouped affiliation name aliases.
- Refactored configuration handling.
- Updated Jupyter notebooks.
- Updated Zenodo affiliation record ID to v2.
- Improved barplot legend text.

### Fixed
- Fixed bug in gravity variable assignment.
- Fixed bug in column renaming.


[v0.9.2] – 2025‑12‑29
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

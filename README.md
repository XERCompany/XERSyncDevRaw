# XERSyncDevRaw

Library build **configuration data** for `xer_sync_dev` (the XER dependency
tool, sources in XERCompany/XER under `tools/xer_sync_dev/`).

- `manifest.xersyunc` — the dependency manifest: every third-party library
  (git deps with pinned refs + opensource tarballs) the XER build consumes.
- `deps-config.json` — per-library build configuration:
  - `configure_overrides`: cmake `-D` flags per dep (`{TP}` expands to the
    synced third_party root);
  - `order_hints`: build-order edges the include scan cannot see
    (find_package-only consumption);
  - `custom_build_deps`: deps the generated cmake mini-project cannot build
    (rust/GN/autotools/own driver), with the reason.

`xer_sync_dev --cmake-build-all` loads `deps-config.json` (searched next to
the manifest, via `--deps-config`, or `$XER_SYNC_DEV_CONFIG`); entries extend
the built-in defaults.

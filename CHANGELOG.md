# Changelog

All notable changes to this project are documented in this file.

The format is based on [Keep a Changelog](https://keepachangelog.com/en/1.1.0/),
and this project adheres to [Semantic Versioning](https://semver.org/spec/v2.0.0.html).

## [0.1.0] - 2026-08-15

Initial release.

### Added

- `VoxelGrid<T>`: dense 3D grid with physical `spacing` and `origin` metadata,
  x-fastest storage, `Index`/`IndexMut` on `[usize; 3]`, bounds-checked `get`,
  and a position-carrying `iter`.
- Builder helpers `filled`, `from_vec`, `with_spacing`, and `with_origin`.
- `VoxelGrid::threshold` for segmentation into a `Mask` (`VoxelGrid<bool>`).
- Binary morphology on masks with a 6-connected structuring element: `erode`,
  `dilate`, `open`, and `close`.
- `Mask::to_mesh`: boundary surface extraction into an indexed triangle `Mesh`
  in physical coordinates, with interior faces culled, vertices deduplicated,
  and outward-facing winding.
- `Mesh::to_obj` for Wavefront OBJ export and `Mesh::surface_area` for
  measurement in physical units.

[0.1.0]: https://github.com/faizanali2k05/voxelops/releases/tag/v0.1.0

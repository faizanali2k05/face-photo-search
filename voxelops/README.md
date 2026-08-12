# voxelops

Processing of dense 3D voxel grids for **scientific and medical data** (MRI/CT, microscopy, simulation) — not game rendering. Fills a documented gap in the Rust ecosystem (not-yet-awesome-rust, Geometry section).

v0.1: `VoxelGrid<T>` with physical spacing/origin, thresholding, binary morphology (erode / dilate / open / close, 6-connectivity), and surface mesh extraction with OBJ export.

```rust
use voxelops::VoxelGrid;

let mask = volume.threshold(50.0).close();
let mesh = mask.to_mesh();
std::fs::write("surface.obj", mesh.to_obj())?;
```

License: MIT OR Apache-2.0

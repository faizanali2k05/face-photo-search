//! Segment a synthetic volume and export its surface as a Wavefront OBJ.
//!
//! Run with:
//!
//! ```sh
//! cargo run --example segment_and_export
//! ```
//!
//! The result, `sphere.obj`, opens in Blender, MeshLab, or any OBJ viewer.

use voxelops::VoxelGrid;

fn main() -> std::io::Result<()> {
    // A 48^3 volume standing in for a scan, with 0.5 mm isotropic voxels.
    let dims = [48, 48, 48];
    let mut volume = VoxelGrid::filled(dims, 0.0f32).with_spacing([0.5, 0.5, 0.5]);

    // Paint a soft-edged sphere: intensity falls off with distance from centre.
    let centre = [23.5, 23.5, 23.5];
    let radius = 16.0;
    for z in 0..dims[2] {
        for y in 0..dims[1] {
            for x in 0..dims[0] {
                let d = ((x as f64 - centre[0]).powi(2)
                    + (y as f64 - centre[1]).powi(2)
                    + (z as f64 - centre[2]).powi(2))
                .sqrt();
                volume[[x, y, z]] = (100.0 * (1.0 - d / radius)).max(0.0) as f32;
            }
        }
    }

    // Segment everything above half intensity, then close small holes.
    let mask = volume.threshold(50.0).close();
    println!("segmented {} of {} voxels", mask.count(), mask.len());

    // Opening strips isolated specks; on a solid sphere it only shaves corners.
    let cleaned = mask.open();
    println!("after opening: {} voxels", cleaned.count());

    // Extract the boundary surface in physical (millimetre) coordinates.
    let mesh = cleaned.to_mesh();
    println!(
        "mesh: {} vertices, {} triangles, {:.2} mm^2 surface area",
        mesh.vertices.len(),
        mesh.triangles.len(),
        mesh.surface_area()
    );

    std::fs::write("sphere.obj", mesh.to_obj())?;
    println!("wrote sphere.obj");

    Ok(())
}

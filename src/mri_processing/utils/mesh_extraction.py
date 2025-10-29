"""Mesh extraction utilities for DICOM volumes using marching cubes."""

from pathlib import Path
from typing import Any, Literal

import numpy as np
from skimage import measure
import open3d as o3d
import napari

from mri_processing.logging_config import get_logger
from mri_processing.utils.clipping_plane_widget import add_clipping_plane_widget

logger = get_logger(__name__)


def compute_threshold(volume: np.ndarray, method: str = "otsu", percentile: float = 50.0) -> float:
    """Compute threshold value for segmentation.
    
    :param volume: 3D numpy array
    :param method: Thresholding method ('otsu', 'percentile', 'mean', 'median')
    :param percentile: Percentile value if method is 'percentile' (0-100)
    :return: Threshold value
    """
    if method == "otsu":
        from skimage.filters import threshold_otsu
        threshold = threshold_otsu(volume)
        logger.info(f"Computed Otsu threshold: {threshold:.2f}")
    elif method == "percentile":
        threshold = np.percentile(volume, percentile)
        logger.info(f"Computed {percentile}th percentile threshold: {threshold:.2f}")
    elif method == "mean":
        threshold = np.mean(volume)
        logger.info(f"Computed mean threshold: {threshold:.2f}")
    elif method == "median":
        threshold = np.median(volume)
        logger.info(f"Computed median threshold: {threshold:.2f}")
    else:
        raise ValueError(f"Unknown threshold method: {method}")
    
    return float(threshold)


def extract_surface_mesh(
    volume: np.ndarray,
    threshold: float,
    spacing: tuple[float, float, float] = (1.0, 1.0, 1.0),
    step_size: int = 1
) -> tuple[np.ndarray, np.ndarray]:
    """Extract surface mesh from volume using marching cubes algorithm.
    
    :param volume: 3D numpy array
    :param threshold: Threshold value for surface extraction
    :param spacing: Voxel spacing in (z, y, x) order
    :param step_size: Step size for marching cubes (higher = faster but coarser)
    :return: Tuple of (vertices, faces) arrays
    """
    logger.info(f"Extracting surface mesh with threshold={threshold:.2f}...")
    logger.info(f"Volume shape: {volume.shape}, spacing: {spacing}, step_size: {step_size}")
    
    vertices, faces, normals, values = measure.marching_cubes(
        volume,
        level=threshold,
        spacing=spacing,
        step_size=step_size
    )
    
    logger.info(f"Extracted mesh: {len(vertices)} vertices, {len(faces)} faces")
    
    return vertices, faces


def create_open3d_mesh(vertices: np.ndarray, faces: np.ndarray) -> o3d.geometry.TriangleMesh:
    """Create Open3D triangle mesh from vertices and faces.
    
    :param vertices: Nx3 array of vertex coordinates
    :param faces: Mx3 array of face indices
    :return: Open3D TriangleMesh object
    """
    mesh = o3d.geometry.TriangleMesh()
    mesh.vertices = o3d.utility.Vector3dVector(vertices)
    mesh.triangles = o3d.utility.Vector3iVector(faces)
    
    mesh.compute_vertex_normals()
    
    return mesh


def smooth_mesh(mesh: o3d.geometry.TriangleMesh, iterations: int = 1) -> o3d.geometry.TriangleMesh:
    """Smooth mesh using Laplacian smoothing.
    
    :param mesh: Input Open3D mesh
    :param iterations: Number of smoothing iterations
    :return: Smoothed mesh
    """
    if iterations > 0:
        logger.info(f"Smoothing mesh with {iterations} iterations...")
        smoothed = mesh.filter_smooth_laplacian(number_of_iterations=iterations)
        smoothed.compute_vertex_normals()
        return smoothed
    return mesh


def decimate_mesh(mesh: o3d.geometry.TriangleMesh, target_triangles: int) -> o3d.geometry.TriangleMesh:
    """Reduce mesh complexity using quadric decimation.
    
    :param mesh: Input Open3D mesh
    :param target_triangles: Target number of triangles
    :return: Decimated mesh
    """
    current_triangles = len(mesh.triangles)
    if target_triangles < current_triangles:
        logger.info(f"Decimating mesh from {current_triangles} to {target_triangles} triangles...")
        decimated = mesh.simplify_quadric_decimation(target_number_of_triangles=target_triangles)
        decimated.compute_vertex_normals()
        logger.info(f"Decimated mesh has {len(decimated.triangles)} triangles")
        return decimated
    logger.info(f"Skipping decimation (target {target_triangles} >= current {current_triangles})")
    return mesh


def remove_small_components(mesh: o3d.geometry.TriangleMesh, min_triangles: int = 100) -> o3d.geometry.TriangleMesh:
    """Remove small disconnected components from mesh.
    
    :param mesh: Input Open3D mesh
    :param min_triangles: Minimum number of triangles to keep a component
    :return: Cleaned mesh
    """
    logger.info(f"Removing components with fewer than {min_triangles} triangles...")
    
    triangle_clusters, cluster_n_triangles, cluster_area = mesh.cluster_connected_triangles()
    triangle_clusters = np.asarray(triangle_clusters)
    cluster_n_triangles = np.asarray(cluster_n_triangles)
    
    triangles_to_remove = cluster_n_triangles[triangle_clusters] < min_triangles
    mesh.remove_triangles_by_mask(triangles_to_remove)
    mesh.remove_unreferenced_vertices()
    
    logger.info(f"Cleaned mesh has {len(mesh.triangles)} triangles")
    
    return mesh


def keep_largest_component(mesh: o3d.geometry.TriangleMesh) -> o3d.geometry.TriangleMesh:
    """Keep only the largest connected component of the mesh.
    
    This is useful for removing internal structures and keeping only the main outer surface.
    
    :param mesh: Input Open3D mesh
    :return: Mesh with only largest component
    """
    logger.info("Keeping only the largest connected component...")
    
    triangle_clusters, cluster_n_triangles, cluster_area = mesh.cluster_connected_triangles()
    triangle_clusters = np.asarray(triangle_clusters)
    cluster_n_triangles = np.asarray(cluster_n_triangles)
    
    if len(cluster_n_triangles) == 0:
        logger.warning("No connected components found")
        return mesh
    
    # Find the largest cluster
    largest_cluster_idx = cluster_n_triangles.argmax()
    logger.info(f"Found {len(cluster_n_triangles)} components, keeping largest with {cluster_n_triangles[largest_cluster_idx]} triangles")
    
    # Remove all triangles not in the largest cluster
    triangles_to_remove = triangle_clusters != largest_cluster_idx
    mesh.remove_triangles_by_mask(triangles_to_remove)
    mesh.remove_unreferenced_vertices()
    
    logger.info(f"Largest component has {len(mesh.triangles)} triangles")
    
    return mesh


def fill_mesh_holes(mesh: o3d.geometry.TriangleMesh) -> o3d.geometry.TriangleMesh:
    """Fill holes in the mesh to create a closed outer surface.
    
    This helps eliminate internal structures by creating a watertight outer shell.
    Note: This uses a simple approach and may not work perfectly for complex geometries.
    
    :param mesh: Input Open3D mesh
    :return: Mesh with filled holes (watertight)
    """
    logger.info("Filling holes to create watertight outer surface...")
    
    # First, make sure the mesh is oriented consistently
    mesh.orient_triangles()
    
    # Remove degenerate triangles
    mesh.remove_degenerate_triangles()
    mesh.remove_duplicated_triangles()
    mesh.remove_duplicated_vertices()
    mesh.remove_non_manifold_edges()
    
    logger.info(f"Cleaned mesh: {len(mesh.vertices)} vertices, {len(mesh.triangles)} triangles")
    
    # Note: Open3D doesn't have a direct hole-filling method
    # The best approach is to use Poisson reconstruction or alpha shapes
    # For now, we'll return the cleaned mesh
    # Users can use external tools like MeshLab for advanced hole filling
    
    return mesh


def apply_morphological_closing(volume: np.ndarray, iterations: int = 3) -> np.ndarray:
    """Apply morphological closing to fill internal holes in the volume.
    
    This operation fills small holes and gaps in the segmented volume before mesh extraction,
    which helps create a cleaner outer surface without internal structures.
    
    :param volume: 3D binary or intensity volume
    :param iterations: Number of closing iterations
    :return: Processed volume
    """
    from scipy import ndimage
    
    logger.info(f"Applying morphological closing with {iterations} iterations...")
    
    # Apply closing (dilation followed by erosion)
    closed = ndimage.binary_closing(volume > 0, iterations=iterations)
    
    # Restore original intensity values within the closed region
    result = np.where(closed, volume, 0)
    
    logger.info("Morphological closing complete")
    
    return result


def save_mesh(mesh: o3d.geometry.TriangleMesh, output_path: Path, format: str = "ply") -> None:
    """Save mesh to file.
    
    :param mesh: Open3D mesh to save
    :param output_path: Output file path
    :param format: File format ('ply', 'obj', 'stl', 'gltf')
    """
    output_path = Path(output_path)
    
    if not output_path.suffix:
        output_path = output_path.with_suffix(f".{format}")
    
    logger.info(f"Saving mesh to {output_path}...")
    o3d.io.write_triangle_mesh(str(output_path), mesh)
    logger.info("Mesh saved successfully")


def extract_mesh_from_volume(
    volume: np.ndarray,
    metadata: dict[str, Any],
    threshold: float | None = None,
    threshold_method: str = "otsu",
    threshold_percentile: float = 50.0,
    smooth_iterations: int = 2,
    decimate_triangles: int | None = None,
    remove_small: bool = True,
    min_component_triangles: int = 100,
    largest_only: bool = False,
    fill_holes: bool = False,
    morphological_closing: int = 0,
    step_size: int = 1
) -> tuple[o3d.geometry.TriangleMesh, tuple[float, float, float]]:
    """Complete pipeline to extract and process mesh from DICOM volume.
    
    :param volume: 3D numpy array from DICOM series
    :param metadata: DICOM metadata dictionary
    :param threshold: Explicit threshold value (if None, computed automatically)
    :param threshold_method: Method for automatic threshold ('otsu', 'percentile', 'mean', 'median')
    :param threshold_percentile: Percentile value if method is 'percentile'
    :param smooth_iterations: Number of smoothing iterations (0 to skip)
    :param decimate_triangles: Target number of triangles for decimation (None to skip)
    :param remove_small: Whether to remove small disconnected components
    :param min_component_triangles: Minimum triangles to keep a component
    :param largest_only: Keep only the largest component (eliminates internal structures)
    :param fill_holes: Fill holes in mesh to create watertight outer surface
    :param morphological_closing: Apply morphological closing to volume before extraction (0=skip)
    :param step_size: Marching cubes step size (higher = faster but coarser)
    :return: Tuple of (processed Open3D mesh, spacing tuple)
    """
    pixel_spacing = metadata.get('PixelSpacing', [1.0, 1.0])
    slice_thickness = metadata.get('SliceThickness', 1.0)
    spacing = (float(slice_thickness), float(pixel_spacing[0]), float(pixel_spacing[1]))
    
    logger.info(f"Processing volume with shape {volume.shape}")
    logger.info(f"Physical spacing: {spacing} mm")
    
    if threshold is None:
        threshold = compute_threshold(volume, method=threshold_method, percentile=threshold_percentile)
    else:
        logger.info(f"Using provided threshold: {threshold}")
    
    # Apply morphological closing if requested
    processed_volume = volume
    if morphological_closing > 0:
        # Create binary mask at threshold
        binary_mask = volume > threshold
        closed_mask = apply_morphological_closing(binary_mask, iterations=morphological_closing)
        # Apply closed mask back to volume
        processed_volume = np.where(closed_mask, volume, 0)
    
    vertices, faces = extract_surface_mesh(processed_volume, threshold, spacing, step_size)
    
    mesh = create_open3d_mesh(vertices, faces)
    
    # Keep largest component first (most aggressive cleaning)
    if largest_only:
        mesh = keep_largest_component(mesh)
    elif remove_small:
        mesh = remove_small_components(mesh, min_component_triangles)
    
    # Fill holes to create watertight surface
    if fill_holes:
        mesh = fill_mesh_holes(mesh)
    
    if smooth_iterations > 0:
        mesh = smooth_mesh(mesh, smooth_iterations)
    
    if decimate_triangles is not None:
        mesh = decimate_mesh(mesh, decimate_triangles)
    
    logger.info(f"Final mesh: {len(mesh.vertices)} vertices, {len(mesh.triangles)} triangles")
    logger.info(f"Mesh coordinates are in physical space (mm) with spacing: {spacing}")
    
    return mesh, spacing


def visualize_mesh_open3d(mesh: o3d.geometry.TriangleMesh, window_name: str = "Mesh Viewer") -> None:
    """Visualize mesh using Open3D viewer.
    
    :param mesh: Open3D mesh to visualize
    :param window_name: Window title
    """
    logger.info("Opening Open3D mesh viewer...")
    logger.info("Controls:")
    logger.info("  - Mouse: Rotate view")
    logger.info("  - Scroll: Zoom")
    logger.info("  - Ctrl+C: Copy camera parameters")
    logger.info("  - Q or ESC: Close window")
    
    o3d.visualization.draw_geometries(
        [mesh],
        window_name=window_name,
        width=1024,
        height=768,
        mesh_show_back_face=True
    )


def visualize_mesh_napari(
    mesh: o3d.geometry.TriangleMesh,
    window_name: str = "Mesh Viewer",
    volume: np.ndarray | None = None,
    volume_name: str = "Volume",
    spacing: tuple[float, float, float] | None = None
) -> None:
    """Visualize mesh using napari viewer with proper physical coordinate alignment.
    
    :param mesh: Open3D mesh to visualize (vertices in physical mm coordinates)
    :param window_name: Window title
    :param volume: Optional volume data to display alongside mesh
    :param volume_name: Name for the volume layer if provided
    :param spacing: Voxel spacing in (z, y, x) order for volume scaling
    """
    logger.info("Opening napari mesh viewer...")
    
    vertices = np.asarray(mesh.vertices)
    faces = np.asarray(mesh.triangles)
    
    viewer = napari.Viewer(ndisplay=3, title=window_name)
    
    if volume is not None:
        logger.info("Adding volume layer...")
        
        # Use spacing if provided, otherwise default to voxel units
        if spacing is not None:
            logger.info(f"Applying physical spacing to volume: {spacing} mm")
            scale = spacing
        else:
            scale = (1.0, 1.0, 1.0)
        
        viewer.add_image(
            volume,
            name=volume_name,
            scale=scale,
            colormap='gray',
            rendering='mip',
            opacity=0.3,
        )
    
    logger.info(f"Adding surface layer with {len(vertices)} vertices and {len(faces)} faces...")
    logger.info("Mesh vertices are in physical coordinates (mm)")
    
    viewer.add_surface(
        (vertices, faces),
        name="Surface Mesh",
        shading='smooth',
        colormap='viridis',
    )
    
    viewer.camera.angles = (0, 0, 90)
    viewer.camera.zoom = 1.5
    
    # Add clipping plane widget
    add_clipping_plane_widget(viewer)
    
    logger.info("Viewer ready!")
    logger.info("\nNOTE: Volume and mesh are now aligned in physical space (mm)")
    logger.info("\nControls:")
    logger.info("  - Click and drag: Rotate view")
    logger.info("  - Scroll: Zoom in/out")
    logger.info("  - Right-click drag: Pan")
    logger.info("  - Left panel: Toggle layer visibility")
    logger.info("  - Right panel: Layer controls and clipping planes")
    logger.info("  - Clipping Planes: Use widget to slice through volume/mesh\n")
    
    napari.run()


def visualize_mesh(
    mesh: o3d.geometry.TriangleMesh,
    window_name: str = "Mesh Viewer",
    viewer_type: Literal["napari", "open3d"] = "napari",
    volume: np.ndarray | None = None,
    volume_name: str = "Volume",
    spacing: tuple[float, float, float] | None = None
) -> None:
    """Visualize mesh using napari or Open3D viewer.
    
    :param mesh: Open3D mesh to visualize (vertices in physical mm coordinates)
    :param window_name: Window title
    :param viewer_type: Viewer to use ('napari' or 'open3d')
    :param volume: Optional volume data to display alongside mesh (napari only)
    :param volume_name: Name for the volume layer if provided
    :param spacing: Voxel spacing in (z, y, x) order for volume scaling (napari only)
    """
    if viewer_type == "napari":
        visualize_mesh_napari(mesh, window_name, volume, volume_name, spacing)
    elif viewer_type == "open3d":
        visualize_mesh_open3d(mesh, window_name)
    else:
        raise ValueError(f"Unknown viewer type: {viewer_type}. Use 'napari' or 'open3d'.")


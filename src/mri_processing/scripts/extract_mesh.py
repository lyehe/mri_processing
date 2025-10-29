"""CLI script to extract surface mesh from DICOM series."""

from pathlib import Path
from typing import Literal

import tyro

from mri_processing.loaders.dicom_loader import load_dicom_series_parallel
from mri_processing.utils.mesh_extraction import (
    extract_mesh_from_volume,
    save_mesh,
    visualize_mesh,
)
from mri_processing.logging_config import get_logger

logger = get_logger(__name__)


def main(
    input_dir: Path,
    output: Path | None = None,
    threshold: float | None = None,
    threshold_method: Literal["otsu", "percentile", "mean", "median"] = "otsu",
    threshold_percentile: float = 50.0,
    smooth: int = 2,
    decimate: int | None = None,
    remove_small: bool = True,
    min_triangles: int = 100,
    largest_only: bool = False,
    fill_holes: bool = False,
    morphological_closing: int = 0,
    step_size: int = 1,
    format: Literal["ply", "obj", "stl", "gltf"] = "ply",
    visualize: bool = True,
    viewer: Literal["napari", "open3d"] = "napari",
    show_volume: bool = True,
    workers: int = 4,
) -> None:
    """Extract surface mesh from DICOM series using marching cubes.
    
    This script loads a DICOM series, applies thresholding, and extracts
    a 3D surface mesh using the marching cubes algorithm. The mesh can be
    smoothed, decimated, cleaned, and saved in various formats.
    
    :param input_dir: Directory containing DICOM files
    :param output: Output file path (default: saves to input_dir/mesh/[series_name].[format])
    :param threshold: Explicit threshold value (if None, computed automatically)
    :param threshold_method: Method for automatic threshold computation
    :param threshold_percentile: Percentile value if method is 'percentile' (0-100)
    :param smooth: Number of Laplacian smoothing iterations (0 to skip)
    :param decimate: Target number of triangles for decimation (None to skip)
    :param remove_small: Remove small disconnected components
    :param min_triangles: Minimum triangles to keep a component
    :param largest_only: Keep only largest component (eliminates internal structures)
    :param fill_holes: Fill holes to create watertight outer surface
    :param morphological_closing: Apply morphological closing iterations (0=skip, 3-5 recommended)
    :param step_size: Marching cubes step size (1=finest, higher=coarser/faster)
    :param format: Output mesh format
    :param visualize: Show mesh in 3D viewer after extraction
    :param viewer: Viewer type ('napari' or 'open3d')
    :param show_volume: Show original volume alongside mesh (napari only)
    :param workers: Number of parallel workers for DICOM loading
    """
    logger.info("="*80)
    logger.info("DICOM Surface Mesh Extraction")
    logger.info("="*80)
    
    logger.info(f"\nInput directory: {input_dir}")
    
    # If no output specified, create default path in mesh subdirectory
    if output is None:
        mesh_dir = input_dir / "mesh"
        mesh_dir.mkdir(exist_ok=True)
        output = mesh_dir / f"{input_dir.name}.{format}"
        logger.info(f"No output specified, using default: {output}")
    else:
        logger.info(f"Output file: {output}")
    
    logger.info(f"Threshold: {'auto (' + threshold_method + ')' if threshold is None else threshold}")
    logger.info(f"Smoothing iterations: {smooth}")
    logger.info(f"Decimation target: {decimate if decimate else 'None'}")
    logger.info(f"Remove small components: {remove_small}")
    logger.info(f"Keep largest only: {largest_only}")
    logger.info(f"Fill holes: {fill_holes}")
    logger.info(f"Morphological closing: {morphological_closing} iterations")
    logger.info(f"Step size: {step_size}")
    if visualize:
        logger.info(f"Viewer: {viewer}")
        if viewer == "napari":
            logger.info(f"Show volume: {show_volume}")
    
    logger.info("\n" + "="*80)
    logger.info("Loading DICOM series...")
    logger.info("="*80 + "\n")
    
    volume, metadata = load_dicom_series_parallel(input_dir, workers=workers, verbose=True)
    
    if volume is None:
        logger.error("Failed to load DICOM series")
        return
    
    logger.info("\n" + "="*80)
    logger.info("Extracting surface mesh...")
    logger.info("="*80 + "\n")
    
    mesh, spacing = extract_mesh_from_volume(
        volume=volume,
        metadata=metadata,
        threshold=threshold,
        threshold_method=threshold_method,
        threshold_percentile=threshold_percentile,
        smooth_iterations=smooth,
        decimate_triangles=decimate,
        remove_small=remove_small,
        min_component_triangles=min_triangles,
        largest_only=largest_only,
        fill_holes=fill_holes,
        morphological_closing=morphological_closing,
        step_size=step_size,
    )
    
    logger.info("\n" + "="*80)
    logger.info("Saving mesh...")
    logger.info("="*80 + "\n")
    
    save_mesh(mesh, output, format=format)
    
    if visualize:
        logger.info("\n" + "="*80)
        logger.info("Visualizing mesh...")
        logger.info("="*80 + "\n")
        
        volume_to_show = volume if (viewer == "napari" and show_volume) else None
        spacing_to_use = spacing if (viewer == "napari" and show_volume) else None
        visualize_mesh(
            mesh,
            window_name=f"Mesh: {input_dir.name}",
            viewer_type=viewer,
            volume=volume_to_show,
            volume_name=input_dir.name,
            spacing=spacing_to_use
        )
    
    logger.info("\n" + "="*80)
    logger.info("Done!")
    logger.info("="*80)


def cli() -> None:
    """CLI entry point."""
    tyro.cli(main)


if __name__ == "__main__":
    cli()


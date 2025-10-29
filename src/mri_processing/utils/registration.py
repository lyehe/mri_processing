"""Spatial alignment and registration utilities for DICOM series."""

from pathlib import Path
from typing import Any

import numpy as np

from mri_processing.loaders.dicom_loader import load_dicom_series_parallel
from mri_processing.logging_config import get_logger

logger = get_logger(__name__)


def get_affine_matrix(metadata: dict[str, Any]) -> np.ndarray:
    """Compute affine transformation matrix from DICOM metadata.
    
    :param metadata: DICOM metadata dictionary containing spatial information
    :return: 4x4 affine transformation matrix
    """
    # Get spatial parameters
    image_position = metadata.get('ImagePositionPatient')
    image_orientation = metadata.get('ImageOrientationPatient')
    pixel_spacing = metadata.get('PixelSpacing')
    slice_thickness = metadata.get('SliceThickness')
    
    if image_position is None or image_orientation is None:
        logger.warning("Missing spatial metadata, using identity transform")
        return np.eye(4)
    
    # Image orientation contains [row_x, row_y, row_z, col_x, col_y, col_z]
    row_cosines = np.array(image_orientation[:3])
    col_cosines = np.array(image_orientation[3:6])
    
    # Cross product gives slice direction
    slice_cosines = np.cross(row_cosines, col_cosines)
    
    # Get spacing
    if pixel_spacing is not None:
        row_spacing = float(pixel_spacing[0])
        col_spacing = float(pixel_spacing[1])
    else:
        row_spacing = col_spacing = 1.0
        logger.warning("Missing pixel spacing, using 1.0mm")
    
    if slice_thickness is not None:
        slice_spacing = float(slice_thickness)
    else:
        slice_spacing = 1.0
        logger.warning("Missing slice thickness, using 1.0mm")
    
    # Build affine matrix
    # Array indices are [slice, row, col] so columns should be [slice_direction, row_direction, col_direction]
    # to match the order of array indexing
    affine = np.eye(4)
    affine[:3, 0] = slice_cosines * slice_spacing  # Column 0 for axis 0 (slice)
    affine[:3, 1] = row_cosines * row_spacing      # Column 1 for axis 1 (row)
    affine[:3, 2] = col_cosines * col_spacing      # Column 2 for axis 2 (col)
    affine[:3, 3] = np.array(image_position)       # Origin
    
    return affine


def compute_bounding_box(volumes_with_metadata: list[tuple[np.ndarray, dict[str, Any]]]) -> tuple[np.ndarray, np.ndarray]:
    """Compute bounding box that encompasses all volumes in physical space.
    
    :param volumes_with_metadata: List of (volume, metadata) tuples
    :return: Tuple of (min_coords, max_coords) in physical space
    """
    all_corners = []
    
    for volume, metadata in volumes_with_metadata:
        affine = get_affine_matrix(metadata)
        shape = volume.shape
        
        # Get corners of volume in voxel space
        corners_voxel = np.array([
            [0, 0, 0, 1],
            [shape[0], 0, 0, 1],
            [0, shape[1], 0, 1],
            [0, 0, shape[2], 1],
            [shape[0], shape[1], 0, 1],
            [shape[0], 0, shape[2], 1],
            [0, shape[1], shape[2], 1],
            [shape[0], shape[1], shape[2], 1],
        ]).T
        
        # Transform to physical space
        corners_physical = affine @ corners_voxel
        all_corners.append(corners_physical[:3, :].T)
    
    all_corners = np.vstack(all_corners)
    min_coords = all_corners.min(axis=0)
    max_coords = all_corners.max(axis=0)
    
    return min_coords, max_coords


def get_scale_for_napari(metadata: dict[str, Any]) -> tuple[float, float, float]:
    """Get scale factors for napari visualization.
    
    Extracts the voxel size in each array dimension from the affine matrix.
    This gives the step size in world coordinates for each array axis.
    
    :param metadata: DICOM metadata dictionary
    :return: Tuple of (axis0_scale, axis1_scale, axis2_scale) for napari
    """
    affine = get_affine_matrix(metadata)
    
    # The affine matrix columns (excluding translation) give the step in world coords
    # for a unit step in each array dimension
    # Column 0 = step for axis 0 (slice), Column 1 = step for axis 1 (row), Column 2 = step for axis 2 (col)
    axis0_step = affine[:3, 0]  # World coordinate change per slice
    axis1_step = affine[:3, 1]  # World coordinate change per row
    axis2_step = affine[:3, 2]  # World coordinate change per column
    
    # The magnitude of each step vector is the spacing in world coordinates
    axis0_scale = float(np.linalg.norm(axis0_step))
    axis1_scale = float(np.linalg.norm(axis1_step))
    axis2_scale = float(np.linalg.norm(axis2_step))
    
    return (axis0_scale, axis1_scale, axis2_scale)


def get_translation_for_napari(metadata: dict[str, Any]) -> tuple[float, float, float]:
    """Get translation offset for napari visualization.
    
    :param metadata: DICOM metadata dictionary
    :return: Tuple of (z_offset, y_offset, x_offset) for napari
    """
    image_position = metadata.get('ImagePositionPatient')
    
    if image_position is None:
        return (0.0, 0.0, 0.0)
    
    # ImagePositionPatient is [x, y, z] in DICOM LPS coordinate system
    # Napari applies: physical_coord[i] = translate[i] + scale[i] * array_index[i]
    # To align in physical space, we interpret Napari axes as world coordinates:
    #   - Napari axis 0 → world Z
    #   - Napari axis 1 → world Y  
    #   - Napari axis 2 → world X
    # So translate must be ordered as (Z, Y, X) from ImagePositionPatient [X, Y, Z]
    x_pos = float(image_position[0])
    y_pos = float(image_position[1])
    z_pos = float(image_position[2])
    
    # Return in (Z, Y, X) order for Napari
    return (z_pos, y_pos, x_pos)


def load_and_align_series(
    series_paths: list[Path],
    workers: int = 4,
    verbose: bool = True,
    apply_rotation: bool = False,
    save_transforms: bool = True,
    interpolation_order: int = 1
) -> list[dict[str, Any]]:
    """Load multiple DICOM series and compute alignment information.
    
    :param series_paths: List of paths to DICOM series directories
    :param workers: Number of parallel workers for loading
    :param verbose: Whether to print progress information
    :param apply_rotation: Whether to rotate volumes to canonical orientation
    :param save_transforms: Whether to save transformation metadata to YAML files
    :param interpolation_order: Interpolation order for rotation (0=nearest, 1=linear, 3=cubic)
    :return: List of dictionaries containing volume, metadata, and alignment info
    """
    from mri_processing.utils.transform import align_volume_to_canonical
    
    results = []
    
    if verbose:
        logger.info(f"\nLoading {len(series_paths)} series for alignment...")
        if apply_rotation:
            logger.info("(Volumes will be rotated to canonical RAS orientation)")
        logger.info("=" * 80)
    
    # Load all series
    for idx, series_path in enumerate(series_paths, 1):
        if verbose:
            logger.info(f"\n[{idx}/{len(series_paths)}] Loading: {series_path.name}")
        
        # Look for DICOM files in the dicom subdirectory if it exists
        dicom_dir = series_path / "dicom"
        if dicom_dir.exists() and dicom_dir.is_dir():
            load_dir = dicom_dir
        else:
            load_dir = series_path
        
        volume, metadata = load_dicom_series_parallel(
            directory=load_dir,
            workers=workers,
            verbose=verbose
        )
        
        if volume is None:
            if verbose:
                logger.warning(f"Skipping {series_path.name} - failed to load")
            continue
        
        # Apply rotation if requested
        if apply_rotation:
            save_dir = series_path if save_transforms else None
            volume, scale, translation = align_volume_to_canonical(
                volume, metadata, save_transform_to=save_dir, interpolation_order=interpolation_order
            )
        else:
            # Use original alignment (may not work well with different orientations)
            scale = get_scale_for_napari(metadata)
            translation = get_translation_for_napari(metadata)
        
        # Compute affine for reference
        affine = get_affine_matrix(metadata)
        
        results.append({
            'volume': volume,
            'metadata': metadata,
            'path': series_path,
            'affine': affine,
            'scale': scale,
            'translate': translation,
            'name': f"{metadata.get('SeriesNumber', '')} - {metadata.get('SeriesDescription', 'Unknown')}",
            'rotated': apply_rotation,
        })
        
        if verbose:
            logger.info(f"Loaded {series_path.name}")
            logger.info(f"  Scale: {scale}")
            logger.info(f"  Translation: {translation}")
            if apply_rotation:
                logger.info(f"  Rotated to RAS orientation")
            logger.info("-" * 80)
    
    if verbose:
        logger.info(f"\nSuccessfully loaded and aligned {len(results)} series")
        logger.info("=" * 80 + "\n")
    
    return results


def print_alignment_info(aligned_series: list[dict[str, Any]]) -> None:
    """Print alignment information for multiple series.
    
    :param aligned_series: List of alignment dictionaries from load_and_align_series
    """
    logger.info("\n" + "=" * 80)
    logger.info("SPATIAL ALIGNMENT INFORMATION")
    logger.info("=" * 80 + "\n")
    
    for idx, series in enumerate(aligned_series, 1):
        metadata = series['metadata']
        logger.info(f"Series {idx}: {series['name']}")
        logger.info(f"  Shape: {series['volume'].shape}")
        logger.info(f"  Scale (z,y,x): {series['scale']}")
        logger.info(f"  Translation (z,y,x): {series['translate']}")
        logger.info(f"  Image Position: {metadata.get('ImagePositionPatient', 'N/A')}")
        logger.info(f"  Image Orientation: {metadata.get('ImageOrientationPatient', 'N/A')}")
        logger.info(f"  Pixel Spacing: {metadata.get('PixelSpacing', 'N/A')}")
        logger.info(f"  Slice Thickness: {metadata.get('SliceThickness', 'N/A')}\n")
    
    # Compute and display relative positions
    if len(aligned_series) > 1:
        logger.info("Relative Positions:")
        ref_trans = np.array(aligned_series[0]['translate'])
        for idx, series in enumerate(aligned_series[1:], 2):
            curr_trans = np.array(series['translate'])
            diff = curr_trans - ref_trans
            distance = np.linalg.norm(diff)
            logger.info(f"  Series {idx} relative to Series 1:")
            logger.info(f"    Offset (z,y,x): ({diff[0]:.2f}, {diff[1]:.2f}, {diff[2]:.2f}) mm")
            logger.info(f"    Distance: {distance:.2f} mm\n")
    
    logger.info("=" * 80 + "\n")


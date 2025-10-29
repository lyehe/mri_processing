"""Volume transformation utilities for spatial alignment."""

from pathlib import Path
from typing import Any
import numpy as np
import yaml

from mri_processing.logging_config import get_logger

logger = get_logger(__name__)


def compute_axis_transform(metadata: dict[str, Any]) -> tuple[tuple[int, int, int], tuple[int, int, int]]:
    """Compute axis permutation and flips to align volume to canonical RAS orientation.
    
    Returns which array axis corresponds to which RAS axis and whether to flip.
    This avoids interpolation artifacts by using axis permutation + flip instead of rotation.
    
    :param metadata: DICOM metadata dictionary
    :return: Tuple of (axis_order, flip_flags) where:
        - axis_order: (axis_for_R, axis_for_A, axis_for_S) - which array axis maps to each RAS axis
        - flip_flags: (flip_R, flip_A, flip_S) - whether to flip each RAS axis (1=no flip, -1=flip)
    """
    image_orientation = metadata.get('ImageOrientationPatient')
    
    if image_orientation is None:
        logger.warning("No ImageOrientationPatient found, using default axis order")
        return (2, 1, 0), (1, 1, 1)  # Default: assume already RAS
    
    # Image orientation contains [row_x, row_y, row_z, col_x, col_y, col_z]
    row_cosines = np.array(image_orientation[:3])
    col_cosines = np.array(image_orientation[3:6])
    
    # Cross product gives slice direction
    slice_cosines = np.cross(row_cosines, col_cosines)
    
    # Normalize
    slice_cosines = slice_cosines / np.linalg.norm(slice_cosines)
    row_cosines = row_cosines / np.linalg.norm(row_cosines)
    col_cosines = col_cosines / np.linalg.norm(col_cosines)
    
    # Build orientation matrix: array axes [slice, row, col] map to world [X, Y, Z]
    # Each column shows which world direction an array axis points to
    orientation_matrix = np.column_stack([slice_cosines, row_cosines, col_cosines])
    
    # Determine which array axis best corresponds to each RAS world axis
    # RAS = [R=X+, A=Y+, S=Z+]
    axis_order = []
    flip_flags = []
    
    for world_axis in range(3):  # For X, Y, Z in RAS
        # Find which array axis is most aligned with this world axis
        abs_values = np.abs(orientation_matrix[world_axis, :])
        array_axis = int(np.argmax(abs_values))
        axis_order.append(array_axis)
        
        # Determine if we need to flip this axis
        # Positive value means array axis points in positive world direction (no flip needed)
        # Negative value means array axis points in negative world direction (flip needed)
        sign = orientation_matrix[world_axis, array_axis]
        flip_flags.append(1 if sign > 0 else -1)
    
    logger.info(f"Axis mapping computed:")
    logger.info(f"  R (X+) from array axis {axis_order[0]}, flip={'yes' if flip_flags[0]<0 else 'no'}")
    logger.info(f"  A (Y+) from array axis {axis_order[1]}, flip={'yes' if flip_flags[1]<0 else 'no'}")
    logger.info(f"  S (Z+) from array axis {axis_order[2]}, flip={'yes' if flip_flags[2]<0 else 'no'}")
    
    return tuple(axis_order), tuple(flip_flags)


def reorient_volume(volume: np.ndarray, axis_order: tuple[int, int, int], flip_flags: tuple[int, int, int]) -> np.ndarray:
    """Reorient a 3D volume using axis permutation and flipping.
    
    This is much faster and more accurate than rotation since it avoids interpolation.
    
    :param volume: 3D numpy array to reorient
    :param axis_order: Tuple (axis_for_R, axis_for_A, axis_for_S) specifying which array axis maps to each RAS axis
    :param flip_flags: Tuple (flip_R, flip_A, flip_S) specifying whether to flip each RAS axis (1=no, -1=yes)
    :return: Reoriented 3D volume
    """
    # axis_order tells us: RAS axis i should use data from array axis axis_order[i]
    # So to build the new volume: new_axis_i = old_axis_axis_order[i]
    # This is exactly what np.transpose needs
    reoriented = np.transpose(volume, axis_order)
    
    # Now flip axes as needed in the NEW coordinate system
    for axis, flip in enumerate(flip_flags):
        if flip < 0:
            reoriented = np.flip(reoriented, axis=axis)
    
    return reoriented


def _convert_to_native_types(value: Any) -> Any:
    """Convert DICOM and numpy types to native Python types for YAML serialization.
    
    :param value: Value to convert
    :return: Native Python type
    """
    if isinstance(value, (np.integer, np.floating)):
        return float(value)
    elif isinstance(value, np.ndarray):
        return value.tolist()
    elif isinstance(value, (list, tuple)):
        return [_convert_to_native_types(v) for v in value]
    elif hasattr(value, '__float__'):
        return float(value)
    elif hasattr(value, '__int__'):
        return int(value)
    elif hasattr(value, '__str__') and not isinstance(value, str):
        return str(value)
    return value


def save_transformation(
    series_dir: Path,
    scale: tuple[float, float, float],
    translate: tuple[float, float, float],
    axis_order: tuple[int, int, int],
    flip_flags: tuple[int, int, int],
    metadata: dict[str, Any]
) -> None:
    """Save transformation metadata to YAML file.
    
    :param series_dir: Series directory path
    :param scale: Scale factors (z, y, x)
    :param translate: Translation offsets (z, y, x)
    :param axis_order: Axis permutation applied
    :param flip_flags: Axis flips applied
    :param metadata: DICOM metadata dictionary
    """
    # Helper to safely convert values
    def safe_convert(key, default):
        value = metadata.get(key, default)
        return _convert_to_native_types(value)
    
    transformation_data = {
        'series_info': {
            'SeriesNumber': safe_convert('SeriesNumber', None),
            'SeriesDescription': safe_convert('SeriesDescription', None),
            'SeriesInstanceUID': safe_convert('SeriesInstanceUID', None),
        },
        'original_dicom_metadata': {
            'ImagePositionPatient': _convert_to_native_types(metadata.get('ImagePositionPatient', [0, 0, 0])),
            'ImageOrientationPatient': _convert_to_native_types(metadata.get('ImageOrientationPatient', [1,0,0,0,1,0])),
            'PixelSpacing': _convert_to_native_types(metadata.get('PixelSpacing', [1.0, 1.0])),
            'SliceThickness': float(safe_convert('SliceThickness', 1.0)),
        },
        'transformation': {
            'method': 'axis_permutation_and_flip',
            'description': 'Volume reoriented to RAS using axis permutation and flipping (no interpolation)',
            'axis_order': {
                'R_from_array_axis': int(axis_order[0]),
                'A_from_array_axis': int(axis_order[1]),
                'S_from_array_axis': int(axis_order[2]),
                'description': 'Which original array axis maps to each RAS axis',
            },
            'flip_flags': {
                'flip_R': int(flip_flags[0]),
                'flip_A': int(flip_flags[1]),
                'flip_S': int(flip_flags[2]),
                'description': '1 = no flip, -1 = flip axis',
            },
            'scale': {
                'z': float(scale[0]),
                'y': float(scale[1]),
                'x': float(scale[2]),
            },
            'translate': {
                'z': float(translate[0]),
                'y': float(translate[1]),
                'x': float(translate[2]),
            },
        },
        'napari_parameters': {
            'scale': [float(x) for x in scale],
            'translate': [float(x) for x in translate],
            'note': 'After reorientation, volume can be displayed with these scale/translate parameters',
        },
        'coordinate_system': 'RAS',
        'coordinate_system_description': 'Right-Anterior-Superior standard radiological coordinates',
    }
    
    # Save to YAML file
    yaml_path = series_dir / 'transformation.yaml'
    with open(yaml_path, 'w') as f:
        yaml.dump(transformation_data, f, default_flow_style=False, sort_keys=False)
    
    logger.info(f"Saved transformation metadata: {yaml_path.name}")


def load_transformation(series_dir: Path) -> dict[str, Any] | None:
    """Load transformation metadata from YAML file.
    
    :param series_dir: Series directory path
    :return: Transformation data dictionary or None if not found
    """
    yaml_path = series_dir / 'transformation.yaml'
    
    if not yaml_path.exists():
        return None
    
    with open(yaml_path, 'r') as f:
        data = yaml.safe_load(f)
    
    # Convert rotation_matrix back to numpy array
    if 'transformation' in data and 'rotation_matrix' in data['transformation']:
        data['transformation']['rotation_matrix'] = np.array(
            data['transformation']['rotation_matrix']
        )
    
    return data


def align_volume_to_canonical(
    volume: np.ndarray,
    metadata: dict[str, Any],
    save_transform_to: Path | None = None,
    interpolation_order: int = 1
) -> tuple[np.ndarray, tuple[float, float, float], tuple[float, float, float]]:
    """Align a volume to canonical RAS orientation and compute napari parameters.
    
    :param volume: Input 3D volume
    :param metadata: DICOM metadata
    :param save_transform_to: If provided, save transformation to this directory
    :param interpolation_order: Unused (kept for compatibility)
    :return: Tuple of (reoriented_volume, scale, translate) for napari
    """
    # Compute axis transformation (permutation + flips)
    axis_order, flip_flags = compute_axis_transform(metadata)
    
    # Check if reorientation is needed
    needs_reorientation = not (axis_order == (2, 1, 0) and flip_flags == (1, 1, 1))
    
    if needs_reorientation:
        logger.info("Reorienting volume to canonical RAS orientation...")
        logger.info(f"  Axis order: R from axis {axis_order[0]}, A from axis {axis_order[1]}, S from axis {axis_order[2]}")
        logger.info(f"  Flip flags: R={flip_flags[0]}, A={flip_flags[1]}, S={flip_flags[2]}")
        reoriented_volume = reorient_volume(volume, axis_order, flip_flags)
        logger.info(f"  Reoriented to RAS (X,Y,Z): {volume.shape} -> {reoriented_volume.shape}")
    else:
        logger.info("Volume already in canonical RAS (X,Y,Z) orientation")
        reoriented_volume = volume
    
    # Napari 3D display: axis 0=depth(into screen), axis 1=height(up), axis 2=width(right)
    # User wants: head up, nose right
    # So we need: height=Superior(head), width=Anterior(nose), depth=Right
    # That means: from RAS (X,Y,Z) we need transpose (1, 2, 0) to get (Y, Z, X)
    logger.info(f"  Transposing from RAS (X,Y,Z) to Napari order (Y,Z,X)...")
    reoriented_volume = np.transpose(reoriented_volume, (1, 2, 0))
    logger.info(f"  Final shape for Napari: {reoriented_volume.shape}")
    logger.info(f"    Napari axis 0 (depth) = RAS Y (Anterior/nose direction)")
    logger.info(f"    Napari axis 1 (height/UP) = RAS Z (Superior/head UP)")
    logger.info(f"    Napari axis 2 (width/RIGHT) = RAS X (Right side)")
    
    # Compute scale (voxel spacing) after reorientation
    # Need to reorder the spacing values to match the new axis order
    pixel_spacing = metadata.get('PixelSpacing', [1.0, 1.0])
    slice_thickness = metadata.get('SliceThickness', 1.0)
    
    # Original spacing for [slice, row, col]
    original_spacing = [float(slice_thickness), float(pixel_spacing[0]), float(pixel_spacing[1])]
    
    # After reorientation AND the final transpose to (Y,Z,X), the spacing order is:
    scale = (
        original_spacing[axis_order[1]],  # Napari axis 0 (Y/Anterior) spacing
        original_spacing[axis_order[2]],  # Napari axis 1 (Z/Superior) spacing
        original_spacing[axis_order[0]]   # Napari axis 2 (X/Right) spacing
    )
    
    # Compute translation (origin position)
    image_position = metadata.get('ImagePositionPatient', [0.0, 0.0, 0.0])
    # ImagePositionPatient is in [X, Y, Z] = RAS order
    # Napari expects (Y, Z, X) order to match our transpose
    translate = (float(image_position[1]), float(image_position[2]), float(image_position[0]))
    
    # Save transformation if requested
    if save_transform_to is not None:
        save_transformation(save_transform_to, scale, translate, axis_order, flip_flags, metadata)
    
    return reoriented_volume, scale, translate


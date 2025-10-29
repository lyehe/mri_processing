"""Single DICOM series viewer using napari."""

from pathlib import Path

import napari

from mri_processing.loaders.dicom_loader import load_dicom_series_parallel, print_metadata
from mri_processing.logging_config import get_logger
from mri_processing.utils.clipping_plane_widget import add_clipping_plane_widget

logger = get_logger(__name__)


def view_single_series(
    data_dir: Path,
    workers: int = 4,
    show_metadata: bool = True,
) -> None:
    """View DICOM series in napari with parallel loading.

    :param data_dir: Path to directory containing DICOM files
    :param workers: Number of parallel workers for loading
    :param show_metadata: Whether to print metadata to console
    """
    logger.info(f"\nStarting DICOM viewer...")
    logger.info(f"Data directory: {data_dir}")

    # Load DICOM series
    volume, metadata = load_dicom_series_parallel(
        directory=data_dir,
        workers=workers,
        verbose=True
    )

    if volume is None:
        logger.error(f"Failed to load DICOM series from {data_dir}")
        return

    # Print metadata if requested
    if show_metadata:
        print_metadata(metadata, title=f"DICOM Metadata - {data_dir.name}")

    # Create napari viewer
    logger.info(f"Launching napari viewer...")
    viewer = napari.Viewer()

    # Add image layer
    layer_name = f"{data_dir.name} ({metadata.get('SeriesDescription', 'Unknown')})"

    viewer.add_image(
        volume,
        name=layer_name,
        contrast_limits=[volume.min(), volume.max()],
        colormap='gray',
    )

    # Add metadata to layer properties
    viewer.layers[0].metadata = metadata

    # Set window title
    viewer.title = f"DICOM Viewer - {data_dir.name}"
    
    # Add clipping plane widget for 3D exploration
    add_clipping_plane_widget(viewer)

    logger.info("Viewer ready!")
    logger.info("\nControls:")
    logger.info("  - Scroll mouse wheel: Navigate through slices")
    logger.info("  - Click and drag: Adjust contrast/brightness")
    logger.info("  - Right panel: Layer controls and clipping planes")
    logger.info("  - Switch to 3D view (bottom left) to use clipping planes\n")

    # Start napari event loop
    napari.run()


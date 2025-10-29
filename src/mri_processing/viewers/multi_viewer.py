"""Multi-series DICOM viewer for comparing multiple directories."""

from pathlib import Path

import napari

from mri_processing.loaders.dicom_loader import load_dicom_series_parallel, print_metadata
from mri_processing.logging_config import get_logger
from mri_processing.utils.clipping_plane_widget import add_clipping_plane_widget

logger = get_logger(__name__)


def view_multiple_series(
    data_dirs: list[Path],
    workers: int = 4,
    show_metadata: bool = True,
) -> None:
    """View multiple DICOM series in napari for comparison.

    :param data_dirs: List of paths to directories containing DICOM files
    :param workers: Number of parallel workers for loading
    :param show_metadata: Whether to print metadata to console
    """
    logger.info(f"\nStarting multi-series DICOM viewer...")
    logger.info(f"Loading {len(data_dirs)} series...")

    # Create napari viewer first
    viewer = napari.Viewer()
    viewer.title = "DICOM Viewer - Multi-Series Comparison"

    # Load each series
    loaded_count = 0
    for idx, data_dir in enumerate(data_dirs):
        if not data_dir.exists():
            logger.error(f"Directory does not exist: {data_dir}")
            continue

        logger.info(f"\nLoading series {idx + 1}/{len(data_dirs)}: {data_dir.name}")

        # Load DICOM series
        volume, metadata = load_dicom_series_parallel(
            directory=data_dir,
            workers=workers,
            verbose=True
        )

        if volume is None:
            logger.error(f"Failed to load DICOM series from {data_dir}")
            continue

        # Print metadata if requested
        if show_metadata:
            print_metadata(metadata, title=f"DICOM Metadata - {data_dir.name}")

        # Add image layer
        layer_name = f"{data_dir.name} ({metadata.get('SeriesDescription', 'Unknown')})"

        viewer.add_image(
            volume,
            name=layer_name,
            contrast_limits=[volume.min(), volume.max()],
            colormap='gray',
            blending='additive',
            visible=(idx == 0),
        )

        # Add metadata to layer properties
        viewer.layers[-1].metadata = metadata

        loaded_count += 1

    if loaded_count == 0:
        logger.error("\nNo DICOM series could be loaded")
        return

    logger.info(f"\nSuccessfully loaded {loaded_count} series!")
    
    # Add clipping plane widget
    add_clipping_plane_widget(viewer)
    
    logger.info("Viewer ready!")
    logger.info("\nControls:")
    logger.info("  - Scroll mouse wheel: Navigate through slices")
    logger.info("  - Click and drag on image: Adjust contrast/brightness")
    logger.info("  - Left panel: Toggle layer visibility (eye icon)")
    logger.info("  - Right panel: Layer controls and clipping planes")
    logger.info("  - Switch to 3D view (bottom left) to use clipping planes")
    logger.info("  - Tip: Use blending modes to overlay series\n")

    # Start napari event loop
    napari.run()


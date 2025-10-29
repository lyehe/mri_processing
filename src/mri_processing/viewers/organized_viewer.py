"""Viewer for organized DICOM directory structure with multiple series."""

from pathlib import Path

import napari

from mri_processing.loaders.dicom_loader import (
    load_dicom_series_parallel,
    print_metadata,
)
from mri_processing.logging_config import get_logger
from mri_processing.utils.clipping_plane_widget import add_clipping_plane_widget


logger = get_logger(__name__)


def load_organized_directory(
    organized_dir: Path, workers: int = 4, verbose: bool = True
) -> list[tuple[str, dict]]:
    """Load all series from an organized directory structure.

    :param organized_dir: Path to organized directory containing series folders
    :param workers: Number of parallel workers for loading
    :param verbose: Whether to print progress information
    :return: List of tuples (layer_name, layer_data) where layer_data contains volume and metadata
    """
    organized_dir = Path(organized_dir)

    if not organized_dir.exists():
        logger.error(f"Directory does not exist: {organized_dir}")
        return []

    # Find all subdirectories (each is a series)
    series_folders = [d for d in organized_dir.iterdir() if d.is_dir()]

    if not series_folders:
        logger.error(f"No series folders found in {organized_dir}")
        return []

    # Sort folders by name (which includes series number)
    series_folders.sort()

    logger.info(f"\nFound {len(series_folders)} series folders in {organized_dir.name}")
    logger.info("=" * 80)

    layers_data = []

    for idx, series_folder in enumerate(series_folders, 1):
        logger.info(f"\n[{idx}/{len(series_folders)}] Loading: {series_folder.name}")

        # Look for DICOM files in the dicom subdirectory if it exists
        dicom_dir = series_folder / "dicom"
        if dicom_dir.exists() and dicom_dir.is_dir():
            load_dir = dicom_dir
        else:
            load_dir = series_folder

        # Load the DICOM series
        volume, metadata = load_dicom_series_parallel(
            directory=load_dir, workers=workers, verbose=verbose
        )

        if volume is None:
            logger.warning(f"Skipping {series_folder.name} - failed to load")
            continue

        # Create layer name from series description
        series_desc = metadata.get("SeriesDescription", "Unknown")
        series_num = metadata.get("SeriesNumber", "")
        layer_name = f"{series_num} - {series_desc}" if series_num else series_desc

        layers_data.append((layer_name, {"volume": volume, "metadata": metadata}))

        logger.info(f"Loaded {layer_name}: shape {volume.shape}")
        logger.info("-" * 80)

    return layers_data


def view_organized_directory(
    organized_dir: Path,
    workers: int = 4,
    show_metadata: bool = False,
) -> None:
    """View all DICOM series from organized directory in napari.

    :param organized_dir: Path to organized directory containing series folders
    :param workers: Number of parallel workers for loading
    :param show_metadata: Whether to print metadata for each series to console
    """
    logger.info("\nStarting DICOM series viewer...")
    logger.info(f"Organized directory: {organized_dir}")

    # Load all series
    layers_data = load_organized_directory(
        organized_dir=organized_dir, workers=workers, verbose=True
    )

    if not layers_data:
        logger.error(f"No series loaded from {organized_dir}")
        return

    logger.info(f"\n{'=' * 80}")
    logger.info(f"Successfully loaded {len(layers_data)} series")
    logger.info(f"{'=' * 80}\n")

    # Print metadata if requested
    if show_metadata:
        for layer_name, layer_data in layers_data:
            print_metadata(layer_data["metadata"], title=f"Metadata: {layer_name}")

    # Create napari viewer
    logger.info("Launching napari viewer...")
    viewer = napari.Viewer()
    viewer.title = f"DICOM Viewer - {organized_dir.name}"

    # Add each series as a separate layer
    for layer_name, layer_data in layers_data:
        volume = layer_data["volume"]
        metadata = layer_data["metadata"]

        # Determine colormap based on series type
        series_desc = metadata.get("SeriesDescription", "").lower()
        if "ciss" in series_desc:
            colormap = "cyan"
        elif "mpr" in series_desc:
            colormap = "magenta"
        elif "localizer" in series_desc:
            colormap = "yellow"
        else:
            colormap = "gray"

        # Add layer
        layer = viewer.add_image(
            volume,
            name=layer_name,
            contrast_limits=[volume.min(), volume.max()],
            colormap=colormap,
            visible=True,
            blending="additive",
        )

        # Store metadata in layer
        layer.metadata = metadata

        logger.info(f"Added layer: {layer_name} ({colormap} colormap)")

    # Set initial view
    viewer.dims.ndisplay = 3
    viewer.camera.angles = (0, 0, 90)
    viewer.camera.zoom = 1.5
    
    # Add clipping plane widget
    add_clipping_plane_widget(viewer)

    logger.info(f"\nViewer ready with {len(layers_data)} layers!")
    logger.info("\nControls:")
    logger.info("  - Toggle 2D/3D: Click '2D/3D' button or press '3'")
    logger.info("  - Navigate slices: Scroll mouse wheel")
    logger.info("  - Toggle layers: Use layer list on left")
    logger.info("  - Adjust opacity: Opacity slider for each layer")
    logger.info("  - Change colormap: Click colormap dropdown for each layer")
    logger.info("  - Clipping planes: Use widget in right panel to slice through volumes")
    logger.info(
        "  - Blending mode: Change 'additive' to 'translucent' for better overlay"
    )
    logger.info("\nLayer Tips:")
    logger.info("  - Turn off all layers except one to view individually")
    logger.info("  - Use 'additive' blending to see multiple series overlaid")
    logger.info("  - Adjust contrast with right-click drag on layer\n")

    # Start napari event loop
    napari.run()

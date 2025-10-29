"""Viewer for spatially aligned DICOM series using metadata."""

from pathlib import Path

import napari

from mri_processing.utils.registration import (
    load_and_align_series,
    print_alignment_info,
)
from mri_processing.logging_config import get_logger
from mri_processing.utils.clipping_plane_widget import add_clipping_plane_widget

logger = get_logger(__name__)


def view_aligned_series(
    series_paths: list[Path],
    workers: int = 4,
    show_alignment_info: bool = True,
) -> None:
    """View multiple DICOM series aligned in physical space using metadata.

    :param series_paths: List of paths to DICOM series directories
    :param workers: Number of parallel workers for loading
    :param show_alignment_info: Whether to print alignment information
    """
    logger.info("\nStarting spatially aligned DICOM viewer...")
    logger.info(f"Loading {len(series_paths)} series with spatial alignment...")

    # Load and compute alignment
    aligned_series = load_and_align_series(
        series_paths=series_paths, workers=workers, verbose=True
    )

    if not aligned_series:
        logger.error("No series loaded successfully")
        return

    # Print alignment information
    if show_alignment_info:
        print_alignment_info(aligned_series)

    # Create napari viewer
    logger.info("Launching napari viewer with spatially aligned volumes...")
    viewer = napari.Viewer(ndisplay=3)
    viewer.title = "DICOM Viewer - Spatially Aligned Series"

    # Add each series as a layer with proper alignment
    for idx, series in enumerate(aligned_series):
        volume = series["volume"]
        metadata = series["metadata"]
        scale = series["scale"]
        translate = series["translate"]
        name = series["name"]

        # Determine colormap based on series type
        series_desc = metadata.get("SeriesDescription", "").lower()
        if "ciss" in series_desc:
            colormap = "cyan"
            blending = "translucent"
        elif "mpr" in series_desc:
            colormap = "magenta"
            blending = "translucent"
        elif "mprage" in series_desc or "t1" in series_desc:
            colormap = "gray"
            blending = "translucent"
        elif "localizer" in series_desc:
            colormap = "yellow"
            blending = "additive"
        else:
            # Use different colors for different series
            colors = ["gray", "green", "red", "blue", "yellow"]
            colormap = colors[idx % len(colors)]
            blending = "translucent"

        # Add layer with spatial transformation
        layer = viewer.add_image(
            volume,
            name=name,
            scale=scale,
            translate=translate,
            contrast_limits=[volume.min(), volume.max()],
            colormap=colormap,
            blending=blending,
            visible=True,
            opacity=0.7 if len(aligned_series) > 1 else 1.0,
        )

        # Store metadata
        layer.metadata = metadata
        layer.metadata["affine"] = series["affine"]

        logger.info(f"Added layer: {name}")
        logger.info(f"  Colormap: {colormap}, Scale: {scale}, Translate: {translate}")

    # Set up 3D view
    viewer.dims.ndisplay = 3
    viewer.camera.angles = (0, 0, 90)
    viewer.camera.zoom = 1.0

    # Reset view to see all layers
    viewer.reset_view()
    
    # Add clipping plane widget
    add_clipping_plane_widget(viewer)

    logger.info(f"\nViewer ready with {len(aligned_series)} spatially aligned layers!")
    logger.info("\n" + "=" * 80)
    logger.info("SPATIAL ALIGNMENT FEATURES")
    logger.info("=" * 80)
    logger.info("\n All series are now aligned in the same physical coordinate system!")
    logger.info("\nKey Points:")
    logger.info("  • Volumes are positioned based on ImagePositionPatient")
    logger.info("  • Scaling is based on PixelSpacing and SliceThickness")
    logger.info("  • All measurements are in millimeters (mm)")
    logger.info("\nImportant Note:")
    logger.info("  • Napari only supports scale+translate (no rotation)")
    logger.info("  • Volumes with different orientations will show relative position")
    logger.info("    but may not overlay perfectly")
    logger.info("  • For best alignment, compare series from same orientation")
    logger.info("\nControls:")
    logger.info("  - Rotate: Click and drag")
    logger.info("  - Zoom: Scroll mouse wheel")
    logger.info("  - Pan: Shift + click and drag")
    logger.info("  - Toggle layers: Use layer list on left")
    logger.info("  - Adjust opacity: Opacity slider for each layer")
    logger.info("  - Toggle 2D/3D: Click '2D/3D' button or press '3'")
    logger.info("  - Reset view: Click 'Reset view' button")
    logger.info("  - Clipping planes: Use widget in right panel to slice through volumes")
    logger.info("\nVisualization Tips:")
    logger.info("  - Adjust opacity to see overlay between series")
    logger.info("  - Turn off layers to compare specific series")
    logger.info("  - Use 'translucent' blending for better overlay visualization")
    logger.info("  - Measurements in napari are in physical space (mm)")
    logger.info("\n" + "=" * 80 + "\n")

    # Start napari event loop
    napari.run()

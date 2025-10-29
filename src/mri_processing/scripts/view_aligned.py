"""CLI script for viewing spatially aligned DICOM series."""

from pathlib import Path

import tyro

from mri_processing.viewers.aligned_viewer import view_aligned_series
from mri_processing.logging_config import get_logger

logger = get_logger(__name__)


def main(
    series_dirs: list[Path],
    workers: int = 4,
    show_alignment_info: bool = True,
) -> None:
    """View multiple DICOM series aligned in physical space using metadata.
    
    :param series_dirs: List of paths to DICOM series directories to align and view
    :param workers: Number of parallel workers for loading (default: 4)
    :param show_alignment_info: Whether to print alignment information (default: True)
    """
    if not series_dirs:
        logger.error("Please provide at least one series directory")
        logger.info("Example: uv run python src/scripts/view_aligned.py --series-dirs series1 series2")
        return
    
    view_aligned_series(series_dirs, workers, show_alignment_info)


def cli() -> None:
    """CLI entry point."""
    tyro.cli(main)


if __name__ == "__main__":
    cli()


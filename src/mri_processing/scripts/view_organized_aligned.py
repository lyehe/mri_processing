"""CLI script for viewing all series from organized directory with spatial alignment."""

from pathlib import Path

import tyro

from mri_processing.viewers.aligned_viewer import view_aligned_series
from mri_processing.logging_config import get_logger

logger = get_logger(__name__)


def main(
    organized_dir: Path,
    workers: int = 4,
    show_alignment_info: bool = True,
) -> None:
    """View all DICOM series from organized directory with spatial alignment.
    
    :param organized_dir: Path to organized directory containing series folders
    :param workers: Number of parallel workers for loading (default: 4)
    :param show_alignment_info: Whether to print alignment information (default: True)
    """
    organized_dir = Path(organized_dir)
    
    if not organized_dir.exists():
        logger.error(f"Directory does not exist: {organized_dir}")
        return
    
    # Find all subdirectories (each is a series)
    series_folders = sorted([d for d in organized_dir.iterdir() if d.is_dir()])
    
    if not series_folders:
        logger.error(f"No series folders found in {organized_dir}")
        return
    
    logger.info(f"Found {len(series_folders)} series in {organized_dir.name}")
    
    view_aligned_series(series_folders, workers, show_alignment_info)


def cli() -> None:
    """CLI entry point."""
    tyro.cli(main)


if __name__ == "__main__":
    cli()


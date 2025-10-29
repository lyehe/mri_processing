"""CLI script for viewing multiple DICOM series for comparison."""

from pathlib import Path

import tyro

from mri_processing.viewers.multi_viewer import view_multiple_series
from mri_processing.logging_config import get_logger

logger = get_logger(__name__)


def main(
    data_dirs: list[Path] | None = None,
    workers: int = 4,
    show_metadata: bool = True,
) -> None:
    """View multiple DICOM series in napari for comparison.

    :param data_dirs: List of paths to directories containing DICOM files.
                      If not provided, defaults to data_1 and data_2 in current directory.
    :param workers: Number of parallel workers for loading (default: 4)
    :param show_metadata: Whether to print metadata to console (default: True)
    """
    # Default to data_1 and data_2 if not provided
    if data_dirs is None or len(data_dirs) == 0:
        current_dir = Path.cwd()
        data_dirs = [
            current_dir / "data_1",
            current_dir / "data_2",
        ]
        logger.info("No directories specified, using default: data_1 and data_2")

    view_multiple_series(data_dirs, workers, show_metadata)


def cli() -> None:
    """CLI entry point."""
    tyro.cli(main)


if __name__ == "__main__":
    cli()


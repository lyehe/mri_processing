"""CLI script for viewing all series from an organized directory structure."""

from pathlib import Path

import tyro

from mri_processing.viewers.organized_viewer import view_organized_directory


def main(
    organized_dir: Path,
    workers: int = 4,
    show_metadata: bool = False,
) -> None:
    """View all DICOM series from organized directory in napari.

    :param organized_dir: Path to organized directory containing series folders
    :param workers: Number of parallel workers for loading (default: 4)
    :param show_metadata: Whether to print metadata for each series to console (default: False)
    """
    view_organized_directory(organized_dir, workers, show_metadata)


def cli() -> None:
    """CLI entry point."""
    tyro.cli(main)


if __name__ == "__main__":
    cli()


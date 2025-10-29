"""CLI script for viewing a single DICOM series."""

from pathlib import Path

import tyro

from mri_processing.viewers.single_viewer import view_single_series


def main(
    data_dir: Path,
    workers: int = 4,
    show_metadata: bool = True,
) -> None:
    """View DICOM series in napari with parallel loading.

    :param data_dir: Path to directory containing DICOM files
    :param workers: Number of parallel workers for loading (default: 4)
    :param show_metadata: Whether to print metadata to console (default: True)
    """
    view_single_series(data_dir, workers, show_metadata)


def cli() -> None:
    """CLI entry point."""
    tyro.cli(main)


if __name__ == "__main__":
    cli()


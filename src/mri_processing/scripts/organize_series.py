"""CLI script for organizing DICOM files into series folders."""

from pathlib import Path

import tyro

from mri_processing.utils.organizer import organize_dicom_series


def main(source_dir: Path, output_dir: Path, copy: bool = True) -> None:
    """Organize DICOM files into series folders with documentation.

    :param source_dir: Source directory containing DICOM files
    :param output_dir: Output directory for organized files
    :param copy: Copy files instead of moving them (default: True)
    """
    organize_dicom_series(source_dir, output_dir, copy_files=copy)


def cli() -> None:
    """CLI entry point."""
    tyro.cli(main)


if __name__ == "__main__":
    cli()


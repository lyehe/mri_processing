"""Utility functions for organizing DICOM files into series folders."""

import shutil
from collections import defaultdict
from pathlib import Path
from typing import Any

from mri_processing.loaders.dicom_loader import load_single_dicom, extract_metadata
from mri_processing.logging_config import get_logger

logger = get_logger(__name__)


def sanitize_folder_name(name: str) -> str:
    """Sanitize a string to be used as a folder name.

    :param name: Original name
    :return: Sanitized name safe for filesystem
    """
    invalid_chars = '<>:"/\\|?*'
    for char in invalid_chars:
        name = name.replace(char, "_")
    return name.strip()


def generate_markdown(series_info: dict[str, Any], output_path: Path) -> None:
    """Generate a markdown file documenting a DICOM series.

    :param series_info: Dictionary containing series information
    :param output_path: Path where markdown file should be saved
    """
    metadata = series_info["representative_metadata"]
    files = series_info["files"]

    md_content = f"""# DICOM Series: {metadata.get('SeriesDescription', 'Unknown')}

## Overview

- **Series Number**: {metadata.get('SeriesNumber', 'N/A')}
- **Modality**: {metadata.get('Modality', 'N/A')}
- **Number of Files**: {len(files)}
- **Series Instance UID**: {metadata.get('SeriesInstanceUID', 'N/A')}

## Patient Information

- **Patient ID**: {metadata.get('PatientID', 'N/A')}
- **Patient Name**: {metadata.get('PatientName', 'N/A')}
- **Patient Sex**: {metadata.get('PatientSex', 'N/A')}
- **Patient Birth Date**: {metadata.get('PatientBirthDate', 'N/A')}

## Study Information

- **Study Date**: {metadata.get('StudyDate', 'N/A')}
- **Study Time**: {metadata.get('StudyTime', 'N/A')}
- **Study Description**: {metadata.get('StudyDescription', 'N/A')}
- **Study Instance UID**: {metadata.get('StudyInstanceUID', 'N/A')}

## Image Information

- **Image Dimensions**: {metadata.get('Rows', 'N/A')} × {metadata.get('Columns', 'N/A')}
- **Pixel Spacing**: {metadata.get('PixelSpacing', 'N/A')} mm
- **Slice Thickness**: {metadata.get('SliceThickness', 'N/A')} mm
- **Number of Slices**: {len(files)}

## Acquisition Parameters

- **Echo Time (TE)**: {metadata.get('EchoTime', 'N/A')} ms
- **Repetition Time (TR)**: {metadata.get('RepetitionTime', 'N/A')} ms
- **Flip Angle**: {metadata.get('FlipAngle', 'N/A')}°
- **Magnetic Field Strength**: {metadata.get('MagneticFieldStrength', 'N/A')} T

## File Information

- **First Instance Number**: {min(f['instance_number'] for f in files if f['instance_number'] is not None)}
- **Last Instance Number**: {max(f['instance_number'] for f in files if f['instance_number'] is not None)}
"""

    # Add slice location info if available
    slice_locs = [f["slice_location"] for f in files if f["slice_location"] is not None]
    if slice_locs:
        md_content += f"- **Slice Location Range**: {min(slice_locs):.2f} to {max(slice_locs):.2f} mm\n"

    md_content += f"""
## Files in This Series

Total: {len(files)} files

All DICOM files are located in the `dicom/` subdirectory.

| Instance # | Filename | Slice Location |
|------------|----------|----------------|
"""

    # Sort files by instance number
    sorted_files = sorted(
        files,
        key=lambda x: x["instance_number"] if x["instance_number"] is not None else 0,
    )

    for file_info in sorted_files:
        inst_num = (
            file_info["instance_number"]
            if file_info["instance_number"] is not None
            else "N/A"
        )
        filename = file_info["filename"]
        slice_loc = (
            f"{file_info['slice_location']:.2f}"
            if file_info["slice_location"] is not None
            else "N/A"
        )
        md_content += f"| {inst_num} | `{filename}` | {slice_loc} |\n"

    md_content += """
---
*Generated automatically from DICOM metadata*
"""

    output_path.write_text(md_content, encoding="utf-8")


def create_master_index(
    output_dir: Path, series_groups: dict[str, dict[str, Any]]
) -> None:
    """Create a master index markdown file for all series.

    :param output_dir: Output directory
    :param series_groups: Dictionary of series information
    """
    index_content = f"""# DICOM Series Index

This directory contains {len(series_groups)} organized DICOM series.

## Series Overview

| # | Series Description | Series # | Modality | Files | Dimensions | Folder |
|---|-------------------|----------|----------|-------|------------|--------|
"""

    # Sort by series number
    sorted_series = sorted(
        series_groups.items(),
        key=lambda x: x[1]["representative_metadata"].get("SeriesNumber", 0),
    )

    for idx, (series_uid, series_info) in enumerate(sorted_series, 1):
        metadata = series_info["representative_metadata"]
        files = series_info["files"]
        shape = series_info["shape"]

        series_desc = metadata.get("SeriesDescription", "Unknown")
        series_num = metadata.get("SeriesNumber", "Unknown")
        modality = metadata.get("Modality", "N/A")

        folder_name = (
            f"{series_num:04d}_{sanitize_folder_name(series_desc)}"
            if isinstance(series_num, int)
            else sanitize_folder_name(series_desc)
        )

        dimensions = f"{shape[0]}×{shape[1]}" if len(shape) == 2 else str(shape)

        index_content += f"| {idx} | {series_desc} | {series_num} | {modality} | {len(files)} | {dimensions} | [`{folder_name}/`](./{folder_name}/) |\n"

    index_content += """
## Study Information

Based on first series:
"""

    first_metadata = next(iter(series_groups.values()))["representative_metadata"]

    index_content += f"""
- **Study Date**: {first_metadata.get('StudyDate', 'N/A')}
- **Study Time**: {first_metadata.get('StudyTime', 'N/A')}
- **Study Description**: {first_metadata.get('StudyDescription', 'N/A')}
- **Patient ID**: {first_metadata.get('PatientID', 'N/A')}

---
*Generated automatically from DICOM metadata*
"""

    index_path = output_dir / "INDEX.md"
    index_path.write_text(index_content, encoding="utf-8")
    logger.info("Created master index: INDEX.md")


def organize_dicom_series(
    source_dir: Path, output_dir: Path, copy_files: bool = True
) -> None:
    """Organize DICOM files into series folders with markdown documentation.

    :param source_dir: Source directory containing DICOM files
    :param output_dir: Output directory where organized folders will be created
    :param copy_files: If True, copy files; if False, move files
    """
    source_dir = Path(source_dir)
    output_dir = Path(output_dir)

    if not source_dir.exists():
        logger.error(f"Source directory does not exist: {source_dir}")
        return

    all_files = [f for f in source_dir.iterdir() if f.is_file()]

    if not all_files:
        logger.error(f"No files found in {source_dir}")
        return

    logger.info(f"\nFound {len(all_files)} files in {source_dir.name}")
    logger.info("Analyzing and grouping by series...")

    # Group files by series UID
    series_groups: dict[str, dict[str, Any]] = defaultdict(
        lambda: {"files": [], "representative_metadata": None, "shape": None}
    )

    for filepath in all_files:
        ds, pixel_array = load_single_dicom(filepath)

        if ds is not None and pixel_array is not None:
            metadata = extract_metadata(ds)
            series_uid = metadata.get("SeriesInstanceUID", "Unknown")

            if series_groups[series_uid]["representative_metadata"] is None:
                series_groups[series_uid]["representative_metadata"] = metadata
                series_groups[series_uid]["shape"] = pixel_array.shape

            series_groups[series_uid]["files"].append(
                {
                    "filepath": filepath,
                    "filename": filepath.name,
                    "instance_number": metadata.get("InstanceNumber"),
                    "slice_location": metadata.get("SliceLocation"),
                    "metadata": metadata,
                }
            )

    if not series_groups:
        logger.error("No valid DICOM files loaded")
        return

    logger.info(f"Found {len(series_groups)} different series\n")

    # Create output directory
    output_dir.mkdir(parents=True, exist_ok=True)

    # Process each series
    for idx, (series_uid, series_info) in enumerate(sorted(series_groups.items()), 1):
        metadata = series_info["representative_metadata"]
        files = series_info["files"]
        shape = series_info["shape"]

        series_desc = metadata.get("SeriesDescription", "Unknown")
        series_num = metadata.get("SeriesNumber", "Unknown")

        logger.info(f"[{idx}/{len(series_groups)}] Processing: {series_desc}")
        logger.info(f"  Series Number: {series_num}")
        logger.info(f"  Files: {len(files)}")
        logger.info(f"  Shape: {shape}")

        # Create folder name
        folder_name = (
            f"{series_num:04d}_{sanitize_folder_name(series_desc)}"
            if isinstance(series_num, int)
            else sanitize_folder_name(series_desc)
        )
        series_folder = output_dir / folder_name
        series_folder.mkdir(parents=True, exist_ok=True)
        
        # Create dicom subdirectory
        dicom_folder = series_folder / "dicom"
        dicom_folder.mkdir(parents=True, exist_ok=True)

        # Copy or move files
        operation = shutil.copy2 if copy_files else shutil.move
        operation_name = "Copying" if copy_files else "Moving"

        for file_info in files:
            source_path = file_info["filepath"]
            dest_path = dicom_folder / source_path.name
            operation(str(source_path), str(dest_path))

        logger.info(f"  {operation_name} {len(files)} files to {folder_name}/dicom/")

        # Generate markdown
        md_path = series_folder / "README.md"
        generate_markdown(series_info, md_path)
        logger.info("  Generated README.md\n")

    # Create master index
    create_master_index(output_dir, series_groups)

    logger.info("Organization complete!")
    logger.info(f"Output directory: {output_dir}")
    logger.info(f"Created {len(series_groups)} series folders")


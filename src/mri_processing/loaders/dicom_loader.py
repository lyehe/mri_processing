"""DICOM loader with parallel processing and metadata extraction."""

from concurrent.futures import ThreadPoolExecutor, as_completed
from pathlib import Path
from typing import Any

import numpy as np
import pydicom
from pydicom.dataset import FileDataset
from mri_processing.logging_config import get_logger

logger = get_logger(__name__)


def resolve_dicom_directory(directory: Path) -> Path:
    """Resolve the actual DICOM directory, checking for dicom subdirectory.
    
    If a 'dicom' subdirectory exists within the given directory, return that path.
    Otherwise, return the original directory path.
    
    :param directory: Base directory path
    :return: Path to directory containing DICOM files
    """
    dicom_subdir = directory / "dicom"
    if dicom_subdir.exists() and dicom_subdir.is_dir():
        logger.info(f"Found dicom subdirectory, using: {dicom_subdir}")
        return dicom_subdir
    return directory


def load_single_dicom(filepath: Path) -> tuple[FileDataset | None, np.ndarray | None]:
    """Load a single DICOM file and return the dataset and pixel array.

    :param filepath: Path to the DICOM file
    :return: Tuple of (pydicom dataset, pixel array) or (None, None) if loading fails
    """
    try:
        ds = pydicom.dcmread(str(filepath))
        pixel_array = ds.pixel_array
        return ds, pixel_array
    except Exception as e:
        print(f"[FAIL] Error loading {filepath.name}: {e}")
        return None, None


def extract_metadata(ds: FileDataset) -> dict[str, Any]:
    """Extract key metadata from a DICOM dataset.

    :param ds: pydicom FileDataset
    :return: Dictionary containing extracted metadata
    """
    metadata = {}

    # Patient information
    metadata["PatientName"] = str(getattr(ds, "PatientName", "Unknown"))
    metadata["PatientID"] = str(getattr(ds, "PatientID", "Unknown"))
    metadata["PatientBirthDate"] = str(getattr(ds, "PatientBirthDate", "Unknown"))
    metadata["PatientSex"] = str(getattr(ds, "PatientSex", "Unknown"))

    # Study information
    metadata["StudyDate"] = str(getattr(ds, "StudyDate", "Unknown"))
    metadata["StudyTime"] = str(getattr(ds, "StudyTime", "Unknown"))
    metadata["StudyDescription"] = str(getattr(ds, "StudyDescription", "Unknown"))
    metadata["StudyInstanceUID"] = str(getattr(ds, "StudyInstanceUID", "Unknown"))

    # Series information
    metadata["SeriesNumber"] = getattr(ds, "SeriesNumber", "Unknown")
    metadata["SeriesDescription"] = str(getattr(ds, "SeriesDescription", "Unknown"))
    metadata["SeriesInstanceUID"] = str(getattr(ds, "SeriesInstanceUID", "Unknown"))
    metadata["Modality"] = str(getattr(ds, "Modality", "Unknown"))

    # Image information
    metadata["InstanceNumber"] = getattr(ds, "InstanceNumber", None)
    metadata["SliceLocation"] = getattr(ds, "SliceLocation", None)
    metadata["ImagePositionPatient"] = getattr(ds, "ImagePositionPatient", None)
    metadata["ImageOrientationPatient"] = getattr(ds, "ImageOrientationPatient", None)
    metadata["PixelSpacing"] = getattr(ds, "PixelSpacing", None)
    metadata["SliceThickness"] = getattr(ds, "SliceThickness", None)
    metadata["Rows"] = getattr(ds, "Rows", None)
    metadata["Columns"] = getattr(ds, "Columns", None)

    # Acquisition parameters
    metadata["EchoTime"] = getattr(ds, "EchoTime", None)
    metadata["RepetitionTime"] = getattr(ds, "RepetitionTime", None)
    metadata["FlipAngle"] = getattr(ds, "FlipAngle", None)
    metadata["MagneticFieldStrength"] = getattr(ds, "MagneticFieldStrength", None)

    return metadata


def load_dicom_series_parallel(
    directory: Path, workers: int = 4, verbose: bool = True
) -> tuple[np.ndarray | None, dict[str, Any]]:
    """Load a DICOM series from a directory using parallel processing.
    
    Automatically looks for DICOM files in a 'dicom' subdirectory if it exists,
    otherwise loads from the specified directory.

    :param directory: Path to directory containing DICOM files (or containing a dicom/ subdirectory)
    :param workers: Number of parallel workers for loading
    :param verbose: Whether to print progress information
    :return: Tuple of (3D numpy array, metadata dict) or (None, {}) if loading fails
    """
    directory = Path(directory)

    if not directory.exists():
        print(f"[FAIL] Directory does not exist: {directory}")
        return None, {}
    
    # Check for dicom subdirectory
    directory = resolve_dicom_directory(directory)

    # Find all files in directory (DICOM files may not have extensions)
    all_files = [f for f in directory.iterdir() if f.is_file()]

    if not all_files:
        print(f"[FAIL] No files found in {directory}")
        return None, {}

    if verbose:
        print(f"[OK] Found {len(all_files)} files in {directory.name}")
        print(f"[OK] Loading with {workers} parallel workers...")

    # Load files in parallel
    slices_data = []

    with ThreadPoolExecutor(max_workers=workers) as executor:
        # Submit all tasks
        future_to_file = {
            executor.submit(load_single_dicom, filepath): filepath
            for filepath in all_files
        }

        # Collect results as they complete
        for future in as_completed(future_to_file):
            filepath = future_to_file[future]
            ds, pixel_array = future.result()

            if ds is not None and pixel_array is not None:
                slices_data.append(
                    {"dataset": ds, "pixel_array": pixel_array, "filepath": filepath}
                )

    if not slices_data:
        print(f"[FAIL] No valid DICOM files loaded from {directory}")
        return None, {}

    if verbose:
        print(f"[OK] Successfully loaded {len(slices_data)} DICOM files")

    # Sort slices by Instance Number or Slice Location
    def get_sort_key(item: dict) -> float:
        ds = item["dataset"]
        # Try Instance Number first
        if hasattr(ds, "InstanceNumber") and ds.InstanceNumber is not None:
            return float(ds.InstanceNumber)
        # Try Slice Location
        if hasattr(ds, "SliceLocation") and ds.SliceLocation is not None:
            return float(ds.SliceLocation)
        # Try Image Position Patient (Z coordinate)
        if hasattr(ds, "ImagePositionPatient") and ds.ImagePositionPatient is not None:
            return float(ds.ImagePositionPatient[2])
        # Default to 0 if no sorting info available
        return 0.0

    slices_data.sort(key=get_sort_key)

    # Check shapes and filter to most common shape
    shapes = [item["pixel_array"].shape for item in slices_data]
    unique_shapes = {}
    for shape in shapes:
        unique_shapes[shape] = unique_shapes.get(shape, 0) + 1

    if len(unique_shapes) > 1:
        # Multiple shapes found, use the most common one
        most_common_shape = max(unique_shapes.items(), key=lambda x: x[1])[0]
        if verbose:
            print(f"[WARN] Found {len(unique_shapes)} different image shapes:")
            for shape, count in sorted(unique_shapes.items(), key=lambda x: -x[1]):
                print(f"       {shape}: {count} files")
            print(f"[WARN] Using most common shape: {most_common_shape}")

        # Filter to only include slices with the most common shape
        filtered_slices = [
            item
            for item in slices_data
            if item["pixel_array"].shape == most_common_shape
        ]

        if verbose:
            skipped_count = len(slices_data) - len(filtered_slices)
            if skipped_count > 0:
                print(f"[WARN] Skipping {skipped_count} files with different shapes")

        slices_data = filtered_slices

    # Stack into 3D array
    pixel_arrays = [item["pixel_array"] for item in slices_data]
    volume = np.stack(pixel_arrays, axis=0)

    # Extract metadata from first slice (representative of series)
    first_ds = slices_data[0]["dataset"]
    metadata = extract_metadata(first_ds)

    # Add series-level information
    metadata["NumSlices"] = len(slices_data)
    metadata["VolumeShape"] = volume.shape
    metadata["DataType"] = str(volume.dtype)
    metadata["Directory"] = str(directory)

    if verbose:
        print(f"[OK] Created 3D volume with shape: {volume.shape}")
        print(f"[OK] Data type: {volume.dtype}")

    return volume, metadata


def print_metadata(metadata: dict[str, Any], title: str = "DICOM Metadata") -> None:
    """Print metadata in a formatted way.

    :param metadata: Dictionary of metadata to print
    :param title: Title for the metadata section
    """
    logger.info(f"\n{'=' * 60}")
    logger.info(f"{title}")
    logger.info(f"{'=' * 60}")

    logger.info("\nPatient Information:")
    logger.info(f"  Name: {metadata.get('PatientName', 'N/A')}")
    logger.info(f"  ID: {metadata.get('PatientID', 'N/A')}")
    logger.info(f"  Birth Date: {metadata.get('PatientBirthDate', 'N/A')}")
    logger.info(f"  Sex: {metadata.get('PatientSex', 'N/A')}")

    logger.info("\nStudy Information:")
    logger.info(f"  Date: {metadata.get('StudyDate', 'N/A')}")
    logger.info(f"  Time: {metadata.get('StudyTime', 'N/A')}")
    logger.info(f"  Description: {metadata.get('StudyDescription', 'N/A')}")

    logger.info("\nSeries Information:")
    logger.info(f"  Number: {metadata.get('SeriesNumber', 'N/A')}")
    logger.info(f"  Description: {metadata.get('SeriesDescription', 'N/A')}")
    logger.info(f"  Modality: {metadata.get('Modality', 'N/A')}")

    logger.info("\nImage Information:")
    logger.info(f"  Number of Slices: {metadata.get('NumSlices', 'N/A')}")
    logger.info(f"  Volume Shape: {metadata.get('VolumeShape', 'N/A')}")
    logger.info(
        f"  Rows x Columns: {metadata.get('Rows', 'N/A')} x {metadata.get('Columns', 'N/A')}"
    )
    logger.info(f"  Pixel Spacing: {metadata.get('PixelSpacing', 'N/A')}")
    logger.info(f"  Slice Thickness: {metadata.get('SliceThickness', 'N/A')}")
    logger.info(f"  Data Type: {metadata.get('DataType', 'N/A')}")

    logger.info("\nAcquisition Parameters:")
    logger.info(f"  Echo Time (TE): {metadata.get('EchoTime', 'N/A')}")
    logger.info(f"  Repetition Time (TR): {metadata.get('RepetitionTime', 'N/A')}")
    logger.info(f"  Flip Angle: {metadata.get('FlipAngle', 'N/A')}")
    logger.info(
        f"  Magnetic Field Strength: {metadata.get('MagneticFieldStrength', 'N/A')}"
    )

    logger.info(f"\n{'=' * 60}\n")

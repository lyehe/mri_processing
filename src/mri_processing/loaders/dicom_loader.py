"""Refactored DICOM loader following SOLID principles."""

from concurrent.futures import ThreadPoolExecutor, as_completed
from pathlib import Path
from typing import Any, Protocol

import numpy as np
import pydicom
from pydicom.dataset import FileDataset

from mri_processing.logging_config import get_logger

logger = get_logger(__name__)


class DicomFileReaderProtocol(Protocol):
    """Protocol for DICOM file readers.
    
    Dependency Inversion Principle: Depend on abstractions.
    """

    def read_file(self, filepath: Path) -> tuple[FileDataset | None, np.ndarray | None]:
        """Read a DICOM file.
        
        :param filepath: Path to DICOM file
        :return: Tuple of (dataset, pixel_array)
        """
        ...


class DicomFileReader:
    """Reads individual DICOM files.
    
    Single Responsibility: Handle DICOM file I/O.
    """

    def read_file(self, filepath: Path) -> tuple[FileDataset | None, np.ndarray | None]:
        """Read a DICOM file and return dataset and pixel array.
        
        :param filepath: Path to DICOM file
        :return: Tuple of (dataset, pixel_array) or (None, None) on error
        """
        try:
            ds = pydicom.dcmread(str(filepath))
            pixel_array = ds.pixel_array
            return ds, pixel_array
        except Exception as e:
            logger.warning(f"Error loading {filepath.name}: {e}")
            return None, None


class DicomSeriesSorter:
    """Sorts DICOM slices into correct order.
    
    Single Responsibility: Sort DICOM slices by position/instance number.
    """

    def get_sort_key(self, dataset: FileDataset) -> float:
        """Get sorting key for a DICOM dataset.
        
        :param dataset: DICOM dataset
        :return: Sort key value
        """
        if hasattr(dataset, "InstanceNumber") and dataset.InstanceNumber is not None:
            return float(dataset.InstanceNumber)
        
        if hasattr(dataset, "SliceLocation") and dataset.SliceLocation is not None:
            return float(dataset.SliceLocation)
        
        if hasattr(dataset, "ImagePositionPatient") and dataset.ImagePositionPatient is not None:
            return float(dataset.ImagePositionPatient[2])
        
        return 0.0

    def sort_slices(
        self,
        slices_data: list[dict[str, Any]]
    ) -> list[dict[str, Any]]:
        """Sort DICOM slices by position.
        
        :param slices_data: List of slice dictionaries
        :return: Sorted list
        """
        return sorted(slices_data, key=lambda item: self.get_sort_key(item["dataset"]))


class ShapeFilter:
    """Filters DICOM slices by shape consistency.
    
    Single Responsibility: Handle shape filtering and validation.
    """

    def analyze_shapes(
        self,
        slices_data: list[dict[str, Any]]
    ) -> dict[tuple[int, ...], int]:
        """Analyze shapes in slice data.
        
        :param slices_data: List of slice dictionaries
        :return: Dictionary mapping shapes to counts
        """
        shapes: dict[tuple[int, ...], int] = {}
        for item in slices_data:
            shape = item["pixel_array"].shape
            shapes[shape] = shapes.get(shape, 0) + 1
        return shapes

    def find_most_common_shape(
        self,
        shape_counts: dict[tuple[int, ...], int]
    ) -> tuple[int, ...] | None:
        """Find the most common shape.
        
        :param shape_counts: Dictionary mapping shapes to counts
        :return: Most common shape or None
        """
        if not shape_counts:
            return None
        return max(shape_counts.items(), key=lambda x: x[1])[0]

    def filter_by_shape(
        self,
        slices_data: list[dict[str, Any]],
        target_shape: tuple[int, ...]
    ) -> list[dict[str, Any]]:
        """Filter slices to only include target shape.
        
        :param slices_data: List of slice dictionaries
        :param target_shape: Target shape to keep
        :return: Filtered list
        """
        return [
            item for item in slices_data
            if item["pixel_array"].shape == target_shape
        ]

    def apply_shape_filtering(
        self,
        slices_data: list[dict[str, Any]],
        verbose: bool = True
    ) -> list[dict[str, Any]]:
        """Apply shape filtering if needed.
        
        :param slices_data: List of slice dictionaries
        :param verbose: Whether to log information
        :return: Filtered list
        """
        shape_counts = self.analyze_shapes(slices_data)
        
        if len(shape_counts) <= 1:
            return slices_data

        most_common_shape = self.find_most_common_shape(shape_counts)
        if most_common_shape is None:
            return slices_data

        if verbose:
            logger.info(f"Found {len(shape_counts)} different image shapes:")
            for shape, count in sorted(shape_counts.items(), key=lambda x: -x[1]):
                logger.info(f"  {shape}: {count} files")
            logger.info(f"Using most common shape: {most_common_shape}")

        filtered = self.filter_by_shape(slices_data, most_common_shape)

        if verbose:
            skipped = len(slices_data) - len(filtered)
            if skipped > 0:
                logger.info(f"Skipped {skipped} files with different shapes")

        return filtered


class VolumeAssembler:
    """Assembles 3D volumes from 2D slices.
    
    Single Responsibility: Create 3D volumes from slice data.
    """

    def assemble_volume(
        self,
        slices_data: list[dict[str, Any]]
    ) -> np.ndarray:
        """Assemble slices into 3D volume.
        
        :param slices_data: Sorted list of slice dictionaries
        :return: 3D numpy array
        """
        pixel_arrays = [item["pixel_array"] for item in slices_data]
        return np.stack(pixel_arrays, axis=0)


class MetadataExtractor:
    """Extracts metadata from DICOM datasets.
    
    Single Responsibility: Extract and organize DICOM metadata.
    """

    def extract_basic_metadata(self, dataset: FileDataset) -> dict[str, Any]:
        """Extract basic metadata from DICOM dataset.
        
        :param dataset: DICOM dataset
        :return: Metadata dictionary
        """
        return {
            "PatientName": str(getattr(dataset, "PatientName", "Unknown")),
            "PatientID": str(getattr(dataset, "PatientID", "Unknown")),
            "PatientBirthDate": str(getattr(dataset, "PatientBirthDate", "Unknown")),
            "PatientSex": str(getattr(dataset, "PatientSex", "Unknown")),
            "StudyDate": str(getattr(dataset, "StudyDate", "Unknown")),
            "StudyTime": str(getattr(dataset, "StudyTime", "Unknown")),
            "StudyDescription": str(getattr(dataset, "StudyDescription", "Unknown")),
            "StudyInstanceUID": str(getattr(dataset, "StudyInstanceUID", "Unknown")),
            "SeriesNumber": getattr(dataset, "SeriesNumber", "Unknown"),
            "SeriesDescription": str(getattr(dataset, "SeriesDescription", "Unknown")),
            "SeriesInstanceUID": str(getattr(dataset, "SeriesInstanceUID", "Unknown")),
            "Modality": str(getattr(dataset, "Modality", "Unknown")),
        }

    def extract_image_metadata(self, dataset: FileDataset) -> dict[str, Any]:
        """Extract image-specific metadata.
        
        :param dataset: DICOM dataset
        :return: Metadata dictionary
        """
        return {
            "InstanceNumber": getattr(dataset, "InstanceNumber", None),
            "SliceLocation": getattr(dataset, "SliceLocation", None),
            "ImagePositionPatient": getattr(dataset, "ImagePositionPatient", None),
            "ImageOrientationPatient": getattr(dataset, "ImageOrientationPatient", None),
            "PixelSpacing": getattr(dataset, "PixelSpacing", None),
            "SliceThickness": getattr(dataset, "SliceThickness", None),
            "Rows": getattr(dataset, "Rows", None),
            "Columns": getattr(dataset, "Columns", None),
        }

    def extract_acquisition_metadata(self, dataset: FileDataset) -> dict[str, Any]:
        """Extract acquisition parameters.
        
        :param dataset: DICOM dataset
        :return: Metadata dictionary
        """
        return {
            "EchoTime": getattr(dataset, "EchoTime", None),
            "RepetitionTime": getattr(dataset, "RepetitionTime", None),
            "FlipAngle": getattr(dataset, "FlipAngle", None),
            "MagneticFieldStrength": getattr(dataset, "MagneticFieldStrength", None),
        }

    def extract_all_metadata(self, dataset: FileDataset) -> dict[str, Any]:
        """Extract all metadata from DICOM dataset.
        
        :param dataset: DICOM dataset
        :return: Complete metadata dictionary
        """
        metadata = {}
        metadata.update(self.extract_basic_metadata(dataset))
        metadata.update(self.extract_image_metadata(dataset))
        metadata.update(self.extract_acquisition_metadata(dataset))
        return metadata

    def add_volume_metadata(
        self,
        metadata: dict[str, Any],
        volume: np.ndarray,
        num_slices: int,
        directory: Path
    ) -> dict[str, Any]:
        """Add volume-specific metadata.
        
        :param metadata: Existing metadata dictionary
        :param volume: 3D volume array
        :param num_slices: Number of slices
        :param directory: Source directory
        :return: Updated metadata dictionary
        """
        metadata["NumSlices"] = num_slices
        metadata["VolumeShape"] = volume.shape
        metadata["DataType"] = str(volume.dtype)
        metadata["Directory"] = str(directory)
        return metadata


class DirectoryResolver:
    """Resolves DICOM directory paths.
    
    Single Responsibility: Handle directory path resolution.
    """

    def resolve_dicom_directory(self, directory: Path) -> Path:
        """Resolve actual DICOM directory, checking for dicom subdirectory.
        
        :param directory: Base directory path
        :return: Path to directory containing DICOM files
        """
        dicom_subdir = directory / "dicom"
        if dicom_subdir.exists() and dicom_subdir.is_dir():
            logger.info(f"Found dicom subdirectory: {dicom_subdir}")
            return dicom_subdir
        return directory


class ParallelDicomLoader:
    """Loads DICOM files in parallel.
    
    Single Responsibility: Coordinate parallel file loading.
    """

    def __init__(self, file_reader: DicomFileReaderProtocol, workers: int = 4) -> None:
        """Initialize parallel loader.
        
        :param file_reader: File reader instance
        :param workers: Number of parallel workers
        """
        self.file_reader = file_reader
        self.workers = workers

    def load_files(
        self,
        filepaths: list[Path]
    ) -> list[dict[str, Any]]:
        """Load multiple DICOM files in parallel.
        
        :param filepaths: List of file paths to load
        :return: List of loaded slice dictionaries
        """
        slices_data = []

        with ThreadPoolExecutor(max_workers=self.workers) as executor:
            future_to_file = {
                executor.submit(self.file_reader.read_file, filepath): filepath
                for filepath in filepaths
            }

            for future in as_completed(future_to_file):
                filepath = future_to_file[future]
                dataset, pixel_array = future.result()

                if dataset is not None and pixel_array is not None:
                    slices_data.append({
                        "dataset": dataset,
                        "pixel_array": pixel_array,
                        "filepath": filepath
                    })

        return slices_data


class DicomSeriesLoader:
    """Main DICOM series loader coordinating all components.
    
    Single Responsibility: Orchestrate the loading pipeline.
    Open/Closed Principle: Can be extended by injecting different components.
    Dependency Inversion: Depends on abstractions (protocols).
    """

    def __init__(
        self,
        file_reader: DicomFileReaderProtocol | None = None,
        workers: int = 4
    ) -> None:
        """Initialize DICOM series loader.
        
        :param file_reader: File reader instance (uses default if None)
        :param workers: Number of parallel workers
        """
        self.directory_resolver = DirectoryResolver()
        self.file_reader = file_reader or DicomFileReader()
        self.parallel_loader = ParallelDicomLoader(self.file_reader, workers)
        self.sorter = DicomSeriesSorter()
        self.shape_filter = ShapeFilter()
        self.volume_assembler = VolumeAssembler()
        self.metadata_extractor = MetadataExtractor()

    def load_series(
        self,
        directory: Path,
        verbose: bool = True
    ) -> tuple[np.ndarray | None, dict[str, Any]]:
        """Load DICOM series from directory.
        
        :param directory: Path to directory containing DICOM files
        :param verbose: Whether to print progress information
        :return: Tuple of (3D numpy array, metadata dict)
        """
        directory = Path(directory)

        if not directory.exists():
            logger.error(f"Directory does not exist: {directory}")
            return None, {}

        directory = self.directory_resolver.resolve_dicom_directory(directory)

        filepaths = [f for f in directory.iterdir() if f.is_file()]
        if not filepaths:
            logger.error(f"No files found in {directory}")
            return None, {}

        if verbose:
            logger.info(f"Found {len(filepaths)} files in {directory.name}")
            logger.info(f"Loading with {self.parallel_loader.workers} parallel workers...")

        slices_data = self.parallel_loader.load_files(filepaths)

        if not slices_data:
            logger.error(f"No valid DICOM files loaded from {directory}")
            return None, {}

        if verbose:
            logger.info(f"Successfully loaded {len(slices_data)} DICOM files")

        slices_data = self.sorter.sort_slices(slices_data)
        slices_data = self.shape_filter.apply_shape_filtering(slices_data, verbose)

        if not slices_data:
            logger.error("No slices remaining after filtering")
            return None, {}

        volume = self.volume_assembler.assemble_volume(slices_data)
        
        first_dataset = slices_data[0]["dataset"]
        metadata = self.metadata_extractor.extract_all_metadata(first_dataset)
        metadata = self.metadata_extractor.add_volume_metadata(
            metadata, volume, len(slices_data), directory
        )

        if verbose:
            logger.info(f"Created 3D volume with shape: {volume.shape}")
            logger.info(f"Data type: {volume.dtype}")

        return volume, metadata


def load_dicom_series_parallel(
    directory: Path,
    workers: int = 4,
    verbose: bool = True
) -> tuple[np.ndarray | None, dict[str, Any]]:
    """Load DICOM series using refactored loader (backward compatible API).
    
    :param directory: Path to directory containing DICOM files
    :param workers: Number of parallel workers
    :param verbose: Whether to print progress information
    :return: Tuple of (3D numpy array, metadata dict)
    """
    loader = DicomSeriesLoader(workers=workers)
    return loader.load_series(directory, verbose)


def load_single_dicom(filepath: Path) -> tuple[FileDataset | None, np.ndarray | None]:
    """Load a single DICOM file (backward compatible API).
    
    :param filepath: Path to the DICOM file
    :return: Tuple of (pydicom dataset, pixel array) or (None, None) if loading fails
    """
    reader = DicomFileReader()
    return reader.read_file(filepath)


def resolve_dicom_directory(directory: Path) -> Path:
    """Resolve DICOM directory (backward compatible API).
    
    :param directory: Base directory path
    :return: Path to directory containing DICOM files
    """
    resolver = DirectoryResolver()
    return resolver.resolve_dicom_directory(directory)


def extract_metadata(dataset: FileDataset) -> dict[str, Any]:
    """Extract metadata from DICOM dataset (backward compatible API).
    
    :param dataset: DICOM dataset
    :return: Metadata dictionary
    """
    extractor = MetadataExtractor()
    return extractor.extract_all_metadata(dataset)


def print_metadata(metadata: dict[str, Any], title: str = "DICOM Metadata") -> None:
    """Print metadata in formatted way.
    
    :param metadata: Metadata dictionary
    :param title: Title for metadata section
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


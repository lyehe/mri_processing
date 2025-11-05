"""Tests for refactored DICOM loader."""

import numpy as np
from pathlib import Path
from unittest.mock import Mock

from mri_processing.loaders.dicom_loader import (
    DicomFileReader,
    DicomSeriesSorter,
    ShapeFilter,
    VolumeAssembler,
    MetadataExtractor,
    DirectoryResolver,
    DicomSeriesLoader,
)


class TestDicomFileReader:
    """Test suite for DicomFileReader."""

    def test_read_file_success(self, tmp_path, sample_dicom_dataset):
        """Test successfully reading DICOM file."""
        reader = DicomFileReader()
        
        # This test would require actual DICOM file
        # For now, we'll test the interface
        assert hasattr(reader, 'read_file')


class TestDicomSeriesSorter:
    """Test suite for DicomSeriesSorter."""

    def setup_method(self):
        """Set up test fixtures."""
        self.sorter = DicomSeriesSorter()

    def test_get_sort_key_instance_number(self):
        """Test getting sort key from instance number."""
        ds = Mock()
        ds.InstanceNumber = 5
        ds.SliceLocation = None
        ds.ImagePositionPatient = None
        
        key = self.sorter.get_sort_key(ds)
        assert key == 5.0

    def test_get_sort_key_slice_location(self):
        """Test getting sort key from slice location."""
        ds = Mock()
        ds.InstanceNumber = None
        ds.SliceLocation = 10.5
        ds.ImagePositionPatient = None
        
        key = self.sorter.get_sort_key(ds)
        assert key == 10.5

    def test_get_sort_key_image_position(self):
        """Test getting sort key from image position."""
        ds = Mock()
        ds.InstanceNumber = None
        ds.SliceLocation = None
        ds.ImagePositionPatient = [0.0, 0.0, 20.0]
        
        key = self.sorter.get_sort_key(ds)
        assert key == 20.0

    def test_get_sort_key_default(self):
        """Test getting default sort key."""
        ds = Mock()
        ds.InstanceNumber = None
        ds.SliceLocation = None
        ds.ImagePositionPatient = None
        
        key = self.sorter.get_sort_key(ds)
        assert key == 0.0

    def test_sort_slices(self):
        """Test sorting slices."""
        ds1 = Mock()
        ds1.InstanceNumber = 3
        ds1.SliceLocation = None
        ds1.ImagePositionPatient = None
        
        ds2 = Mock()
        ds2.InstanceNumber = 1
        ds2.SliceLocation = None
        ds2.ImagePositionPatient = None
        
        ds3 = Mock()
        ds3.InstanceNumber = 2
        ds3.SliceLocation = None
        ds3.ImagePositionPatient = None
        
        slices_data = [
            {"dataset": ds1, "pixel_array": np.zeros((10, 10)), "filepath": Path("1")},
            {"dataset": ds2, "pixel_array": np.zeros((10, 10)), "filepath": Path("2")},
            {"dataset": ds3, "pixel_array": np.zeros((10, 10)), "filepath": Path("3")},
        ]
        
        sorted_slices = self.sorter.sort_slices(slices_data)
        
        assert sorted_slices[0]["dataset"].InstanceNumber == 1
        assert sorted_slices[1]["dataset"].InstanceNumber == 2
        assert sorted_slices[2]["dataset"].InstanceNumber == 3


class TestShapeFilter:
    """Test suite for ShapeFilter."""

    def setup_method(self):
        """Set up test fixtures."""
        self.filter = ShapeFilter()

    def test_analyze_shapes(self):
        """Test analyzing shapes in slice data."""
        slices_data = [
            {"pixel_array": np.zeros((10, 10))},
            {"pixel_array": np.zeros((10, 10))},
            {"pixel_array": np.zeros((20, 20))},
        ]
        
        shape_counts = self.filter.analyze_shapes(slices_data)
        
        assert shape_counts[(10, 10)] == 2
        assert shape_counts[(20, 20)] == 1

    def test_find_most_common_shape(self):
        """Test finding most common shape."""
        shape_counts = {
            (10, 10): 5,
            (20, 20): 2,
            (15, 15): 8,
        }
        
        most_common = self.filter.find_most_common_shape(shape_counts)
        
        assert most_common == (15, 15)

    def test_find_most_common_shape_empty(self):
        """Test finding most common shape with empty dict."""
        shape_counts = {}
        
        most_common = self.filter.find_most_common_shape(shape_counts)
        
        assert most_common is None

    def test_filter_by_shape(self):
        """Test filtering slices by shape."""
        slices_data = [
            {"pixel_array": np.zeros((10, 10))},
            {"pixel_array": np.zeros((10, 10))},
            {"pixel_array": np.zeros((20, 20))},
        ]
        
        filtered = self.filter.filter_by_shape(slices_data, (10, 10))
        
        assert len(filtered) == 2

    def test_apply_shape_filtering_single_shape(self):
        """Test applying shape filtering with single shape."""
        slices_data = [
            {"pixel_array": np.zeros((10, 10))},
            {"pixel_array": np.zeros((10, 10))},
        ]
        
        filtered = self.filter.apply_shape_filtering(slices_data, verbose=False)
        
        assert len(filtered) == 2

    def test_apply_shape_filtering_multiple_shapes(self):
        """Test applying shape filtering with multiple shapes."""
        slices_data = [
            {"pixel_array": np.zeros((10, 10))},
            {"pixel_array": np.zeros((10, 10))},
            {"pixel_array": np.zeros((20, 20))},
        ]
        
        filtered = self.filter.apply_shape_filtering(slices_data, verbose=False)
        
        assert len(filtered) == 2


class TestVolumeAssembler:
    """Test suite for VolumeAssembler."""

    def test_assemble_volume(self):
        """Test assembling volume from slices."""
        assembler = VolumeAssembler()
        
        slices_data = [
            {"pixel_array": np.ones((10, 20)) * 1},
            {"pixel_array": np.ones((10, 20)) * 2},
            {"pixel_array": np.ones((10, 20)) * 3},
        ]
        
        volume = assembler.assemble_volume(slices_data)
        
        assert volume.shape == (3, 10, 20)
        assert volume[0, 0, 0] == 1
        assert volume[1, 0, 0] == 2
        assert volume[2, 0, 0] == 3


class TestMetadataExtractor:
    """Test suite for MetadataExtractor."""

    def setup_method(self):
        """Set up test fixtures."""
        self.extractor = MetadataExtractor()

    def test_extract_basic_metadata(self, sample_dicom_dataset):
        """Test extracting basic metadata."""
        metadata = self.extractor.extract_basic_metadata(sample_dicom_dataset)
        
        assert metadata["PatientName"] == "Test Patient"
        assert metadata["PatientID"] == "12345"
        assert metadata["SeriesDescription"] == "Test Series"
        assert metadata["Modality"] == "MR"

    def test_extract_image_metadata(self, sample_dicom_dataset):
        """Test extracting image metadata."""
        metadata = self.extractor.extract_image_metadata(sample_dicom_dataset)
        
        assert metadata["InstanceNumber"] == 1
        assert metadata["SliceLocation"] == 0.0
        assert metadata["PixelSpacing"] == [1.0, 1.0]
        assert metadata["SliceThickness"] == 2.0

    def test_extract_acquisition_metadata(self, sample_dicom_dataset):
        """Test extracting acquisition metadata."""
        metadata = self.extractor.extract_acquisition_metadata(sample_dicom_dataset)
        
        assert metadata["EchoTime"] == 30
        assert metadata["RepetitionTime"] == 3000
        assert metadata["FlipAngle"] == 90
        assert metadata["MagneticFieldStrength"] == 3.0

    def test_extract_all_metadata(self, sample_dicom_dataset):
        """Test extracting all metadata."""
        metadata = self.extractor.extract_all_metadata(sample_dicom_dataset)
        
        assert "PatientName" in metadata
        assert "InstanceNumber" in metadata
        assert "EchoTime" in metadata

    def test_add_volume_metadata(self):
        """Test adding volume metadata."""
        metadata = {}
        volume = np.zeros((10, 256, 256))
        directory = Path("/test/dir")
        
        metadata = self.extractor.add_volume_metadata(
            metadata, volume, 10, directory
        )
        
        assert metadata["NumSlices"] == 10
        assert metadata["VolumeShape"] == (10, 256, 256)
        assert metadata["DataType"] == "float64"
        assert str(directory) in metadata["Directory"]


class TestDirectoryResolver:
    """Test suite for DirectoryResolver."""

    def test_resolve_dicom_directory_with_subdir(self, tmp_path):
        """Test resolving directory with dicom subdirectory."""
        resolver = DirectoryResolver()
        
        base_dir = tmp_path / "series"
        dicom_dir = base_dir / "dicom"
        dicom_dir.mkdir(parents=True)
        
        resolved = resolver.resolve_dicom_directory(base_dir)
        
        assert resolved == dicom_dir

    def test_resolve_dicom_directory_without_subdir(self, tmp_path):
        """Test resolving directory without dicom subdirectory."""
        resolver = DirectoryResolver()
        
        base_dir = tmp_path / "series"
        base_dir.mkdir()
        
        resolved = resolver.resolve_dicom_directory(base_dir)
        
        assert resolved == base_dir


class TestDicomSeriesLoader:
    """Test suite for DicomSeriesLoader."""

    def test_initialization(self):
        """Test initializing DICOM series loader."""
        loader = DicomSeriesLoader(workers=4)
        
        assert loader.directory_resolver is not None
        assert loader.file_reader is not None
        assert loader.parallel_loader is not None
        assert loader.sorter is not None
        assert loader.shape_filter is not None
        assert loader.volume_assembler is not None
        assert loader.metadata_extractor is not None

    def test_initialization_custom_reader(self):
        """Test initializing with custom reader."""
        custom_reader = Mock()
        loader = DicomSeriesLoader(file_reader=custom_reader)
        
        assert loader.file_reader == custom_reader


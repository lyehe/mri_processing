"""Pytest configuration and fixtures."""

import numpy as np
import pytest
from unittest.mock import Mock


@pytest.fixture
def sample_volume() -> np.ndarray:
    """Create sample 3D volume for testing.
    
    :return: 3D numpy array
    """
    return np.random.rand(10, 20, 30) * 100


@pytest.fixture
def sample_metadata() -> dict:
    """Create sample DICOM metadata for testing.
    
    :return: Metadata dictionary
    """
    return {
        "PatientName": "Test Patient",
        "PatientID": "12345",
        "SeriesDescription": "Test Series",
        "PixelSpacing": [1.0, 1.0],
        "SliceThickness": 2.0,
        "Rows": 256,
        "Columns": 256,
        "NumSlices": 10,
        "VolumeShape": (10, 256, 256),
    }


@pytest.fixture
def mock_viewer():
    """Create mock napari viewer.
    
    :return: Mock viewer object
    """
    viewer = Mock()
    viewer.layers = Mock()
    viewer.layers.__iter__ = Mock(return_value=iter([]))
    viewer.layers.selection = Mock()
    viewer.layers.selection.events = Mock()
    viewer.layers.events = Mock()
    viewer.layers.events.inserted = Mock()
    viewer.layers.events.removed = Mock()
    return viewer


@pytest.fixture
def mock_layer():
    """Create mock napari layer.
    
    :return: Mock layer object
    """
    layer = Mock()
    layer.name = "Test Layer"
    layer.data = np.random.rand(10, 20, 30)
    layer.scale = [1.0, 1.0, 1.0]
    layer.translate = [0.0, 0.0, 0.0]
    layer.visible = True
    layer.experimental_clipping_planes = []
    return layer


@pytest.fixture
def mock_volume_layer():
    """Create mock volume layer.
    
    :return: Mock volume layer
    """
    layer = Mock()
    layer.name = "Volume Layer"
    layer.data = np.random.rand(10, 20, 30)
    layer.scale = [1.0, 1.0, 1.0]
    layer.translate = [0.0, 0.0, 0.0]
    layer.visible = True
    layer.contrast_limits = (0, 100)
    layer.rendering = "mip"
    layer.opacity = 1.0
    layer.attenuation = 0.5
    return layer


@pytest.fixture
def sample_dicom_dataset():
    """Create sample DICOM dataset.
    
    :return: Mock DICOM dataset
    """
    ds = Mock()
    ds.PatientName = "Test Patient"
    ds.PatientID = "12345"
    ds.PatientBirthDate = "19800101"
    ds.PatientSex = "M"
    ds.StudyDate = "20240101"
    ds.StudyTime = "120000"
    ds.StudyDescription = "Test Study"
    ds.StudyInstanceUID = "1.2.3.4.5"
    ds.SeriesNumber = 1
    ds.SeriesDescription = "Test Series"
    ds.SeriesInstanceUID = "1.2.3.4.5.6"
    ds.Modality = "MR"
    ds.InstanceNumber = 1
    ds.SliceLocation = 0.0
    ds.ImagePositionPatient = [0.0, 0.0, 0.0]
    ds.ImageOrientationPatient = [1.0, 0.0, 0.0, 0.0, 1.0, 0.0]
    ds.PixelSpacing = [1.0, 1.0]
    ds.SliceThickness = 2.0
    ds.Rows = 256
    ds.Columns = 256
    ds.EchoTime = 30
    ds.RepetitionTime = 3000
    ds.FlipAngle = 90
    ds.MagneticFieldStrength = 3.0
    ds.pixel_array = np.random.randint(0, 4096, (256, 256), dtype=np.uint16)
    return ds


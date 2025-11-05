"""Tests for ClippingPlaneCalculator."""

import numpy as np

from mri_processing.utils.clipping_plane_calculator import ClippingPlaneCalculator


class TestClippingPlaneCalculator:
    """Test suite for ClippingPlaneCalculator."""

    def setup_method(self):
        """Set up test fixtures."""
        self.calculator = ClippingPlaneCalculator()

    def test_calculate_plane_normal_x(self):
        """Test calculating normal for X plane."""
        normal = self.calculator.calculate_plane_normal(0)
        assert normal == [1.0, 0.0, 0.0]

    def test_calculate_plane_normal_y(self):
        """Test calculating normal for Y plane."""
        normal = self.calculator.calculate_plane_normal(1)
        assert normal == [0.0, 1.0, 0.0]

    def test_calculate_plane_normal_z(self):
        """Test calculating normal for Z plane."""
        normal = self.calculator.calculate_plane_normal(2)
        assert normal == [0.0, 0.0, 1.0]

    def test_calculate_plane_position_x(self):
        """Test calculating position for X plane."""
        position = self.calculator.calculate_plane_position(
            plane_idx=0,
            slider_value=50,
            scale=[2.0, 1.0, 1.0],
            translate=[10.0, 0.0, 0.0]
        )
        assert position == [110.0, 0.0, 0.0]

    def test_calculate_plane_position_y(self):
        """Test calculating position for Y plane."""
        position = self.calculator.calculate_plane_position(
            plane_idx=1,
            slider_value=30,
            scale=[1.0, 1.5, 1.0],
            translate=[0.0, 5.0, 0.0]
        )
        assert position == [0.0, 50.0, 0.0]

    def test_calculate_plane_position_z(self):
        """Test calculating position for Z plane."""
        position = self.calculator.calculate_plane_position(
            plane_idx=2,
            slider_value=100,
            scale=[1.0, 1.0, 0.5],
            translate=[0.0, 0.0, 20.0]
        )
        assert position == [0.0, 0.0, 70.0]

    def test_create_clipping_plane_dict(self):
        """Test creating complete clipping plane dictionary."""
        plane = self.calculator.create_clipping_plane_dict(
            plane_idx=1,
            slider_value=25,
            scale=[1.0, 2.0, 1.0],
            translate=[0.0, 0.0, 0.0]
        )
        
        assert "position" in plane
        assert "normal" in plane
        assert plane["position"] == [0.0, 50.0, 0.0]
        assert plane["normal"] == [0.0, 1.0, 0.0]

    def test_get_axis_name(self):
        """Test getting axis names."""
        assert self.calculator.get_axis_name(0) == "X"
        assert self.calculator.get_axis_name(1) == "Y"
        assert self.calculator.get_axis_name(2) == "Z"

    def test_calculate_slider_range_for_surface(self):
        """Test calculating slider range for surface layer."""
        vertices = np.array([
            [10.0, 20.0, 30.0],
            [15.0, 25.0, 35.0],
            [5.0, 15.0, 25.0],
        ])
        
        min_val, max_val, mid_val = self.calculator.calculate_slider_range_for_surface(
            vertices, plane_idx=0
        )
        
        assert min_val == 5
        assert max_val == 15
        assert mid_val == 10

    def test_calculate_slider_range_for_surface_empty(self):
        """Test calculating slider range for empty surface."""
        vertices = np.array([])
        
        min_val, max_val, mid_val = self.calculator.calculate_slider_range_for_surface(
            vertices, plane_idx=0
        )
        
        assert min_val == 0
        assert max_val == 100
        assert mid_val == 50

    def test_calculate_slider_range_for_volume(self):
        """Test calculating slider range for volume layer."""
        shape = (50, 100, 80)
        
        min_val, max_val, mid_val = self.calculator.calculate_slider_range_for_volume(
            shape, plane_idx=1
        )
        
        assert min_val == 0
        assert max_val == 99
        assert mid_val == 50

    def test_calculate_slider_range_for_volume_invalid_shape(self):
        """Test calculating slider range for invalid volume shape."""
        shape = (10, 20)  # 2D, not 3D
        
        min_val, max_val, mid_val = self.calculator.calculate_slider_range_for_volume(
            shape, plane_idx=0
        )
        
        assert min_val == 0
        assert max_val == 100
        assert mid_val == 50


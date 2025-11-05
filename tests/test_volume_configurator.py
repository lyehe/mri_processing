"""Tests for VolumeConfigurator."""

import numpy as np
from unittest.mock import Mock

from mri_processing.utils.volume_configurator import VolumeConfigurator


class TestVolumeConfigurator:
    """Test suite for VolumeConfigurator."""

    def setup_method(self):
        """Set up test fixtures."""
        self.configurator = VolumeConfigurator()

    def test_initialization_defaults(self):
        """Test initialization with default values."""
        configurator = VolumeConfigurator()
        
        assert configurator.contrast_percentile_min == 0.05
        assert configurator.contrast_percentile_max == 0.95
        assert configurator.default_rendering == "attenuated_mip"
        assert configurator.default_attenuation == 0.5
        assert configurator.default_opacity == 1.0

    def test_initialization_custom(self):
        """Test initialization with custom values."""
        configurator = VolumeConfigurator(
            contrast_percentile_min=0.1,
            contrast_percentile_max=0.9,
            default_rendering="mip",
            default_attenuation=0.3,
            default_opacity=0.8
        )
        
        assert configurator.contrast_percentile_min == 0.1
        assert configurator.contrast_percentile_max == 0.9
        assert configurator.default_rendering == "mip"
        assert configurator.default_attenuation == 0.3
        assert configurator.default_opacity == 0.8

    def test_calculate_contrast_limits_success(self):
        """Test successfully calculating contrast limits."""
        data = np.array([0, 10, 20, 30, 40, 50, 60, 70, 80, 90, 100])
        
        limits = self.configurator.calculate_contrast_limits(data)
        
        assert limits is not None
        min_val, max_val = limits
        
        # 5% to 95% of 0-100 range
        expected_min = 0 + 0.05 * 100
        expected_max = 0 + 0.95 * 100
        
        assert abs(min_val - expected_min) < 0.1
        assert abs(max_val - expected_max) < 0.1

    def test_calculate_contrast_limits_no_methods(self):
        """Test calculating contrast limits with invalid data."""
        data = "not an array"
        
        limits = self.configurator.calculate_contrast_limits(data)
        
        assert limits is None

    def test_configure_volume_layer_success(self, mock_volume_layer):
        """Test successfully configuring volume layer."""
        success = self.configurator.configure_volume_layer(mock_volume_layer)
        
        assert success is True
        assert hasattr(mock_volume_layer, 'contrast_limits')
        assert mock_volume_layer.rendering == "attenuated_mip"
        assert mock_volume_layer.attenuation == 0.5
        assert mock_volume_layer.opacity == 1.0

    def test_configure_volume_layer_no_data(self):
        """Test configuring layer without data."""
        layer = Mock(spec=[])
        
        success = self.configurator.configure_volume_layer(layer)
        
        assert success is False

    def test_configure_volume_layer_tuple_data(self):
        """Test configuring layer with tuple data (surface)."""
        layer = Mock()
        layer.data = (np.zeros((100, 3)), np.zeros((50, 3)))
        
        success = self.configurator.configure_volume_layer(layer)
        
        assert success is False

    def test_configure_volume_layer_2d_data(self):
        """Test configuring layer with 2D data."""
        layer = Mock()
        layer.data = np.zeros((20, 30))
        
        success = self.configurator.configure_volume_layer(layer)
        
        assert success is False

    def test_create_slice_layer_config_no_limits(self):
        """Test creating slice layer config without contrast limits."""
        config = self.configurator.create_slice_layer_config()
        
        assert config["colormap"] == "gray"
        assert config["blending"] == "translucent"
        assert config["opacity"] == 1.0
        assert config["rendering"] == "attenuated_mip"
        assert "contrast_limits" not in config

    def test_create_slice_layer_config_with_limits(self):
        """Test creating slice layer config with contrast limits."""
        contrast_limits = (10.0, 90.0)
        config = self.configurator.create_slice_layer_config(contrast_limits)
        
        assert config["colormap"] == "gray"
        assert config["blending"] == "translucent"
        assert config["opacity"] == 1.0
        assert config["rendering"] == "attenuated_mip"
        assert config["contrast_limits"] == contrast_limits


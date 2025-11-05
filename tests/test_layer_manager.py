"""Tests for LayerManager and LayerFilter."""

import numpy as np
from unittest.mock import Mock

from mri_processing.utils.layer_manager import LayerFilter, LayerManager


class TestLayerFilter:
    """Test suite for LayerFilter."""

    def setup_method(self):
        """Set up test fixtures."""
        self.filter = LayerFilter()

    def test_is_slice_layer_in_dict(self):
        """Test identifying slice layer by dictionary."""
        layer = Mock()
        layer.name = "Slice_X"
        slice_layers = {"Slice_X": layer}
        
        assert self.filter.is_slice_layer(layer, slice_layers) is True

    def test_is_slice_layer_by_name(self):
        """Test identifying slice layer by name pattern."""
        layer = Mock()
        layer.name = "Slice_Y"
        slice_layers = {}
        
        assert self.filter.is_slice_layer(layer, slice_layers) is True

    def test_is_not_slice_layer(self):
        """Test identifying non-slice layer."""
        layer = Mock()
        layer.name = "Volume"
        slice_layers = {}
        
        assert self.filter.is_slice_layer(layer, slice_layers) is False

    def test_supports_clipping_planes_true(self):
        """Test layer that supports clipping planes."""
        layer = Mock()
        layer.experimental_clipping_planes = []
        
        assert self.filter.supports_clipping_planes(layer) is True

    def test_supports_clipping_planes_false(self):
        """Test layer that doesn't support clipping planes."""
        layer = Mock(spec=[])
        
        assert self.filter.supports_clipping_planes(layer) is False

    def test_is_volume_layer_true(self):
        """Test identifying volume layer."""
        layer = Mock()
        layer.data = np.zeros((10, 20, 30))
        
        assert self.filter.is_volume_layer(layer) is True

    def test_is_volume_layer_tuple(self):
        """Test identifying surface layer (tuple data)."""
        layer = Mock()
        layer.data = (np.zeros((100, 3)), np.zeros((50, 3)))
        
        assert self.filter.is_volume_layer(layer) is False

    def test_is_volume_layer_2d(self):
        """Test identifying 2D layer."""
        layer = Mock()
        layer.data = np.zeros((20, 30))
        
        assert self.filter.is_volume_layer(layer) is False

    def test_is_volume_layer_no_data(self):
        """Test layer without data attribute."""
        layer = Mock(spec=[])
        
        assert self.filter.is_volume_layer(layer) is False

    def test_get_clippable_layers(self):
        """Test getting clippable layers."""
        viewer = Mock()
        
        layer1 = Mock()
        layer1.name = "Volume"
        layer1.experimental_clipping_planes = []
        layer1.visible = True
        
        layer2 = Mock()
        layer2.name = "Slice_X"
        
        layer3 = Mock()
        layer3.name = "Surface"
        layer3.experimental_clipping_planes = []
        layer3.visible = False
        
        viewer.layers = [layer1, layer2, layer3]
        slice_layers = {"Slice_X": layer2}
        
        # All clippable layers (including invisible)
        layers = self.filter.get_clippable_layers(viewer, slice_layers, visible_only=False)
        assert len(layers) == 2
        assert layer1 in layers
        assert layer3 in layers
        
        # Only visible clippable layers
        layers = self.filter.get_clippable_layers(viewer, slice_layers, visible_only=True)
        assert len(layers) == 1
        assert layer1 in layers

    def test_get_volume_layers(self):
        """Test getting volume layers."""
        viewer = Mock()
        
        layer1 = Mock()
        layer1.name = "Volume"
        layer1.data = np.zeros((10, 20, 30))
        
        layer2 = Mock()
        layer2.name = "Slice_X"
        
        layer3 = Mock()
        layer3.name = "Surface"
        layer3.data = (np.zeros((100, 3)), np.zeros((50, 3)))
        
        viewer.layers = [layer1, layer2, layer3]
        slice_layers = {"Slice_X": layer2}
        
        layers = self.filter.get_volume_layers(viewer, slice_layers)
        assert len(layers) == 1
        assert layer1 in layers


class TestLayerManager:
    """Test suite for LayerManager."""

    def setup_method(self):
        """Set up test fixtures."""
        self.manager = LayerManager()

    def test_get_layer_transform_with_attributes(self):
        """Test getting layer transform with scale and translate."""
        layer = Mock()
        layer.scale = [2.0, 1.5, 1.0]
        layer.translate = [10.0, 5.0, 0.0]
        
        scale, translate = self.manager.get_layer_transform(layer)
        
        assert scale == [2.0, 1.5, 1.0]
        assert translate == [10.0, 5.0, 0.0]

    def test_get_layer_transform_defaults(self):
        """Test getting layer transform with defaults."""
        layer = Mock(spec=[])
        
        scale, translate = self.manager.get_layer_transform(layer)
        
        assert scale == [1.0, 1.0, 1.0]
        assert translate == [0.0, 0.0, 0.0]

    def test_apply_clipping_plane_success(self):
        """Test successfully applying clipping plane."""
        layer = Mock()
        layer.experimental_clipping_planes = []
        
        config = {
            "position": [0.0, 50.0, 0.0],
            "normal": [0.0, 1.0, 0.0]
        }
        
        success = self.manager.apply_clipping_plane(layer, config)
        
        assert success is True
        assert layer.experimental_clipping_planes == [config]

    def test_apply_clipping_plane_no_support(self):
        """Test applying clipping plane to unsupported layer."""
        layer = Mock(spec=[])
        
        config = {
            "position": [0.0, 50.0, 0.0],
            "normal": [0.0, 1.0, 0.0]
        }
        
        success = self.manager.apply_clipping_plane(layer, config)
        
        assert success is False

    def test_apply_clipping_plane_exception(self):
        """Test handling exception when applying clipping plane."""
        layer = Mock()
        # Make setting experimental_clipping_planes raise an exception
        type(layer).experimental_clipping_planes = property(
            fget=lambda self: [],
            fset=lambda self, value: (_ for _ in ()).throw(Exception("Error"))
        )
        
        config = {
            "position": [0.0, 50.0, 0.0],
            "normal": [0.0, 1.0, 0.0]
        }
        
        success = self.manager.apply_clipping_plane(layer, config)
        
        assert success is False

    def test_reset_clipping_plane_success(self):
        """Test successfully resetting clipping plane."""
        layer = Mock()
        layer.experimental_clipping_planes = [{"position": [0, 0, 0], "normal": [1, 0, 0]}]
        
        success = self.manager.reset_clipping_plane(layer)
        
        assert success is True
        assert layer.experimental_clipping_planes == []

    def test_reset_clipping_plane_no_support(self):
        """Test resetting clipping plane on unsupported layer."""
        layer = Mock(spec=[])
        
        success = self.manager.reset_clipping_plane(layer)
        
        assert success is False

    def test_find_layer_by_name_found(self):
        """Test finding layer by name."""
        viewer = Mock()
        
        layer1 = Mock()
        layer1.name = "Volume"
        
        layer2 = Mock()
        layer2.name = "Surface"
        
        viewer.layers = [layer1, layer2]
        
        found = self.manager.find_layer_by_name(viewer, "Surface")
        
        assert found == layer2

    def test_find_layer_by_name_not_found(self):
        """Test finding non-existent layer."""
        viewer = Mock()
        
        layer1 = Mock()
        layer1.name = "Volume"
        
        viewer.layers = [layer1]
        
        found = self.manager.find_layer_by_name(viewer, "Missing")
        
        assert found is None


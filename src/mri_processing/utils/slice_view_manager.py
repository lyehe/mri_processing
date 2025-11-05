"""Slice view management for 3D visualization."""

from typing import Any

import numpy as np

from mri_processing.logging_config import get_logger
from mri_processing.utils.layer_manager import ViewerProtocol, LayerManager
from mri_processing.utils.volume_configurator import VolumeConfigurator

logger = get_logger(__name__)


class SliceExtractor:
    """Extracts 2D slices from 3D volumes.
    
    Single Responsibility: Extract and prepare slice data.
    """

    def __init__(self) -> None:
        """Initialize slice extractor."""
        self.axis_names = ["X", "Y", "Z"]

    def extract_slice_volume(
        self,
        volume: np.ndarray,
        axis: int,
        position: int
    ) -> np.ndarray | None:
        """Extract 2D slice as a thin 3D volume for proper positioning.
        
        :param volume: 3D volume data
        :param axis: Axis to slice along (0=X, 1=Y, 2=Z)
        :param position: Position along axis
        :return: Thin 3D volume or None if invalid
        """
        if not hasattr(volume, "shape") or len(volume.shape) < 3:
            return None

        if position < 0 or position >= volume.shape[axis]:
            return None

        try:
            if axis == 0:
                slice_data_2d = volume[position, :, :]
                return slice_data_2d.reshape(1, slice_data_2d.shape[0], slice_data_2d.shape[1])
            elif axis == 1:
                slice_data_2d = volume[:, position, :]
                return slice_data_2d.reshape(slice_data_2d.shape[0], 1, slice_data_2d.shape[1])
            else:
                slice_data_2d = volume[:, :, position]
                return slice_data_2d.reshape(slice_data_2d.shape[0], slice_data_2d.shape[1], 1)
        except Exception as e:
            logger.warning(f"Failed to extract slice: {e}")
            return None

    def calculate_slice_transform(
        self,
        axis: int,
        position: int,
        source_scale: list[float],
        source_translate: list[float]
    ) -> tuple[list[float], list[float]]:
        """Calculate scale and translation for slice positioning.
        
        :param axis: Axis to slice along (0=X, 1=Y, 2=Z)
        :param position: Position along axis
        :param source_scale: Source volume scale
        :param source_translate: Source volume translation
        :return: Tuple of (scale, translate) for slice
        """
        scale = list(source_scale)
        translate = list(source_translate)
        translate[axis] = source_translate[axis] + position * source_scale[axis]
        return scale, translate


class SliceViewManager:
    """Manages 2D slice views for 3D visualization.
    
    Single Responsibility: Coordinate slice view creation and updates.
    """

    def __init__(
        self,
        viewer: ViewerProtocol,
        layer_manager: LayerManager,
        volume_configurator: VolumeConfigurator
    ) -> None:
        """Initialize slice view manager.
        
        :param viewer: Viewer instance
        :param layer_manager: Layer manager instance
        :param volume_configurator: Volume configurator instance
        """
        self.viewer = viewer
        self.layer_manager = layer_manager
        self.volume_configurator = volume_configurator
        self.extractor = SliceExtractor()
        self.slice_layers: dict[str, Any] = {}
        self._updating = False

    def is_updating(self) -> bool:
        """Check if slice is currently being updated.
        
        :return: True if updating
        """
        return self._updating

    def get_slice_name(self, axis: int) -> str:
        """Get slice layer name for given axis.
        
        :param axis: Axis index (0=X, 1=Y, 2=Z)
        :return: Slice layer name
        """
        return f"Slice_{self.extractor.axis_names[axis]}"

    def create_or_update_slice(
        self,
        source_layer: Any,
        axis: int,
        position: int
    ) -> bool:
        """Create or update slice view at given position.
        
        :param source_layer: Source volume layer
        :param axis: Axis to slice along (0=X, 1=Y, 2=Z)
        :param position: Position along axis
        :return: True if successful
        """
        if self._updating:
            return False

        try:
            self._updating = True

            if not hasattr(source_layer, "data"):
                return False

            data = source_layer.data
            if isinstance(data, tuple):
                logger.warning("Cannot slice surface layers")
                return False

            slice_volume = self.extractor.extract_slice_volume(data, axis, position)
            if slice_volume is None:
                return False

            source_scale, source_translate = self.layer_manager.get_layer_transform(
                source_layer
            )
            slice_scale, slice_translate = self.extractor.calculate_slice_transform(
                axis, position, source_scale, source_translate
            )

            slice_name = self.get_slice_name(axis)

            self._remove_other_axis_slices(axis)

            if slice_name in self.slice_layers:
                self._update_existing_slice(
                    slice_name, slice_volume, slice_translate
                )
            else:
                self._create_new_slice(
                    slice_name, slice_volume, slice_scale, slice_translate, source_layer
                )

            return True

        except Exception as e:
            logger.warning(f"Failed to create/update slice: {e}")
            return False
        finally:
            self._updating = False

    def _remove_other_axis_slices(self, current_axis: int) -> None:
        """Remove slice layers for other axes.
        
        :param current_axis: Current axis to keep
        """
        current_slice_name = self.get_slice_name(current_axis)
        for slice_name in list(self.slice_layers.keys()):
            if slice_name != current_slice_name:
                self._remove_slice_layer(slice_name)

    def _remove_slice_layer(self, slice_name: str) -> None:
        """Remove a slice layer.
        
        :param slice_name: Name of slice layer to remove
        """
        if slice_name not in self.slice_layers:
            return

        layer = self.slice_layers[slice_name]
        try:
            if layer in self.viewer.layers:
                self.viewer.layers.remove(layer)
        except (ValueError, KeyError):
            pass
        del self.slice_layers[slice_name]

    def _update_existing_slice(
        self,
        slice_name: str,
        slice_volume: np.ndarray,
        translate: list[float]
    ) -> None:
        """Update existing slice layer.
        
        :param slice_name: Name of slice layer
        :param slice_volume: New slice volume data
        :param translate: New translation
        """
        slice_layer = self.slice_layers[slice_name]
        current_contrast = slice_layer.contrast_limits
        slice_layer.data = slice_volume
        slice_layer.translate = translate
        slice_layer.contrast_limits = current_contrast

    def _create_new_slice(
        self,
        slice_name: str,
        slice_volume: np.ndarray,
        scale: list[float],
        translate: list[float],
        source_layer: Any
    ) -> None:
        """Create new slice layer.
        
        :param slice_name: Name for slice layer
        :param slice_volume: Slice volume data
        :param scale: Scale transformation
        :param translate: Translation transformation
        :param source_layer: Source volume layer
        """
        contrast_limits = None
        if hasattr(source_layer, "contrast_limits"):
            contrast_limits = source_layer.contrast_limits

        if contrast_limits is None:
            contrast_limits = self.volume_configurator.calculate_contrast_limits(
                slice_volume
            )

        config = self.volume_configurator.create_slice_layer_config(contrast_limits)

        slice_layer = self.viewer.layers.add_image(
            slice_volume,
            name=slice_name,
            translate=translate,
            scale=scale,
            **config
        )

        if hasattr(slice_layer, "attenuation"):
            slice_layer.attenuation = self.volume_configurator.default_attenuation

        self.slice_layers[slice_name] = slice_layer
        logger.info(
            f"Created slice {slice_name} at position "
            f"{self.extractor.axis_names[self.extractor.axis_names.index(slice_name.split('_')[1])]}"
        )

    def remove_all_slices(self) -> None:
        """Remove all slice layers."""
        for slice_name in list(self.slice_layers.keys()):
            self._remove_slice_layer(slice_name)

    def get_slice_layers_dict(self) -> dict[str, Any]:
        """Get dictionary of slice layers.
        
        :return: Dictionary mapping slice names to layers
        """
        return self.slice_layers.copy()


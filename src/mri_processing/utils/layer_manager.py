"""Layer management utilities for viewer interactions."""

from typing import Any, Protocol


class ViewerProtocol(Protocol):
    """Protocol defining the interface for a viewer.
    
    Dependency Inversion Principle: Depend on abstractions, not concrete implementations.
    """

    @property
    def layers(self) -> Any:
        """Get viewer layers."""
        ...


class LayerFilter:
    """Filters layers based on various criteria.
    
    Single Responsibility: Filter layers by type and properties.
    """

    def __init__(self) -> None:
        """Initialize layer filter."""
        pass

    def is_slice_layer(self, layer: Any, slice_layers: dict[str, Any]) -> bool:
        """Check if layer is a slice layer.
        
        :param layer: Layer to check
        :param slice_layers: Dictionary of known slice layers
        :return: True if layer is a slice layer
        """
        return (
            layer.name in slice_layers
            or layer.name.startswith("Slice_")
        )

    def supports_clipping_planes(self, layer: Any) -> bool:
        """Check if layer supports clipping planes.
        
        :param layer: Layer to check
        :return: True if layer supports clipping planes
        """
        return hasattr(layer, "experimental_clipping_planes")

    def is_volume_layer(self, layer: Any) -> bool:
        """Check if layer is a volume (3D image).
        
        :param layer: Layer to check
        :return: True if layer is a volume
        """
        if not hasattr(layer, "data"):
            return False

        data = layer.data
        return (
            not isinstance(data, tuple)
            and hasattr(data, "shape")
            and len(data.shape) >= 3
        )

    def get_clippable_layers(
        self,
        viewer: ViewerProtocol,
        slice_layers: dict[str, Any],
        visible_only: bool = False
    ) -> list[Any]:
        """Get all layers that support clipping planes.
        
        :param viewer: Viewer instance
        :param slice_layers: Dictionary of known slice layers
        :param visible_only: Only return visible layers
        :return: List of clippable layers
        """
        layers = []
        for layer in viewer.layers:
            if self.is_slice_layer(layer, slice_layers):
                continue
            if not self.supports_clipping_planes(layer):
                continue
            if visible_only and not layer.visible:
                continue
            layers.append(layer)
        return layers

    def get_volume_layers(
        self,
        viewer: ViewerProtocol,
        slice_layers: dict[str, Any]
    ) -> list[Any]:
        """Get all volume layers suitable for slicing.
        
        :param viewer: Viewer instance
        :param slice_layers: Dictionary of known slice layers
        :return: List of volume layers
        """
        layers = []
        for layer in viewer.layers:
            if self.is_slice_layer(layer, slice_layers):
                continue
            if self.is_volume_layer(layer):
                layers.append(layer)
        return layers


class LayerManager:
    """Manages layer operations for clipping and slicing.
    
    Single Responsibility: Coordinate layer filtering and transformations.
    """

    def __init__(self) -> None:
        """Initialize layer manager."""
        self.filter = LayerFilter()

    def get_layer_transform(self, layer: Any) -> tuple[list[float], list[float]]:
        """Get layer scale and translation.
        
        :param layer: Layer to get transform from
        :return: Tuple of (scale, translate)
        """
        scale = list(getattr(layer, "scale", [1.0, 1.0, 1.0]))
        translate = list(getattr(layer, "translate", [0.0, 0.0, 0.0]))
        return scale, translate

    def apply_clipping_plane(
        self,
        layer: Any,
        clipping_plane_config: dict[str, Any]
    ) -> bool:
        """Apply clipping plane to a layer.
        
        :param layer: Layer to apply clipping to
        :param clipping_plane_config: Clipping plane configuration
        :return: True if successful
        """
        if not self.filter.supports_clipping_planes(layer):
            return False

        try:
            layer.experimental_clipping_planes = [clipping_plane_config]
            return True
        except Exception:
            return False

    def reset_clipping_plane(self, layer: Any) -> bool:
        """Reset clipping plane for a layer.
        
        :param layer: Layer to reset
        :return: True if successful
        """
        if not self.filter.supports_clipping_planes(layer):
            return False

        try:
            layer.experimental_clipping_planes = []
            return True
        except Exception:
            return False

    def find_layer_by_name(self, viewer: ViewerProtocol, name: str) -> Any | None:
        """Find layer by name.
        
        :param viewer: Viewer instance
        :param name: Layer name to find
        :return: Layer or None if not found
        """
        for layer in viewer.layers:
            if layer.name == name:
                return layer
        return None


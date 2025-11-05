"""Volume layer configuration utilities."""

from typing import Any

from mri_processing.logging_config import get_logger

logger = get_logger(__name__)


class VolumeConfigurator:
    """Configures volume layer rendering and contrast settings.
    
    Single Responsibility: Configure volume visualization parameters.
    """

    def __init__(
        self,
        contrast_percentile_min: float = 0.05,
        contrast_percentile_max: float = 0.95,
        default_rendering: str = "attenuated_mip",
        default_attenuation: float = 0.5,
        default_opacity: float = 1.0
    ) -> None:
        """Initialize volume configurator.
        
        :param contrast_percentile_min: Minimum contrast percentile (0-1)
        :param contrast_percentile_max: Maximum contrast percentile (0-1)
        :param default_rendering: Default rendering mode
        :param default_attenuation: Default attenuation value
        :param default_opacity: Default opacity value
        """
        self.contrast_percentile_min = contrast_percentile_min
        self.contrast_percentile_max = contrast_percentile_max
        self.default_rendering = default_rendering
        self.default_attenuation = default_attenuation
        self.default_opacity = default_opacity

    def calculate_contrast_limits(
        self,
        data: Any
    ) -> tuple[float, float] | None:
        """Calculate optimal contrast limits for volume data.
        
        :param data: Volume data array
        :return: Tuple of (min, max) or None if calculation fails
        """
        if not hasattr(data, "min") or not hasattr(data, "max"):
            return None

        try:
            data_min = float(data.min())
            data_max = float(data.max())
            range_span = data_max - data_min

            contrast_min = data_min + self.contrast_percentile_min * range_span
            contrast_max = data_min + self.contrast_percentile_max * range_span

            return contrast_min, contrast_max
        except Exception as e:
            logger.warning(f"Failed to calculate contrast limits: {e}")
            return None

    def configure_volume_layer(self, layer: Any) -> bool:
        """Configure volume layer with optimal visualization settings.
        
        :param layer: Volume layer to configure
        :return: True if successful
        """
        if not hasattr(layer, "data"):
            return False

        data = layer.data
        if isinstance(data, tuple) or not hasattr(data, "shape") or len(data.shape) < 3:
            return False

        try:
            contrast_limits = self.calculate_contrast_limits(data)
            if contrast_limits is not None and hasattr(layer, "contrast_limits"):
                layer.contrast_limits = contrast_limits
                logger.info(
                    f"Set contrast on {layer.name}: "
                    f"{contrast_limits[0]:.1f}-{contrast_limits[1]:.1f} "
                    f"({int(self.contrast_percentile_min*100)}%-{int(self.contrast_percentile_max*100)}% of range)"
                )

            if hasattr(layer, "rendering"):
                layer.rendering = self.default_rendering

            if hasattr(layer, "attenuation"):
                layer.attenuation = self.default_attenuation

            if hasattr(layer, "opacity"):
                layer.opacity = self.default_opacity

            return True
        except Exception as e:
            logger.warning(f"Failed to configure volume {layer.name}: {e}")
            return False

    def create_slice_layer_config(
        self,
        contrast_limits: tuple[float, float] | None = None
    ) -> dict[str, Any]:
        """Create configuration for slice layers.
        
        :param contrast_limits: Optional contrast limits to use
        :return: Configuration dictionary
        """
        config = {
            "colormap": "gray",
            "blending": "translucent",
            "opacity": self.default_opacity,
            "rendering": self.default_rendering,
        }

        if contrast_limits is not None:
            config["contrast_limits"] = contrast_limits

        return config


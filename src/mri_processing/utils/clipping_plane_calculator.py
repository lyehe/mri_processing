"""Clipping plane calculation utilities."""

from typing import Any


class ClippingPlaneCalculator:
    """Handles clipping plane position and normal calculations.
    
    Single Responsibility: Calculate clipping plane geometry.
    """

    def __init__(self) -> None:
        """Initialize clipping plane calculator."""
        self.axis_names = ["X", "Y", "Z"]

    def calculate_plane_normal(self, plane_idx: int) -> list[float]:
        """Calculate plane normal vector for given axis.
        
        :param plane_idx: Plane index (0=X, 1=Y, 2=Z)
        :return: Normal vector [x, y, z]
        """
        normal = [0.0, 0.0, 0.0]
        normal[plane_idx] = 1.0
        return normal

    def calculate_plane_position(
        self,
        plane_idx: int,
        slider_value: int,
        scale: list[float],
        translate: list[float]
    ) -> list[float]:
        """Calculate plane position in world coordinates.
        
        :param plane_idx: Plane index (0=X, 1=Y, 2=Z)
        :param slider_value: Current slider value
        :param scale: Layer scale transformation
        :param translate: Layer translation transformation
        :return: Position vector [x, y, z]
        """
        position = [translate[0], translate[1], translate[2]]
        position[plane_idx] = (
            translate[plane_idx] + float(slider_value) * scale[plane_idx]
        )
        return position

    def create_clipping_plane_dict(
        self,
        plane_idx: int,
        slider_value: int,
        scale: list[float],
        translate: list[float]
    ) -> dict[str, Any]:
        """Create clipping plane configuration dictionary.
        
        :param plane_idx: Plane index (0=X, 1=Y, 2=Z)
        :param slider_value: Current slider value
        :param scale: Layer scale transformation
        :param translate: Layer translation transformation
        :return: Clipping plane configuration
        """
        return {
            "position": self.calculate_plane_position(
                plane_idx, slider_value, scale, translate
            ),
            "normal": self.calculate_plane_normal(plane_idx),
        }

    def get_axis_name(self, plane_idx: int) -> str:
        """Get axis name for given plane index.
        
        :param plane_idx: Plane index (0=X, 1=Y, 2=Z)
        :return: Axis name
        """
        return self.axis_names[plane_idx]

    def calculate_slider_range_for_surface(
        self,
        vertices: Any,
        plane_idx: int
    ) -> tuple[int, int, int]:
        """Calculate slider range for surface layer.
        
        :param vertices: Surface vertices array
        :param plane_idx: Plane index (0=X, 1=Y, 2=Z)
        :return: Tuple of (min_val, max_val, mid_val)
        """
        if len(vertices) == 0:
            return 0, 100, 50

        min_val = vertices[:, plane_idx].min()
        max_val = vertices[:, plane_idx].max()
        mid_val = (min_val + max_val) / 2
        
        return int(min_val), int(max_val), int(mid_val)

    def calculate_slider_range_for_volume(
        self,
        shape: tuple[int, ...],
        plane_idx: int
    ) -> tuple[int, int, int]:
        """Calculate slider range for volume layer.
        
        :param shape: Volume data shape
        :param plane_idx: Plane index (0=X, 1=Y, 2=Z)
        :return: Tuple of (min_val, max_val, mid_val)
        """
        if len(shape) < 3:
            return 0, 100, 50

        axis_size = shape[plane_idx]
        return 0, axis_size - 1, axis_size // 2


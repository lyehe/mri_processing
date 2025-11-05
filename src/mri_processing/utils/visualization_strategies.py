"""Visualization strategies following Strategy pattern.

Open/Closed Principle: Open for extension, closed for modification.
"""

from abc import ABC, abstractmethod
from typing import Any

import numpy as np
import open3d as o3d

from mri_processing.logging_config import get_logger

logger = get_logger(__name__)


class VisualizationStrategy(ABC):
    """Abstract base class for mesh visualization strategies.
    
    Open/Closed Principle: New visualization methods can be added without modifying existing code.
    """

    @abstractmethod
    def visualize(
        self,
        mesh: o3d.geometry.TriangleMesh,
        window_name: str,
        **kwargs: Any
    ) -> None:
        """Visualize mesh.
        
        :param mesh: Open3D mesh to visualize
        :param window_name: Window title
        :param kwargs: Additional visualization parameters
        """
        pass

    @abstractmethod
    def get_name(self) -> str:
        """Get strategy name.
        
        :return: Strategy name
        """
        pass

    @abstractmethod
    def supports_volume_overlay(self) -> bool:
        """Check if strategy supports volume overlay.
        
        :return: True if volume overlay is supported
        """
        pass


class Open3DVisualizationStrategy(VisualizationStrategy):
    """Visualization using Open3D viewer."""

    def visualize(
        self,
        mesh: o3d.geometry.TriangleMesh,
        window_name: str,
        **kwargs: Any
    ) -> None:
        """Visualize mesh using Open3D viewer.
        
        :param mesh: Open3D mesh to visualize
        :param window_name: Window title
        :param kwargs: Additional parameters (width, height, mesh_show_back_face)
        """
        logger.info("Opening Open3D mesh viewer...")
        logger.info("Controls:")
        logger.info("  - Mouse: Rotate view")
        logger.info("  - Scroll: Zoom")
        logger.info("  - Ctrl+C: Copy camera parameters")
        logger.info("  - Q or ESC: Close window")

        width = kwargs.get("width", 1024)
        height = kwargs.get("height", 768)
        show_back_face = kwargs.get("mesh_show_back_face", True)

        o3d.visualization.draw_geometries(
            [mesh],
            window_name=window_name,
            width=width,
            height=height,
            mesh_show_back_face=show_back_face
        )

    def get_name(self) -> str:
        """Get strategy name.
        
        :return: Strategy name
        """
        return "open3d"

    def supports_volume_overlay(self) -> bool:
        """Check if strategy supports volume overlay.
        
        :return: False (Open3D doesn't support volume overlay)
        """
        return False


class NapariVisualizationStrategy(VisualizationStrategy):
    """Visualization using napari viewer."""

    def visualize(
        self,
        mesh: o3d.geometry.TriangleMesh,
        window_name: str,
        **kwargs: Any
    ) -> None:
        """Visualize mesh using napari viewer.
        
        :param mesh: Open3D mesh to visualize
        :param window_name: Window title
        :param kwargs: Additional parameters (volume, volume_name, spacing)
        """
        import napari

        logger.info("Opening napari mesh viewer...")

        vertices = np.asarray(mesh.vertices)
        faces = np.asarray(mesh.triangles)

        viewer = napari.Viewer(ndisplay=3, title=window_name)

        volume = kwargs.get("volume")
        if volume is not None:
            volume_name = kwargs.get("volume_name", "Volume")
            spacing = kwargs.get("spacing", (1.0, 1.0, 1.0))

            logger.info("Adding volume layer...")
            logger.info(f"Applying physical spacing to volume: {spacing} mm")

            viewer.add_image(
                volume,
                name=volume_name,
                scale=spacing,
                colormap='gray',
                rendering='mip',
                opacity=0.3,
            )

        logger.info(f"Adding surface layer with {len(vertices)} vertices and {len(faces)} faces...")
        logger.info("Mesh vertices are in physical coordinates (mm)")

        viewer.add_surface(
            (vertices, faces),
            name="Surface Mesh",
            shading='smooth',
            colormap='viridis',
        )

        viewer.camera.angles = (0, 0, 90)
        viewer.camera.zoom = 1.5

        from mri_processing.utils.clipping_plane_widget import (
            add_clipping_plane_widget
        )
        add_clipping_plane_widget(viewer)

        logger.info("Viewer ready!")
        logger.info("\nNOTE: Volume and mesh are now aligned in physical space (mm)")
        logger.info("\nControls:")
        logger.info("  - Click and drag: Rotate view")
        logger.info("  - Scroll: Zoom in/out")
        logger.info("  - Right-click drag: Pan")
        logger.info("  - Left panel: Toggle layer visibility")
        logger.info("  - Right panel: Layer controls and clipping planes")
        logger.info("  - Clipping Planes: Use widget to slice through volume/mesh\n")

        napari.run()

    def get_name(self) -> str:
        """Get strategy name.
        
        :return: Strategy name
        """
        return "napari"

    def supports_volume_overlay(self) -> bool:
        """Check if strategy supports volume overlay.
        
        :return: True (napari supports volume overlay)
        """
        return True


class VisualizationStrategyFactory:
    """Factory for creating visualization strategies.
    
    Single Responsibility: Create visualization strategy instances.
    """

    @staticmethod
    def create_strategy(viewer_type: str) -> VisualizationStrategy:
        """Create visualization strategy by type.
        
        :param viewer_type: Viewer type ('napari' or 'open3d')
        :return: Visualization strategy instance
        """
        if viewer_type == "napari":
            return NapariVisualizationStrategy()
        elif viewer_type == "open3d":
            return Open3DVisualizationStrategy()
        else:
            raise ValueError(
                f"Unknown viewer type: {viewer_type}. Use 'napari' or 'open3d'"
            )

    @staticmethod
    def get_available_types() -> list[str]:
        """Get list of available viewer types.
        
        :return: List of viewer type names
        """
        return ["napari", "open3d"]


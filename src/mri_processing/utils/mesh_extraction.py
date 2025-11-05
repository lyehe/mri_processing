"""Refactored mesh extraction following SOLID principles."""

from pathlib import Path
from typing import Any

import numpy as np
import open3d as o3d
from skimage import measure

from mri_processing.logging_config import get_logger
from mri_processing.utils.threshold_strategies import (
    ThresholdStrategy,
    ThresholdStrategyFactory
)
from mri_processing.utils.visualization_strategies import (
    VisualizationStrategy,
    VisualizationStrategyFactory
)

logger = get_logger(__name__)


class SurfaceExtractor:
    """Extracts surface meshes from volumes using marching cubes.
    
    Single Responsibility: Extract surface from volume data.
    """

    def extract_surface(
        self,
        volume: np.ndarray,
        threshold: float,
        spacing: tuple[float, float, float] = (1.0, 1.0, 1.0),
        step_size: int = 1
    ) -> tuple[np.ndarray, np.ndarray]:
        """Extract surface mesh using marching cubes.
        
        :param volume: 3D numpy array
        :param threshold: Threshold value
        :param spacing: Voxel spacing in (z, y, x) order
        :param step_size: Step size for marching cubes
        :return: Tuple of (vertices, faces)
        """
        logger.info(f"Extracting surface with threshold={threshold:.2f}...")
        logger.info(f"Volume shape: {volume.shape}, spacing: {spacing}, step_size: {step_size}")

        vertices, faces, normals, values = measure.marching_cubes(
            volume,
            level=threshold,
            spacing=spacing,
            step_size=step_size
        )

        logger.info(f"Extracted mesh: {len(vertices)} vertices, {len(faces)} faces")
        return vertices, faces


class MeshBuilder:
    """Builds Open3D meshes from vertex and face data.
    
    Single Responsibility: Create and configure Open3D mesh objects.
    """

    def create_mesh(
        self,
        vertices: np.ndarray,
        faces: np.ndarray
    ) -> o3d.geometry.TriangleMesh:
        """Create Open3D mesh from vertices and faces.
        
        :param vertices: Nx3 array of vertex coordinates
        :param faces: Mx3 array of face indices
        :return: Open3D TriangleMesh
        """
        mesh = o3d.geometry.TriangleMesh()
        mesh.vertices = o3d.utility.Vector3dVector(vertices)
        mesh.triangles = o3d.utility.Vector3iVector(faces)
        mesh.compute_vertex_normals()
        return mesh


class MeshProcessor:
    """Processes meshes with various operations.
    
    Single Responsibility: Apply mesh processing operations.
    """

    def smooth(
        self,
        mesh: o3d.geometry.TriangleMesh,
        iterations: int = 1
    ) -> o3d.geometry.TriangleMesh:
        """Smooth mesh using Laplacian smoothing.
        
        :param mesh: Input mesh
        :param iterations: Number of smoothing iterations
        :return: Smoothed mesh
        """
        if iterations > 0:
            logger.info(f"Smoothing mesh with {iterations} iterations...")
            smoothed = mesh.filter_smooth_laplacian(number_of_iterations=iterations)
            smoothed.compute_vertex_normals()
            return smoothed
        return mesh

    def decimate(
        self,
        mesh: o3d.geometry.TriangleMesh,
        target_triangles: int
    ) -> o3d.geometry.TriangleMesh:
        """Reduce mesh complexity using quadric decimation.
        
        :param mesh: Input mesh
        :param target_triangles: Target number of triangles
        :return: Decimated mesh
        """
        current_triangles = len(mesh.triangles)
        if target_triangles < current_triangles:
            logger.info(f"Decimating from {current_triangles} to {target_triangles} triangles...")
            decimated = mesh.simplify_quadric_decimation(
                target_number_of_triangles=target_triangles
            )
            decimated.compute_vertex_normals()
            logger.info(f"Decimated mesh has {len(decimated.triangles)} triangles")
            return decimated
        logger.info("Skipping decimation (target >= current)")
        return mesh

    def remove_small_components(
        self,
        mesh: o3d.geometry.TriangleMesh,
        min_triangles: int = 100
    ) -> o3d.geometry.TriangleMesh:
        """Remove small disconnected components.
        
        :param mesh: Input mesh
        :param min_triangles: Minimum triangles to keep
        :return: Cleaned mesh
        """
        logger.info(f"Removing components with < {min_triangles} triangles...")

        triangle_clusters, cluster_n_triangles, cluster_area = (
            mesh.cluster_connected_triangles()
        )
        triangle_clusters = np.asarray(triangle_clusters)
        cluster_n_triangles = np.asarray(cluster_n_triangles)

        triangles_to_remove = cluster_n_triangles[triangle_clusters] < min_triangles
        mesh.remove_triangles_by_mask(triangles_to_remove)
        mesh.remove_unreferenced_vertices()

        logger.info(f"Cleaned mesh has {len(mesh.triangles)} triangles")
        return mesh

    def keep_largest_component(
        self,
        mesh: o3d.geometry.TriangleMesh
    ) -> o3d.geometry.TriangleMesh:
        """Keep only the largest connected component.
        
        :param mesh: Input mesh
        :return: Mesh with only largest component
        """
        logger.info("Keeping only the largest connected component...")

        triangle_clusters, cluster_n_triangles, cluster_area = (
            mesh.cluster_connected_triangles()
        )
        triangle_clusters = np.asarray(triangle_clusters)
        cluster_n_triangles = np.asarray(cluster_n_triangles)

        if len(cluster_n_triangles) == 0:
            logger.warning("No connected components found")
            return mesh

        largest_cluster_idx = cluster_n_triangles.argmax()
        logger.info(
            f"Found {len(cluster_n_triangles)} components, "
            f"keeping largest with {cluster_n_triangles[largest_cluster_idx]} triangles"
        )

        triangles_to_remove = triangle_clusters != largest_cluster_idx
        mesh.remove_triangles_by_mask(triangles_to_remove)
        mesh.remove_unreferenced_vertices()

        logger.info(f"Largest component has {len(mesh.triangles)} triangles")
        return mesh

    def fill_holes(
        self,
        mesh: o3d.geometry.TriangleMesh
    ) -> o3d.geometry.TriangleMesh:
        """Clean mesh to create watertight surface.
        
        :param mesh: Input mesh
        :return: Cleaned mesh
        """
        logger.info("Filling holes to create watertight surface...")

        mesh.orient_triangles()
        mesh.remove_degenerate_triangles()
        mesh.remove_duplicated_triangles()
        mesh.remove_duplicated_vertices()
        mesh.remove_non_manifold_edges()

        logger.info(f"Cleaned mesh: {len(mesh.vertices)} vertices, {len(mesh.triangles)} triangles")
        return mesh


class VolumePreprocessor:
    """Preprocesses volumes before mesh extraction.
    
    Single Responsibility: Apply volume preprocessing operations.
    """

    def apply_morphological_closing(
        self,
        volume: np.ndarray,
        iterations: int = 3
    ) -> np.ndarray:
        """Apply morphological closing to fill holes.
        
        :param volume: 3D volume
        :param iterations: Number of closing iterations
        :return: Processed volume
        """
        from scipy import ndimage

        logger.info(f"Applying morphological closing with {iterations} iterations...")

        closed = ndimage.binary_closing(volume > 0, iterations=iterations)
        result = np.where(closed, volume, 0)

        logger.info("Morphological closing complete")
        return result


class MeshExtractionPipeline:
    """Complete pipeline for mesh extraction from volumes.
    
    Single Responsibility: Orchestrate the mesh extraction process.
    Open/Closed Principle: Can be extended by injecting different strategies.
    Dependency Inversion: Depends on threshold and visualization strategies.
    """

    def __init__(
        self,
        threshold_strategy: ThresholdStrategy | None = None,
        visualization_strategy: VisualizationStrategy | None = None
    ) -> None:
        """Initialize mesh extraction pipeline.
        
        :param threshold_strategy: Strategy for threshold computation
        :param visualization_strategy: Strategy for visualization
        """
        self.threshold_strategy = threshold_strategy
        self.visualization_strategy = visualization_strategy
        
        self.surface_extractor = SurfaceExtractor()
        self.mesh_builder = MeshBuilder()
        self.mesh_processor = MeshProcessor()
        self.volume_preprocessor = VolumePreprocessor()

    def extract_mesh(
        self,
        volume: np.ndarray,
        metadata: dict[str, Any],
        threshold: float | None = None,
        smooth_iterations: int = 2,
        decimate_triangles: int | None = None,
        remove_small: bool = True,
        min_component_triangles: int = 100,
        largest_only: bool = False,
        fill_holes: bool = False,
        morphological_closing: int = 0,
        step_size: int = 1
    ) -> tuple[o3d.geometry.TriangleMesh, tuple[float, float, float]]:
        """Extract mesh from volume.
        
        :param volume: 3D numpy array
        :param metadata: DICOM metadata
        :param threshold: Explicit threshold (uses strategy if None)
        :param smooth_iterations: Smoothing iterations
        :param decimate_triangles: Target triangle count
        :param remove_small: Remove small components
        :param min_component_triangles: Min triangles to keep
        :param largest_only: Keep only largest component
        :param fill_holes: Fill holes in mesh
        :param morphological_closing: Closing iterations
        :param step_size: Marching cubes step size
        :return: Tuple of (mesh, spacing)
        """
        pixel_spacing = metadata.get('PixelSpacing', [1.0, 1.0])
        slice_thickness = metadata.get('SliceThickness', 1.0)
        spacing = (
            float(slice_thickness),
            float(pixel_spacing[0]),
            float(pixel_spacing[1])
        )

        logger.info(f"Processing volume with shape {volume.shape}")
        logger.info(f"Physical spacing: {spacing} mm")

        if threshold is None:
            if self.threshold_strategy is None:
                from mri_processing.utils.threshold_strategies import OtsuThresholdStrategy
                self.threshold_strategy = OtsuThresholdStrategy()
            threshold = self.threshold_strategy.compute_threshold(volume)
        else:
            logger.info(f"Using provided threshold: {threshold}")

        processed_volume = volume
        if morphological_closing > 0:
            binary_mask = volume > threshold
            closed_mask = self.volume_preprocessor.apply_morphological_closing(
                binary_mask, iterations=morphological_closing
            )
            processed_volume = np.where(closed_mask, volume, 0)

        vertices, faces = self.surface_extractor.extract_surface(
            processed_volume, threshold, spacing, step_size
        )

        mesh = self.mesh_builder.create_mesh(vertices, faces)

        if largest_only:
            mesh = self.mesh_processor.keep_largest_component(mesh)
        elif remove_small:
            mesh = self.mesh_processor.remove_small_components(
                mesh, min_component_triangles
            )

        if fill_holes:
            mesh = self.mesh_processor.fill_holes(mesh)

        if smooth_iterations > 0:
            mesh = self.mesh_processor.smooth(mesh, smooth_iterations)

        if decimate_triangles is not None:
            mesh = self.mesh_processor.decimate(mesh, decimate_triangles)

        logger.info(
            f"Final mesh: {len(mesh.vertices)} vertices, {len(mesh.triangles)} triangles"
        )
        logger.info(f"Mesh coordinates in physical space (mm) with spacing: {spacing}")

        return mesh, spacing

    def visualize_mesh(
        self,
        mesh: o3d.geometry.TriangleMesh,
        window_name: str = "Mesh Viewer",
        volume: np.ndarray | None = None,
        volume_name: str = "Volume",
        spacing: tuple[float, float, float] | None = None,
        **kwargs: Any
    ) -> None:
        """Visualize mesh using configured strategy.
        
        :param mesh: Mesh to visualize
        :param window_name: Window title
        :param volume: Optional volume overlay
        :param volume_name: Volume layer name
        :param spacing: Volume spacing
        :param kwargs: Additional visualization parameters
        """
        if self.visualization_strategy is None:
            from mri_processing.utils.visualization_strategies import (
                NapariVisualizationStrategy
            )
            self.visualization_strategy = NapariVisualizationStrategy()

        viz_kwargs = {
            "volume": volume,
            "volume_name": volume_name,
            "spacing": spacing,
        }
        viz_kwargs.update(kwargs)

        self.visualization_strategy.visualize(mesh, window_name, **viz_kwargs)


class MeshIO:
    """Handles mesh file I/O operations.
    
    Single Responsibility: Save and load meshes.
    """

    @staticmethod
    def save_mesh(
        mesh: o3d.geometry.TriangleMesh,
        output_path: Path,
        format: str = "ply"
    ) -> None:
        """Save mesh to file.
        
        :param mesh: Mesh to save
        :param output_path: Output file path
        :param format: File format
        """
        output_path = Path(output_path)

        if not output_path.suffix:
            output_path = output_path.with_suffix(f".{format}")

        logger.info(f"Saving mesh to {output_path}...")
        o3d.io.write_triangle_mesh(str(output_path), mesh)
        logger.info("Mesh saved successfully")


def extract_mesh_from_volume(
    volume: np.ndarray,
    metadata: dict[str, Any],
    threshold: float | None = None,
    threshold_method: str = "otsu",
    threshold_percentile: float = 50.0,
    smooth_iterations: int = 2,
    decimate_triangles: int | None = None,
    remove_small: bool = True,
    min_component_triangles: int = 100,
    largest_only: bool = False,
    fill_holes: bool = False,
    morphological_closing: int = 0,
    step_size: int = 1
) -> tuple[o3d.geometry.TriangleMesh, tuple[float, float, float]]:
    """Extract mesh from volume (backward compatible API).
    
    :param volume: 3D numpy array
    :param metadata: DICOM metadata
    :param threshold: Explicit threshold
    :param threshold_method: Threshold computation method
    :param threshold_percentile: Percentile for percentile method
    :param smooth_iterations: Smoothing iterations
    :param decimate_triangles: Target triangle count
    :param remove_small: Remove small components
    :param min_component_triangles: Min triangles to keep
    :param largest_only: Keep only largest component
    :param fill_holes: Fill holes
    :param morphological_closing: Closing iterations
    :param step_size: Marching cubes step size
    :return: Tuple of (mesh, spacing)
    """
    threshold_strategy = None
    if threshold is None:
        threshold_strategy = ThresholdStrategyFactory.create_strategy(
            threshold_method, percentile=threshold_percentile
        )

    pipeline = MeshExtractionPipeline(threshold_strategy=threshold_strategy)
    
    return pipeline.extract_mesh(
        volume=volume,
        metadata=metadata,
        threshold=threshold,
        smooth_iterations=smooth_iterations,
        decimate_triangles=decimate_triangles,
        remove_small=remove_small,
        min_component_triangles=min_component_triangles,
        largest_only=largest_only,
        fill_holes=fill_holes,
        morphological_closing=morphological_closing,
        step_size=step_size
    )


def visualize_mesh(
    mesh: o3d.geometry.TriangleMesh,
    window_name: str = "Mesh Viewer",
    viewer_type: str = "napari",
    volume: np.ndarray | None = None,
    volume_name: str = "Volume",
    spacing: tuple[float, float, float] | None = None
) -> None:
    """Visualize mesh (backward compatible API).
    
    :param mesh: Mesh to visualize
    :param window_name: Window title
    :param viewer_type: Viewer type ('napari' or 'open3d')
    :param volume: Optional volume overlay
    :param volume_name: Volume layer name
    :param spacing: Volume spacing
    """
    visualization_strategy = VisualizationStrategyFactory.create_strategy(viewer_type)
    pipeline = MeshExtractionPipeline(visualization_strategy=visualization_strategy)
    pipeline.visualize_mesh(mesh, window_name, volume, volume_name, spacing)


def save_mesh(
    mesh: o3d.geometry.TriangleMesh,
    output_path: Path,
    format: str = "ply"
) -> None:
    """Save mesh to file (backward compatible API).
    
    :param mesh: Mesh to save
    :param output_path: Output file path
    :param format: File format
    """
    MeshIO.save_mesh(mesh, output_path, format)


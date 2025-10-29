"""Example script demonstrating mesh extraction from DICOM data."""

from pathlib import Path
import numpy as np
from mri_processing.loaders.dicom_loader import load_dicom_series_parallel
from mri_processing.utils.mesh_extraction import (
    extract_mesh_from_volume,
    save_mesh,
    visualize_mesh,
    compute_threshold,
)


def basic_extraction_example():
    """Basic example: Load DICOM and extract mesh with napari viewer."""
    print("=" * 80)
    print("Example 1: Basic Mesh Extraction with Napari")
    print("=" * 80)
    
    dicom_dir = Path("data_1_organized/2001_t1_mprage_sag_p2_iso_0.9")
    
    if not dicom_dir.exists():
        print(f"Directory not found: {dicom_dir}")
        print("Please update the path to your DICOM data")
        return
    
    volume, metadata = load_dicom_series_parallel(dicom_dir, workers=4)
    
    if volume is None:
        print("Failed to load DICOM data")
        return
    
    mesh, spacing = extract_mesh_from_volume(
        volume=volume,
        metadata=metadata,
        threshold_method="otsu",
        smooth_iterations=2,
        remove_small=True,
    )
    
    output_path = Path("output_mesh.ply")
    save_mesh(mesh, output_path)
    
    # Visualize with napari (default) - shows both volume and mesh in physical coordinates
    visualize_mesh(
        mesh,
        window_name="Basic Extraction Example",
        viewer_type="napari",
        volume=volume,
        volume_name="Original Volume",
        spacing=spacing
    )


def custom_threshold_example():
    """Example: Manual threshold selection and processing."""
    print("=" * 80)
    print("Example 2: Custom Threshold and Processing")
    print("=" * 80)
    
    dicom_dir = Path("data_1_organized/2001_t1_mprage_sag_p2_iso_0.9")
    
    if not dicom_dir.exists():
        print(f"Directory not found: {dicom_dir}")
        return
    
    volume, metadata = load_dicom_series_parallel(dicom_dir, workers=4)
    
    if volume is None:
        return
    
    print("\nVolume statistics:")
    print(f"  Min: {volume.min():.2f}")
    print(f"  Max: {volume.max():.2f}")
    print(f"  Mean: {volume.mean():.2f}")
    print(f"  Median: {np.median(volume):.2f}")
    
    threshold_otsu = compute_threshold(volume, method="otsu")
    threshold_60th = compute_threshold(volume, method="percentile", percentile=60)
    
    print("\nComputed thresholds:")
    print(f"  Otsu: {threshold_otsu:.2f}")
    print(f"  60th percentile: {threshold_60th:.2f}")
    
    mesh, spacing = extract_mesh_from_volume(
        volume=volume,
        metadata=metadata,
        threshold=threshold_60th,
        smooth_iterations=5,
        decimate_triangles=100000,
        remove_small=True,
        min_component_triangles=500,
    )
    
    save_mesh(mesh, Path("custom_threshold_mesh.ply"))
    visualize_mesh(mesh, window_name="Custom Threshold Example", spacing=spacing, volume=volume)


def multi_resolution_example():
    """Example: Extract meshes at different resolutions."""
    print("=" * 80)
    print("Example 3: Multi-Resolution Extraction")
    print("=" * 80)
    
    dicom_dir = Path("data_1_organized/2001_t1_mprage_sag_p2_iso_0.9")
    
    if not dicom_dir.exists():
        print(f"Directory not found: {dicom_dir}")
        return
    
    volume, metadata = load_dicom_series_parallel(dicom_dir, workers=4)
    
    if volume is None:
        return
    
    resolutions = [
        ("low", 3, 10000, "low_res_mesh.ply"),
        ("medium", 2, 50000, "medium_res_mesh.ply"),
        ("high", 1, None, "high_res_mesh.ply"),
    ]
    
    for res_name, step_size, decimate_target, output_file in resolutions:
        print(f"\n--- Extracting {res_name} resolution mesh ---")
        
        mesh, spacing = extract_mesh_from_volume(
            volume=volume,
            metadata=metadata,
            threshold_method="otsu",
            smooth_iterations=2,
            decimate_triangles=decimate_target,
            step_size=step_size,
        )
        
        save_mesh(mesh, Path(output_file))
        print(f"Saved: {output_file}")


def batch_processing_example():
    """Example: Process multiple DICOM series."""
    print("=" * 80)
    print("Example 4: Batch Processing")
    print("=" * 80)
    
    base_dir = Path("data_1_organized")
    output_dir = Path("extracted_meshes")
    output_dir.mkdir(exist_ok=True)
    
    series_dirs = [d for d in base_dir.iterdir() if d.is_dir()]
    
    print(f"Found {len(series_dirs)} series to process\n")
    
    for series_dir in series_dirs[:3]:
        print(f"\n--- Processing: {series_dir.name} ---")
        
        volume, metadata = load_dicom_series_parallel(series_dir, workers=4, verbose=False)
        
        if volume is None:
            print(f"Skipping {series_dir.name} (failed to load)")
            continue
        
        try:
            mesh, spacing = extract_mesh_from_volume(
                volume=volume,
                metadata=metadata,
                threshold_method="percentile",
                threshold_percentile=60,
                smooth_iterations=2,
                decimate_triangles=50000,
                step_size=2,
            )
            
            output_file = output_dir / f"{series_dir.name}.ply"
            save_mesh(mesh, output_file)
            print(f"Saved: {output_file}")
            
        except Exception as e:
            print(f"Error processing {series_dir.name}: {e}")


if __name__ == "__main__":
    import sys
    
    examples = {
        "1": ("Basic extraction", basic_extraction_example),
        "2": ("Custom threshold", custom_threshold_example),
        "3": ("Multi-resolution", multi_resolution_example),
        "4": ("Batch processing", batch_processing_example),
    }
    
    print("\nMesh Extraction Examples")
    print("=" * 80)
    print("\nAvailable examples:")
    for key, (name, _) in examples.items():
        print(f"  {key}: {name}")
    print()
    
    if len(sys.argv) > 1:
        choice = sys.argv[1]
    else:
        choice = input("Select example (1-4, or 'all'): ").strip()
    
    if choice.lower() == "all":
        for name, func in examples.values():
            func()
            print("\n")
    elif choice in examples:
        examples[choice][1]()
    else:
        print("Invalid choice")


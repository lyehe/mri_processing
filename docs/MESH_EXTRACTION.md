# Surface Mesh Extraction from DICOM

This module provides tools to extract 3D surface meshes from DICOM medical imaging data using the marching cubes algorithm.

## Overview

The mesh extraction pipeline:

1. **Load DICOM Series** - Load and stack 2D DICOM slices into a 3D volume
2. **Threshold Segmentation** - Identify regions of interest using various thresholding methods
3. **Marching Cubes** - Extract isosurface mesh at the threshold level
4. **Post-processing** - Clean, smooth, and decimate the mesh
5. **Export/Visualize** - Save to various formats or view interactively

## Command Line Usage

After installing the package, use the `extract-mesh` command:

```bash
# Basic usage - saves to path/to/dicom/folder/mesh/[series_name].ply
extract-mesh path/to/dicom/folder

# Or specify custom output path
extract-mesh path/to/dicom/folder --output mesh.ply

# Custom threshold value
extract-mesh path/to/dicom/folder --output mesh.stl --threshold 500

# Use percentile thresholding (e.g., 60th percentile)
extract-mesh path/to/dicom/folder --output mesh.obj \
  --threshold-method percentile --threshold-percentile 60

# Smooth and decimate the mesh
extract-mesh path/to/dicom/folder --output mesh.ply \
  --smooth 5 --decimate 50000

# Faster extraction with coarser step size
extract-mesh path/to/dicom/folder --output mesh.ply --step-size 2

# Just visualize without saving
extract-mesh path/to/dicom/folder --output None
```

## Parameters

### Thresholding

- `--threshold FLOAT`: Explicit threshold value (overrides automatic methods)
- `--threshold-method {otsu,percentile,mean,median}`: Automatic threshold method
  - `otsu`: Otsu's method (good for bimodal distributions)
  - `percentile`: Use specific percentile of intensity values
  - `mean`: Use mean intensity
  - `median`: Use median intensity
- `--threshold-percentile FLOAT`: Percentile value (0-100) when using percentile method

### Mesh Processing

- `--smooth INT`: Number of Laplacian smoothing iterations (default: 2)
- `--decimate INT`: Target number of triangles for mesh decimation
- `--remove-small`: Remove small disconnected components (default: True)
- `--min-triangles INT`: Minimum triangles to keep a component (default: 100)
- `--step-size INT`: Marching cubes step size (1=finest, higher=coarser/faster)

### Output

- `--output PATH`: Output file path (extensions: .ply, .obj, .stl, .gltf)
- `--format {ply,obj,stl,gltf}`: Output format (auto-detected from extension)
- `--visualize/--no-visualize`: Show 3D viewer (default: True)

## Programmatic Usage

```python
from pathlib import Path
from mri_processing.loaders.dicom_loader import load_dicom_series_parallel
from mri_processing.utils.mesh_extraction import (
    extract_mesh_from_volume,
    save_mesh,
    visualize_mesh,
)

# Load DICOM series
volume, metadata = load_dicom_series_parallel(Path("path/to/dicom"))

# Extract mesh
mesh = extract_mesh_from_volume(
    volume=volume,
    metadata=metadata,
    threshold=None,  # Auto-compute
    threshold_method="otsu",
    smooth_iterations=2,
    decimate_triangles=100000,
    remove_small=True,
    step_size=1,
)

# Save mesh
save_mesh(mesh, Path("output.ply"))

# Or visualize
visualize_mesh(mesh)
```

## Output Formats

### PLY (Polygon File Format)
- **Recommended for general use**
- Stores geometry, color, normals
- Well-supported by most 3D software

### OBJ (Wavefront Object)
- Universal compatibility
- Text-based, human-readable
- Can be imported into Blender, MeshLab, etc.

### STL (Stereolithography)
- Standard for 3D printing
- Binary or ASCII format
- Widely supported by slicing software

### GLTF (GL Transmission Format)
- Modern format for web and real-time rendering
- Compact binary representation
- Good for Three.js, Babylon.js

## Tips for Best Results

### Choosing the Right Threshold

1. **Start with Otsu**: Good default for most cases
2. **Inspect histogram**: Use napari or similar to view intensity distribution
3. **Try percentile**: 50-70th percentile often works well for soft tissue
4. **Iterative refinement**: Extract with different thresholds and compare

### Performance Optimization

1. **Increase step_size**: Use 2-4 for quick previews (10x faster)
2. **Decimate early**: Reduce to ~50k triangles for interactive viewing
3. **Process subvolumes**: For very large datasets, extract regions of interest

### Quality Improvements

1. **Smoothing**: 1-5 iterations smooths out voxel artifacts
2. **Remove small components**: Eliminates noise and floating pieces
3. **Decimation**: Reduces file size while preserving shape (target ~100k triangles)

## Common Use Cases

### Brain Surface Extraction
```bash
extract-mesh brain_t1_mprage/ --output brain.ply \
  --threshold-method otsu \
  --smooth 3 \
  --decimate 100000
```

### Skull Segmentation
```bash
extract-mesh ct_head/ --output skull.stl \
  --threshold 300 \
  --smooth 2 \
  --decimate 200000
```

### Quick Preview
```bash
extract-mesh scan/ --output None \
  --step-size 3 \
  --smooth 1
```

## Dependencies

- **scikit-image**: Marching cubes algorithm and image processing
- **Open3D**: Mesh processing, smoothing, decimation, and visualization
- **NumPy**: Array operations
- **PyDICOM**: DICOM file reading

## Technical Details

### Marching Cubes Algorithm

The marching cubes algorithm (Lorensen & Cline, 1987) extracts an isosurface from a 3D scalar field:

1. Divides volume into cubes (voxels)
2. Determines which cube vertices are inside/outside the surface
3. Generates triangles that approximate the surface within each cube
4. Connects triangles to form a continuous mesh

### Physical Spacing

The pipeline respects DICOM voxel spacing (`PixelSpacing` and `SliceThickness`) to create meshes with correct physical dimensions in millimeters.

### Mesh Quality

- **Vertices**: Typically 50k-500k depending on resolution
- **Triangles**: Typically 100k-1M before decimation
- **Watertightness**: Marching cubes produces watertight meshes
- **Normals**: Automatically computed from triangle orientation

## Troubleshooting

### Empty or Small Mesh
- Threshold too high/low: try different values or methods
- Volume is mostly empty: check DICOM data
- Step size too large: reduce to 1 or 2

### Mesh Too Large/Complex
- Use decimation: `--decimate 50000`
- Increase step size: `--step-size 2`
- Remove small components: ensure `--remove-small` is enabled

### Noisy/Rough Surface
- Increase smoothing: `--smooth 5`
- Adjust threshold to capture main structure
- Remove small components with higher `--min-triangles`

### Visualization Issues
- Open3D window not opening: check display/graphics drivers
- Mesh appears inside-out: normals may be inverted (Open3D can fix this)
- Performance lag: decimate mesh to <100k triangles

## References

- Lorensen, W. E., & Cline, H. E. (1987). Marching cubes: A high resolution 3D surface construction algorithm. *ACM SIGGRAPH Computer Graphics*, 21(4), 163-169.
- Open3D: http://www.open3d.org/
- scikit-image: https://scikit-image.org/


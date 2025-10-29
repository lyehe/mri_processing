# Quick Start: 3D Mesh Extraction from DICOM

This guide will get you extracting 3D surface meshes from your DICOM data in minutes.

## Setup

1. Install dependencies:
```bash
uv sync
```

This will install scikit-image (marching cubes) and Open3D (mesh processing).

## Basic Usage

### 1. Extract and Visualize (Napari)
```bash
uv run extract-mesh data_1_organized/2001_t1_mprage_sag_p2_iso_0.9
```
This will:
- Load the DICOM series
- Automatically compute threshold (Otsu's method)
- Extract surface mesh
- **Save to `data_1_organized/2001_t1_mprage_sag_p2_iso_0.9/mesh/[series_name].ply`**
- Open napari 3D viewer showing both volume and surface mesh

### 1b. Use Open3D Viewer (Alternative)
```bash
uv run extract-mesh data_1_organized/2001_t1_mprage_sag_p2_iso_0.9 \
  --viewer open3d
```
Uses Open3D's standalone viewer instead of napari.

### 2. Custom Output Path
```bash
# By default, saves to input_dir/mesh/[series_name].ply
# Use --output to specify a custom path:
uv run extract-mesh data_1_organized/2001_t1_mprage_sag_p2_iso_0.9 \
  --output custom_location/brain.ply
```
Supports: `.ply`, `.obj`, `.stl`, `.gltf`

### 3. Custom Threshold
```bash
uv run extract-mesh data_1_organized/2001_t1_mprage_sag_p2_iso_0.9 \
  --output brain.ply \
  --threshold 500
```

### 4. Smooth and Simplify
```bash
uv run extract-mesh data_1_organized/2001_t1_mprage_sag_p2_iso_0.9 \
  --output brain.ply \
  --smooth 5 \
  --decimate 50000
```

### 5. Eliminate Internal Structures (NEW!)
```bash
# Keep only outer surface - perfect for brain/skull extraction
uv run extract-mesh data_1_organized/2001_t1_mprage_sag_p2_iso_0.9 \
  --output brain_outer.ply \
  --largest-only \
  --morphological-closing 3
```

## Common Workflows

### Brain Surface (T1 MRI)
```bash
# Clean outer brain surface without internal structures
uv run extract-mesh data_1_organized/2001_t1_mprage_sag_p2_iso_0.9 \
  --output brain_surface.ply \
  --threshold-method percentile \
  --threshold-percentile 65 \
  --largest-only \
  --morphological-closing 3 \
  --smooth 3 \
  --decimate 100000
```

### Skull (CT)
```bash
uv run extract-mesh ct_scan/ \
  --output skull.stl \
  --threshold 300 \
  --smooth 2 \
  --decimate 200000
```

### Quick Preview (Fast)
```bash
uv run extract-mesh data_1_organized/2001_t1_mprage_sag_p2_iso_0.9 \
  --output None \
  --step-size 3
```

## Key Parameters

| Parameter | Description | Default | Example |
|-----------|-------------|---------|---------|
| `--threshold` | Explicit threshold value | Auto (Otsu) | `--threshold 500` |
| `--threshold-method` | Auto method: otsu, percentile, mean, median | otsu | `--threshold-method percentile` |
| `--threshold-percentile` | Percentile (0-100) | 50 | `--threshold-percentile 60` |
| `--smooth` | Smoothing iterations | 2 | `--smooth 5` |
| `--decimate` | Target triangle count | None | `--decimate 50000` |
| `--step-size` | Resolution (1=finest) | 1 | `--step-size 2` |
| `--output` | Save path | None | `--output mesh.ply` |
| `--viewer` | Viewer type: napari, open3d | napari | `--viewer open3d` |
| `--show-volume` | Show volume with mesh (napari) | True | `--no-show-volume` |
| `--largest-only` | Keep only largest component | False | `--largest-only` |
| `--fill-holes` | Fill holes (watertight) | False | `--fill-holes` |
| `--morphological-closing` | Closing iterations (0=skip) | 0 | `--morphological-closing 3` |

## Eliminating Internal Structures

When extracting surfaces from medical images, you often want only the **outer surface** without internal cavities, sulci, or disconnected pieces.

### Method 1: Keep Largest Component Only
```bash
uv run extract-mesh your_data/ --largest-only
```
**Best for:** Brain extraction, skull extraction, single organ surfaces  
**Effect:** Removes all but the largest connected mesh component

### Method 2: Morphological Closing
```bash
uv run extract-mesh your_data/ --morphological-closing 3
```
**Best for:** Filling small internal holes and gaps  
**Effect:** Dilates then erodes the volume to close internal spaces  
**Recommended:** 3-5 iterations for most cases

### Method 3: Combined Approach (Recommended)
```bash
uv run extract-mesh your_data/ \
  --largest-only \
  --morphological-closing 3 \
  --smooth 3
```
**Best for:** Clean outer surfaces (brain, skull, organs)  
**Effect:** 
1. Closes internal gaps in volume
2. Extracts surface mesh
3. Keeps only largest component
4. Smooths the result

### Before vs After

**Without cleaning:**
- Multiple disconnected pieces
- Internal structures visible
- Holes and gaps
- Complex topology

**With `--largest-only --morphological-closing 3`:**
- Single connected surface
- Only outer boundary
- Closed surface (watertight)
- Simple topology

## Tips

### Finding the Right Threshold

1. **Start with Otsu** (automatic, works well for bimodal distributions)
```bash
uv run extract-mesh your_data/ --output None
```

2. **Try percentile** if Otsu doesn't work well
```bash
uv run extract-mesh your_data/ --threshold-method percentile --threshold-percentile 60
```

3. **Check the logs** for computed threshold value, then use explicit value:
```bash
uv run extract-mesh your_data/ --threshold 450
```

### Performance

**For quick previews:**
- Use `--step-size 2` or higher (4x-8x faster)
- Use `--decimate 10000` for very low poly
- Use `--smooth 1` or `0`

**For final quality:**
- Use `--step-size 1` (default)
- Use `--smooth 3` to `5`
- Use `--decimate 100000` to reduce file size while keeping quality

### Output Formats

- **PLY**: Best for general use, preserves normals and colors
- **STL**: Best for 3D printing
- **OBJ**: Best for import into Blender, Maya, etc.
- **GLTF**: Best for web/real-time rendering

## Programmatic Use

```python
from pathlib import Path
from mri_processing.loaders.dicom_loader import load_dicom_series_parallel
from mri_processing.utils.mesh_extraction import extract_mesh_from_volume, save_mesh

# Load DICOM
volume, metadata = load_dicom_series_parallel(Path("your_data/"))

# Extract mesh
mesh = extract_mesh_from_volume(
    volume=volume,
    metadata=metadata,
    threshold_method="otsu",
    smooth_iterations=3,
    decimate_triangles=100000
)

# Save
save_mesh(mesh, Path("output.ply"))
```

## Troubleshooting

**Empty or very small mesh:**
- Threshold is too high or too low
- Try different threshold methods or explicit values

**Mesh too complex / slow:**
- Use `--decimate` to reduce triangle count
- Use `--step-size 2` for faster extraction

**Rough/noisy surface:**
- Increase `--smooth` (try 5-10)
- Increase `--min-triangles` to remove small noise

**Viewer won't open:**
- Check if Open3D is installed: `uv pip list | grep open3d`
- Try `--no-visualize` to skip viewer
- Make sure you have graphics drivers installed

## Next Steps

- Read [docs/MESH_EXTRACTION.md](docs/MESH_EXTRACTION.md) for detailed documentation
- See `example_mesh_extraction.py` for programmatic examples
- Import meshes into Blender, MeshLab, or CloudCompare for further processing
- Use meshes for 3D printing, visualization, or analysis

## Examples in the Wild

### Brain Segmentation
Extract outer brain surface from T1-weighted MRI for visualization or surgical planning.

### Skull Reconstruction
Extract skull from CT for craniofacial surgery planning or 3D printing.

### Tumor/Lesion Visualization
Extract specific intensity ranges to visualize abnormalities in 3D.

### Multi-Tissue Segmentation
Run multiple extractions with different thresholds to capture different tissue types.


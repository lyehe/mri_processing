# MRI Processing - DICOM Viewer

A Python-based DICOM viewer using napari with parallel loading and comprehensive metadata display.

## Features

- Fast parallel DICOM loading using ThreadPoolExecutor
- Interactive 3D visualization with napari
- **Interactive clipping planes** for 3D exploration (NEW!)
- **3D surface mesh extraction** using marching cubes (NEW!)
- Comprehensive metadata extraction and display
- Multi-series comparison support
- Type-safe CLI using tyro
- Automatic slice ordering by Instance Number or Slice Location

## Installation

1. Install dependencies:
```bash
uv sync
```

This will install:
- napari (with Qt backend) for visualization
- pydicom for DICOM file reading
- numpy for array operations
- tyro for CLI interface
- scikit-image for mesh extraction (marching cubes)
- open3d for mesh processing and visualization

## Usage

The package is installed with entry point scripts. You can run them directly with `uv run`:

### Organize DICOM Files by Series

First, organize mixed DICOM files into series folders with documentation:

```bash
uv run python src/scripts/organize_series.py --source-dir data_1 --output-dir data_1_organized
# Or after installation:
uv run organize-series --source-dir data_1 --output-dir data_1_organized
```

This will:
- Group files by Series Instance UID
- Create separate folders for each series with a `dicom/` subdirectory
- Store all DICOM files in the `{series}/dicom/` folder
- Generate README.md for each series with full metadata
- Create an INDEX.md with overview of all series
- Copy files (use `--copy False` to move instead)

Options:
- `--source-dir`: Source directory containing mixed DICOM files (required)
- `--output-dir`: Output directory for organized structure (required)
- `--copy`: Copy files instead of moving (default: True)

### View a Single DICOM Series

View DICOM files from a single directory:

```bash
uv run python src/scripts/view_dicom.py --data-dir data_1
# Or after installation:
uv run view-dicom --data-dir data_1
```

Options:
- `--data-dir`: Path to directory containing DICOM files (required)
- `--workers`: Number of parallel workers (default: 4)
- `--show-metadata`: Display metadata in console (default: True)

Examples:
```bash
# View data_1 with default settings
uv run python src/scripts/view_dicom.py --data-dir data_1

# View a specific series from organized structure
uv run python src/scripts/view_dicom.py --data-dir data_1_organized/2001_t1_mprage_sag_p2_iso_0.9

# View with 8 workers for faster loading
uv run python src/scripts/view_dicom.py --data-dir data_2 --workers 8

# View without printing metadata
uv run python src/scripts/view_dicom.py --data-dir data_1 --show-metadata False
```

### View All Series from Organized Directory

View all series from an organized directory structure as separate layers:

```bash
uv run python src/scripts/view_organized.py --organized-dir data_1_organized
# Or after installation:
uv run view-organized --organized-dir data_1_organized
```

This will:
- Automatically detect all series folders
- Load each series as a separate layer in napari
- Apply different colormaps for different sequence types
- Enable multi-series comparison and overlay

Options:
- `--organized-dir`: Path to organized directory containing series folders (required)
- `--workers`: Number of parallel workers (default: 4)
- `--show-metadata`: Display metadata for all series in console (default: False)

Examples:
```bash
# View all series from data_1_organized
uv run python src/scripts/view_organized.py --organized-dir data_1_organized

# View with metadata printout
uv run python src/scripts/view_organized.py --organized-dir data_1_organized --show-metadata True
```

### View Series with Spatial Alignment ⭐ NEW!

View multiple DICOM series aligned in physical space using their metadata:

```bash
# Align specific series
uv run python src/scripts/view_aligned.py --series-dirs \
    data_1_organized/2001_t1_mprage_sag_p2_iso_0.9 \
    data_1_organized/3001_Ax\ CISS\ lower\ 1\ 2\ head
# Or after installation:
uv run view-aligned --series-dirs series1 series2

# Align all series from organized directory
uv run python src/scripts/view_organized_aligned.py --organized-dir data_1_organized
# Or after installation:
uv run view-organized-aligned --organized-dir data_1_organized
```

This will:
- Use DICOM spatial metadata (ImagePositionPatient, ImageOrientationPatient, PixelSpacing)
- Position each series in physical coordinate system
- Display volumes with correct spatial relationships
- Enable anatomical correspondence across sequences
- Show all measurements in millimeters (mm)

Options:
- `--series-dirs`: List of series directories to align (for view_aligned)
- `--organized-dir`: Organized directory (for view_organized_aligned)
- `--workers`: Number of parallel workers (default: 4)
- `--show-alignment-info`: Display spatial alignment details (default: True)

Examples:
```bash
# Compare T1 and CISS with alignment
uv run python src/scripts/view_aligned.py --series-dirs \
    data_1_organized/2001_t1_mprage_sag_p2_iso_0.9 \
    data_1_organized/3001_Ax\ CISS\ lower\ 1\ 2\ head

# View all series aligned
uv run python src/scripts/view_organized_aligned.py --organized-dir data_1_organized

# Without alignment info printout
uv run python src/scripts/view_aligned.py --series-dirs series1 series2 --show-alignment-info False
```

**Why use spatial alignment?**
- ✅ Compare different sequences anatomically
- ✅ Verify registration quality
- ✅ Make physical measurements in mm
- ✅ Overlay functional and structural data
- ✅ Quality control for patient movement

**Important Note:** Napari only supports scale+translate (not rotation). Volumes in the **same orientation** (e.g., all axial, or all MPRs) will align perfectly. Volumes in **different orientations** (e.g., sagittal + axial) will show correct relative positions but won't overlay perfectly. For full orientation support, use 3D Slicer or ITK-SNAP.

See [docs/SPATIAL_ALIGNMENT.md](docs/SPATIAL_ALIGNMENT.md) for detailed documentation.

### Extract 3D Surface Mesh ⭐ NEW!

Extract surface meshes from DICOM volumes using the marching cubes algorithm:

```bash
# Basic usage - saves to data_folder/mesh/[series_name].ply by default
uv run extract-mesh data_1_organized/2001_t1_mprage_sag_p2_iso_0.9

# Or specify custom output path
uv run extract-mesh data_1_organized/2001_t1_mprage_sag_p2_iso_0.9 --output brain.ply

# Custom threshold and processing
uv run extract-mesh data_1_organized/2001_t1_mprage_sag_p2_iso_0.9 \
    --output brain.stl \
    --threshold 500 \
    --smooth 5 \
    --decimate 100000

# Use percentile thresholding
uv run extract-mesh data_1_organized/3001_Ax\ CISS\ lower\ 1\ 2\ head \
    --output ciss.obj \
    --threshold-method percentile \
    --threshold-percentile 60

# Eliminate internal structures - clean outer surface only
uv run extract-mesh data_1_organized/2001_t1_mprage_sag_p2_iso_0.9 \
    --largest-only \
    --morphological-closing 3
```

**Key Features:**
- ✅ Automatic threshold computation (Otsu, percentile, mean, median)
- ✅ **Eliminate internal structures** - extract clean outer surfaces
- ✅ Mesh smoothing and decimation
- ✅ Multiple output formats (PLY, OBJ, STL, GLTF)
- ✅ Interactive 3D visualization with **napari** (default) or Open3D
- ✅ View mesh and original volume side-by-side
- ✅ Physical spacing preserved (mm units)
- ✅ Batch processing support

**Options:**
- `--threshold FLOAT`: Explicit threshold value
- `--threshold-method {otsu,percentile,mean,median}`: Auto-threshold method
- `--smooth INT`: Laplacian smoothing iterations (default: 2)
- `--decimate INT`: Target triangle count for mesh simplification
- `--largest-only`: Keep only largest component (removes internal structures)
- `--morphological-closing INT`: Fill internal gaps (3-5 recommended)
- `--step-size INT`: Marching cubes resolution (1=finest, higher=faster)
- `--output PATH`: Save mesh to file (supports .ply, .obj, .stl, .gltf)
- `--visualize/--no-visualize`: Show 3D viewer (default: True)

See [docs/MESH_EXTRACTION.md](docs/MESH_EXTRACTION.md) for detailed documentation and examples.

### View Multiple DICOM Series for Comparison

View multiple mixed series directories simultaneously:

```bash
uv run python src/scripts/view_all.py
# Or after installation:
uv run view-all
```

By default, this loads both `data_1` and `data_2` from the current directory.

You can specify custom directories:
```bash
uv run python src/scripts/view_all.py --data-dirs data_1 data_2 additional_data
```

Options:
- `--data-dirs`: List of directory paths (default: data_1 and data_2)
- `--workers`: Number of parallel workers (default: 4)
- `--show-metadata`: Display metadata in console (default: True)

**Note:** For mixed DICOM directories, files with different shapes will be automatically filtered to use only the most common shape.

## Metadata Displayed

The viewer extracts and displays comprehensive DICOM metadata including:

### Patient Information
- Name, ID, Birth Date, Sex

### Study Information
- Date, Time, Description, Study Instance UID

### Series Information
- Series Number, Description, Modality, Series Instance UID

### Image Information
- Number of slices, Volume shape, Dimensions (Rows x Columns)
- Pixel Spacing, Slice Thickness, Data Type

### Acquisition Parameters
- Echo Time (TE), Repetition Time (TR)
- Flip Angle, Magnetic Field Strength

## napari Controls

Once the viewer opens:

- **Navigate slices**: Scroll mouse wheel or use the slider
- **Adjust contrast**: Click and drag on the image
- **Toggle layers**: Click eye icon in left panel (multi-series mode)
- **3D mode**: Press `3` or click 2D/3D button
- **Clipping planes**: Use widget in right panel to slice through volumes ⭐ NEW!
- **Layer settings**: Use right panel for advanced controls
- **Blending modes**: Change in layer controls for overlay visualization

## Project Structure

```
mri_processing/
|-- src/
|   |-- mri_processing/              # Main package
|   |   |-- __init__.py
|   |   |-- loaders/                 # DICOM loading modules
|   |   |   |-- __init__.py
|   |   |   |-- dicom_loader.py      # Core parallel DICOM loader
|   |   |-- viewers/                 # Napari viewer modules
|   |   |   |-- __init__.py
|   |   |   |-- single_viewer.py     # Single series viewer
|   |   |   |-- multi_viewer.py      # Multi-series viewer
|   |   |   |-- organized_viewer.py  # Organized directory viewer
|   |   |-- utils/                   # Utility modules
|   |   |   |-- __init__.py
|   |   |   |-- organizer.py         # Series organization tools
|   |   |   |-- transform.py         # Spatial transformation tools
|   |   |   |-- registration.py      # Registration utilities
|   |   |   |-- mesh_extraction.py   # Mesh extraction using marching cubes
|   |   |-- scripts/                 # CLI entry points
|   |       |-- __init__.py
|   |       |-- view_dicom.py        # Single viewer CLI
|   |       |-- view_all.py          # Multi viewer CLI
|   |       |-- view_organized.py    # Organized viewer CLI
|   |       |-- organize_series.py   # Organizer CLI
|   |       |-- view_aligned.py      # Aligned viewer CLI
|   |       |-- view_organized_aligned.py  # Organized aligned viewer CLI
|   |       |-- extract_mesh.py      # Mesh extraction CLI
|   |-- scripts/                     # Alternative script location
|       |-- (symlinks or copies of CLI scripts)
|-- data_1/                          # DICOM dataset 1 (500 files, mixed)
|-- data_2/                          # DICOM dataset 2 (211 files, mixed)
|-- data_1_organized/                # Organized data_1 by series
|   |-- INDEX.md
|   |-- 1001_localizer/
|   |   |-- dicom/                   # DICOM files for this series
|   |   |-- README.md
|   |-- 2001_t1_mprage_sag_p2_iso_0.9/
|   |   |-- dicom/
|   |   |-- README.md
|   |-- 3001_Ax CISS lower 1 2 head/
|   |   |-- dicom/
|   |   |-- README.md
|   |-- 1005001_MPR COR 2mm/
|   |   |-- dicom/
|   |   |-- README.md
|   |-- 1009001_SAG MPR/
|       |-- dicom/
|       |-- README.md
|-- data_2_organized/                # Organized data_2 by series
|   |-- INDEX.md
|   |-- 3001_Ax CISS lower 1 2 head/
|   |   |-- dicom/
|   |   |-- README.md
|   |-- 1014001_MPR AX/
|       |-- dicom/
|       |-- README.md
|-- docs/
|   |-- MR_SEQUENCES_EXPLAINED.md    # Comprehensive MR guide
|   |-- MESH_EXTRACTION.md           # Mesh extraction documentation
|   |-- SPATIAL_ALIGNMENT.md         # Spatial alignment documentation
|   |-- ARCHITECTURE.md              # System architecture
|-- pyproject.toml                   # Project config & dependencies
|-- README.md                        # This file
```

## Technical Details

### Parallel Loading

The loader uses Python's `concurrent.futures.ThreadPoolExecutor` to load multiple DICOM files simultaneously, significantly improving load times for large series.

### Automatic Shape Filtering

When loading mixed DICOM directories, the loader automatically:
1. Detects all unique image dimensions
2. Identifies the most common shape
3. Filters files to use only the most common shape
4. Provides warnings about skipped files

This prevents errors when directories contain multiple series with different dimensions (e.g., localizers, MPRs, and main acquisitions).

### Slice Ordering

Slices are automatically sorted using the following priority:
1. Instance Number (if available)
2. Slice Location (if available)
3. Image Position Patient Z-coordinate (if available)
4. Default ordering (if none available)

### Type Safety

All code uses Python 3.12 type hints with tyro for type-safe CLI argument parsing.

## Troubleshooting

### Import Errors

If you see import errors, ensure dependencies are installed:
```bash
uv sync
```

### Qt Platform Plugin Error

If napari fails to launch, you may need to install Qt:
```bash
uv add "napari[all]"
```

### DICOM Loading Failures

If files fail to load:
- Check that the directory contains valid DICOM files
- Some files may be corrupted and will be skipped automatically
- Check console output for specific error messages

### Shape Mismatch Warnings

If you see warnings about different image shapes:
- This is normal for mixed DICOM directories containing multiple series
- The loader automatically uses the most common shape
- To view all series separately, use `organize_series.py` first, then `view_organized.py`
- Check console output to see which shapes were found and how many files were skipped

## Related Documentation

- [Clipping Planes](docs/CLIPPING_PLANES.md) - Interactive 3D exploration with clipping planes ⭐ NEW!
- [Mesh Extraction Guide](docs/MESH_EXTRACTION.md) - Complete guide to 3D surface mesh extraction
- [Spatial Alignment](docs/SPATIAL_ALIGNMENT.md) - Multi-series spatial alignment
- [MR Sequences Explained](docs/MR_SEQUENCES_EXPLAINED.md) - Understanding MRI sequences
- [Architecture](docs/ARCHITECTURE.md) - System design and implementation

## Future Enhancements

Potential additions:
- Advanced segmentation algorithms
- Multi-label mesh extraction
- Mesh analysis and measurements
- Export to NIfTI format
- ROI drawing and measurements
- Advanced registration tools

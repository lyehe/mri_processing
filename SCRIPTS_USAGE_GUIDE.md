# MRI Processing Scripts - Usage Guide

This guide explains how to use all the CLI scripts in the MRI processing codebase.

## 📋 Available Scripts

The codebase includes 8 CLI scripts for different tasks:

1. **`view-dicom`** - View a single DICOM series
2. **`view-all`** - Compare multiple DICOM series side-by-side
3. **`view-organized`** - View all series from an organized directory
4. **`view-aligned`** - View spatially aligned DICOM series
5. **`view-organized-aligned`** - View organized series with spatial alignment
6. **`organize-series`** - Organize mixed DICOM files by series
7. **`reorganize-dicom`** - Move DICOM files into `dicom/` subdirectories
8. **`extract-mesh`** - Extract 3D surface mesh from DICOM volume

## 🚀 Quick Start

### Installation

First, ensure the package is installed:

```bash
# Install with all dependencies
uv sync

# Or with development dependencies
uv sync --extra dev
```

## 📖 Script Details

### 1. `view-dicom` - View Single DICOM Series

**Purpose:** View a single DICOM series with interactive 3D clipping planes.

**Usage:**
```bash
# Basic usage
uv run view-dicom --data-dir path/to/dicom/series

# With options
uv run view-dicom --data-dir data_1_organized/2001_t1_mprage_sag_p2_iso_0.9 --workers 8 --no-metadata
```

**Options:**
- `--data-dir` (required): Path to directory containing DICOM files
- `--workers` (default: 4): Number of parallel workers for loading
- `--metadata / --no-metadata` (default: show): Whether to print metadata

**What it does:**
- Loads DICOM series in parallel
- Displays volume in napari 3D viewer
- Adds interactive clipping plane widget
- Shows metadata (patient info, acquisition parameters)

**Example:**
```bash
uv run view-dicom --data-dir data_1_organized/1001_localizer
```

---

### 2. `view-all` - Compare Multiple Series

**Purpose:** Load and compare multiple DICOM series from different directories side-by-side.

**Usage:**
```bash
# View two series
uv run view-all --data-dirs data_1/series1 data_1/series2

# View three series with custom workers
uv run view-all --data-dirs series1 series2 series3 --workers 8
```

**Options:**
- `--data-dirs` (required): List of directory paths (space-separated)
- `--workers` (default: 4): Number of parallel workers

**What it does:**
- Loads multiple series in parallel
- Displays all in single napari viewer with different layers
- Assigns different colormaps for easy comparison
- Interactive clipping planes apply to all layers

**Example:**
```bash
uv run view-all --data-dirs \
    data_1_organized/1001_localizer \
    data_1_organized/2001_t1_mprage_sag_p2_iso_0.9
```

---

### 3. `view-organized` - View Organized Directory

**Purpose:** Auto-detect and view all series in an organized directory structure.

**Usage:**
```bash
# View all series in organized directory
uv run view-organized --organized-dir data_1_organized

# With custom workers
uv run view-organized --organized-dir data_2_organized --workers 8
```

**Options:**
- `--organized-dir` (required): Path to organized directory (containing multiple series)
- `--workers` (default: 4): Number of parallel workers

**What it does:**
- Auto-discovers all series subdirectories
- Loads each series with appropriate colormap
- Displays all in single viewer for comparison
- Smart colormap assignment based on sequence type (T1, T2, localizer, etc.)

**Example:**
```bash
uv run view-organized --organized-dir data_1_organized
```

---

### 4. `view-aligned` - View Spatially Aligned Series

**Purpose:** View multiple DICOM series with spatial alignment using transformation matrices.

**Usage:**
```bash
# View aligned series
uv run view-aligned --series-dirs series1 series2

# With custom workers
uv run view-aligned --series-dirs series1 series2 series3 --workers 8
```

**Options:**
- `--series-dirs` (required): List of series directories (space-separated)
- `--workers` (default: 4): Number of parallel workers

**What it does:**
- Loads series and their transformation matrices (if available)
- Applies spatial transformations for proper alignment
- Displays in napari with correct spatial positioning
- Useful for multi-modal imaging or time-series

**Requirements:**
- Each series directory should have `transformation.yaml` file (optional)

**Example:**
```bash
uv run view-aligned --series-dirs \
    data_1_organized/1001_localizer \
    data_1_organized/2001_t1_mprage_sag_p2_iso_0.9
```

---

### 5. `view-organized-aligned` - View Organized with Alignment

**Purpose:** Combine organized directory viewing with spatial alignment.

**Usage:**
```bash
# View organized directory with alignment
uv run view-organized-aligned --organized-dir data_1_organized

# With custom workers
uv run view-organized-aligned --organized-dir data_1_organized --workers 8
```

**Options:**
- `--organized-dir` (required): Path to organized directory
- `--workers` (default: 4): Number of parallel workers

**What it does:**
- Auto-discovers all series in organized directory
- Applies spatial transformations from `transformation.yaml` files
- Displays all series with proper alignment
- Best for viewing complete MRI studies

**Example:**
```bash
uv run view-organized-aligned --organized-dir data_1_organized
```

---

### 6. `organize-series` - Organize DICOM Files

**Purpose:** Organize mixed DICOM files into separate directories by series.

**Usage:**
```bash
# Basic organization
uv run organize-series --source-dir data_mixed --output-dir data_organized

# With options
uv run organize-series \
    --source-dir data_raw \
    --output-dir data_sorted \
    --mode copy \
    --no-markdown
```

**Options:**
- `--source-dir` (required): Directory with mixed DICOM files
- `--output-dir` (required): Output directory for organized series
- `--mode` (default: copy): 'copy' or 'move' files
- `--markdown / --no-markdown` (default: generate): Generate README.md files
- `--master-index / --no-master-index` (default: create): Create INDEX.md

**What it does:**
- Scans source directory for DICOM files
- Groups files by Series Instance UID
- Creates separate directory for each series
- Generates markdown documentation with metadata
- Creates master index for easy navigation

**Directory Structure Created:**
```
data_organized/
├── INDEX.md                                    # Master index
├── 1001_localizer/
│   ├── dicom/                                  # DICOM files
│   │   ├── 39768985
│   │   ├── 39768996
│   │   └── ...
│   └── README.md                               # Series metadata
├── 2001_t1_mprage_sag_p2_iso_0.9/
│   ├── dicom/
│   └── README.md
└── ...
```

**Example:**
```bash
# Organize mixed DICOM files
uv run organize-series --source-dir data_raw --output-dir data_1_organized

# Move instead of copy
uv run organize-series --source-dir data_raw --output-dir data_organized --mode move
```

---

### 7. `reorganize-dicom` - Move Files to dicom/ Subdirectories

**Purpose:** Reorganize existing series directories by moving DICOM files into `dicom/` subdirectories.

**Usage:**
```bash
# Reorganize single series
uv run reorganize-dicom --series-dir data_1_organized/1001_localizer

# Reorganize entire organized directory
uv run reorganize-dicom --organized-dir data_1_organized

# Dry run (preview changes)
uv run reorganize-dicom --organized-dir data_1_organized --dry-run
```

**Options:**
- `--series-dir`: Path to single series directory
- `--organized-dir`: Path to organized directory (all series)
- `--dry-run`: Preview changes without moving files

**What it does:**
- Identifies DICOM files in series root directory
- Creates `dicom/` subdirectory if needed
- Moves DICOM files into `dicom/` subdirectory
- Preserves README.md, transformation.yaml, and other non-DICOM files
- Skips already-reorganized directories

**Before:**
```
1001_localizer/
├── 39768985          # DICOM files in root
├── 39768996
├── 39769007
└── README.md
```

**After:**
```
1001_localizer/
├── dicom/            # DICOM files organized
│   ├── 39768985
│   ├── 39768996
│   └── 39769007
└── README.md
```

**Example:**
```bash
# Preview what will be reorganized
uv run reorganize-dicom --organized-dir data_1_organized --dry-run

# Actually reorganize
uv run reorganize-dicom --organized-dir data_1_organized

# Reorganize single series
uv run reorganize-dicom --series-dir data_1_organized/2001_t1_mprage_sag_p2_iso_0.9
```

---

### 8. `extract-mesh` - Extract 3D Surface Mesh

**Purpose:** Extract 3D surface mesh from DICOM volume using marching cubes algorithm.

**Usage:**
```bash
# Basic mesh extraction
uv run extract-mesh --data-dir path/to/dicom/series --output mesh.ply

# With advanced options
uv run extract-mesh \
    --data-dir data_1_organized/2001_t1_mprage_sag_p2_iso_0.9 \
    --output brain_mesh.ply \
    --threshold-method percentile \
    --threshold-percentile 75 \
    --smooth-iterations 3 \
    --decimate-triangles 50000 \
    --largest-only \
    --viewer napari
```

**Options:**
- `--data-dir` (required): Path to DICOM series directory
- `--output` (required): Output mesh file path (.ply, .obj, .stl, .gltf)
- `--threshold`: Explicit threshold value
- `--threshold-method` (default: otsu): 'otsu', 'percentile', 'mean', 'median'
- `--threshold-percentile` (default: 50): Percentile for percentile method
- `--smooth-iterations` (default: 2): Laplacian smoothing iterations
- `--decimate-triangles`: Target triangle count for decimation
- `--remove-small / --no-remove-small` (default: remove): Remove small components
- `--min-component-triangles` (default: 100): Min triangles to keep component
- `--largest-only`: Keep only largest connected component
- `--fill-holes`: Fill holes for watertight surface
- `--morphological-closing` (default: 0): Closing iterations on volume
- `--step-size` (default: 1): Marching cubes step size
- `--viewer` (default: napari): 'napari' or 'open3d' for visualization
- `--visualize / --no-visualize` (default: visualize): Show mesh after extraction
- `--workers` (default: 4): Parallel workers for loading

**What it does:**
1. Loads DICOM series
2. Computes threshold (automatic or manual)
3. Extracts surface using marching cubes
4. Applies post-processing (smoothing, decimation, cleaning)
5. Saves mesh to file
6. Visualizes result in napari or Open3D

**Threshold Methods:**
- **otsu**: Automatic Otsu thresholding (good default)
- **percentile**: Use Nth percentile of intensity values
- **mean**: Use mean intensity
- **median**: Use median intensity
- **manual**: Use explicit threshold value

**Example - Basic:**
```bash
# Simple mesh extraction with Otsu threshold
uv run extract-mesh \
    --data-dir data_1_organized/2001_t1_mprage_sag_p2_iso_0.9 \
    --output brain.ply
```

**Example - Advanced:**
```bash
# High-quality mesh with post-processing
uv run extract-mesh \
    --data-dir data_1_organized/2001_t1_mprage_sag_p2_iso_0.9 \
    --output brain_high_quality.ply \
    --threshold-method percentile \
    --threshold-percentile 70 \
    --smooth-iterations 5 \
    --decimate-triangles 100000 \
    --largest-only \
    --fill-holes \
    --viewer napari
```

**Example - External Surface Only:**
```bash
# Extract only outer surface (remove internal structures)
uv run extract-mesh \
    --data-dir data_1_organized/2001_t1_mprage_sag_p2_iso_0.9 \
    --output brain_outer.ply \
    --largest-only \
    --morphological-closing 3 \
    --smooth-iterations 3
```

---

## 🔄 Common Workflows

### Workflow 1: From Raw DICOMs to Visualization

```bash
# Step 1: Organize mixed DICOM files
uv run organize-series --source-dir data_raw --output-dir data_organized

# Step 2: View organized series
uv run view-organized --organized-dir data_organized

# Step 3: Extract mesh from specific series
uv run extract-mesh \
    --data-dir data_organized/2001_t1_mprage_sag_p2_iso_0.9 \
    --output brain.ply
```

### Workflow 2: Compare Multiple Acquisitions

```bash
# View multiple series side-by-side
uv run view-all --data-dirs \
    data_organized/1001_localizer \
    data_organized/2001_t1_mprage_sag_p2_iso_0.9 \
    data_organized/3001_Ax_CISS
```

### Workflow 3: Clean Up Directory Structure

```bash
# Step 1: Check what will be reorganized (dry run)
uv run reorganize-dicom --organized-dir data_1_organized --dry-run

# Step 2: Actually reorganize
uv run reorganize-dicom --organized-dir data_1_organized

# Step 3: View reorganized data
uv run view-organized --organized-dir data_1_organized
```

### Workflow 4: Spatial Alignment Analysis

```bash
# View spatially aligned series
uv run view-organized-aligned --organized-dir data_1_organized
```

---

## 🎮 Interactive Controls (Napari Viewers)

All viewer scripts open napari with these controls:

### Mouse Controls:
- **Scroll wheel**: Navigate through slices (2D view)
- **Click and drag**: Adjust contrast/brightness
- **Right-click drag**: Pan view
- **Shift + drag**: Rotate view (3D mode)

### Keyboard Shortcuts:
- **Ctrl/Cmd + E**: Toggle 2D/3D view
- **Ctrl/Cmd + Y**: Toggle grid mode
- **Ctrl/Cmd + R**: Reset view

### Clipping Plane Widget:
- **Plane Selection**: Choose X, Y, or Z axis
- **Position Slider**: Move clipping plane
- **Enable/Disable**: Toggle clipping on/off
- **Apply to All**: Apply clipping to all layers or single layer
- **Show 2D Slice**: Display 2D slice at clipping position

---

## 💡 Tips and Best Practices

### Performance Tips

1. **Adjust worker count** based on your CPU:
   ```bash
   # For 8-core CPU
   uv run view-dicom --data-dir path --workers 8
   ```

2. **Use dry-run** before reorganizing:
   ```bash
   uv run reorganize-dicom --organized-dir data --dry-run
   ```

3. **Decimate large meshes** for better performance:
   ```bash
   uv run extract-mesh --data-dir path --output mesh.ply --decimate-triangles 50000
   ```

### Quality Tips

1. **Use appropriate threshold method**:
   - **Otsu**: Good general-purpose default
   - **Percentile 70-80**: Better for brain tissue
   - **Manual**: When you know the intensity range

2. **Post-processing for clean meshes**:
   ```bash
   uv run extract-mesh \
       --data-dir path \
       --output mesh.ply \
       --smooth-iterations 3 \
       --largest-only \
       --remove-small
   ```

3. **Organize before viewing**:
   - Always organize raw DICOM data first
   - Generates useful metadata documentation
   - Makes data easier to navigate

### Organization Tips

1. **Use copy mode** for safety:
   ```bash
   uv run organize-series --source-dir raw --output-dir organized --mode copy
   ```

2. **Generate documentation**:
   ```bash
   # Keep markdown generation (default)
   uv run organize-series --source-dir raw --output-dir organized --markdown
   ```

3. **Consistent directory structure**:
   ```
   project/
   ├── data_1_raw/           # Original DICOM files
   ├── data_1_organized/     # Organized by series
   └── meshes/               # Extracted meshes
   ```

---

## 🐛 Troubleshooting

### Problem: Script not found

```bash
# Solution: Make sure package is installed
uv sync

# Or run directly
uv run python src/mri_processing/scripts/view_dicom.py --help
```

### Problem: Import errors

```bash
# Solution: Reinstall package
uv sync --reinstall
```

### Problem: Napari window doesn't appear

```bash
# Check if QT backend is available
uv run python -c "import qtpy; print('QT available')"
```

### Problem: Out of memory when loading large series

```bash
# Solution: Reduce workers
uv run view-dicom --data-dir path --workers 2
```

### Problem: Mesh extraction too slow

```bash
# Solution: Increase step size
uv run extract-mesh --data-dir path --output mesh.ply --step-size 2
```

---

## 📚 Additional Resources

- **API Documentation**: See docstrings in each script
- **SOLID Architecture**: See `docs/SOLID_REFACTORING.md`
- **Testing Guide**: See `TESTING_AND_MIGRATION.md`
- **Mesh Extraction Guide**: See `QUICKSTART_MESH.md`
- **Architecture**: See `docs/ARCHITECTURE.md`

---

## 🔗 Quick Reference

| Script | Purpose | Key Option |
|--------|---------|------------|
| `view-dicom` | View single series | `--data-dir` |
| `view-all` | Compare series | `--data-dirs` (multiple) |
| `view-organized` | Auto-view organized dir | `--organized-dir` |
| `view-aligned` | Spatial alignment | `--series-dirs` |
| `view-organized-aligned` | Organized + aligned | `--organized-dir` |
| `organize-series` | Organize by series | `--source-dir`, `--output-dir` |
| `reorganize-dicom` | Move to dicom/ | `--organized-dir`, `--dry-run` |
| `extract-mesh` | Extract 3D mesh | `--data-dir`, `--output` |

---

**All scripts support `--help` for detailed options:**
```bash
uv run view-dicom --help
uv run organize-series --help
uv run extract-mesh --help
```



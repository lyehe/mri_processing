## Clean Architecture Summary

This document describes the reorganized codebase structure for the MRI Processing project.

## Project Structure

The codebase now follows a clean architecture with proper separation of concerns:

```
mri_processing/
├── src/                              # Source code root
│   └── mri_processing/               # Main package
│       ├── __init__.py               # Package initialization & exports
│       ├── loaders/                  # Data loading layer
│       │   ├── __init__.py
│       │   └── dicom_loader.py       # Parallel DICOM loading
│       ├── viewers/                  # Presentation layer
│       │   ├── __init__.py
│       │   ├── single_viewer.py      # Single series napari viewer
│       │   ├── multi_viewer.py       # Multi-series comparison viewer
│       │   └── organized_viewer.py   # Organized directory viewer
│       ├── utils/                    # Business logic/utilities
│       │   ├── __init__.py
│       │   └── organizer.py          # Series organization tools
│       └── scripts/                  # CLI entry points
│           ├── __init__.py
│           ├── view_dicom.py         # Single viewer CLI
│           ├── view_all.py           # Multi viewer CLI
│           ├── view_organized.py     # Organized viewer CLI
│           └── organize_series.py    # Organizer CLI
├── data_1/                           # Raw DICOM data (mixed series)
├── data_2/                           # Raw DICOM data (mixed series)
├── data_1_organized/                 # Organized by series
├── data_2_organized/                 # Organized by series
├── docs/                             # Documentation
│   ├── ARCHITECTURE.md               # This file
│   └── MR_SEQUENCES_EXPLAINED.md     # MR imaging guide
├── pyproject.toml                    # Package configuration
└── README.md                         # User documentation
```

## Architecture Layers

### 1. Data Layer (`loaders/`)

**Purpose:** Handle all data I/O operations

**Modules:**
- `dicom_loader.py`: Core DICOM file loading with parallel processing
  - `load_single_dicom()`: Load individual DICOM file
  - `load_dicom_series_parallel()`: Parallel batch loading
  - `extract_metadata()`: Extract key DICOM metadata
  - `print_metadata()`: Formatted metadata display

**Responsibilities:**
- File I/O operations
- DICOM parsing
- Metadata extraction
- Data validation
- Shape filtering for mixed series

### 2. Presentation Layer (`viewers/`)

**Purpose:** Handle all UI/visualization logic

**Modules:**
- `single_viewer.py`: View one DICOM series
- `multi_viewer.py`: Compare multiple series from different directories
- `organized_viewer.py`: View all series from organized directory structure

**Responsibilities:**
- Napari viewer creation and configuration
- Layer management
- Colormap assignment
- User interaction handling
- UI controls and help text

### 3. Business Logic Layer (`utils/`)

**Purpose:** Core business logic and data processing

**Modules:**
- `organizer.py`: Series organization utilities
  - `sanitize_folder_name()`: Clean filename generation
  - `generate_markdown()`: Documentation generation
  - `create_master_index()`: Master index creation
  - `organize_dicom_series()`: Main organization logic

**Responsibilities:**
- Series grouping by UID
- Folder structure creation
- Markdown documentation generation
- File copying/moving operations

### 4. Application Layer (`scripts/`)

**Purpose:** CLI entry points that tie everything together

**Modules:**
- `view_dicom.py`: Single series viewer entry point
- `view_all.py`: Multi-series viewer entry point
- `view_organized.py`: Organized viewer entry point
- `organize_series.py`: Series organizer entry point

**Responsibilities:**
- CLI argument parsing (using tyro)
- Calling appropriate modules
- Minimal business logic (just orchestration)

## Design Principles

### 1. **Separation of Concerns**
Each module has a single, well-defined responsibility:
- Loaders handle data
- Viewers handle visualization
- Utils handle business logic
- Scripts handle CLI

### 2. **Dependency Direction**
Dependencies flow inward:
```
Scripts → Viewers → Loaders
       → Utils   → Loaders
```

Scripts can import from viewers and utils, but loaders should have no dependencies on higher layers.

### 3. **Reusability**
All core functionality is in importable modules, not scripts. Scripts are thin wrappers that:
- Parse CLI arguments
- Call appropriate module functions
- Handle minimal orchestration

### 4. **Type Safety**
- All functions use type hints (Python 3.12+)
- Docstrings use `:param` and `:return` style
- Type hints are enforced where possible

### 5. **Modularity**
Each component can be:
- Imported independently
- Tested independently
- Extended without affecting others

## Package Installation

The package is configured in `pyproject.toml` with:

```toml
[project.scripts]
view-dicom = "mri_processing.scripts.view_dicom:main"
view-all = "mri_processing.scripts.view_all:main"
view-organized = "mri_processing.scripts.view_organized:main"
organize-series = "mri_processing.scripts.organize_series:main"
```

This creates console entry points that can be run as commands after installation.

## Usage Patterns

### As a Library

```python
from mri_processing import load_dicom_series_parallel
from mri_processing.viewers import view_single_series
from mri_processing.utils import organize_dicom_series

# Load DICOM series
volume, metadata = load_dicom_series_parallel("data/series1")

# Organize files
organize_dicom_series("data_mixed", "data_organized")

# View in napari
view_single_series("data/series1")
```

### As CLI Tools

```bash
# Direct script execution
uv run python src/scripts/view_dicom.py --data-dir data_1

# Installed console scripts (after uv sync)
uv run view-dicom --data-dir data_1
uv run organize-series --source-dir data_1 --output-dir data_1_organized
```

## Key Features

### 1. Parallel DICOM Loading
- ThreadPoolExecutor for concurrent file loading
- Configurable worker count
- Automatic error handling and reporting

### 2. Automatic Shape Filtering
- Detects multiple image dimensions in mixed directories
- Automatically uses most common shape
- Warns about skipped files

### 3. Series Organization
- Groups by Series Instance UID
- Generates comprehensive markdown documentation
- Creates master index for easy navigation

### 4. Flexible Visualization
- Single series viewing
- Multi-series comparison
- Organized directory viewing with auto-detection
- Smart colormap assignment by sequence type

## Testing

To test the reorganized structure:

```bash
# Install/reinstall package
uv sync

# Test CLI help
uv run python src/scripts/view_dicom.py --help

# Test actual viewing
uv run python src/scripts/view_dicom.py --data-dir data_1_organized/2001_t1_mprage_sag_p2_iso_0.9

# Test as library
python -c "from mri_processing import load_dicom_series_parallel; print('Import successful!')"
```

## Migration from Old Structure

### Old Structure (Flat)
```
mri_processing/
├── dicom_loader.py        # Everything mixed together
├── view_dicom.py
├── view_all.py
└── ...
```

### New Structure (Layered)
```
mri_processing/
└── src/
    └── mri_processing/
        ├── loaders/       # Data layer
        ├── viewers/       # Presentation layer
        ├── utils/         # Business logic
        └── scripts/       # CLI layer
```

### Benefits
1. **Clear boundaries**: Each layer has defined responsibilities
2. **Better testability**: Modules can be tested in isolation
3. **Easier maintenance**: Changes are localized to specific layers
4. **Professional structure**: Follows Python packaging best practices
5. **Reusable components**: Can import and use individual parts

## Future Enhancements

With this clean architecture, future additions become easier:

1. **New viewers**: Add to `viewers/` (e.g., 3D volume rendering)
2. **New loaders**: Add to `loaders/` (e.g., NIfTI support)
3. **New utilities**: Add to `utils/` (e.g., image processing)
4. **New CLIs**: Add to `scripts/` (e.g., batch processing)
5. **Tests**: Add `tests/` directory with unit/integration tests
6. **API**: Add `api/` layer for REST/GraphQL endpoints

## SOLID Principles Refactoring

The codebase has been refactored to follow SOLID principles for improved maintainability and extensibility:

### Refactored Components

1. **Clipping Plane Widget** - Split into 6 focused classes following SRP
2. **DICOM Loader** - Modular pipeline with 8 specialized components
3. **Mesh Extraction** - Strategy pattern for thresholds and visualization (OCP)

### Key Improvements

- **Single Responsibility**: Each class has one clear purpose
- **Open/Closed**: Extend via strategies without modifying existing code
- **Dependency Inversion**: Components depend on abstractions (protocols)
- **Better Testability**: Components can be tested in isolation
- **Greater Extensibility**: Add features without breaking changes

### Documentation

- **Full Guide**: [`docs/SOLID_REFACTORING.md`](SOLID_REFACTORING.md) - Complete refactoring documentation
- **Quick Reference**: [`docs/SOLID_QUICK_REFERENCE.md`](SOLID_QUICK_REFERENCE.md) - Developer quick guide

### Backward Compatibility

All refactored components maintain backward compatibility with the original API.

```python
# Original API still works
from mri_processing.loaders.dicom_loader import load_dicom_series_parallel

# New modular API also available
from mri_processing.loaders.dicom_loader_refactored import DicomSeriesLoader
```

## Summary

The reorganized codebase provides:
- ✅ Clean separation of concerns
- ✅ Professional package structure
- ✅ Type-safe code
- ✅ Reusable components
- ✅ Easy to test and maintain
- ✅ Follows Python best practices
- ✅ Extensible architecture
- ✅ **SOLID principles applied throughout**
- ✅ **Strategy patterns for extensibility**
- ✅ **Protocol-based abstractions for flexibility**


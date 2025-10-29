# Interactive Clipping Planes in Napari

## Overview

All napari viewers in this project now include an **interactive clipping plane widget** that allows you to slice through 3D volumes and meshes in real-time. This is perfect for exploring internal structures and analyzing specific regions.

## How to Use

### 1. Open Any Viewer in 3D Mode

The clipping plane widget is available in all viewers:
- `view-dicom` - Single series viewer
- `view-all` - Multi-series viewer
- `view-organized` - Organized series viewer
- `view-aligned` - Spatially aligned viewer
- `extract-mesh` - Mesh extraction with napari viewer

### 2. Locate the Widget

The clipping plane widget appears in the **right panel** of the napari window:
- Look for "Clipping Planes" tab
- It's docked alongside layer controls

### 3. Basic Controls

```
┌─────────────────────────────────┐
│ Layer:     [Select Layer ▼]     │
│ Plane:     [X-axis ▼]           │
│ Position:  ────●─────  50%      │
│ [Enable Clipping]  [Reset]      │
│ ☑ Apply to All Layers           │
│                                 │
│ 2D Slice View:                  │
│ Source:    [Select Volume ▼]    │
│ [Show 2D Slice]                 │
└─────────────────────────────────┘
```

**Layer**: Select which volume or mesh to clip  
**Plane**: Choose clipping plane orientation (X, Y, or Z axis)  
**Position**: Slider to move the plane through the volume  
**Enable Clipping**: Toggle clipping on/off  
**Reset**: Remove all clipping planes  
**Apply to All Layers**: When checked, clipping applies to all visible layers simultaneously  
**2D Slice Source**: Select which volume layer to extract slices from (only shows voxel grids)  
**Show 2D Slice**: Display a 2D cross-section at the clipping plane position

## Features

### Multi-Axis Clipping
- **X-axis**: Slice left/right (sagittal view)
- **Y-axis**: Slice front/back (coronal view)
- **Z-axis**: Slice top/bottom (axial view)

### Real-Time Updates
- Move the slider to see instant updates
- Switch between axes dynamically
- No lag even with large volumes

### Multi-Layer Support
- Each layer can have its own clipping plane
- Switch between layers in the dropdown
- Combine with layer visibility controls
- **Apply to All Layers**: Check this to clip all visible layers at once (default)

### 2D Slice View
- Display a 2D cross-section at the clipping plane position
- **Source Selection**: Choose which volume to slice from (only voxel grids, not meshes)
- Automatically updates as you move the clipping plane slider
- Shows exact slice data for detailed inspection
- Useful for comparing different volumes side-by-side

## Use Cases

### 1. Explore Brain Structures
```bash
uv run view-dicom --data-dir brain_scan/
```
- Enable clipping in 3D view
- Slice through to see internal anatomy
- Toggle between axes for different perspectives

### 2. Analyze Mesh and Volume Together
```bash
uv run extract-mesh brain_scan/
```
- View extracted mesh with original volume
- Use clipping to verify mesh accuracy
- Compare surface with internal structures

### 3. Compare Multiple Series
```bash
uv run view-aligned --series-dirs series1/ series2/
```
- Clip through aligned volumes simultaneously
- Verify anatomical correspondence
- Inspect registration quality

### 4. Inspect Specific Regions
- Clip to region of interest (ROI)
- Hide surrounding anatomy
- Focus analysis on specific structures

## Tips and Tricks

### Combine with Layer Controls
1. Adjust opacity to see through volumes
2. Use clipping to reveal internal structures
3. Toggle layer visibility for comparison

### Quick Workflow
1. Switch to 3D view (press `3` or click button)
2. Select layer in clipping widget
3. Choose clipping axis
4. Enable clipping
5. Move slider to explore

### Best Practices
- **Start with Z-axis** for axial slicing (most intuitive)
- **Use position slider** for precise control
- **Reset before changing** to avoid confusion
- **Combine with rotation** for comprehensive view

## Keyboard Shortcuts

While using napari:
- `3`: Toggle between 2D and 3D view
- Mouse drag: Rotate view
- Scroll: Zoom
- Shift + drag: Pan

## Examples

### Example 1: Brain Surface Exploration
```bash
# Extract brain mesh with volume
uv run extract-mesh brain_t1/ --show-volume

# In viewer:
# 1. Switch to 3D view
# 2. Select "Volume" layer
# 3. Choose Z-axis
# 4. Enable clipping
# 5. Slide through to see mesh-volume correspondence
```

### Example 2: Multi-Series Comparison
```bash
# View aligned series
uv run view-aligned --series-dirs t1/ t2/ ciss/

# In viewer:
# 1. Select first layer
# 2. Enable Y-axis clipping at position 50
# 3. Switch to second layer
# 4. Enable same clipping to compare
```

### Example 3: Mesh Accuracy Check
```bash
# Extract and visualize
uv run extract-mesh scan/ --largest-only --morphological-closing 3

# Use clipping to verify:
# - Surface follows anatomy correctly
# - No internal structures leaked through
# - Morphological closing worked properly
```

### Example 4: 2D Slice Analysis
```bash
# View mesh with original volume
uv run extract-mesh brain_scan/ --show-volume --viewer napari

# In viewer:
# 1. In "2D Slice View" section, select the volume layer from "Source" dropdown
# 2. Click "Show 2D Slice" button
# 3. Move the position slider to see cross-sections
# 4. Switch between X/Y/Z planes to view different orientations
# 5. Compare the 2D slice with the 3D mesh to verify extraction accuracy
```

## Technical Details

### Implementation
- Uses napari's `experimental_clipping_planes` API
- Qt widget for interactive controls
- Updates in real-time without performance impact

### Coordinate System
- Clipping planes work in data coordinates
- Position values match array indices
- Works with physical spacing (mm) in aligned views

### Limitations
- One active plane per layer at a time
- Plane is always axis-aligned (no arbitrary angles)
- Requires napari with Qt backend

## Troubleshooting

### Widget Not Appearing
- Ensure you're using napari with Qt backend
- Check that qtpy is installed: `uv pip list | grep qtpy`
- Look for warning messages in console

### Clipping Not Working
- Make sure layer is selected in widget
- Verify "Enable Clipping" is checked
- Try resetting and enabling again
- Switch to 3D view if in 2D mode

### Performance Issues
- Reduce volume size with decimation
- Lower mesh triangle count
- Close other applications

### Slider Range Issues
- Slider range auto-adjusts to layer dimensions
- If seems wrong, try resetting
- Check layer shape in layer controls

## Advanced Usage

### Programmatic Control

```python
import napari

viewer = napari.Viewer(ndisplay=3)
layer = viewer.add_image(volume)

# Set clipping plane
layer.experimental_clipping_planes = [
    {
        'position': (50, 50, 50),  # Position in data coordinates
        'normal': (1, 0, 0),         # Normal vector (X-axis)
    }
]
```

### Multiple Planes (Experimental)

```python
# Clip from two sides
layer.experimental_clipping_planes = [
    {'position': (30, 50, 50), 'normal': (1, 0, 0)},    # Left
    {'position': (70, 50, 50), 'normal': (-1, 0, 0)},  # Right
]
```

## Related Features

- **Layer Visibility**: Turn layers on/off to isolate structures
- **Opacity Control**: Make layers transparent for overlay
- **Blending Modes**: Combine multiple volumes visually
- **3D Rendering**: Switch between MIP, translucent, attenuated

## References

- Napari Documentation: https://napari.org/
- Experimental Clipping Planes: https://napari.org/stable/howtos/layers/experimental_clipping.html
- Qt Widgets: https://doc.qt.io/qt-6/qtwidgets-index.html


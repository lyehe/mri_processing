## Spatial Alignment of DICOM Series

This guide explains how to use the spatial alignment features to view multiple DICOM series in the same physical coordinate system.

## What is Spatial Alignment?

DICOM files contain rich metadata that describes where each image is located in 3D space:

- **ImagePositionPatient**: The (x, y, z) coordinates of the top-left voxel in mm
- **ImageOrientationPatient**: The direction cosines describing the orientation
- **PixelSpacing**: The physical distance between pixel centers
- **SliceThickness**: The spacing between slices

Using this metadata, we can display multiple series (e.g., T1 MPRAGE, CISS, MPRs) overlaid in their correct spatial relationship.

## Why is This Useful?

### Clinical Applications
- **Multi-sequence comparison**: Overlay T1, T2, FLAIR, etc. to see how different contrasts correspond
- **Registration verification**: Check if different acquisitions are properly aligned
- **Anatomical correlation**: See how structures appear across different sequences
- **Quality control**: Verify patient didn't move between sequences

### Research Applications
- **Multi-modal imaging**: Combine MR with CT, PET, or other modalities
- **Longitudinal studies**: Compare scans from different time points
- **Template registration**: Align subject scans to atlas space
- **Surgical planning**: Overlay functional and structural data

## How It Works

### 1. Affine Transformation Matrix

For each series, we compute a 4x4 affine transformation matrix:

```
[r_x*s_x  c_x*s_y  sl_x*s_z  origin_x]
[r_y*s_x  c_y*s_y  sl_y*s_z  origin_y]
[r_z*s_x  c_z*s_y  sl_z*s_z  origin_z]
[0        0        0         1        ]
```

Where:
- `r`, `c`, `sl` = row, column, slice direction cosines from ImageOrientationPatient
- `s_x`, `s_y`, `s_z` = voxel spacing (PixelSpacing and SliceThickness)
- `origin` = ImagePositionPatient

### 2. Napari Transform

Napari uses `scale` and `translate` parameters to position volumes:

```python
# Scale: voxel size in mm
scale = (slice_thickness, row_spacing, col_spacing)

# Translate: origin position in mm
translate = (z_position, y_position, x_position)
```

All measurements in napari become physical measurements in millimeters!

## Usage

### View Specific Series Aligned

Load and align specific series directories:

```bash
# View T1 MPRAGE and CISS aligned
uv run python src/scripts/view_aligned.py --series-dirs \
    data_1_organized/2001_t1_mprage_sag_p2_iso_0.9 \
    data_1_organized/3001_Ax\ CISS\ lower\ 1\ 2\ head

# View all MPR reconstructions aligned
uv run python src/scripts/view_aligned.py --series-dirs \
    data_1_organized/1005001_MPR\ COR\ 2mm \
    data_1_organized/1009001_SAG\ MPR
```

### View All Series from Organized Directory Aligned

Automatically load all series from an organized directory:

```bash
uv run python src/scripts/view_organized_aligned.py --organized-dir data_1_organized
```

### From Python

```python
from pathlib import Path
from mri_processing.viewers import view_aligned_series

# Align specific series
series_paths = [
    Path("data_1_organized/2001_t1_mprage_sag_p2_iso_0.9"),
    Path("data_1_organized/3001_Ax CISS lower 1 2 head"),
]

view_aligned_series(series_paths, workers=4)
```

## Understanding the Output

When you run an aligned viewer, you'll see:

### Alignment Information
```
SPATIAL ALIGNMENT INFORMATION
================================================================================

Series 1: 2001 - t1_mprage_sag_p2_iso_0.9
  Shape: (192, 288, 288)
  Scale (z,y,x): (0.9, 0.895833, 0.895833)
  Translation (z,y,x): (-83.725, 12.345, -45.678)
  Image Position: [-45.678, 12.345, -83.725]
  Image Orientation: [1.0, 0.0, 0.0, 0.0, 1.0, 0.0]
  Pixel Spacing: [0.895833, 0.895833]
  Slice Thickness: 0.9

Series 2: 3001 - Ax CISS lower 1 2 head
  Shape: (86, 256, 256)
  Scale (z,y,x): (0.6, 0.601562, 0.601562)
  Translation (z,y,x): (-64.2554, 8.234, -52.456)
  ...

Relative Positions:
  Series 2 relative to Series 1:
    Offset (z,y,x): (19.47, -4.11, -6.78) mm
    Distance: 21.32 mm
```

This tells you:
- **Shape**: Volume dimensions in voxels
- **Scale**: Physical size of each voxel in mm
- **Translation**: Origin position in physical space
- **Relative Position**: How far apart the series are

## Visualization Tips

### Opacity and Blending
- **Single series**: Opacity = 1.0, use 'translucent' or 'additive'
- **Multiple series**: Opacity = 0.5-0.7, use 'translucent' for overlay
- **Highlighting**: Set one series to opacity 1.0, others to 0.3

### Colormaps
The viewer automatically assigns colormaps:
- **T1 MPRAGE**: Gray (anatomical reference)
- **CISS**: Cyan (CSF/nerves bright)
- **MPR**: Magenta (reconstructed views)
- **Other**: Green, red, blue, yellow

You can change these in napari's layer controls.

### Navigation
```
Rotate:    Click and drag
Zoom:      Scroll mouse wheel
Pan:       Shift + click and drag
2D/3D:     Press '3' or click button
Reset:     Click 'Reset view' button
```

### Comparing Series
1. **Toggle layers on/off** to compare specific sequences
2. **Adjust opacity** to see overlay/correspondence
3. **Use different colormaps** for better visual separation
4. **Switch between 2D and 3D** to examine specific slices

## Common Use Cases

### Example 1: Verify Registration

Compare main acquisition with MPR reconstructions:

```bash
uv run python src/scripts/view_aligned.py --series-dirs \
    data_1_organized/2001_t1_mprage_sag_p2_iso_0.9 \
    data_1_organized/1005001_MPR\ COR\ 2mm
```

The MPR should perfectly overlay the original MPRAGE since it's derived from it.

### Example 2: Multi-Sequence Comparison

Compare structural (T1) and CSF-sensitive (CISS) imaging:

```bash
uv run python src/scripts/view_aligned.py --series-dirs \
    data_1_organized/2001_t1_mprage_sag_p2_iso_0.9 \
    data_1_organized/3001_Ax\ CISS\ lower\ 1\ 2\ head \
    --show-alignment-info True
```

You can see how cranial nerves (bright in CISS) correspond to brain structures (visible in T1).

### Example 3: Quality Control

View all series to check for misalignment:

```bash
uv run python src/scripts/view_organized_aligned.py \
    --organized-dir data_1_organized
```

If series are misaligned, it may indicate patient motion between sequences.

## Coordinate Systems

### DICOM Coordinate System (LPS)
- **L**eft to right (x-axis increases to patient's left)
- **P**osterior to anterior (y-axis increases toward patient's front)
- **S**uperior to inferior (z-axis increases toward patient's feet)

### Napari Coordinate System
Napari uses array indexing (z, y, x), where:
- z = slice/stack dimension
- y = rows
- x = columns

Our alignment code handles the coordinate system transformations automatically.

## Technical Details

### What Metadata is Required?

**Essential:**
- `ImagePositionPatient`: Without this, series will not be spatially aligned
- `ImageOrientationPatient`: Defines how the volume is oriented in space

**Important:**
- `PixelSpacing`: For correct scaling (defaults to 1mm if missing)
- `SliceThickness`: For correct z-spacing (defaults to 1mm if missing)

**Optional but useful:**
- `SeriesDescription`: For layer naming
- `SeriesNumber`: For sorting

### Limitations

#### Critical Limitation: No Rotation Support

**Napari only supports `scale` + `translate` transforms, NOT rotation.**

This means:
- ✅ **Same orientation volumes** (e.g., all axial, or all MPRs) → Will align perfectly
- ⚠️ **Different orientation volumes** (e.g., sagittal + axial) → Will show relative **position** but NOT overlay

**What You'll See:**

When viewing differently-oriented volumes:
1. **Origins are correctly positioned** in space relative to each other
2. **Distances between series** are accurate (shown in alignment info)
3. **But volumes won't overlay** - they'll appear in different orientations

**Example:** If you load a sagittal T1 MPRAGE and an axial CISS:
- The CISS will be positioned at the correct distance from the MPRAGE
- But one volume's slices go left-right while the other's go top-bottom
- They show the same anatomy but from different viewing angles
- Napari cannot rotate one to match the other

**Workarounds:**
- **Option 1**: Compare only same-orientation series (all axial, or all MPRs)
- **Option 2**: Use MPR reconstructions which are already in standard planes
- **Option 3**: Use software with full affine support:
  - **3D Slicer** (free, powerful, medical imaging focused)
  - **ITK-SNAP** (free, good for segmentation and viewing)
  - **ANTs/SimpleITK** (programmatic registration and resampling)

#### Other Limitations

2. **Oblique acquisitions**: Non-orthogonal acquisitions may not display optimally with scale+translate only.

3. **Non-uniform spacing**: Assumes equal slice spacing throughout the volume.

4. **Different scanners**: May have slight calibration differences between different scanner models.

5. **Patient movement**: Cannot correct for motion between sequences if patient moved.

6. **Registration**: Does not perform deformable or rigid registration - only displays using metadata transforms.

### Future Enhancements

Planned features:
- [ ] Full oblique orientation support
- [ ] Resampling to common grid
- [ ] Automatic intensity matching
- [ ] Export aligned volumes
- [ ] Save/load alignment transforms
- [ ] Integration with registration libraries (SimpleITK, ANTs)

## Troubleshooting

### Series Don't Appear Aligned

**Possible causes:**
1. Missing spatial metadata → Check with `--show-alignment-info True`
2. Different coordinate systems → Some DICOM variants use different conventions
3. Wrong orientation interpretation → May need coordinate system refinement

**Solutions:**
- Check console output for "[WARN] Missing spatial metadata"
- Verify ImagePositionPatient exists in DICOM header
- Try toggling 2D/3D view to see each slice

### Series Are Offset

**Expected behavior if:**
- Different field of view (FOV)
- Different patient positioning
- Acquired at different times
- Different imaging protocols

**Check:**
- Look at "Relative Positions" in alignment info
- Distance should make anatomical sense
- MPRs should align with source scan

### Can't See Overlay

**Try:**
1. Adjust opacity of all layers to 0.5-0.7
2. Change blending mode to 'translucent'
3. Use different colormaps for each series
4. Zoom out to see full extent
5. Click 'Reset view'

## Summary

Spatial alignment using DICOM metadata allows you to:

✅ View multiple series in physical coordinate system  
✅ Compare different sequences anatomically  
✅ Verify registration and alignment  
✅ Perform quality control  
✅ Make physical measurements in mm  
✅ Prepare for advanced analysis  

This is a powerful feature for both clinical and research applications!


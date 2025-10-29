# MR Sequences Explained

This document explains the different MR sequences found in your DICOM data.

## Overview

All your data is **MR (Magnetic Resonance)** modality, but uses different **pulse sequences** - specific protocols that manipulate magnetic fields to create different types of contrast. Each sequence is optimized for different clinical purposes.

---

## Sequences in Your Data

### 1. T1 MPRAGE (Magnetization Prepared Rapid Gradient Echo)

**Found in:** `2001_t1_mprage_sag_p2_iso_0.9/`

**Technical Details:**
- **Type:** T1-weighted 3D gradient echo
- **Orientation:** Sagittal
- **Resolution:** 0.9mm isotropic (same resolution in all directions)
- **TE/TR:** 2.34ms / 1900ms
- **Flip Angle:** 8°

**What it shows:**
- Excellent gray/white matter differentiation
- High anatomical detail
- Gray matter appears gray, white matter appears bright
- CSF (cerebrospinal fluid) appears dark

**Primary Use:**
- **Main anatomical reference scan**
- Brain structure analysis
- Volumetric measurements
- Cortical thickness analysis
- Used for segmentation and registration

**Why it's important:**
This is typically the "gold standard" structural scan. The isotropic resolution means you can reformat it in any plane without loss of quality.

---

### 2. CISS (Constructive Interference in Steady State)

**Found in:** `3001_Ax CISS lower 1 2 head/`

**Technical Details:**
- **Type:** T2-weighted 3D gradient echo
- **Orientation:** Axial
- **Resolution:** 0.6mm (very high resolution!)
- **TE/TR:** 2.33ms / 5.24ms
- **Flip Angle:** 42°

**What it shows:**
- **Extremely bright CSF** (cerebrospinal fluid)
- Very dark brain tissue
- Excellent visualization of:
  - Cranial nerves
  - Internal auditory canal
  - Cerebellopontine angle
  - Fluid-filled spaces

**Primary Use:**
- **Cranial nerve imaging**
- Detecting acoustic neuromas (vestibular schwannomas)
- Evaluating facial nerve (CN VII) and vestibulocochlear nerve (CN VIII)
- Assessing fluid-containing structures

**Why it's important:**
CISS provides the best contrast between nerves and surrounding CSF, making it ideal for detecting small lesions near nerves.

---

### 3. MPR (Multi-Planar Reconstruction)

**Found in:**
- `1005001_MPR COR 2mm/` (Coronal)
- `1009001_SAG MPR/` (Sagittal)
- `1014001_MPR AX/` (Axial - in data_2)

**Technical Details:**
- **Type:** Reconstructed images (not original acquisitions)
- **Source:** Created from the original T1 MPRAGE
- **Resolution:** 2mm slices (lower than source)
- **Orientation:** All three anatomical planes

**What they show:**
- Same contrast as source scan (T1-weighted)
- Reformatted in different viewing planes:
  - **Coronal:** Front-to-back view (face looking forward)
  - **Sagittal:** Side view (profile)
  - **Axial:** Top-down view (horizontal slices)

**Primary Use:**
- **Clinical review and diagnosis**
- Easier interpretation in standard anatomical planes
- Quick assessment of structures
- Documentation and reporting

**Why it's important:**
While the original MPRAGE is sagittal, radiologists often prefer to review images in all three planes. MPRs provide these views without needing to rescan the patient.

**Note:** These are **derived data**, not independent acquisitions. If you have the original MPRAGE, you can recreate these yourself.

---

### 4. Localizer (Scout Images)

**Found in:** `1001_localizer/`

**Technical Details:**
- **Type:** Fast gradient echo
- **Resolution:** Large pixels (0.6mm), thick slices (8mm)
- **TE/TR:** 2.25ms / 6ms
- **Flip Angle:** 20°
- **Very fast acquisition:** ~10 seconds

**What it shows:**
- Low-resolution overview images
- 3 orthogonal planes
- Basic anatomical landmarks

**Primary Use:**
- **Scan planning/prescription**
- Used by the technologist to position subsequent scans
- Quality check (patient position, coverage)
- Quick anatomy overview

**Why it's important:**
These are the first images acquired in any MRI exam. They're not used for diagnosis but are essential for planning the diagnostic sequences.

**Note:** Usually not needed for analysis - these are primarily for the MRI technologist.

---

## Comparison Table

| Sequence | Resolution | Slices | Weighting | CSF | Gray Matter | White Matter | Best For |
|----------|-----------|--------|-----------|-----|-------------|--------------|----------|
| **T1 MPRAGE** | 0.9mm iso | 192 | T1 | Dark | Gray | Bright | Anatomy, structure |
| **CISS** | 0.6mm | 86 | T2 | Very Bright | Dark | Dark | Cranial nerves |
| **MPR** | 2mm | 90-185 | T1 | Dark | Gray | Bright | Clinical review |
| **Localizer** | 8mm | 6 | Mixed | Medium | Medium | Medium | Scan planning |

---

## Key Concepts

### Signal Intensity

- **Bright (Hyperintense):** Strong MR signal
- **Dark (Hypointense):** Weak MR signal
- **Gray (Isointense):** Medium signal

### T1 vs T2 Weighting

**T1-weighted (like MPRAGE):**
- Fat: Bright
- Water/CSF: Dark
- Gray matter: Gray
- White matter: Bright
- **Good for:** Anatomy, structure

**T2-weighted (like CISS):**
- Fat: Dark to medium
- Water/CSF: Very bright
- Gray matter: Bright
- White matter: Darker than gray
- **Good for:** Pathology (edema, inflammation), fluid spaces

### Acquisition vs Reconstruction

- **Original Acquisition:** Data directly from scanner (MPRAGE, CISS, Localizer)
- **Reconstruction:** Derived from other scans (MPR series)

---

## Which Sequences Should You Use?

### For Structural Analysis
✅ **Use:** `2001_t1_mprage_sag_p2_iso_0.9/`
- Highest quality structural data
- Isotropic resolution
- Standard for brain analysis

❌ **Skip:** MPR series (redundant, lower resolution)

### For Cranial Nerve Analysis
✅ **Use:** `3001_Ax CISS lower 1 2 head/`
- Specialized for this purpose
- Highest resolution

### For Quick Overview
✅ **Use:** Any MPR series
- Pre-formatted for easy viewing
- Standard radiological planes

### Never Use for Analysis
❌ **Skip:** `1001_localizer/`
- Too low resolution
- Only for planning

---

## Technical Details: Why These Parameters?

### MPRAGE (TE=2.34, TR=1900, FA=8°)
- Long TR with short TE → T1 weighting
- Low flip angle (8°) → Maintains T1 contrast
- Magnetization preparation → Enhanced gray/white contrast

### CISS (TE=2.33, TR=5.24, FA=42°)
- Very short TR → Steady state
- Higher flip angle (42°) → T2 weighting
- Combines two acquisitions → Reduced artifacts

---

## Clinical Workflow

Typical MR brain exam flow:
1. **Localizer** (10 sec) - Planning
2. **T1 MPRAGE** (5-7 min) - Main structural scan
3. **CISS** (4-6 min) - Cranial nerve detail
4. **MPR** (1-2 min) - Automatic reconstruction from MPRAGE
5. **Additional sequences** (T2, FLAIR, DWI, etc.) - Not in your dataset

---

## Summary

Your dataset contains:
- **1 high-quality structural scan** (T1 MPRAGE) - Use this!
- **1 specialized nerve imaging scan** (CISS) - Use if studying cranial nerves
- **3 reformatted views** (MPRs) - Convenient for viewing, redundant for processing
- **1 planning scan** (Localizer) - Can ignore

**Recommendation:** For most neuroimaging analysis (segmentation, registration, volumetrics), use the **T1 MPRAGE** series.


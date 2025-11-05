# SOLID Principles Quick Reference

Quick guide for working with the refactored codebase.

## Quick Decision Tree

### "I want to add a new threshold method"

```python
# 1. Create new strategy (don't modify existing code!)
from mri_processing.utils.threshold_strategies import ThresholdStrategy

class MyThresholdStrategy(ThresholdStrategy):
    def compute_threshold(self, volume: np.ndarray) -> float:
        return my_logic(volume)
    
    def get_name(self) -> str:
        return "my_method"

# 2. Use it
from mri_processing.utils.mesh_extraction_refactored import MeshExtractionPipeline

pipeline = MeshExtractionPipeline(threshold_strategy=MyThresholdStrategy())
mesh, spacing = pipeline.extract_mesh(volume, metadata)
```

### "I want to add a new visualization method"

```python
# 1. Create new strategy
from mri_processing.utils.visualization_strategies import VisualizationStrategy

class MyVisualizationStrategy(VisualizationStrategy):
    def visualize(self, mesh, window_name, **kwargs):
        # Your visualization logic
        pass
    
    def get_name(self) -> str:
        return "my_viewer"
    
    def supports_volume_overlay(self) -> bool:
        return True  # or False

# 2. Use it
pipeline = MeshExtractionPipeline(visualization_strategy=MyVisualizationStrategy())
pipeline.visualize_mesh(mesh)
```

### "I want to customize layer filtering"

```python
# 1. Use LayerFilter
from mri_processing.utils.layer_manager import LayerFilter, LayerManager

filter = LayerFilter()
manager = LayerManager()

# Get clippable layers
clippable = filter.get_clippable_layers(viewer, slice_layers)

# Get volume layers
volumes = filter.get_volume_layers(viewer, slice_layers)

# Check layer properties
if filter.is_volume_layer(layer):
    # Process volume
    pass
```

### "I want to customize DICOM loading"

```python
# 1. Create custom reader implementing protocol
from mri_processing.loaders.dicom_loader_refactored import DicomFileReaderProtocol

class MyFileReader:
    def read_file(self, filepath):
        # Your loading logic
        return dataset, pixel_array

# 2. Inject into loader
from mri_processing.loaders.dicom_loader_refactored import DicomSeriesLoader

loader = DicomSeriesLoader(file_reader=MyFileReader())
volume, metadata = loader.load_series(directory)
```

### "I want to use the clipping widget"

```python
# Same as before!
from mri_processing.utils.clipping_plane_widget_refactored import add_clipping_plane_widget

viewer = napari.Viewer()
widget = add_clipping_plane_widget(viewer)
```

## Common Patterns

### Pattern 1: Strategy Pattern (OCP)

**When to use:** Adding new algorithms/behaviors without modifying existing code

```python
# 1. Define strategy interface
class MyStrategy(ABC):
    @abstractmethod
    def execute(self, data):
        pass

# 2. Implement concrete strategies
class StrategyA(MyStrategy):
    def execute(self, data):
        return method_a(data)

class StrategyB(MyStrategy):
    def execute(self, data):
        return method_b(data)

# 3. Use via injection
class Processor:
    def __init__(self, strategy: MyStrategy):
        self.strategy = strategy
    
    def process(self, data):
        return self.strategy.execute(data)
```

### Pattern 2: Dependency Injection (DIP)

**When to use:** Reducing coupling between components

```python
# Define protocol (interface)
class DataLoaderProtocol(Protocol):
    def load(self, path: Path) -> np.ndarray:
        ...

# Depend on protocol, not concrete class
class Processor:
    def __init__(self, loader: DataLoaderProtocol):
        self.loader = loader
    
    def process(self, path: Path):
        data = self.loader.load(path)  # Works with ANY loader!
        return process_data(data)
```

### Pattern 3: Single Responsibility (SRP)

**When to use:** Class is doing too many things

```python
# BAD: One class doing everything
class DataManager:
    def load_data(self): ...
    def process_data(self): ...
    def save_data(self): ...
    def visualize_data(self): ...
    def validate_data(self): ...

# GOOD: Each class has ONE responsibility
class DataLoader:
    def load(self): ...

class DataProcessor:
    def process(self): ...

class DataSaver:
    def save(self): ...

class DataVisualizer:
    def visualize(self): ...

class DataValidator:
    def validate(self): ...

# Orchestrator coordinates them
class DataPipeline:
    def __init__(self):
        self.loader = DataLoader()
        self.processor = DataProcessor()
        # ... etc
```

## Component Reference

### Clipping Plane Components

| Component | Responsibility | Import |
|-----------|---------------|--------|
| `ClippingPlaneCalculator` | Calculate plane geometry | `from mri_processing.utils.clipping_plane_calculator import ...` |
| `LayerManager` | Manage layers | `from mri_processing.utils.layer_manager import ...` |
| `VolumeConfigurator` | Configure volume rendering | `from mri_processing.utils.volume_configurator import ...` |
| `SliceViewManager` | Manage slice views | `from mri_processing.utils.slice_view_manager import ...` |

### DICOM Loader Components

| Component | Responsibility | Import |
|-----------|---------------|--------|
| `DicomFileReader` | Read DICOM files | `from mri_processing.loaders.dicom_loader_refactored import ...` |
| `DicomSeriesSorter` | Sort slices | `from mri_processing.loaders.dicom_loader_refactored import ...` |
| `ShapeFilter` | Filter by shape | `from mri_processing.loaders.dicom_loader_refactored import ...` |
| `VolumeAssembler` | Assemble volumes | `from mri_processing.loaders.dicom_loader_refactored import ...` |
| `MetadataExtractor` | Extract metadata | `from mri_processing.loaders.dicom_loader_refactored import ...` |

### Mesh Extraction Components

| Component | Responsibility | Import |
|-----------|---------------|--------|
| `SurfaceExtractor` | Extract surfaces | `from mri_processing.utils.mesh_extraction_refactored import ...` |
| `MeshBuilder` | Build meshes | `from mri_processing.utils.mesh_extraction_refactored import ...` |
| `MeshProcessor` | Process meshes | `from mri_processing.utils.mesh_extraction_refactored import ...` |
| `ThresholdStrategy` | Compute thresholds | `from mri_processing.utils.threshold_strategies import ...` |
| `VisualizationStrategy` | Visualize meshes | `from mri_processing.utils.visualization_strategies import ...` |

## Testing Examples

### Unit Test Example

```python
def test_clipping_plane_calculator():
    """Test clipping plane calculations"""
    calc = ClippingPlaneCalculator()
    
    # Test normal calculation
    normal = calc.calculate_plane_normal(plane_idx=0)
    assert normal == [1.0, 0.0, 0.0]
    
    # Test position calculation
    pos = calc.calculate_plane_position(
        plane_idx=1,
        slider_value=50,
        scale=[1.0, 2.0, 1.0],
        translate=[0.0, 0.0, 0.0]
    )
    assert pos == [0.0, 100.0, 0.0]
```

### Integration Test Example

```python
def test_dicom_loading_pipeline():
    """Test complete DICOM loading pipeline"""
    loader = DicomSeriesLoader(workers=2)
    volume, metadata = loader.load_series(test_directory)
    
    assert volume is not None
    assert volume.ndim == 3
    assert "SeriesDescription" in metadata
```

### Strategy Test Example

```python
def test_threshold_strategies():
    """Test different threshold strategies produce valid results"""
    volume = np.random.rand(10, 10, 10)
    
    strategies = [
        OtsuThresholdStrategy(),
        MeanThresholdStrategy(),
        MedianThresholdStrategy(),
    ]
    
    for strategy in strategies:
        threshold = strategy.compute_threshold(volume)
        assert isinstance(threshold, float)
        assert 0 <= threshold <= 1
```

## Cheat Sheet

### SOLID Principle Checklist

When writing new code, ask:

- ✅ **SRP**: Does this class have only ONE reason to change?
- ✅ **OCP**: Can I add features without modifying this code?
- ✅ **LSP**: Can I substitute implementations without breaking?
- ✅ **ISP**: Does this interface have only what's needed?
- ✅ **DIP**: Am I depending on abstractions, not concretions?

### Code Smells to Avoid

❌ **God Class**: One class doing everything  
✅ **Solution**: Split into focused classes

❌ **Hard-coded Logic**: `if method == "otsu": ...`  
✅ **Solution**: Use Strategy pattern

❌ **Concrete Dependencies**: `viewer: napari.Viewer`  
✅ **Solution**: Use Protocol/ABC

❌ **Fat Interfaces**: Interface with 20+ methods  
✅ **Solution**: Split into focused interfaces

❌ **Tight Coupling**: Direct imports of concrete classes  
✅ **Solution**: Depend on abstractions

## FAQ

### Q: Do I need to refactor all existing code?

**A:** No! The refactored components maintain backward compatibility. Use them for new code, migrate old code gradually.

### Q: How do I know which pattern to use?

**A:** Follow the decision tree above. Generally:
- Adding new behaviors → Strategy pattern
- Reducing coupling → Dependency Injection
- Class too large → Split by responsibility

### Q: Can I mix old and new code?

**A:** Yes! Both APIs work together:

```python
# Old API
from mri_processing.loaders.dicom_loader import load_dicom_series_parallel

# New API
from mri_processing.loaders.dicom_loader_refactored import DicomSeriesLoader

# Both work fine!
```

### Q: How do I test my custom strategies?

**A:** Just test the strategy class directly:

```python
def test_my_strategy():
    strategy = MyCustomStrategy()
    result = strategy.execute(test_data)
    assert result == expected
```

### Q: What if I need to modify a refactored component?

**A:** Ask yourself:
1. Can I extend via strategy? → Yes: Create new strategy
2. Can I subclass? → Yes: Create subclass
3. Must modify? → Consider if design needs adjustment

## Resources

- Full documentation: [`docs/SOLID_REFACTORING.md`](SOLID_REFACTORING.md)
- Architecture guide: [`docs/ARCHITECTURE.md`](ARCHITECTURE.md)
- Example usage: See test files in `tests/` directory

---

Remember: **SOLID principles make code easier to understand, test, and maintain!**


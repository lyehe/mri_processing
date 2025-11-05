"""Refactored interactive clipping plane widget following SOLID principles."""

from typing import Any

try:
    from qtpy.QtWidgets import (
        QWidget,
        QVBoxLayout,
        QHBoxLayout,
        QLabel,
        QSlider,
        QPushButton,
        QComboBox,
        QLineEdit,
    )
    from qtpy.QtCore import Qt
    from qtpy.QtGui import QIntValidator

    QTPY_AVAILABLE = True
except ImportError:
    QTPY_AVAILABLE = False

from mri_processing.logging_config import get_logger
from mri_processing.utils.clipping_plane_calculator import ClippingPlaneCalculator
from mri_processing.utils.layer_manager import LayerManager, ViewerProtocol
from mri_processing.utils.volume_configurator import VolumeConfigurator
from mri_processing.utils.slice_view_manager import SliceViewManager

logger = get_logger(__name__)


class ClippingPlaneUI:
    """Manages UI component creation and layout.
    
    Single Responsibility: Create and organize UI components.
    """

    def __init__(self, parent: QWidget) -> None:
        """Initialize UI manager.
        
        :param parent: Parent widget
        """
        self.parent = parent

    def create_layer_selection(self) -> tuple[QHBoxLayout, QComboBox]:
        """Create layer selection combo box.
        
        :return: Tuple of (layout, combo box)
        """
        layout = QHBoxLayout()
        layout.addWidget(QLabel("Layer:"))
        combo = QComboBox()
        layout.addWidget(combo)
        return layout, combo

    def create_apply_all_checkbox(self) -> QPushButton:
        """Create apply to all layers checkbox button.
        
        :return: Checkbox button
        """
        button = QPushButton("☑ Apply to All Layers")
        button.setCheckable(True)
        button.setChecked(True)
        return button

    def create_plane_selection(self) -> tuple[QHBoxLayout, QPushButton, QPushButton, QPushButton]:
        """Create plane selection buttons.
        
        :return: Tuple of (layout, x_button, y_button, z_button)
        """
        layout = QHBoxLayout()
        layout.addWidget(QLabel("Plane:"))

        x_button = QPushButton("X")
        x_button.setCheckable(True)
        x_button.setChecked(True)

        y_button = QPushButton("Y")
        y_button.setCheckable(True)

        z_button = QPushButton("Z")
        z_button.setCheckable(True)

        layout.addWidget(x_button)
        layout.addWidget(y_button)
        layout.addWidget(z_button)

        return layout, x_button, y_button, z_button

    def create_position_slider(self) -> tuple[QHBoxLayout, QSlider, QLineEdit]:
        """Create position slider with text input.
        
        :return: Tuple of (layout, slider, text_edit)
        """
        layout = QHBoxLayout()
        layout.addWidget(QLabel("Position:"))

        slider = QSlider(Qt.Horizontal)
        slider.setRange(0, 100)
        slider.setValue(50)
        layout.addWidget(slider)

        text_edit = QLineEdit("50")
        text_edit.setMaximumWidth(50)
        text_edit.setAlignment(Qt.AlignRight)
        text_edit.setValidator(QIntValidator(0, 100))
        layout.addWidget(text_edit)

        return layout, slider, text_edit

    def create_enable_button(self) -> QPushButton:
        """Create enable clipping button.
        
        :return: Enable button
        """
        button = QPushButton("Enable Clipping")
        button.setCheckable(True)
        return button

    def create_source_selection(self) -> tuple[QHBoxLayout, QComboBox]:
        """Create source volume selection combo box.
        
        :return: Tuple of (layout, combo box)
        """
        layout = QHBoxLayout()
        layout.addWidget(QLabel("Source:"))
        combo = QComboBox()
        layout.addWidget(combo)
        return layout, combo

    def create_show_slice_button(self) -> QPushButton:
        """Create show slice button.
        
        :return: Show slice button
        """
        button = QPushButton("Show 2D Slice")
        button.setCheckable(True)
        return button

    def create_info_label(self) -> QLabel:
        """Create info label.
        
        :return: Info label
        """
        label = QLabel("Ready")
        label.setWordWrap(True)
        label.setStyleSheet("color: #666; font-size: 9pt;")
        return label


class ClippingPlaneWidget(QWidget):
    """Refactored clipping plane widget following SOLID principles.
    
    This widget now follows:
    - Single Responsibility: Orchestrates UI and coordinate components
    - Open/Closed: Components can be extended without modifying this class
    - Liskov Substitution: Uses protocol/abstraction for viewer
    - Interface Segregation: Components have minimal, focused interfaces
    - Dependency Inversion: Depends on abstractions (ViewerProtocol)
    """

    def __init__(self, viewer: ViewerProtocol) -> None:
        """Initialize clipping plane widget.
        
        :param viewer: Viewer instance (napari or compatible)
        """
        if not QTPY_AVAILABLE:
            raise ImportError("qtpy is required for clipping plane widget")

        super().__init__()
        
        self.viewer = viewer
        self.current_plane_idx = 0
        self.apply_to_all = True
        self.active_layer: Any | None = None
        self.slice_source_layer: Any | None = None

        self.calculator = ClippingPlaneCalculator()
        self.layer_manager = LayerManager()
        self.volume_configurator = VolumeConfigurator()
        self.slice_manager = SliceViewManager(
            viewer, self.layer_manager, self.volume_configurator
        )
        self.ui = ClippingPlaneUI(self)

        self._setup_ui()
        self._connect_signals()
        self._initialize_state()

    def _setup_ui(self) -> None:
        """Setup the widget UI."""
        layout = QVBoxLayout()

        layer_layout, self.layer_combo = self.ui.create_layer_selection()
        layout.addLayout(layer_layout)

        self.apply_all_checkbox = self.ui.create_apply_all_checkbox()
        layout.addWidget(self.apply_all_checkbox)

        plane_layout, self.plane_x_button, self.plane_y_button, self.plane_z_button = (
            self.ui.create_plane_selection()
        )
        layout.addLayout(plane_layout)

        position_layout, self.position_slider, self.position_edit = (
            self.ui.create_position_slider()
        )
        layout.addLayout(position_layout)

        self.enable_button = self.ui.create_enable_button()
        layout.addWidget(self.enable_button)

        layout.addSpacing(15)

        source_layout, self.slice_source_combo = self.ui.create_source_selection()
        layout.addLayout(source_layout)

        self.show_slice_checkbox = self.ui.create_show_slice_button()
        layout.addWidget(self.show_slice_checkbox)

        layout.addSpacing(10)

        self.info_label = self.ui.create_info_label()
        layout.addWidget(self.info_label)

        layout.addStretch()
        self.setLayout(layout)

    def _connect_signals(self) -> None:
        """Connect UI signals to handlers."""
        self.layer_combo.currentTextChanged.connect(self._on_layer_changed)
        self.apply_all_checkbox.toggled.connect(self._on_apply_all_toggled)
        
        self.plane_x_button.clicked.connect(lambda: self._on_plane_changed(0))
        self.plane_y_button.clicked.connect(lambda: self._on_plane_changed(1))
        self.plane_z_button.clicked.connect(lambda: self._on_plane_changed(2))
        
        self.position_slider.valueChanged.connect(self._on_slider_changed)
        self.position_edit.returnPressed.connect(self._on_position_edit_changed)
        self.position_edit.editingFinished.connect(self._on_position_edit_changed)
        
        self.enable_button.toggled.connect(self._toggle_clipping)
        self.slice_source_combo.currentTextChanged.connect(self._on_slice_source_changed)
        self.show_slice_checkbox.toggled.connect(self._toggle_slice_view)

        self.viewer.layers.events.inserted.connect(self._update_layer_lists)
        self.viewer.layers.events.removed.connect(self._update_layer_lists)
        self.viewer.layers.selection.events.changed.connect(
            self._on_layer_selection_changed
        )

    def _initialize_state(self) -> None:
        """Initialize widget state."""
        self._update_layer_lists()
        
        if self.slice_source_layer is not None:
            self.volume_configurator.configure_volume_layer(self.slice_source_layer)
            self._update_slider_range()

    def _update_layer_lists(self) -> None:
        """Update layer selection combo boxes."""
        slice_layers = self.slice_manager.get_slice_layers_dict()
        
        self.layer_combo.blockSignals(True)
        self.layer_combo.clear()
        for layer in self.layer_manager.filter.get_clippable_layers(
            self.viewer, slice_layers
        ):
            self.layer_combo.addItem(layer.name)
        self.layer_combo.blockSignals(False)

        self._update_slice_source_list()

    def _update_slice_source_list(self) -> None:
        """Update volume source selection combo box."""
        slice_layers = self.slice_manager.get_slice_layers_dict()
        
        self.slice_source_combo.blockSignals(True)
        current_selection = self.slice_source_combo.currentText()
        self.slice_source_combo.clear()

        for layer in self.layer_manager.filter.get_volume_layers(
            self.viewer, slice_layers
        ):
            self.slice_source_combo.addItem(layer.name)

        restored = False
        if current_selection:
            idx = self.slice_source_combo.findText(current_selection)
            if idx >= 0:
                self.slice_source_combo.setCurrentIndex(idx)
                restored = True

        if not restored and self.slice_source_combo.count() > 0:
            self.slice_source_combo.setCurrentIndex(0)
            first_layer_name = self.slice_source_combo.currentText()
            if first_layer_name:
                layer = self.layer_manager.find_layer_by_name(
                    self.viewer, first_layer_name
                )
                if layer and self.layer_manager.filter.is_volume_layer(layer):
                    self.slice_source_layer = layer
                    self._update_slider_range()

        self.slice_source_combo.blockSignals(False)

    def _on_layer_selection_changed(self) -> None:
        """Handle layer selection change in viewer."""
        if len(self.viewer.layers.selection) > 0:
            selected = list(self.viewer.layers.selection)[0]
            if self.layer_manager.filter.supports_clipping_planes(selected):
                idx = self.layer_combo.findText(selected.name)
                if idx >= 0:
                    self.layer_combo.setCurrentIndex(idx)

    def _on_layer_changed(self, layer_name: str) -> None:
        """Handle layer selection change.
        
        :param layer_name: Selected layer name
        """
        if not layer_name:
            self.active_layer = None
            return

        layer = self.layer_manager.find_layer_by_name(self.viewer, layer_name)
        if layer:
            self.active_layer = layer
            self._update_slider_range()

    def _on_slice_source_changed(self, layer_name: str) -> None:
        """Handle slice source selection change.
        
        :param layer_name: Selected layer name
        """
        if not layer_name:
            self.slice_source_layer = None
            return

        layer = self.layer_manager.find_layer_by_name(self.viewer, layer_name)
        if layer and self.layer_manager.filter.is_volume_layer(layer):
            self.slice_source_layer = layer
            self.volume_configurator.configure_volume_layer(layer)
            self._update_slider_range()
            
            if self.show_slice_checkbox.isChecked():
                self.slice_manager.remove_all_slices()
                self._update_slice_view()

    def _on_apply_all_toggled(self, checked: bool) -> None:
        """Handle apply to all toggle.
        
        :param checked: Whether apply to all is enabled
        """
        self.apply_to_all = checked
        self.layer_combo.setEnabled(not checked)

        if checked:
            self.apply_all_checkbox.setText("Apply to All Layers ✓")
            self.info_label.setText("Clipping applies to all visible layers")
        else:
            self.apply_all_checkbox.setText("Apply to Single Layer")
            self.info_label.setText("Clipping applies to selected layer only")

        if self.enable_button.isChecked():
            self._apply_clipping_plane(self.position_slider.value())

        if self.show_slice_checkbox.isChecked():
            self._update_slice_view()

    def _on_plane_changed(self, plane_idx: int) -> None:
        """Handle plane selection change.
        
        :param plane_idx: Plane index (0=X, 1=Y, 2=Z)
        """
        self.plane_x_button.setChecked(plane_idx == 0)
        self.plane_y_button.setChecked(plane_idx == 1)
        self.plane_z_button.setChecked(plane_idx == 2)

        self.current_plane_idx = plane_idx
        self._update_slider_range()
        
        if self.enable_button.isChecked():
            self._apply_clipping_plane(self.position_slider.value())

        if self.show_slice_checkbox.isChecked():
            self.slice_manager.remove_all_slices()
            self._update_slice_view()

    def _update_slider_range(self) -> None:
        """Update slider range based on layer dimensions."""
        layer_to_use = (
            self.slice_source_layer if self.slice_source_layer else self.active_layer
        )

        if layer_to_use is None:
            return

        if not hasattr(layer_to_use, "data"):
            return

        data = layer_to_use.data

        if isinstance(data, tuple):
            if len(data) > 0 and hasattr(data[0], "shape"):
                vertices = data[0]
                min_val, max_val, mid_val = (
                    self.calculator.calculate_slider_range_for_surface(
                        vertices, self.current_plane_idx
                    )
                )
                self._set_slider_range(min_val, max_val, mid_val)
        elif hasattr(data, "shape"):
            min_val, max_val, mid_val = (
                self.calculator.calculate_slider_range_for_volume(
                    data.shape, self.current_plane_idx
                )
            )
            self._set_slider_range(min_val, max_val, mid_val)

    def _set_slider_range(self, min_val: int, max_val: int, mid_val: int) -> None:
        """Set slider range and value.
        
        :param min_val: Minimum value
        :param max_val: Maximum value
        :param mid_val: Middle value
        """
        self.position_slider.setRange(min_val, max_val)
        self.position_slider.setValue(mid_val)
        self.position_edit.setValidator(QIntValidator(min_val, max_val))
        self.position_edit.setText(str(mid_val))

    def _on_slider_changed(self, value: int) -> None:
        """Handle slider value change.
        
        :param value: New slider value
        """
        self.position_edit.setText(str(value))
        self._apply_clipping_plane(value)

    def _on_position_edit_changed(self) -> None:
        """Handle manual position text edit."""
        try:
            value = int(self.position_edit.text())
            min_val = self.position_slider.minimum()
            max_val = self.position_slider.maximum()
            value = max(min_val, min(max_val, value))
            self.position_slider.setValue(value)
            self.position_edit.setText(str(value))
        except ValueError:
            self.position_edit.setText(str(self.position_slider.value()))

    def _toggle_clipping(self, enabled: bool) -> None:
        """Toggle clipping on/off.
        
        :param enabled: Whether to enable clipping
        """
        if enabled:
            self._update_slider_range()
            self.enable_button.setText("Disable Clipping")
            self._apply_clipping_plane(self.position_slider.value())
            
            if self.apply_to_all:
                self.info_label.setText("Clipping enabled on all layers")
            elif self.active_layer:
                self.info_label.setText(f"Clipping enabled on {self.active_layer.name}")
        else:
            self.enable_button.setText("Enable Clipping")
            self._reset_clipping()
            self.info_label.setText("Clipping disabled")

    def _apply_clipping_plane(self, value: int) -> None:
        """Apply clipping plane at given position.
        
        :param value: Slider position value
        """
        if not self.enable_button.isChecked():
            return

        layer_to_use = (
            self.slice_source_layer if self.slice_source_layer else self.active_layer
        )
        
        scale, translate = [1.0, 1.0, 1.0], [0.0, 0.0, 0.0]
        if layer_to_use:
            scale, translate = self.layer_manager.get_layer_transform(layer_to_use)

        clipping_plane = self.calculator.create_clipping_plane_dict(
            self.current_plane_idx, value, scale, translate
        )

        axis_name = self.calculator.get_axis_name(self.current_plane_idx)

        if self.apply_to_all:
            slice_layers = self.slice_manager.get_slice_layers_dict()
            layers = self.layer_manager.filter.get_clippable_layers(
                self.viewer, slice_layers, visible_only=True
            )
            success_count = sum(
                self.layer_manager.apply_clipping_plane(layer, clipping_plane)
                for layer in layers
            )
            self.info_label.setText(
                f"Clipping at {axis_name}={value} ({success_count} layers)"
            )
        else:
            if self.active_layer is None:
                self.info_label.setText("No layer selected")
                return

            success = self.layer_manager.apply_clipping_plane(
                self.active_layer, clipping_plane
            )
            if success:
                self.info_label.setText(
                    f"Clipping {self.active_layer.name} at {axis_name}={value}"
                )
            else:
                self.info_label.setText("Failed to apply clipping")

        if self.show_slice_checkbox.isChecked():
            self._update_slice_view()

    def _reset_clipping(self) -> None:
        """Reset clipping planes."""
        slice_layers = self.slice_manager.get_slice_layers_dict()
        
        if self.apply_to_all:
            layers = self.layer_manager.filter.get_clippable_layers(
                self.viewer, slice_layers
            )
            reset_count = sum(
                self.layer_manager.reset_clipping_plane(layer) for layer in layers
            )
            self.info_label.setText(f"Clipping reset ({reset_count} layers)")
        else:
            if self.active_layer is not None:
                self.layer_manager.reset_clipping_plane(self.active_layer)
                self.info_label.setText("Clipping reset")

    def _toggle_slice_view(self, enabled: bool) -> None:
        """Toggle slice view on/off.
        
        :param enabled: Whether to enable slice view
        """
        if enabled:
            self.show_slice_checkbox.setText("Hide 2D Slice")
            self._update_slice_view()
        else:
            self.show_slice_checkbox.setText("Show 2D Slice")
            self.slice_manager.remove_all_slices()

    def _update_slice_view(self) -> None:
        """Update slice view at current position."""
        if not self.show_slice_checkbox.isChecked():
            return

        if self.slice_manager.is_updating():
            return

        if self.slice_source_layer is None:
            self.info_label.setText("Please select a volume source for slicing")
            return

        position = self.position_slider.value()
        success = self.slice_manager.create_or_update_slice(
            self.slice_source_layer, self.current_plane_idx, position
        )
        
        if not success:
            self.info_label.setText("Failed to create slice view")


def add_clipping_plane_widget(viewer: Any) -> ClippingPlaneWidget | None:
    """Add refactored clipping plane widget to viewer.
    
    :param viewer: Napari viewer instance
    :return: ClippingPlaneWidget instance or None if qtpy not available
    """
    if not QTPY_AVAILABLE:
        logger.warning("qtpy not available, skipping clipping plane widget")
        return None

    try:
        widget = ClippingPlaneWidget(viewer)
        viewer.window.add_dock_widget(widget, name="Clipping Planes", area="right")
        logger.info("Added clipping plane widget to viewer")
        return widget
    except Exception as e:
        logger.warning(f"Failed to add clipping plane widget: {e}")
        return None


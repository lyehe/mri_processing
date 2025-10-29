"""Interactive clipping plane widget for napari 3D visualization."""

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
    )
    from qtpy.QtCore import Qt

    QTPY_AVAILABLE = True
except ImportError:
    QTPY_AVAILABLE = False

from mri_processing.logging_config import get_logger

logger = get_logger(__name__)


class ClippingPlaneWidget(QWidget):
    """Interactive widget for controlling clipping planes in napari 3D view.

    Allows users to slice through volumes and meshes using movable planes.
    """

    def __init__(self, viewer: Any) -> None:
        """Initialize clipping plane widget.

        :param viewer: Napari viewer instance
        """
        if not QTPY_AVAILABLE:
            raise ImportError("qtpy is required for clipping plane widget")

        super().__init__()
        self.viewer = viewer
        self.active_layer = None
        self.current_plane_idx = 0
        self.apply_to_all = True  # Apply to all layers by default
        self.slice_layers = {}  # Track created slice layers
        self.slice_source_layer = None  # Selected volume for slicing
        self._updating_slice = False  # Flag to prevent recursive updates

        self.setup_ui()
        self.update_layer_list()
        self.update_slice_source_list()

        # Initialize slider range and contrast if we have a source layer
        if self.slice_source_layer is not None:
            self._set_volume_contrast_limits(self.slice_source_layer)
            self.update_slider_range()

        # Connect viewer layer events
        self.viewer.layers.events.inserted.connect(self.update_layer_list)
        self.viewer.layers.events.removed.connect(self.update_layer_list)
        self.viewer.layers.selection.events.changed.connect(
            self.on_layer_selection_changed
        )

    def _set_volume_contrast_limits(self, layer) -> None:
        """Set contrast limits and rendering on volume layer to optimal defaults.

        :param layer: Volume layer to configure
        """
        if not hasattr(layer, "data") or not hasattr(layer, "contrast_limits"):
            return

        data = layer.data
        if isinstance(data, tuple) or not hasattr(data, "shape") or len(data.shape) < 3:
            return

        try:
            # Calculate 5%-95% of the min-max range
            data_min = float(data.min())
            data_max = float(data.max())
            range_span = data_max - data_min
            contrast_min = data_min + 0.05 * range_span  # 5% of range
            contrast_max = data_min + 0.95 * range_span  # 95% of range

            # Set contrast limits on the volume layer
            layer.contrast_limits = (contrast_min, contrast_max)

            # Set rendering to attenuated_mip
            if hasattr(layer, "rendering"):
                layer.rendering = "attenuated_mip"

            # Set attenuation to 0.5
            if hasattr(layer, "attenuation"):
                layer.attenuation = 0.5

            # Set opacity to 1.0
            if hasattr(layer, "opacity"):
                layer.opacity = 1.0

            logger.info(
                f"Set volume config on {layer.name}: contrast {contrast_min:.1f}-{contrast_max:.1f} (5%-95% of range), attenuated_mip, opacity 1.0"
            )
        except Exception as e:
            logger.warning(f"Failed to configure volume {layer.name}: {e}")

    def setup_ui(self) -> None:
        """Setup the widget UI."""
        layout = QVBoxLayout()

        # Layer selection
        layer_layout = QHBoxLayout()
        layer_layout.addWidget(QLabel("Layer:"))
        self.layer_combo = QComboBox()
        self.layer_combo.currentTextChanged.connect(self.on_layer_changed)
        layer_layout.addWidget(self.layer_combo)
        layout.addLayout(layer_layout)

        # Apply to all layers checkbox
        self.apply_all_checkbox = QPushButton("☑ Apply to All Layers")
        self.apply_all_checkbox.setCheckable(True)
        self.apply_all_checkbox.setChecked(True)
        self.apply_all_checkbox.toggled.connect(self.on_apply_all_toggled)
        layout.addWidget(self.apply_all_checkbox)

        # Plane selection with toggle buttons (inline with label)
        plane_button_layout = QHBoxLayout()
        plane_button_layout.addWidget(QLabel("Plane:"))

        self.plane_x_button = QPushButton("X")
        self.plane_x_button.setCheckable(True)
        self.plane_x_button.setChecked(True)
        self.plane_x_button.clicked.connect(lambda: self.on_plane_changed(0))
        plane_button_layout.addWidget(self.plane_x_button)

        self.plane_y_button = QPushButton("Y")
        self.plane_y_button.setCheckable(True)
        self.plane_y_button.clicked.connect(lambda: self.on_plane_changed(1))
        plane_button_layout.addWidget(self.plane_y_button)

        self.plane_z_button = QPushButton("Z")
        self.plane_z_button.setCheckable(True)
        self.plane_z_button.clicked.connect(lambda: self.on_plane_changed(2))
        plane_button_layout.addWidget(self.plane_z_button)

        layout.addLayout(plane_button_layout)

        # Position slider with editable value
        position_layout = QHBoxLayout()
        position_layout.addWidget(QLabel("Position:"))
        self.position_slider = QSlider(Qt.Horizontal)
        self.position_slider.setRange(0, 100)
        self.position_slider.setValue(50)
        self.position_slider.valueChanged.connect(self.on_slider_changed)
        position_layout.addWidget(self.position_slider)
        
        from qtpy.QtWidgets import QLineEdit
        from qtpy.QtGui import QIntValidator
        self.position_edit = QLineEdit("50")
        self.position_edit.setMaximumWidth(50)
        self.position_edit.setAlignment(Qt.AlignRight)
        self.position_edit.setValidator(QIntValidator(0, 100))
        self.position_edit.returnPressed.connect(self.on_position_edit_changed)
        self.position_edit.editingFinished.connect(self.on_position_edit_changed)
        position_layout.addWidget(self.position_edit)
        
        layout.addLayout(position_layout)

        # Enable clipping button
        self.enable_button = QPushButton("Enable Clipping")
        self.enable_button.setCheckable(True)
        self.enable_button.toggled.connect(self.toggle_clipping)
        layout.addWidget(self.enable_button)

        # Separator
        layout.addSpacing(15)

        # Source volume selection
        slice_source_layout = QHBoxLayout()
        slice_source_layout.addWidget(QLabel("Source:"))
        self.slice_source_combo = QComboBox()
        self.slice_source_combo.currentTextChanged.connect(self.on_slice_source_changed)
        slice_source_layout.addWidget(self.slice_source_combo)
        layout.addLayout(slice_source_layout)

        # Show slice button
        self.show_slice_checkbox = QPushButton("Show 2D Slice")
        self.show_slice_checkbox.setCheckable(True)
        self.show_slice_checkbox.toggled.connect(self.toggle_slice_view)
        layout.addWidget(self.show_slice_checkbox)

        # Separator
        layout.addSpacing(10)

        # Info label
        self.info_label = QLabel("Ready")
        self.info_label.setWordWrap(True)
        self.info_label.setStyleSheet("color: #666; font-size: 9pt;")
        layout.addWidget(self.info_label)

        layout.addStretch()
        self.setLayout(layout)

    def update_layer_list(self) -> None:
        """Update the list of available layers."""
        # Block signals to prevent cascade
        self.layer_combo.blockSignals(True)

        self.layer_combo.clear()
        for layer in self.viewer.layers:
            # Skip slice layers
            if layer.name in self.slice_layers or layer.name.startswith("Slice_"):
                continue

            if hasattr(layer, "experimental_clipping_planes"):
                self.layer_combo.addItem(layer.name)

        self.layer_combo.blockSignals(False)

        # Also update slice source list when layers change
        self.update_slice_source_list()

    def update_slice_source_list(self) -> None:
        """Update the list of volume layers available for slicing."""
        # Block signals to prevent cascade
        self.slice_source_combo.blockSignals(True)

        current_selection = self.slice_source_combo.currentText()
        self.slice_source_combo.clear()

        # Only add image/volume layers (not surfaces or slice layers)
        for layer in self.viewer.layers:
            # Skip slice layers we created (check both dictionary and name pattern)
            if layer.name in self.slice_layers or layer.name.startswith("Slice_"):
                continue

            if hasattr(layer, "data"):
                data = layer.data
                # Check if it's a volume (3D array), not a surface (tuple)
                if (
                    not isinstance(data, tuple)
                    and hasattr(data, "shape")
                    and len(data.shape) >= 3
                ):
                    self.slice_source_combo.addItem(layer.name)

        # Restore previous selection if still available, otherwise select first
        restored = False
        if current_selection:
            idx = self.slice_source_combo.findText(current_selection)
            if idx >= 0:
                self.slice_source_combo.setCurrentIndex(idx)
                restored = True

        # If nothing was restored and we have items, select the first one
        if not restored and self.slice_source_combo.count() > 0:
            self.slice_source_combo.setCurrentIndex(0)
            # Manually trigger the selection since signals are blocked
            first_layer_name = self.slice_source_combo.currentText()
            if first_layer_name:
                for layer in self.viewer.layers:
                    if layer.name == first_layer_name:
                        data = layer.data
                        if (
                            not isinstance(data, tuple)
                            and hasattr(data, "shape")
                            and len(data.shape) >= 3
                        ):
                            self.slice_source_layer = layer
                            # Update slider range when auto-selecting
                            self.update_slider_range()
                        break

        self.slice_source_combo.blockSignals(False)

    def on_layer_selection_changed(self) -> None:
        """Handle layer selection change in viewer."""
        if len(self.viewer.layers.selection) > 0:
            selected = list(self.viewer.layers.selection)[0]
            if hasattr(selected, "experimental_clipping_planes"):
                idx = self.layer_combo.findText(selected.name)
                if idx >= 0:
                    self.layer_combo.setCurrentIndex(idx)

    def on_layer_changed(self, layer_name: str) -> None:
        """Handle layer selection change in combo box.

        :param layer_name: Name of selected layer
        """
        if not layer_name:
            self.active_layer = None
            return

        for layer in self.viewer.layers:
            if layer.name == layer_name:
                self.active_layer = layer
                self.update_slider_range()
                break

    def on_slice_source_changed(self, layer_name: str) -> None:
        """Handle slice source layer selection change.

        :param layer_name: Name of selected volume layer
        """
        if not layer_name:
            self.slice_source_layer = None
            return

        for layer in self.viewer.layers:
            if layer.name == layer_name:
                # Verify it's a volume layer
                data = layer.data
                if (
                    not isinstance(data, tuple)
                    and hasattr(data, "shape")
                    and len(data.shape) >= 3
                ):
                    self.slice_source_layer = layer

                    # Set contrast limits on source volume to 5%-95% percentile
                    self._set_volume_contrast_limits(layer)

                    # Update slider range to match new volume dimensions
                    self.update_slider_range()
                    # Update slice if currently showing
                    if self.show_slice_checkbox.isChecked():
                        self.remove_slice_layers()
                        self.update_slice_view()
                break

    def on_apply_all_toggled(self, checked: bool) -> None:
        """Handle apply to all layers toggle.

        :param checked: Whether to apply to all layers
        """
        self.apply_to_all = checked
        self.layer_combo.setEnabled(not checked)

        if checked:
            self.apply_all_checkbox.setText("Apply to All Layers ✓")
            self.info_label.setText("Clipping applies to all visible layers")
        else:
            self.apply_all_checkbox.setText("Apply to Single Layer")
            self.info_label.setText("Clipping applies to selected layer only")

        # Update clipping if enabled
        if self.enable_button.isChecked():
            self.update_clipping_plane(self.position_slider.value())

        # Update slice view if enabled
        if self.show_slice_checkbox.isChecked():
            self.update_slice_view()

    def on_plane_changed(self, index: int) -> None:
        """Handle plane selection change.
        
        :param index: Index of selected plane (0=X, 1=Y, 2=Z)
        """
        # Update button states
        self.plane_x_button.setChecked(index == 0)
        self.plane_y_button.setChecked(index == 1)
        self.plane_z_button.setChecked(index == 2)
        
        self.current_plane_idx = index
        self.update_slider_range()
        if self.enable_button.isChecked():
            self.update_clipping_plane(self.position_slider.value())
        
        # Update slice view if enabled
        if self.show_slice_checkbox.isChecked():
            # Remove old slices and create new ones for the new axis
            self.remove_slice_layers()
            self.update_slice_view()

    def update_slider_range(self) -> None:
        """Update slider range based on layer dimensions."""
        # Use slice source layer if available, otherwise use active layer
        layer_to_use = (
            self.slice_source_layer if self.slice_source_layer else self.active_layer
        )

        if layer_to_use is None:
            return

        # Get layer data shape
        if hasattr(layer_to_use, "data"):
            data = layer_to_use.data

            # Handle different layer types
            if isinstance(data, tuple):
                # Surface layer: data is (vertices, faces)
                if len(data) > 0 and hasattr(data[0], "shape"):
                    vertices = data[0]
                    # Get bounding box of vertices for slider range
                    if len(vertices) > 0:
                        min_val = vertices[:, self.current_plane_idx].min()
                        max_val = vertices[:, self.current_plane_idx].max()
                        mid_val = (min_val + max_val) / 2
                        self.position_slider.setRange(int(min_val), int(max_val))
                        self.position_slider.setValue(int(mid_val))
                        # Update text field validator range
                        from qtpy.QtGui import QIntValidator
                        self.position_edit.setValidator(QIntValidator(int(min_val), int(max_val)))
                        self.position_edit.setText(str(int(mid_val)))
            elif hasattr(data, "shape"):
                # Image layer: data is numpy array
                shape = data.shape
                if len(shape) >= 3:
                    axis_size = shape[self.current_plane_idx]
                    self.position_slider.setRange(0, axis_size - 1)
                    self.position_slider.setValue(axis_size // 2)
                    # Update text field validator range
                    from qtpy.QtGui import QIntValidator
                    self.position_edit.setValidator(QIntValidator(0, axis_size - 1))
                    self.position_edit.setText(str(axis_size // 2))

    def toggle_clipping(self, enabled: bool) -> None:
        """Enable or disable clipping planes.

        :param enabled: Whether to enable clipping
        """
        if enabled:
            # Ensure slider range is up to date before enabling
            self.update_slider_range()

            self.enable_button.setText("Disable Clipping")
            self.update_clipping_plane(self.position_slider.value())
            if self.apply_to_all:
                self.info_label.setText("Clipping enabled on all layers")
            elif self.active_layer:
                self.info_label.setText(f"Clipping enabled on {self.active_layer.name}")
        else:
            self.enable_button.setText("Enable Clipping")
            self.reset_clipping()
            self.info_label.setText("Clipping disabled")

    def on_slider_changed(self, value: int) -> None:
        """Handle slider value change.
        
        :param value: Slider value
        """
        # Update text field
        self.position_edit.setText(str(value))
        
        # Update clipping plane
        self.update_clipping_plane(value)
    
    def on_position_edit_changed(self) -> None:
        """Handle manual position text edit."""
        try:
            value = int(self.position_edit.text())
            # Clamp to valid range
            min_val = self.position_slider.minimum()
            max_val = self.position_slider.maximum()
            value = max(min_val, min(max_val, value))
            
            # Update slider (which will trigger update_clipping_plane)
            self.position_slider.setValue(value)
            self.position_edit.setText(str(value))
        except ValueError:
            # Reset to current slider value if invalid
            self.position_edit.setText(str(self.position_slider.value()))
    
    def update_clipping_plane(self, value: int) -> None:
        """Update clipping plane position.
        
        :param value: Slider value
        """
        if not self.enable_button.isChecked():
            return

        # Get scale and translate from source layer to align with slice
        layer_to_use = (
            self.slice_source_layer if self.slice_source_layer else self.active_layer
        )
        source_scale = [1.0, 1.0, 1.0]
        source_translate = [0.0, 0.0, 0.0]

        if layer_to_use and hasattr(layer_to_use, "scale"):
            source_scale = list(getattr(layer_to_use, "scale", [1.0, 1.0, 1.0]))
        if layer_to_use and hasattr(layer_to_use, "translate"):
            source_translate = list(getattr(layer_to_use, "translate", [0.0, 0.0, 0.0]))

        # Create clipping plane
        normal = [0.0, 0.0, 0.0]
        normal[self.current_plane_idx] = 1.0

        # Calculate position in world coordinates (matching slice position)
        position = [source_translate[0], source_translate[1], source_translate[2]]
        position[self.current_plane_idx] = (
            source_translate[self.current_plane_idx]
            + float(value) * source_scale[self.current_plane_idx]
        )

        clipping_planes = [
            {
                "position": position,
                "normal": normal,
            }
        ]

        axis_names = ["X", "Y", "Z"]

        # Apply to all layers or just the selected one
        if self.apply_to_all:
            success_count = 0
            for layer in self.viewer.layers:
                # Skip slice layers
                if layer.name in self.slice_layers or layer.name.startswith("Slice_"):
                    continue

                if hasattr(layer, "experimental_clipping_planes") and layer.visible:
                    try:
                        layer.experimental_clipping_planes = clipping_planes
                        success_count += 1
                    except Exception as e:
                        logger.warning(
                            f"Failed to set clipping plane on {layer.name}: {e}"
                        )

            self.info_label.setText(
                f"Clipping at {axis_names[self.current_plane_idx]}={value} ({success_count} layers)"
            )
        else:
            # Apply to single layer
            if self.active_layer is None:
                self.info_label.setText("No layer selected")
                return

            try:
                self.active_layer.experimental_clipping_planes = clipping_planes
                self.info_label.setText(
                    f"Clipping {self.active_layer.name} at {axis_names[self.current_plane_idx]}={value}"
                )
            except Exception as e:
                logger.warning(f"Failed to set clipping plane: {e}")
                self.info_label.setText(f"Error: {str(e)}")

        # Update slice view if enabled
        if self.show_slice_checkbox.isChecked():
            self.update_slice_view()

    def reset_clipping(self) -> None:
        """Reset clipping planes to default (disabled)."""
        if self.apply_to_all:
            # Reset all layers (except slice layers)
            reset_count = 0
            for layer in self.viewer.layers:
                # Skip slice layers
                if layer.name in self.slice_layers or layer.name.startswith("Slice_"):
                    continue

                if hasattr(layer, "experimental_clipping_planes"):
                    try:
                        layer.experimental_clipping_planes = []
                        reset_count += 1
                    except Exception as e:
                        logger.warning(
                            f"Failed to reset clipping plane on {layer.name}: {e}"
                        )
            self.info_label.setText(f"Clipping reset ({reset_count} layers)")
        else:
            # Reset single layer
            if self.active_layer is not None:
                try:
                    self.active_layer.experimental_clipping_planes = []
                    self.info_label.setText("Clipping reset")
                except Exception as e:
                    logger.warning(f"Failed to reset clipping plane: {e}")

    def toggle_slice_view(self, enabled: bool) -> None:
        """Toggle display of 2D slice at clipping plane position.

        :param enabled: Whether to show slice view
        """
        if enabled:
            self.show_slice_checkbox.setText("Hide 2D Slice")
            self.update_slice_view()
        else:
            self.show_slice_checkbox.setText("Show 2D Slice")
            self.remove_slice_layers()

    def update_slice_view(self) -> None:
        """Update or create 2D slice view at current clipping position."""
        # Prevent recursive calls
        if self._updating_slice:
            return

        if not self.show_slice_checkbox.isChecked():
            return

        # Check if we have a valid source layer selected
        if self.slice_source_layer is None:
            # Try to auto-select from combo box
            if self.slice_source_combo.count() > 0:
                layer_name = self.slice_source_combo.currentText()
                if layer_name:
                    for layer in self.viewer.layers:
                        if layer.name == layer_name:
                            data = layer.data
                            if (
                                not isinstance(data, tuple)
                                and hasattr(data, "shape")
                                and len(data.shape) >= 3
                            ):
                                self.slice_source_layer = layer
                                break

            # If still no source, show message
            if self.slice_source_layer is None:
                self.info_label.setText("Please select a volume source for slicing")
                return

        try:
            self._updating_slice = True

            position = self.position_slider.value()
            layer = self.slice_source_layer

            if not hasattr(layer, "data"):
                return

            data = layer.data

            # Verify it's a volume (not a surface)
            if isinstance(data, tuple):
                self.info_label.setText(
                    "Selected layer is not a volume (surfaces cannot be sliced)"
                )
                return

            if not hasattr(data, "shape") or len(data.shape) < 3:
                self.info_label.setText("Selected layer is not a 3D volume")
                return

            # Extract 2D slice
            axis = self.current_plane_idx
            axis_names = ["X", "Y", "Z"]

            # Check if position is within bounds
            if position < 0 or position >= data.shape[axis]:
                self.info_label.setText(
                    f"Position {position} out of bounds for {axis_names[axis]}-axis"
                )
                return

            # Get scale and translate from source layer
            source_scale = getattr(layer, "scale", None)
            if source_scale is None:
                source_scale = [1.0, 1.0, 1.0]

            source_translate = getattr(layer, "translate", None)
            if source_translate is None:
                source_translate = [0.0, 0.0, 0.0]

            # Create a 3D volume with just one slice filled in
            # This allows proper 3D positioning in napari
            if axis == 0:  # X-axis (sagittal)
                # Create thin volume: 1 x Y x Z
                slice_data_2d = data[position, :, :]
                slice_volume = slice_data_2d.reshape(
                    1, slice_data_2d.shape[0], slice_data_2d.shape[1]
                )
                translate = [
                    source_translate[0] + position * source_scale[0],
                    source_translate[1],
                    source_translate[2],
                ]
                scale = source_scale
            elif axis == 1:  # Y-axis (coronal)
                # Create thin volume: X x 1 x Z
                slice_data_2d = data[:, position, :]
                slice_volume = slice_data_2d.reshape(
                    slice_data_2d.shape[0], 1, slice_data_2d.shape[1]
                )
                translate = [
                    source_translate[0],
                    source_translate[1] + position * source_scale[1],
                    source_translate[2],
                ]
                scale = source_scale
            else:  # Z-axis (axial)
                # Create thin volume: X x Y x 1
                slice_data_2d = data[:, :, position]
                slice_volume = slice_data_2d.reshape(
                    slice_data_2d.shape[0], slice_data_2d.shape[1], 1
                )
                translate = [
                    source_translate[0],
                    source_translate[1],
                    source_translate[2] + position * source_scale[2],
                ]
                scale = source_scale

            # Create unique name for this axis
            slice_name = f"Slice_{axis_names[axis]}"

            # Remove old slice layers for different axes
            for old_name in list(self.slice_layers.keys()):
                if old_name != slice_name:
                    old_layer = self.slice_layers[old_name]
                    try:
                        self.viewer.layers.remove(old_layer)
                    except (ValueError, KeyError):
                        pass
                    del self.slice_layers[old_name]

            if slice_name in self.slice_layers:
                # Update existing layer - preserve contrast limits
                slice_layer = self.slice_layers[slice_name]

                # Store current contrast limits before updating
                current_contrast = slice_layer.contrast_limits

                slice_layer.data = slice_volume
                slice_layer.translate = translate

                # Restore contrast limits after data update
                slice_layer.contrast_limits = current_contrast
            else:
                data_min = float(slice_volume.min())
                data_max = float(slice_volume.max())
                range_span = data_max - data_min
                contrast_min = data_min + 0.05 * range_span  # 5% of range
                contrast_max = data_min + 0.95 * range_span  # 95% of range

                # Get contrast limits from source layer if available
                source_contrast_limits = None
                if hasattr(layer, "contrast_limits"):
                    source_contrast_limits = layer.contrast_limits

                # Use source limits if available, otherwise use 5%-95% of range
                if source_contrast_limits is None:
                    contrast_limits = (contrast_min, contrast_max)
                else:
                    contrast_limits = source_contrast_limits

                # Create new layer with proper positioning
                slice_layer = self.viewer.add_image(
                    slice_volume,
                    name=slice_name,
                    colormap="gray",
                    blending="translucent",
                    opacity=1.0,
                    translate=translate,
                    scale=scale,
                    rendering="attenuated_mip",
                    contrast_limits=contrast_limits,
                )

                # Set attenuation for attenuated_mip rendering
                if hasattr(slice_layer, "attenuation"):
                    slice_layer.attenuation = 0.5

                self.slice_layers[slice_name] = slice_layer
                logger.info(f"Created 2D slice at {axis_names[axis]}={position}")

            # Don't update info label - position is already shown in slider

        except Exception as e:
            logger.warning(f"Failed to create slice: {e}")
            self.info_label.setText(f"Error creating slice: {str(e)}")
        finally:
            self._updating_slice = False

    def remove_slice_layers(self) -> None:
        """Remove all created slice layers."""
        for slice_name, slice_layer in list(self.slice_layers.items()):
            try:
                if slice_layer in self.viewer.layers:
                    self.viewer.layers.remove(slice_layer)
            except Exception as e:
                logger.warning(f"Failed to remove slice layer {slice_name}: {e}")

        self.slice_layers.clear()


def add_clipping_plane_widget(viewer: Any) -> ClippingPlaneWidget | None:
    """Add clipping plane widget to napari viewer as a dock widget.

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

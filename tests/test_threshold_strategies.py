"""Tests for threshold strategies."""

import numpy as np
import pytest

from mri_processing.utils.threshold_strategies import (
    ThresholdStrategyFactory,
    OtsuThresholdStrategy,
    PercentileThresholdStrategy,
    MeanThresholdStrategy,
    MedianThresholdStrategy,
    ManualThresholdStrategy,
)


class TestOtsuThresholdStrategy:
    """Test suite for OtsuThresholdStrategy."""

    def test_compute_threshold(self, sample_volume):
        """Test computing Otsu threshold."""
        strategy = OtsuThresholdStrategy()
        threshold = strategy.compute_threshold(sample_volume)
        
        assert isinstance(threshold, float)
        assert threshold > 0
        assert threshold < sample_volume.max()

    def test_get_name(self):
        """Test getting strategy name."""
        strategy = OtsuThresholdStrategy()
        assert strategy.get_name() == "otsu"


class TestPercentileThresholdStrategy:
    """Test suite for PercentileThresholdStrategy."""

    def test_compute_threshold_50th(self, sample_volume):
        """Test computing 50th percentile threshold."""
        strategy = PercentileThresholdStrategy(percentile=50.0)
        threshold = strategy.compute_threshold(sample_volume)
        
        expected = np.percentile(sample_volume, 50.0)
        assert isinstance(threshold, float)
        assert abs(threshold - expected) < 0.01

    def test_compute_threshold_75th(self, sample_volume):
        """Test computing 75th percentile threshold."""
        strategy = PercentileThresholdStrategy(percentile=75.0)
        threshold = strategy.compute_threshold(sample_volume)
        
        expected = np.percentile(sample_volume, 75.0)
        assert isinstance(threshold, float)
        assert abs(threshold - expected) < 0.01

    def test_get_name(self):
        """Test getting strategy name."""
        strategy = PercentileThresholdStrategy(percentile=75.0)
        assert strategy.get_name() == "percentile_75.0"


class TestMeanThresholdStrategy:
    """Test suite for MeanThresholdStrategy."""

    def test_compute_threshold(self, sample_volume):
        """Test computing mean threshold."""
        strategy = MeanThresholdStrategy()
        threshold = strategy.compute_threshold(sample_volume)
        
        expected = np.mean(sample_volume)
        assert isinstance(threshold, float)
        assert abs(threshold - expected) < 0.01

    def test_get_name(self):
        """Test getting strategy name."""
        strategy = MeanThresholdStrategy()
        assert strategy.get_name() == "mean"


class TestMedianThresholdStrategy:
    """Test suite for MedianThresholdStrategy."""

    def test_compute_threshold(self, sample_volume):
        """Test computing median threshold."""
        strategy = MedianThresholdStrategy()
        threshold = strategy.compute_threshold(sample_volume)
        
        expected = np.median(sample_volume)
        assert isinstance(threshold, float)
        assert abs(threshold - expected) < 0.01

    def test_get_name(self):
        """Test getting strategy name."""
        strategy = MedianThresholdStrategy()
        assert strategy.get_name() == "median"


class TestManualThresholdStrategy:
    """Test suite for ManualThresholdStrategy."""

    def test_compute_threshold(self, sample_volume):
        """Test computing manual threshold."""
        manual_value = 42.5
        strategy = ManualThresholdStrategy(threshold=manual_value)
        threshold = strategy.compute_threshold(sample_volume)
        
        assert threshold == manual_value

    def test_get_name(self):
        """Test getting strategy name."""
        strategy = ManualThresholdStrategy(threshold=42.5)
        assert strategy.get_name() == "manual_42.5"


class TestThresholdStrategyFactory:
    """Test suite for ThresholdStrategyFactory."""

    def test_create_otsu_strategy(self):
        """Test creating Otsu strategy."""
        strategy = ThresholdStrategyFactory.create_strategy("otsu")
        assert isinstance(strategy, OtsuThresholdStrategy)

    def test_create_percentile_strategy(self):
        """Test creating percentile strategy."""
        strategy = ThresholdStrategyFactory.create_strategy("percentile", percentile=80.0)
        assert isinstance(strategy, PercentileThresholdStrategy)
        assert strategy.percentile == 80.0

    def test_create_mean_strategy(self):
        """Test creating mean strategy."""
        strategy = ThresholdStrategyFactory.create_strategy("mean")
        assert isinstance(strategy, MeanThresholdStrategy)

    def test_create_median_strategy(self):
        """Test creating median strategy."""
        strategy = ThresholdStrategyFactory.create_strategy("median")
        assert isinstance(strategy, MedianThresholdStrategy)

    def test_create_manual_strategy(self):
        """Test creating manual strategy."""
        strategy = ThresholdStrategyFactory.create_strategy("manual", threshold=55.0)
        assert isinstance(strategy, ManualThresholdStrategy)
        assert strategy._threshold == 55.0

    def test_create_manual_strategy_no_threshold(self):
        """Test creating manual strategy without threshold raises error."""
        with pytest.raises(ValueError, match="Manual threshold method requires threshold value"):
            ThresholdStrategyFactory.create_strategy("manual")

    def test_create_unknown_strategy(self):
        """Test creating unknown strategy raises error."""
        with pytest.raises(ValueError, match="Unknown threshold method"):
            ThresholdStrategyFactory.create_strategy("unknown_method")

    def test_get_available_methods(self):
        """Test getting available methods."""
        methods = ThresholdStrategyFactory.get_available_methods()
        
        assert "otsu" in methods
        assert "percentile" in methods
        assert "mean" in methods
        assert "median" in methods
        assert "manual" in methods
        assert len(methods) == 5


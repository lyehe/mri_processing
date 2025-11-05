"""Threshold computation strategies following Strategy pattern.

Open/Closed Principle: Open for extension, closed for modification.
"""

from abc import ABC, abstractmethod

import numpy as np

from mri_processing.logging_config import get_logger

logger = get_logger(__name__)


class ThresholdStrategy(ABC):
    """Abstract base class for threshold computation strategies.
    
    Open/Closed Principle: New strategies can be added without modifying existing code.
    """

    @abstractmethod
    def compute_threshold(self, volume: np.ndarray) -> float:
        """Compute threshold value for volume.
        
        :param volume: 3D numpy array
        :return: Threshold value
        """
        pass

    @abstractmethod
    def get_name(self) -> str:
        """Get strategy name.
        
        :return: Strategy name
        """
        pass


class OtsuThresholdStrategy(ThresholdStrategy):
    """Otsu's method for automatic threshold computation."""

    def compute_threshold(self, volume: np.ndarray) -> float:
        """Compute threshold using Otsu's method.
        
        :param volume: 3D numpy array
        :return: Threshold value
        """
        from skimage.filters import threshold_otsu
        threshold = threshold_otsu(volume)
        logger.info(f"Computed Otsu threshold: {threshold:.2f}")
        return float(threshold)

    def get_name(self) -> str:
        """Get strategy name.
        
        :return: Strategy name
        """
        return "otsu"


class PercentileThresholdStrategy(ThresholdStrategy):
    """Percentile-based threshold computation."""

    def __init__(self, percentile: float = 50.0) -> None:
        """Initialize percentile strategy.
        
        :param percentile: Percentile value (0-100)
        """
        self.percentile = percentile

    def compute_threshold(self, volume: np.ndarray) -> float:
        """Compute threshold using percentile.
        
        :param volume: 3D numpy array
        :return: Threshold value
        """
        threshold = np.percentile(volume, self.percentile)
        logger.info(f"Computed {self.percentile}th percentile threshold: {threshold:.2f}")
        return float(threshold)

    def get_name(self) -> str:
        """Get strategy name.
        
        :return: Strategy name
        """
        return f"percentile_{self.percentile}"


class MeanThresholdStrategy(ThresholdStrategy):
    """Mean-based threshold computation."""

    def compute_threshold(self, volume: np.ndarray) -> float:
        """Compute threshold using mean.
        
        :param volume: 3D numpy array
        :return: Threshold value
        """
        threshold = np.mean(volume)
        logger.info(f"Computed mean threshold: {threshold:.2f}")
        return float(threshold)

    def get_name(self) -> str:
        """Get strategy name.
        
        :return: Strategy name
        """
        return "mean"


class MedianThresholdStrategy(ThresholdStrategy):
    """Median-based threshold computation."""

    def compute_threshold(self, volume: np.ndarray) -> float:
        """Compute threshold using median.
        
        :param volume: 3D numpy array
        :return: Threshold value
        """
        threshold = np.median(volume)
        logger.info(f"Computed median threshold: {threshold:.2f}")
        return float(threshold)

    def get_name(self) -> str:
        """Get strategy name.
        
        :return: Strategy name
        """
        return "median"


class ManualThresholdStrategy(ThresholdStrategy):
    """Manual threshold specification."""

    def __init__(self, threshold: float) -> None:
        """Initialize manual strategy.
        
        :param threshold: Explicit threshold value
        """
        self._threshold = threshold

    def compute_threshold(self, volume: np.ndarray) -> float:
        """Return manual threshold.
        
        :param volume: 3D numpy array (unused)
        :return: Threshold value
        """
        logger.info(f"Using manual threshold: {self._threshold:.2f}")
        return self._threshold

    def get_name(self) -> str:
        """Get strategy name.
        
        :return: Strategy name
        """
        return f"manual_{self._threshold}"


class ThresholdStrategyFactory:
    """Factory for creating threshold strategies.
    
    Single Responsibility: Create threshold strategy instances.
    """

    @staticmethod
    def create_strategy(
        method: str,
        percentile: float = 50.0,
        threshold: float | None = None
    ) -> ThresholdStrategy:
        """Create threshold strategy by method name.
        
        :param method: Method name ('otsu', 'percentile', 'mean', 'median', 'manual')
        :param percentile: Percentile value for percentile method
        :param threshold: Explicit threshold for manual method
        :return: Threshold strategy instance
        """
        if method == "otsu":
            return OtsuThresholdStrategy()
        elif method == "percentile":
            return PercentileThresholdStrategy(percentile)
        elif method == "mean":
            return MeanThresholdStrategy()
        elif method == "median":
            return MedianThresholdStrategy()
        elif method == "manual":
            if threshold is None:
                raise ValueError("Manual threshold method requires threshold value")
            return ManualThresholdStrategy(threshold)
        else:
            raise ValueError(
                f"Unknown threshold method: {method}. "
                f"Use 'otsu', 'percentile', 'mean', 'median', or 'manual'"
            )

    @staticmethod
    def get_available_methods() -> list[str]:
        """Get list of available threshold methods.
        
        :return: List of method names
        """
        return ["otsu", "percentile", "mean", "median", "manual"]


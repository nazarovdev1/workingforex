import os
import numpy as np
from pathlib import Path
from typing import List, Tuple

from tensorflow.keras.models import load_model


class ModelLoader:
    """
    Loads and manages the AI model
    """
    
    def __init__(self, model_path: str = None):
        self.model_path = model_path or Path(__file__).resolve().parent.parent / 'models' / 'model.h5'
        self.model = None
        self._load_model()
    
    def _load_model(self):
        """
        Load the trained model from file
        """
        if os.path.exists(self.model_path):
            try:
                self.model = load_model(self.model_path)
                print(f"AI Model loaded successfully from {self.model_path}")
            except Exception as e:
                print(f"Failed to load model: {e}. Using fallback mode.")
                self.model = None
        else:
            print(f"Model file not found at {self.model_path}. Using fallback mode.")
            self.model = None
    
    def get_model(self):
        """
        Return the loaded model
        """
        return self.model


class FeatureBuilder:
    """
    Builds features for the AI model from price data
    """
    
    def __init__(self):
        pass
    
    def build_features(self, closes: List[float], sequence_length: int = 20) -> np.ndarray:
        """
        Build features for the AI model from closing prices
        """
        if len(closes) < sequence_length:
            # Pad with zeros if not enough data
            padded_closes = [0.0] * (sequence_length - len(closes)) + closes
        else:
            padded_closes = closes[-sequence_length:]
        
        # Normalize the data
        closes_array = np.array(padded_closes, dtype=np.float32)
        mean = float(closes_array.mean())
        std = float(closes_array.std()) or 1.0
        normalized = (closes_array - mean) / std
        
        # Reshape for LSTM input (batch_size, timesteps, features)
        return normalized.reshape(1, sequence_length, 1)


class AIPredictor:
    """
    Makes predictions using the AI model
    """
    
    def __init__(self, model_loader: ModelLoader):
        self.model_loader = model_loader
    
    def predict(self, closes: List[float]) -> Tuple[str, float, float]:
        """
        Make a prediction using the AI model
        Returns: (signal, confidence, raw_prediction)
        """
        model = self.model_loader.get_model()
        
        if model is None:
            # Fallback: return neutral with random prediction
            raw_prediction = np.random.normal(0, 0.1)
            print("AI Model not loaded, using fallback mode")
        else:
            try:
                features = FeatureBuilder().build_features(closes)
                raw_prediction = float(model.predict(features, verbose=0).squeeze())
                print(f"AI Raw Prediction: {raw_prediction}")
            except Exception as e:
                print(f"Failed to run AI prediction: {e}")
                raw_prediction = np.random.normal(0, 0.1)
        
        signal = self.map_prediction_to_signal(raw_prediction)
        confidence = self.calculate_confidence(raw_prediction)
        
        print(f"AI Signal: {signal}, Confidence: {confidence:.2%}, Raw: {raw_prediction:.6f}")
        
        return signal, confidence, raw_prediction
    
    def calculate_confidence(self, prediction: float) -> float:
        """
        Calculate confidence from raw prediction.
        OPTIMIZED: More aggressive confidence scaling for better signals.
        """
        abs_pred = abs(prediction)
        
        # Yangi optimallashtirilgan confidence formula
        # LSTM output'lari kichik bo'lgani uchun agressivroq scale qilamiz
        
        if abs_pred < 0.005:
            # Juda kichik = past confidence
            confidence = abs_pred * 30  # 0.005 -> 0.15 (15%)
        elif abs_pred < 0.015:
            # Kichik = o'rtacha confidence
            confidence = 0.15 + (abs_pred - 0.005) * 25  # 0.015 -> 0.40 (40%)
        elif abs_pred < 0.03:
            # O'rtacha = yaxshi confidence
            confidence = 0.40 + (abs_pred - 0.015) * 20  # 0.03 -> 0.70 (70%)
        elif abs_pred < 0.05:
            # Yuqori = juda yaxshi confidence
            confidence = 0.70 + (abs_pred - 0.03) * 10  # 0.05 -> 0.90 (90%)
        else:
            # Juda yuqori = maksimal confidence
            confidence = min(1.0, 0.90 + (abs_pred - 0.05) * 2)
        
        return float(min(1.0, max(0.10, confidence)))  # Minimum 10% confidence
    
    def map_prediction_to_signal(self, prediction: float) -> str:
        """
        Map the raw prediction to a trading signal.
        OPTIMIZED: Lower thresholds for more signals while maintaining quality.
        """
        # Optimallashtirilgan thresholdlar - ko'proq signal uchun
        # Lekin sifatni saqlab qolish uchun confidence bilan kombinatsiya qilinadi
        if prediction > 0.015:  # Ijobiy prognoz - BUY signal (eski: 0.03)
            return 'BUY'
        elif prediction < -0.015:  # Salbiy prognoz - SELL signal (eski: -0.03)
            return 'SELL'
        else:
            return 'NEUTRAL'
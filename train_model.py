#!/usr/bin/env python3
"""
XAU/USD LSTM Model Training Script
===================================
Bu skript XAUUSD15.csv ma'lumotlaridan foydalanib LSTM modelni o'qitadi.

Foydalanish:
    source ~/tradingbot_venv/bin/activate
    python train_model.py

Ma'lumotlar: models/XAUUSD15.csv (2017 yildan, 188k+ qator)
"""

import os
import sys
import numpy as np
import pandas as pd
from datetime import datetime

# TensorFlow loglarini yashirish
os.environ['TF_ENABLE_ONEDNN_OPTS'] = '0'
os.environ['TF_CPP_MIN_LOG_LEVEL'] = '2'

import tensorflow as tf
from tensorflow.keras.models import Sequential
from tensorflow.keras.layers import LSTM, Dense, Dropout
from tensorflow.keras.callbacks import EarlyStopping, ModelCheckpoint
from sklearn.preprocessing import MinMaxScaler
from sklearn.model_selection import train_test_split

# Konfiguratsiya
CONFIG = {
    'data_path': 'models/XAUUSD15.csv',        # Yangi dataset
    'fallback_path': 'models/XAU_15m_data.csv', # Eski dataset (zaxira)
    'model_path': 'models/model.h5',
    'sequence_length': 20,   # LSTM uchun ketma-ketlik uzunligi
    'epochs': 20,            # O'qitish davrlari
    'batch_size': 64,        # Batch hajmi
    'test_size': 0.2,        # Test ma'lumotlari ulushi
    'validation_split': 0.1, # Validatsiya ulushi
}


def load_data(file_path: str) -> pd.DataFrame:
    """
    CSV fayldan ma'lumotlarni yuklash.
    Tab yoki vergul bilan ajratilgan formatlarni qo'llab quvvatlaydi.
    """
    print(f"📂 Ma'lumotlar yuklanmoqda: {file_path}")
    
    if not os.path.exists(file_path):
        raise FileNotFoundError(f"Fayl topilmadi: {file_path}")
    
    # Birinchi qatorni tekshirish
    with open(file_path, 'r', encoding='utf-8', errors='ignore') as f:
        first_line = f.readline().strip()
    
    # Delimiter aniqlash
    if '\t' in first_line:
        sep = '\t'
        print("   Format: Tab-separated (TSV)")
    elif ';' in first_line:
        sep = ';'
        print("   Format: Semicolon-separated")
    else:
        sep = ','
        print("   Format: Comma-separated (CSV)")
    
    # Ma'lumotlarni yuklash (header yo'q deb taxmin qilamiz)
    df = pd.read_csv(
        file_path, 
        sep=sep, 
        header=None, 
        names=['Date', 'Open', 'High', 'Low', 'Close', 'Volume'],
        encoding='utf-8',
        on_bad_lines='skip'
    )
    
    # Sana ustunini datetime formatiga o'tkazish
    df['Date'] = pd.to_datetime(df['Date'], errors='coerce')
    
    # NaN qatorlarni olib tashlash
    initial_len = len(df)
    df = df.dropna(subset=['Close'])
    df = df[df['Close'] > 0]  # Manfiy yoki 0 narxlarni olib tashlash
    
    print(f"   Yuklangan qatorlar: {initial_len}")
    print(f"   Tozalangandan keyin: {len(df)}")
    print(f"   Sana oralig'i: {df['Date'].min()} - {df['Date'].max()}")
    
    return df


def create_sequences(closes: np.ndarray, seq_length: int = 20) -> tuple:
    """
    LSTM uchun ketma-ketliklar yaratish.
    
    Args:
        closes: Close narxlari massivi
        seq_length: Ketma-ketlik uzunligi
    
    Returns:
        X: Input ketma-ketliklar (samples, seq_length, 1)
        y: Target qiymatlar (keyingi narx o'zgarishi)
    """
    print(f"📊 Ketma-ketliklar yaratilmoqda (seq_length={seq_length})...")
    
    # Narxlarni normalizatsiya qilish
    scaler = MinMaxScaler(feature_range=(0, 1))
    scaled = scaler.fit_transform(closes.reshape(-1, 1)).flatten()
    
    X, y = [], []
    
    for i in range(len(scaled) - seq_length - 1):
        # Input: seq_length ta element
        seq = scaled[i:i + seq_length]
        
        # Target: keyingi element bilan oxirgi element o'rtasidagi farq
        # Bu narx o'sishi (+) yoki tushishi (-) ni ko'rsatadi
        next_val = scaled[i + seq_length]
        last_val = scaled[i + seq_length - 1]
        change = next_val - last_val
        
        # O'zgarishni [-1, 1] oralig'iga keltirish
        # Kichik o'zgarishlar uchun kuchaytiramiz
        change = change * 10  # Amplifikatsiya
        change = np.clip(change, -1, 1)
        
        X.append(seq.reshape(-1, 1))
        y.append(change)
    
    X = np.array(X, dtype=np.float32)
    y = np.array(y, dtype=np.float32)
    
    print(f"   X shape: {X.shape}")
    print(f"   y shape: {y.shape}")
    print(f"   y range: [{y.min():.4f}, {y.max():.4f}]")
    
    return X, y, scaler


def create_model(seq_length: int = 20) -> Sequential:
    """
    LSTM modelini yaratish.
    """
    print("🧠 Model yaratilmoqda...")
    
    model = Sequential([
        # Birinchi LSTM qatlam
        LSTM(64, input_shape=(seq_length, 1), return_sequences=True),
        Dropout(0.2),
        
        # Ikkinchi LSTM qatlam
        LSTM(32, return_sequences=False),
        Dropout(0.2),
        
        # Dense qatlamlar
        Dense(16, activation='relu'),
        Dense(1, activation='tanh')  # [-1, 1] output uchun tanh
    ])
    
    model.compile(
        optimizer=tf.keras.optimizers.Adam(learning_rate=0.001),
        loss='mse',
        metrics=['mae']
    )
    
    model.summary()
    return model


def train_model():
    """
    Modelni o'qitish.
    """
    print("=" * 60)
    print("🚀 XAU/USD LSTM Model O'qitish")
    print("=" * 60)
    print(f"📅 Vaqt: {datetime.now().strftime('%Y-%m-%d %H:%M:%S')}")
    print()
    
    # Ma'lumotlarni yuklash
    data_path = CONFIG['data_path']
    if not os.path.exists(data_path):
        print(f"⚠️  {data_path} topilmadi, zaxira fayl ishlatiladi...")
        data_path = CONFIG['fallback_path']
    
    try:
        df = load_data(data_path)
    except Exception as e:
        print(f"❌ Ma'lumotlarni yuklashda xatolik: {e}")
        return False
    
    if len(df) < 1000:
        print("❌ Yetarli ma'lumot yo'q (minimum 1000 qator kerak)")
        return False
    
    # Close narxlarni olish
    closes = df['Close'].values.astype(np.float32)
    print(f"\n📈 Close narxlar: min={closes.min():.2f}, max={closes.max():.2f}")
    
    # Ketma-ketliklar yaratish
    X, y, scaler = create_sequences(closes, CONFIG['sequence_length'])
    
    # Train/Test bo'lish
    X_train, X_test, y_train, y_test = train_test_split(
        X, y, 
        test_size=CONFIG['test_size'], 
        random_state=42,
        shuffle=True
    )
    
    print(f"\n📚 Ma'lumotlar bo'linishi:")
    print(f"   Train: {len(X_train)} samples")
    print(f"   Test:  {len(X_test)} samples")
    
    # Model yaratish
    model = create_model(CONFIG['sequence_length'])
    
    # Callbacks
    callbacks = [
        EarlyStopping(
            monitor='val_loss',
            patience=5,
            restore_best_weights=True,
            verbose=1
        ),
        ModelCheckpoint(
            CONFIG['model_path'],
            monitor='val_loss',
            save_best_only=True,
            verbose=1
        )
    ]
    
    # O'qitish
    print(f"\n🏋️ O'qitish boshlanmoqda...")
    print(f"   Epochs: {CONFIG['epochs']}")
    print(f"   Batch size: {CONFIG['batch_size']}")
    print()
    
    history = model.fit(
        X_train, y_train,
        epochs=CONFIG['epochs'],
        batch_size=CONFIG['batch_size'],
        validation_split=CONFIG['validation_split'],
        callbacks=callbacks,
        verbose=1
    )
    
    # Baholash
    print(f"\n📊 Test natijalarini baholash...")
    test_loss, test_mae = model.evaluate(X_test, y_test, verbose=0)
    print(f"   Test Loss (MSE): {test_loss:.6f}")
    print(f"   Test MAE: {test_mae:.6f}")
    
    # Prediction namuna
    print(f"\n🔮 Prediction namunalari:")
    sample_preds = model.predict(X_test[:5], verbose=0)
    for i, (pred, actual) in enumerate(zip(sample_preds[:5], y_test[:5])):
        direction = "📈 UP" if pred[0] > 0 else "📉 DOWN"
        print(f"   Sample {i+1}: Predicted={pred[0]:.4f}, Actual={actual:.4f} {direction}")
    
    # Model saqlash
    model.save(CONFIG['model_path'])
    print(f"\n✅ Model saqlandi: {CONFIG['model_path']}")
    
    print("\n" + "=" * 60)
    print("🎉 O'qitish muvaffaqiyatli yakunlandi!")
    print("=" * 60)
    
    return True


if __name__ == "__main__":
    success = train_model()
    sys.exit(0 if success else 1)

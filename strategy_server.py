from flask import Flask, request, jsonify
import pandas as pd
import numpy as np
from typing import List, Dict, Any
from datetime import datetime, timezone
import sys
import os

# Add project root to path to import modules
sys.path.append(os.path.join(os.path.dirname(__file__)))

# Import the SMC Engine (renamed to smc_logic to avoid conflict)
from smc_logic import SMCEngine
from ai_engine.predict import PredictionEngine


app = Flask(__name__)


# ============== SESSION FILTER ==============
def is_trading_session_active() -> Dict[str, Any]:
    """
    Check if current time is within active trading sessions.
    London: 08:00-17:00 UTC
    New York: 13:00-22:00 UTC
    """
    now = datetime.now(timezone.utc)
    hour = now.hour
    
    london_active = 8 <= hour < 17
    ny_active = 13 <= hour < 22
    overlap = 13 <= hour < 17  # London-NY overlap (eng yaxshi vaqt)
    
    session_info = {
        'london_active': london_active,
        'ny_active': ny_active,
        'overlap': overlap,
        'current_hour_utc': hour,
        'is_active': london_active or ny_active,
        'session_name': 'Overlap' if overlap else ('London' if london_active else ('NY' if ny_active else 'Closed'))
    }
    
    return session_info


# ============== HTF TREND DETECTION ==============
def detect_htf_trend(closes: List[float], period: int = 50) -> str:
    """
    Detect Higher Time Frame trend using multiple MA crossovers.
    """
    if len(closes) < 100:
        return 'NEUTRAL'
    
    # EMA 20 va 50
    ema_20 = calculate_ema(closes, 20)
    ema_50 = calculate_ema(closes, 50)
    
    current_price = closes[-1]
    
    # Strong bullish: price > EMA20 > EMA50
    if current_price > ema_20 > ema_50:
        return 'BULLISH'
    # Strong bearish: price < EMA20 < EMA50
    elif current_price < ema_20 < ema_50:
        return 'BEARISH'
    # Mixed signals
    else:
        return 'NEUTRAL'


def calculate_ema(values: List[float], period: int) -> float:
    """Calculate EMA for the given values."""
    if len(values) < period:
        return values[-1]
    
    k = 2 / (period + 1)
    ema = sum(values[:period]) / period
    
    for price in values[period:]:
        ema = price * k + ema * (1 - k)
    
    return ema


class StrategyProcessor:
    """
    Processes market data and generates trading signals based on SMC and AI
    OPTIMIZED: Session filter, HTF confirmation, better signal combination
    """

    def __init__(self):
        # Initialize the SMC engine
        self.smc_engine = SMCEngine()
        # Initialize the AI engine
        self.ai_engine = PredictionEngine()
        self.signal_count = {'BUY': 0, 'SELL': 0, 'NEUTRAL': 0, 'FILTERED': 0}
        print("Strategy Processor Initialized with SMC, AI, Session Filter, HTF Confirmation")

    def process_data(self, data: Dict[str, List[float]]) -> Dict[str, Any]:
        """
        Process OHLCV data and return trading signal with entry, SL, and TP levels
        OPTIMIZED: Multi-confirmation system
        """
        try:
            # Create DataFrame from received data
            df = pd.DataFrame({
                'open': data.get('open', []),
                'high': data.get('high', []),
                'low': data.get('low', []),
                'close': data.get('close', []),
                'volume': data.get('volume', [])
            })

            if df.empty or len(df) < 50:  # Need minimum data for analysis
                return {
                    'signal': 'NEUTRAL',
                    'entry': None,
                    'sl': None,
                    'tp': None,
                    'reason': 'INSUFFICIENT_DATA',
                    'confidence': 0.0,
                    'aiSignal': 'NEUTRAL',
                    'aiConfidence': 0.0
                }

            # 0. Session Filter - Check if trading session is active
            session_info = is_trading_session_active()
            
            # 1. Run SMC Analysis
            smc_result = self.smc_engine.analyze_market_structure(df)
            
            # 2. Run AI Prediction
            closes = data.get('close', [])
            ai_signal = 'NEUTRAL'
            ai_confidence = 0.0
            
            try:
                ai_result = self.ai_engine.get_prediction(closes)
                ai_signal = ai_result.get('signal', 'NEUTRAL')
                ai_confidence = ai_result.get('confidence', 0.0)
            except Exception as e:
                print(f"Error getting AI prediction: {str(e)}")

            # 3. HTF Trend Detection
            htf_trend = detect_htf_trend(closes)

            # 4. Combine Signals with Multi-Confirmation
            final_signal = 'NEUTRAL'
            confidence = 0.0
            reason = smc_result.get('explanation', '')
            
            smc_bias = smc_result.get('bias', 'NEUTRAL')
            
            # ============== SIGNAL COMBINATION LOGIC ==============
            # Session filter - faqat faol sessiyalarda signal berish
            if not session_info['is_active']:
                self.signal_count['FILTERED'] += 1
                return {
                    'signal': 'NEUTRAL',
                    'entry': None,
                    'sl': None,
                    'tp': None,
                    'reason': f"Session yopiq ({session_info['session_name']}). Keyingi sessiyani kuting.",
                    'confidence': 0.0,
                    'aiSignal': ai_signal,
                    'aiConfidence': ai_confidence,
                    'htf_trend': htf_trend,
                    'session': session_info,
                    'smc_details': smc_result
                }
            
            # Multi-confirmation signal logic
            if smc_bias == 'BUY':
                if ai_signal == 'BUY' and htf_trend == 'BULLISH':
                    # Triple confirmation - eng kuchli
                    final_signal = 'BUY'
                    confidence = 0.95
                    reason += " | AI + HTF CONFIRM ✅✅✅"
                elif ai_signal == 'BUY':
                    # Double confirmation - SMC + AI
                    final_signal = 'BUY'
                    confidence = 0.85
                    reason += " | AI CONFIRMS ✅✅"
                elif htf_trend == 'BULLISH':
                    # Double confirmation - SMC + HTF
                    final_signal = 'BUY'
                    confidence = 0.75
                    reason += " | HTF CONFIRMS ✅"
                elif ai_signal == 'NEUTRAL':
                    # Single confirmation - faqat SMC
                    final_signal = 'BUY'
                    confidence = 0.60
                    reason += " | SMC only"
                else:
                    # AI divergence - ehtiyot bo'lish kerak
                    final_signal = 'NEUTRAL'
                    confidence = 0.30
                    reason += " | AI Divergence ⚠️"
                    
            elif smc_bias == 'SELL':
                if ai_signal == 'SELL' and htf_trend == 'BEARISH':
                    # Triple confirmation - eng kuchli
                    final_signal = 'SELL'
                    confidence = 0.95
                    reason += " | AI + HTF CONFIRM ✅✅✅"
                elif ai_signal == 'SELL':
                    # Double confirmation - SMC + AI
                    final_signal = 'SELL'
                    confidence = 0.85
                    reason += " | AI CONFIRMS ✅✅"
                elif htf_trend == 'BEARISH':
                    # Double confirmation - SMC + HTF
                    final_signal = 'SELL'
                    confidence = 0.75
                    reason += " | HTF CONFIRMS ✅"
                elif ai_signal == 'NEUTRAL':
                    # Single confirmation - faqat SMC
                    final_signal = 'SELL'
                    confidence = 0.60
                    reason += " | SMC only"
                else:
                    # AI divergence - ehtiyot bo'lish kerak
                    final_signal = 'NEUTRAL'
                    confidence = 0.30
                    reason += " | AI Divergence ⚠️"
            
            # If SMC is Neutral, check AI + HTF
            if smc_bias == 'NEUTRAL':
                if ai_signal == 'BUY' and htf_trend == 'BULLISH' and ai_confidence > 0.6:
                    final_signal = 'BUY'
                    confidence = 0.55
                    reason = "AI + HTF alignment (SMC neutral)"
                elif ai_signal == 'SELL' and htf_trend == 'BEARISH' and ai_confidence > 0.6:
                    final_signal = 'SELL'
                    confidence = 0.55
                    reason = "AI + HTF alignment (SMC neutral)"
            
            # ============== PD ZONE FILTER ==============
            pd_zone = smc_result.get('pd_zone', {})
            pd_level = pd_zone.get('level', 0.5)
            
            # Triple confirmation check (AI + HTF + SMC hammasi bir xil yo'nalishda)
            triple_buy = (smc_bias == 'BUY' and ai_signal == 'BUY' and htf_trend == 'BULLISH')
            triple_sell = (smc_bias == 'SELL' and ai_signal == 'SELL' and htf_trend == 'BEARISH')
            
            # BUY faqat Discount zonada, LEKIN triple confirmation bo'lsa Premium zonada ham ruxsat
            if final_signal == 'BUY' and pd_level > 0.7:
                if triple_buy and ai_confidence > 0.7:
                    # Triple confirmation - ruxsat, lekin ogohlantirish
                    reason += f" | ⚠️ PREMIUM ZONE ({pd_level*100:.0f}%) - EHTIYOT!"
                    confidence = min(confidence, 0.75)  # Confidence pasaytirish
                else:
                    # Single/double confirmation - rad etish
                    final_signal = 'NEUTRAL'
                    reason = f"BUY rad etildi: Premium zone ({pd_level*100:.0f}%) - yuqorida sotib olish xavfli"
                    confidence = 0.0
            
            # SELL faqat Premium zonada, LEKIN triple confirmation bo'lsa Discount zonada ham ruxsat
            elif final_signal == 'SELL' and pd_level < 0.3:
                if triple_sell and ai_confidence > 0.7:
                    # Triple confirmation - ruxsat, lekin ogohlantirish
                    reason += f" | ⚠️ DISCOUNT ZONE ({pd_level*100:.0f}%) - EHTIYOT!"
                    confidence = min(confidence, 0.75)
                else:
                    # Single/double confirmation - rad etish
                    final_signal = 'NEUTRAL'
                    reason = f"SELL rad etildi: Discount zone ({pd_level*100:.0f}%) - pastda sotish xavfli"
                    confidence = 0.0
            
            # ============== R:R CALCULATION & FILTER ==============
            entry = smc_result.get('entry')
            sl = smc_result.get('sl')
            tp = smc_result.get('tp')
            current_price = closes[-1] if closes else None
            
            # Entry default
            if entry is None:
                entry = current_price
            
            # SL/TP qayta hisoblash - minimum 1:2 R:R
            MIN_RR_RATIO = 2.0  # Minimal 1:2
            
            if final_signal != 'NEUTRAL' and entry is not None:
                # ATR asosida SL hisoblash
                highs = data.get('high', [])
                lows = data.get('low', [])
                if len(highs) > 14 and len(lows) > 14:
                    # Simple ATR
                    tr_values = []
                    for i in range(1, min(15, len(highs))):
                        tr = max(highs[-i] - lows[-i], abs(highs[-i] - closes[-i-1]), abs(lows[-i] - closes[-i-1]))
                        tr_values.append(tr)
                    atr = sum(tr_values) / len(tr_values) if tr_values else 10
                else:
                    atr = 10  # Default ATR
                
                # SL = 1.5 ATR
                sl_distance = atr * 1.5
                
                if final_signal == 'BUY':
                    if sl is None or abs(entry - sl) < sl_distance * 0.5:
                        sl = entry - sl_distance
                    # TP = SL distance * R:R ratio
                    actual_sl_distance = abs(entry - sl)
                    tp = entry + (actual_sl_distance * MIN_RR_RATIO)
                else:  # SELL
                    if sl is None or abs(sl - entry) < sl_distance * 0.5:
                        sl = entry + sl_distance
                    actual_sl_distance = abs(sl - entry)
                    tp = entry - (actual_sl_distance * MIN_RR_RATIO)
                
                # Final R:R check
                if sl and tp and entry:
                    risk = abs(entry - sl)
                    reward = abs(tp - entry)
                    rr_ratio = reward / risk if risk > 0 else 0
                    
                    if rr_ratio < 1.5:
                        # R:R juda past - signalni rad et
                        final_signal = 'NEUTRAL'
                        reason = f"R:R juda past ({rr_ratio:.1f}). Minimum 1:2 kerak."
                        confidence = 0.0
            
            # Signal counter
            self.signal_count[final_signal] += 1

            return {
                'signal': final_signal,
                'entry': entry,
                'sl': sl,
                'tp': tp,
                'reason': reason,
                'confidence': confidence,
                'aiSignal': ai_signal,
                'aiConfidence': ai_confidence,
                'htf_trend': htf_trend,
                'session': session_info,
                'smc_details': smc_result,
                'signal_stats': self.signal_count
            }

        except Exception as e:
            print(f"Error in process_data: {str(e)}")
            import traceback
            traceback.print_exc()
            return {
                'signal': 'NEUTRAL',
                'entry': None,
                'sl': None,
                'tp': None,
                'reason': f'ERROR: {str(e)}',
                'confidence': 0.0
            }


# Initialize strategy processor
processor = StrategyProcessor()


@app.route('/analyze', methods=['POST'])
def analyze():
    """
    Main endpoint to analyze market data and return trading signals
    """
    try:
        print("DEBUG: Received request to /analyze endpoint")
        data = request.get_json()
        
        if not data:
            return jsonify({'error': 'No data provided'}), 400
        
        symbol = data.get('symbol', 'XAUUSDT')
        
        # Handle two different data formats
        if 'candles' in data and isinstance(data['candles'], list):
            candles = data['candles']
            if not candles:
                return jsonify({'error': 'No candle data provided'}), 400
            open_prices = [c['open'] for c in candles]
            high_prices = [c['high'] for c in candles]
            low_prices = [c['low'] for c in candles]
            close_prices = [c['close'] for c in candles]
            volumes = [c.get('volume', 0) for c in candles]
            
        elif all(key in data for key in ['open', 'high', 'low', 'close']):
            open_prices = data['open']
            high_prices = data['high']
            low_prices = data['low']
            close_prices = data['close']
            volumes = data.get('volume', [0] * len(close_prices))
            
        else:
            return jsonify({'error': 'Invalid data format'}), 400
        
        processed_data = {
            'open': open_prices,
            'high': high_prices,
            'low': low_prices,
            'close': close_prices,
            'volume': volumes
        }
        
        # Process the data
        result = processor.process_data(processed_data)
        print(f"DEBUG: Result - Signal: {result['signal']}, Confidence: {result['confidence']}")
        
        # Return the result
        response = {
            'symbol': symbol,
            'signal': result['signal'],
            'entry': result['entry'],
            'sl': result['sl'],
            'tp': result['tp'],
            'reason': result['reason'],
            'confidence': result['confidence'],
            'aiSignal': result['aiSignal'],
            'aiConfidence': result['aiConfidence'],
            'smc_details': result.get('smc_details', {}),
            'timestamp': pd.Timestamp.now().isoformat()
        }
        
        return jsonify(response)

    except Exception as e:
        print(f"ERROR in /analyze endpoint: {str(e)}")
        import traceback
        traceback.print_exc()

        return jsonify({
            'error': f'Analysis failed: {str(e)}',
            'signal': 'NEUTRAL',
            'confidence': 0.0
        }), 500


@app.route('/health', methods=['GET'])
def health():
    return jsonify({
        'status': 'healthy',
        'service': 'strategy_server',
        'timestamp': pd.Timestamp.now().isoformat()
    })


if __name__ == '__main__':
    app.run(host='0.0.0.0', port=5000, debug=False)
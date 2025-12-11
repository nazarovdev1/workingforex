#!/usr/bin/env python3
"""
Backtest with Realistic Spread for Exness XAU/USD
==================================================
Bu skript real spread va commission bilan backtesting qiladi.

Exness Standard Account uchun:
- Spread: ~25 pips (XAU/USD)
- Commission: 0 (built into spread)
- Lot: 0.01
- Pip value: $0.01 per pip

Foydalanish:
    python backtest_with_spread.py
"""

import os
import sys
import json
import pandas as pd
import numpy as np
from datetime import datetime
from typing import Dict, List, Tuple

# Add project root
sys.path.append(os.path.dirname(__file__))

from smc_logic import SMCEngine
from ai_engine.predict import PredictionEngine


# ============== CONFIGURATION ==============
CONFIG = {
    'data_path': 'models/XAUUSD15.csv',
    'initial_balance': 1000.0,  # $1000 boshlang'ich
    'lot_size': 0.01,
    'spread_pips': 25,  # Exness Standard spread
    'pip_value': 0.01,  # 0.01 lot uchun pip qiymati
    'max_risk_percent': 1.0,  # Har bir savdo uchun max 1%
    'risk_reward': 2.0,  # 1:2 R:R
    'max_trades_per_day': 10,
    'output_file': 'backtest_results/realistic_backtest.json'
}


class RealisticBacktester:
    """Realistic backtesting with spread and slippage"""
    
    def __init__(self, config: Dict):
        self.config = config
        self.smc_engine = SMCEngine()
        
        # Initialize AI engine with error handling
        try:
            self.ai_engine = PredictionEngine()
            self.ai_available = True
        except Exception as e:
            print(f"⚠️ AI Engine not available: {e}")
            self.ai_available = False
        
        self.balance = config['initial_balance']
        self.trades = []
        self.equity_curve = [self.balance]
        
    def load_data(self, file_path: str) -> pd.DataFrame:
        """Load and prepare data"""
        print(f"📂 Loading data from {file_path}...")
        
        if not os.path.exists(file_path):
            raise FileNotFoundError(f"File not found: {file_path}")
        
        # Detect separator
        with open(file_path, 'r', encoding='utf-8', errors='ignore') as f:
            first_line = f.readline().strip()
        
        sep = '\t' if '\t' in first_line else (',' if ',' in first_line else ';')
        
        df = pd.read_csv(
            file_path,
            sep=sep,
            header=None,
            names=['Date', 'Open', 'High', 'Low', 'Close', 'Volume'],
            encoding='utf-8',
            on_bad_lines='skip'
        )
        
        df['Date'] = pd.to_datetime(df['Date'], errors='coerce')
        df = df.dropna(subset=['Close'])
        df = df[df['Close'] > 0]
        
        print(f"   Loaded {len(df)} candles")
        print(f"   Date range: {df['Date'].min()} to {df['Date'].max()}")
        
        return df
    
    def calculate_position_size(self, sl_pips: float) -> float:
        """Calculate position size based on risk"""
        risk_amount = self.balance * (self.config['max_risk_percent'] / 100)
        
        # Position size = Risk Amount / (SL Pips * Pip Value)
        if sl_pips > 0:
            position_size = risk_amount / (sl_pips * self.config['pip_value'])
            # Max 0.01 lot
            return min(position_size, self.config['lot_size'])
        return self.config['lot_size']
    
    def calculate_pnl(self, entry: float, exit_price: float, direction: str, lot_size: float) -> float:
        """Calculate PnL with spread"""
        spread_cost = self.config['spread_pips'] * self.config['pip_value'] * lot_size
        
        if direction == 'BUY':
            pips = (exit_price - entry)
        else:
            pips = (entry - exit_price)
        
        gross_pnl = pips * self.config['pip_value'] * lot_size * 100  # Convert to dollars
        net_pnl = gross_pnl - spread_cost
        
        return net_pnl
    
    def run_backtest(self, df: pd.DataFrame, window_size: int = 100) -> Dict:
        """Run backtest on historical data"""
        print(f"\n🚀 Starting backtest...")
        print(f"   Initial balance: ${self.balance:.2f}")
        print(f"   Spread: {self.config['spread_pips']} pips")
        print(f"   Lot size: {self.config['lot_size']}")
        
        wins = 0
        losses = 0
        total_pnl = 0.0
        max_drawdown = 0.0
        peak_balance = self.balance
        
        # Walk forward through data
        for i in range(window_size, len(df) - 10, 5):  # Step by 5 candles
            window = df.iloc[i - window_size:i].copy()
            
            # Get signal
            signal_data = {
                'open': window['Open'].tolist(),
                'high': window['High'].tolist(),
                'low': window['Low'].tolist(),
                'close': window['Close'].tolist(),
                'volume': window['Volume'].tolist() if 'Volume' in window else [0] * len(window)
            }
            
            try:
                smc_result = self.smc_engine.analyze_market_structure(
                    pd.DataFrame(signal_data)
                )
            except Exception as e:
                continue
            
            signal = smc_result.get('bias', 'NEUTRAL')
            entry = smc_result.get('entry')
            sl = smc_result.get('sl')
            tp = smc_result.get('tp')
            
            if signal == 'NEUTRAL' or entry is None:
                continue
            
            # Simulate trade
            current_price = df.iloc[i]['Close']
            
            # Calculate SL distance
            if sl:
                sl_pips = abs(current_price - sl)
            else:
                sl_pips = current_price * 0.01  # Default 1%
            
            if tp is None:
                tp = current_price + (sl_pips * self.config['risk_reward']) if signal == 'BUY' else current_price - (sl_pips * self.config['risk_reward'])
            
            # Check next 10 candles for exit
            for j in range(i, min(i + 10, len(df))):
                future_candle = df.iloc[j]
                
                if signal == 'BUY':
                    # Check if SL hit
                    if future_candle['Low'] <= sl:
                        pnl = self.calculate_pnl(current_price, sl, 'BUY', self.config['lot_size'])
                        losses += 1
                        break
                    # Check if TP hit
                    elif future_candle['High'] >= tp:
                        pnl = self.calculate_pnl(current_price, tp, 'BUY', self.config['lot_size'])
                        wins += 1
                        break
                else:  # SELL
                    # Check if SL hit
                    if future_candle['High'] >= sl:
                        pnl = self.calculate_pnl(current_price, sl, 'SELL', self.config['lot_size'])
                        losses += 1
                        break
                    # Check if TP hit
                    elif future_candle['Low'] <= tp:
                        pnl = self.calculate_pnl(current_price, tp, 'SELL', self.config['lot_size'])
                        wins += 1
                        break
            else:
                # Exit at last candle if no SL/TP hit
                exit_price = df.iloc[min(i + 9, len(df) - 1)]['Close']
                pnl = self.calculate_pnl(current_price, exit_price, signal, self.config['lot_size'])
                if pnl > 0:
                    wins += 1
                else:
                    losses += 1
            
            # Update balance
            self.balance += pnl
            total_pnl += pnl
            self.equity_curve.append(self.balance)
            
            # Track drawdown
            if self.balance > peak_balance:
                peak_balance = self.balance
            current_drawdown = (peak_balance - self.balance) / peak_balance * 100
            max_drawdown = max(max_drawdown, current_drawdown)
            
            # Record trade
            self.trades.append({
                'signal': signal,
                'entry': current_price,
                'sl': sl,
                'tp': tp,
                'pnl': pnl,
                'balance': self.balance
            })
            
            # Stop if balance too low
            if self.balance < self.config['initial_balance'] * 0.5:
                print("⚠️ Balance dropped below 50%, stopping backtest")
                break
        
        # Calculate results
        total_trades = wins + losses
        win_rate = wins / total_trades * 100 if total_trades > 0 else 0
        profit_factor = abs(sum(t['pnl'] for t in self.trades if t['pnl'] > 0) / 
                          sum(t['pnl'] for t in self.trades if t['pnl'] < 0)) if any(t['pnl'] < 0 for t in self.trades) else float('inf')
        
        results = {
            'initial_balance': self.config['initial_balance'],
            'final_balance': round(self.balance, 2),
            'total_pnl': round(total_pnl, 2),
            'total_return_percent': round((self.balance - self.config['initial_balance']) / self.config['initial_balance'] * 100, 2),
            'total_trades': total_trades,
            'wins': wins,
            'losses': losses,
            'win_rate': round(win_rate, 2),
            'profit_factor': round(profit_factor, 2) if profit_factor != float('inf') else 'Infinity',
            'max_drawdown_percent': round(max_drawdown, 2),
            'spread_pips': self.config['spread_pips'],
            'lot_size': self.config['lot_size'],
            'timestamp': datetime.now().isoformat()
        }
        
        return results
    
    def save_results(self, results: Dict, file_path: str):
        """Save results to JSON"""
        os.makedirs(os.path.dirname(file_path), exist_ok=True)
        
        with open(file_path, 'w') as f:
            json.dump(results, f, indent=2)
        
        print(f"\n💾 Results saved to {file_path}")


def main():
    print("=" * 60)
    print("📊 Realistic Backtest with Exness Spread")
    print("=" * 60)
    
    backtester = RealisticBacktester(CONFIG)
    
    try:
        df = backtester.load_data(CONFIG['data_path'])
        results = backtester.run_backtest(df)
        
        print("\n" + "=" * 60)
        print("📈 BACKTEST RESULTS")
        print("=" * 60)
        print(f"   Initial Balance: ${results['initial_balance']:.2f}")
        print(f"   Final Balance:   ${results['final_balance']:.2f}")
        print(f"   Total PnL:       ${results['total_pnl']:.2f}")
        print(f"   Return:          {results['total_return_percent']:.2f}%")
        print(f"   Total Trades:    {results['total_trades']}")
        print(f"   Win Rate:        {results['win_rate']:.2f}%")
        print(f"   Profit Factor:   {results['profit_factor']}")
        print(f"   Max Drawdown:    {results['max_drawdown_percent']:.2f}%")
        print("=" * 60)
        
        backtester.save_results(results, CONFIG['output_file'])
        
        return results
        
    except Exception as e:
        print(f"❌ Error: {e}")
        import traceback
        traceback.print_exc()
        return None


if __name__ == "__main__":
    main()

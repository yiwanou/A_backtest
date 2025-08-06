import pandas as pd
import numpy as np
import json

class BacktestEngine:
    def __init__(self, initial_capital=100000):
        self.initial_capital = initial_capital
        
    def run_backtest(self, data, strategy):
        signals = strategy.generate_signals(data)
        
        positions = pd.DataFrame(index=signals.index).fillna(0.0)
        positions['stock'] = 100 * signals['signal']
        
        portfolio = positions.multiply(signals['price'], axis=0)
        pos_diff = positions.diff()
        
        portfolio['holdings'] = (positions.multiply(signals['price'], axis=0)).sum(axis=1)
        portfolio['cash'] = self.initial_capital - (pos_diff.multiply(signals['price'], axis=0)).sum(axis=1).cumsum()
        portfolio['total'] = portfolio['cash'] + portfolio['holdings']
        portfolio['returns'] = portfolio['total'].pct_change()
        
        stats = self.calculate_statistics(portfolio, signals)
        
        # 安全转换为字典，处理NaN值
        portfolio_clean = self._clean_dataframe(portfolio)
        signals_clean = self._clean_dataframe(signals)
        
        return {
            'portfolio': portfolio_clean,
            'signals': signals_clean,
            'stats': stats,
            'dates': [d.strftime('%Y-%m-%d') for d in portfolio.index]
        }
    
    def _clean_dataframe(self, df):
        """清理DataFrame，将NaN和inf值替换为None或0"""
        records = []
        for _, row in df.iterrows():
            record = {}
            for col, value in row.items():
                if pd.isna(value) or np.isinf(value):
                    record[col] = 0.0
                else:
                    record[col] = float(value)
            records.append(record)
        return records
    
    def calculate_statistics(self, portfolio, signals):
        returns = portfolio['returns'].dropna()
        
        # 安全计算，避免NaN值
        if len(portfolio) == 0 or portfolio['total'].iloc[-1] <= 0:
            return self._get_zero_stats()
        
        total_return = (portfolio['total'].iloc[-1] / self.initial_capital - 1) * 100
        
        # 避免除零和无效值
        if len(portfolio) <= 1:
            annual_return = 0
            volatility = 0
        else:
            annual_return = ((portfolio['total'].iloc[-1] / self.initial_capital) ** (252 / len(portfolio)) - 1) * 100
            volatility = returns.std() * np.sqrt(252) * 100 if len(returns) > 1 else 0
        
        # 确保所有值都是有效数字
        if np.isnan(volatility) or np.isinf(volatility):
            volatility = 0
        if np.isnan(annual_return) or np.isinf(annual_return):
            annual_return = 0
            
        sharpe_ratio = annual_return / volatility if volatility > 0 else 0
        
        max_drawdown = ((portfolio['total'] / portfolio['total'].cummax() - 1) * 100).min()
        if np.isnan(max_drawdown) or np.isinf(max_drawdown):
            max_drawdown = 0
        
        buy_signals = (signals['positions'] == 1).sum()
        sell_signals = (signals['positions'] == -1).sum()
        
        return {
            'total_return': self._safe_round(total_return),
            'annual_return': self._safe_round(annual_return),
            'volatility': self._safe_round(volatility),
            'sharpe_ratio': self._safe_round(sharpe_ratio),
            'max_drawdown': self._safe_round(max_drawdown),
            'buy_signals': int(buy_signals),
            'sell_signals': int(sell_signals),
            'final_value': self._safe_round(portfolio['total'].iloc[-1])
        }
    
    def _safe_round(self, value):
        """安全的四舍五入，避免NaN和无穷大"""
        if np.isnan(value) or np.isinf(value):
            return 0.0
        return round(float(value), 2)
    
    def _get_zero_stats(self):
        """返回零值统计"""
        return {
            'total_return': 0.0,
            'annual_return': 0.0,
            'volatility': 0.0,
            'sharpe_ratio': 0.0,
            'max_drawdown': 0.0,
            'buy_signals': 0,
            'sell_signals': 0,
            'final_value': float(self.initial_capital)
        }
import pandas as pd
import numpy as np
from .base_strategy import BaseStrategy

class DoubleMovingAverageStrategy(BaseStrategy):
    """
    双均线策略：当短期均线上穿长期均线时买入，下穿时卖出
    """
    
    def __init__(self, short_window=5, long_window=20, **kwargs):
        super().__init__(**kwargs)
        self.short_window = short_window
        self.long_window = long_window
    
    def validate_parameters(self):
        """验证参数"""
        return (self.short_window > 0 and 
                self.long_window > 0 and 
                self.short_window < self.long_window)
    
    def generate_signals(self, data):
        """生成双均线交易信号"""
        if not self.validate_parameters():
            raise ValueError("策略参数无效")
        
        signals = pd.DataFrame(index=data.index)
        signals['price'] = data['close']
        
        # 计算移动平均线
        signals['short_mavg'] = data['close'].rolling(
            window=self.short_window, min_periods=1
        ).mean()
        signals['long_mavg'] = data['close'].rolling(
            window=self.long_window, min_periods=1
        ).mean()
        
        # 生成信号
        signals['signal'] = 0.0
        # 使用iloc进行位置索引
        mask = signals.index >= signals.index[min(self.short_window, len(signals)-1)]
        signals.loc[mask, 'signal'] = np.where(
            signals.loc[mask, 'short_mavg'] > signals.loc[mask, 'long_mavg'], 1.0, 0.0
        )
        
        # 计算仓位变化
        signals['positions'] = signals['signal'].diff()
        
        return signals
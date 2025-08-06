import pandas as pd
import numpy as np
from .base_strategy import BaseStrategy

class RSIStrategy(BaseStrategy):
    """
    RSI策略：基于相对强弱指标的超买超卖策略
    RSI < 超卖线时买入，RSI > 超买线时卖出
    """
    
    def __init__(self, rsi_period=14, oversold=30, overbought=70, **kwargs):
        super().__init__(**kwargs)
        self.rsi_period = rsi_period
        self.oversold = oversold
        self.overbought = overbought
    
    def validate_parameters(self):
        """验证参数"""
        return (self.rsi_period > 0 and 
                0 < self.oversold < self.overbought < 100)
    
    def calculate_rsi(self, prices):
        """计算RSI指标"""
        delta = prices.diff()
        gain = (delta.where(delta > 0, 0)).rolling(window=self.rsi_period).mean()
        loss = (-delta.where(delta < 0, 0)).rolling(window=self.rsi_period).mean()
        
        rs = gain / loss
        rsi = 100 - (100 / (1 + rs))
        return rsi
    
    def generate_signals(self, data):
        """生成RSI交易信号"""
        if not self.validate_parameters():
            raise ValueError("策略参数无效")
        
        signals = pd.DataFrame(index=data.index)
        signals['price'] = data['close']
        
        # 计算RSI
        signals['rsi'] = self.calculate_rsi(data['close'])
        
        # 生成信号
        signals['signal'] = 0.0
        
        # 买入信号：RSI < 超卖线
        buy_condition = signals['rsi'] < self.oversold
        # 卖出信号：RSI > 超买线
        sell_condition = signals['rsi'] > self.overbought
        
        # 创建状态机：0=空仓，1=持仓
        position = 0
        signal_values = []
        
        for i, (buy, sell) in enumerate(zip(buy_condition, sell_condition)):
            if buy and position == 0:  # 买入条件且当前空仓
                position = 1
                signal_values.append(1.0)
            elif sell and position == 1:  # 卖出条件且当前持仓
                position = 0
                signal_values.append(0.0)
            else:
                signal_values.append(position)
        
        signals['signal'] = signal_values
        signals['positions'] = signals['signal'].diff()
        
        # 添加RSI的超买超卖线用于可视化
        signals['oversold_line'] = self.oversold
        signals['overbought_line'] = self.overbought
        
        return signals
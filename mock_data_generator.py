import pandas as pd
import numpy as np
from datetime import datetime, timedelta
import random

class MockStockDataGenerator:
    """智能模拟股票数据生成器，生成符合A股特征的历史数据"""
    
    def __init__(self):
        # 数据缓存
        self.data_cache = {}
        
        # A股特征参数
        self.base_prices = {
            '000001': 12.50,  # 平安银行
            '000002': 18.30,  # 万科A
            '000004': 8.90,   # ST国华
            '000006': 3.20,   # 深振业A
            '000007': 4.80,   # 全新好
            '600000': 8.60,   # 浦发银行
            '600036': 35.20,  # 招商银行
            '600519': 1680.0, # 贵州茅台
            '600887': 15.60,  # 伊利股份
            '000858': 45.20,  # 五粮液
        }
        
        # 为每只股票设置不同的波动率和趋势
        self.volatilities = {
            '000001': 0.02,   # 银行股较稳定
            '000002': 0.025,  # 地产股中等波动
            '000004': 0.04,   # ST股票高波动
            '000006': 0.03,   # 中等波动
            '000007': 0.035,  
            '600000': 0.02,   # 银行股较稳定
            '600036': 0.02,   # 银行股较稳定
            '600519': 0.015,  # 白酒龙头相对稳定
            '600887': 0.025,  # 消费股
            '000858': 0.02,   # 白酒股
        }
        
        # 随机种子，确保每次生成相同股票的数据一致
        self.seeds = {symbol: hash(symbol) % 10000 for symbol in self.base_prices.keys()}
    
    def generate_stock_data(self, symbol, start_date, end_date):
        """生成指定股票的历史数据"""
        
        # 检查缓存
        cache_key = f"{symbol}_{start_date}_{end_date}"
        if cache_key in self.data_cache:
            print(f"使用缓存数据: {symbol}")
            return self.data_cache[cache_key].copy()
        
        if symbol not in self.base_prices:
            # 为未知股票生成默认参数
            base_price = random.uniform(5, 50)
            volatility = random.uniform(0.015, 0.04)
            seed = hash(symbol) % 10000
        else:
            base_price = self.base_prices[symbol]
            volatility = self.volatilities[symbol]
            seed = self.seeds[symbol]
        
        # 设置随机种子确保一致性
        np.random.seed(seed)
        
        # 生成日期范围
        start = datetime.strptime(start_date, '%Y-%m-%d')
        end = datetime.strptime(end_date, '%Y-%m-%d')
        
        # 只包含工作日
        date_range = pd.bdate_range(start=start, end=end)
        
        if len(date_range) < 10:
            print(f"日期范围过短，仅有{len(date_range)}个交易日")
            return pd.DataFrame()
        
        n_days = len(date_range)
        
        # 生成价格序列
        prices = self._generate_price_series(base_price, volatility, n_days, symbol)
        
        # 生成OHLC数据
        data = self._generate_ohlc_data(prices, volatility)
        
        # 生成成交量
        volumes = self._generate_volume_data(prices, n_days, base_price)
        
        # 构建DataFrame
        df = pd.DataFrame({
            'open': data['open'],
            'high': data['high'], 
            'low': data['low'],
            'close': data['close'],
            'volume': volumes
        }, index=date_range)
        
        # 缓存数据
        self.data_cache[cache_key] = df.copy()
        print(f"生成并缓存模拟数据: {symbol}")
        
        return df
    
    def _generate_price_series(self, base_price, volatility, n_days, symbol):
        """生成价格序列，包含趋势和随机波动"""
        prices = [base_price]
        
        # 根据股票特征设置长期趋势
        if symbol in ['600519', '000858']:  # 白酒股，长期上涨趋势
            trend = 0.0003
        elif symbol in ['000001', '600000', '600036']:  # 银行股，相对稳定
            trend = 0.0001
        elif symbol.startswith('000004'):  # ST股，下跌趋势
            trend = -0.0002
        else:  # 其他股票，随机趋势
            trend = np.random.normal(0, 0.0001)
        
        for i in range(1, n_days):
            # 长期趋势 + 短期波动 + 均值回归
            price_change = (
                trend +  # 长期趋势
                np.random.normal(0, volatility) +  # 随机波动
                -0.001 * (prices[i-1] - base_price) / base_price  # 均值回归
            )
            
            # 添加一些市场特征
            if i % 5 == 0:  # 每周可能有较大波动
                price_change += np.random.normal(0, volatility * 0.5)
            
            # 限制单日涨跌幅（A股10%涨跌停）
            price_change = np.clip(price_change, -0.1, 0.1)
            
            new_price = prices[i-1] * (1 + price_change)
            new_price = max(new_price, 0.01)  # 确保价格为正
            prices.append(new_price)
        
        return np.array(prices)
    
    def _generate_ohlc_data(self, close_prices, volatility):
        """根据收盘价生成开高低收数据"""
        n_days = len(close_prices)
        
        opens = np.zeros(n_days)
        highs = np.zeros(n_days)
        lows = np.zeros(n_days)
        
        opens[0] = close_prices[0]
        
        for i in range(n_days):
            if i > 0:
                # 开盘价基于前一日收盘价，有小幅跳空
                gap = np.random.normal(0, volatility * 0.3)
                opens[i] = close_prices[i-1] * (1 + gap)
            
            # 当日波动范围
            intraday_vol = volatility * 0.5
            
            # 生成最高价和最低价
            high_factor = 1 + abs(np.random.normal(0, intraday_vol))
            low_factor = 1 - abs(np.random.normal(0, intraday_vol))
            
            reference_price = (opens[i] + close_prices[i]) / 2
            highs[i] = max(opens[i], close_prices[i], reference_price * high_factor)
            lows[i] = min(opens[i], close_prices[i], reference_price * low_factor)
            
            # 确保逻辑关系：low <= open,close <= high
            lows[i] = min(lows[i], opens[i], close_prices[i])
            highs[i] = max(highs[i], opens[i], close_prices[i])
        
        return {
            'open': opens,
            'high': highs,
            'low': lows,
            'close': close_prices
        }
    
    def _generate_volume_data(self, prices, n_days, base_price):
        """生成成交量数据"""
        # 基础成交量（根据股票价格调整）
        if base_price > 100:  # 高价股如茅台
            base_volume = np.random.uniform(50000, 200000)
        elif base_price > 20:  # 中价股
            base_volume = np.random.uniform(200000, 1000000)
        else:  # 低价股
            base_volume = np.random.uniform(500000, 2000000)
        
        volumes = []
        for i in range(n_days):
            # 价格变动越大，成交量越大
            if i > 0:
                price_change = abs(prices[i] - prices[i-1]) / prices[i-1]
                volume_multiplier = 1 + price_change * 5
            else:
                volume_multiplier = 1
            
            # 添加随机波动
            daily_volume = base_volume * volume_multiplier * np.random.uniform(0.5, 2.0)
            
            # 确保成交量为整数且大于0
            daily_volume = max(int(daily_volume), 1000)
            volumes.append(daily_volume)
        
        return volumes

# 创建全局实例
mock_generator = MockStockDataGenerator()
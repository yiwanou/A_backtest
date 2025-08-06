import akshare as ak
import pandas as pd
from datetime import datetime, timedelta
import time
from mock_data_generator import mock_generator

class StockDataFetcher:
    def __init__(self, use_mock_data=False):
        self.stock_list_cache = None
        self.cache_time = None
        self.use_mock_data = use_mock_data  # 是否强制使用模拟数据
        
    def get_stock_list(self):
        if (self.stock_list_cache is None or 
            self.cache_time is None or 
            datetime.now() - self.cache_time > timedelta(hours=1)):
            
            if not self.use_mock_data:
                try:
                    print("尝试获取真实股票列表...")
                    stock_info = ak.stock_info_a_code_name()
                    self.stock_list_cache = [
                        {
                            'code': row['code'],
                            'name': row['name']
                        }
                        for _, row in stock_info.head(50).iterrows()
                    ]
                    self.cache_time = datetime.now()
                    print(f"成功获取{len(self.stock_list_cache)}只股票信息")
                    return self.stock_list_cache
                except Exception as e:
                    print(f"获取真实股票列表失败: {e}，切换到模拟数据")
            
            # 使用预定义的股票列表（模拟数据）
            print("使用模拟股票列表")
            self.stock_list_cache = [
                {'code': '000001', 'name': '平安银行'},
                {'code': '000002', 'name': '万科A'},
                {'code': '000004', 'name': '*ST国华'},
                {'code': '000006', 'name': '深振业A'},
                {'code': '000007', 'name': '全新好'},
                {'code': '600000', 'name': '浦发银行'},
                {'code': '600036', 'name': '招商银行'},
                {'code': '600519', 'name': '贵州茅台'},
                {'code': '600887', 'name': '伊利股份'},
                {'code': '000858', 'name': '五粮液'},
            ]
            self.cache_time = datetime.now()
        
        return self.stock_list_cache
    
    def get_stock_data(self, symbol, start_date, end_date):
        """获取股票数据，优先使用真实API，失败时使用模拟数据"""
        
        if not self.use_mock_data:
            try:
                print(f"尝试获取股票 {symbol} 的真实数据...")
                stock_hist = ak.stock_zh_a_hist(
                    symbol=symbol,
                    period="daily",
                    start_date=start_date.replace('-', ''),
                    end_date=end_date.replace('-', ''),
                    adjust=""
                )
                
                if not stock_hist.empty:
                    # 检查必要的列是否存在
                    required_cols = ['日期', '开盘', '收盘', '最高', '最低', '成交量']
                    missing_cols = [col for col in required_cols if col not in stock_hist.columns]
                    if not missing_cols:
                        stock_hist['日期'] = pd.to_datetime(stock_hist['日期'])
                        stock_hist = stock_hist.set_index('日期')
                        
                        stock_hist = stock_hist.rename(columns={
                            '开盘': 'open',
                            '收盘': 'close',
                            '最高': 'high',
                            '最低': 'low',
                            '成交量': 'volume',
                            '成交额': 'amount'
                        })
                        
                        stock_hist = stock_hist.sort_index()
                        result = stock_hist[['open', 'high', 'low', 'close', 'volume']].copy()
                        
                        # 数据验证
                        if len(result) >= 10 and result['close'].isna().sum() <= len(result) * 0.1:
                            print(f"成功获取真实数据，共{len(result)}天")
                            return result
                
                print(f"真实数据质量不符合要求，切换到模拟数据")
            except Exception as e:
                print(f"获取真实股票数据失败: {e}，切换到模拟数据")
        
        # 使用模拟数据
        print(f"使用模拟数据生成股票 {symbol} 的历史数据")
        try:
            result = mock_generator.generate_stock_data(symbol, start_date, end_date)
            if not result.empty:
                print(f"成功生成模拟数据，共{len(result)}天")
                return result
            else:
                print("模拟数据生成失败")
                return pd.DataFrame()
        except Exception as e:
            print(f"生成模拟数据失败: {e}")
            return pd.DataFrame()
    
    def get_real_time_price(self, symbol):
        try:
            # 模拟实时价格数据，避免API限制
            import random
            base_price = 10 + random.uniform(-5, 15)
            change_pct = random.uniform(-5, 5)
            change = base_price * (change_pct / 100)
            
            return {
                'price': round(base_price, 2),
                'change': round(change, 2),
                'change_pct': round(change_pct, 2)
            }
        except Exception as e:
            print(f"获取实时价格失败: {e}")
            return {
                'price': 10.00,
                'change': 0.00,
                'change_pct': 0.00
            }
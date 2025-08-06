# A股量化策略回测平台

基于真实A股数据的量化策略回测平台，采用Flask + Bootstrap构建现代化Web界面，支持多种交易策略。

## 功能特性

- 📈 **真实数据源**: 使用AKShare获取A股实时数据
- 🔄 **多种策略**: 支持双均线、RSI等多种量化交易策略
- 🔧 **策略扩展**: 模块化设计，易于添加新策略
- 📊 **可视化分析**: 交互式图表展示价格走势与交易信号
- 💰 **资金曲线**: 直观展示投资组合价值变化
- 📋 **详细统计**: 收益率、夏普比率、最大回撤等关键指标
- 🎛️ **参数调优**: 动态参数设置，支持策略优化
- 🌐 **响应式UI**: 现代化界面设计，支持移动端访问

## 安装使用

### 1. 安装依赖

```bash
pip install -r requirements.txt
```

### 2. 运行应用

```bash
python app.py
```

### 3. 访问界面

在浏览器中打开 http://localhost:8080

## 支持的策略

### 1. 双均线策略 (Double Moving Average)
经典的趋势跟踪策略：
- **买入信号**: 短期均线上穿长期均线（金叉）
- **卖出信号**: 短期均线下穿长期均线（死叉）
- **参数**: 短期均线周期、长期均线周期

### 2. RSI策略 (Relative Strength Index)
基于相对强弱指标的超买超卖策略：
- **买入信号**: RSI < 超卖线（默认30）
- **卖出信号**: RSI > 超买线（默认70）
- **参数**: RSI周期、超买线、超卖线

## 技术架构

```
├── app.py                     # Flask主应用
├── data_fetcher.py           # 数据获取模块
├── backtest_engine.py        # 回测引擎
├── strategies/               # 策略模块
│   ├── base_strategy.py      # 策略基类和注册器
│   ├── double_ma_strategy.py # 双均线策略
│   └── rsi_strategy.py       # RSI策略
├── templates/                # HTML模板
│   └── index.html           # 主页面
├── static/                   # 静态资源
│   ├── css/style.css        # 样式文件
│   └── js/app.js            # 前端逻辑
└── requirements.txt          # 依赖包列表
```

## 添加新策略

1. 在 `strategies/` 目录下创建新的策略文件
2. 继承 `BaseStrategy` 基类
3. 实现 `generate_signals()` 方法
4. 在 `app.py` 中注册新策略

示例：
```python
from strategies.base_strategy import BaseStrategy

class MyStrategy(BaseStrategy):
    def __init__(self, param1=10, **kwargs):
        super().__init__(**kwargs)
        self.param1 = param1
    
    def generate_signals(self, data):
        signals = pd.DataFrame(index=data.index)
        signals['price'] = data['close']
        # 实现您的策略逻辑
        signals['signal'] = 0.0
        signals['positions'] = signals['signal'].diff()
        return signals
```

## API接口

- `GET /api/stocks` - 获取股票列表
- `GET /api/strategies` - 获取策略列表
- `GET /api/stock/<symbol>` - 获取股票实时信息
- `POST /api/backtest` - 执行回测

## 风险提示

本工具仅供学习和研究使用，不构成投资建议。股市有风险，投资需谨慎。
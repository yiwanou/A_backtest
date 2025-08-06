from flask import Flask, render_template, jsonify, request
from flask_cors import CORS
import pandas as pd
import numpy as np
from datetime import datetime, timedelta
import json

from data_fetcher import StockDataFetcher
from strategies.base_strategy import StrategyRegistry
from strategies.double_ma_strategy import DoubleMovingAverageStrategy
from strategies.rsi_strategy import RSIStrategy
from backtest_engine import BacktestEngine

app = Flask(__name__)
CORS(app)

# 策略注册
strategy_registry = StrategyRegistry()
strategy_registry.register('double_ma', DoubleMovingAverageStrategy, {
    'name': '双均线策略',
    'description': '基于短期和长期移动平均线交叉的策略',
    'parameters': [
        {'name': 'short_window', 'label': '短期均线', 'type': 'int', 'min': 3, 'max': 30, 'default': 5},
        {'name': 'long_window', 'label': '长期均线', 'type': 'int', 'min': 10, 'max': 100, 'default': 20}
    ]
})

strategy_registry.register('rsi', RSIStrategy, {
    'name': 'RSI策略', 
    'description': '基于相对强弱指标的超买超卖策略',
    'parameters': [
        {'name': 'rsi_period', 'label': 'RSI周期', 'type': 'int', 'min': 5, 'max': 30, 'default': 14},
        {'name': 'oversold', 'label': '超卖线', 'type': 'float', 'min': 10, 'max': 40, 'default': 30},
        {'name': 'overbought', 'label': '超买线', 'type': 'float', 'min': 60, 'max': 90, 'default': 70}
    ]
})

@app.route('/')
def index():
    return render_template('index.html')

@app.route('/debug_app.js')
def debug_js():
    with open('debug_app.js', 'r') as f:
        return f.read(), 200, {'Content-Type': 'application/javascript'}

@app.route('/api/strategies')
def get_strategies():
    """获取所有可用策略"""
    return jsonify(strategy_registry.get_all_strategies_info())

@app.route('/api/stocks')
def get_stocks():
    """获取股票列表"""
    fetcher = StockDataFetcher()
    stocks = fetcher.get_stock_list()
    return jsonify(stocks)

@app.route('/api/backtest', methods=['POST'])
def run_backtest():
    """执行回测"""
    try:
        data = request.json
        symbol = data.get('symbol')
        start_date = data.get('start_date')
        end_date = data.get('end_date')
        strategy_name = data.get('strategy', 'double_ma')
        strategy_params = data.get('strategy_params', {})
        initial_capital = float(data.get('initial_capital', 100000))
        
        # 获取股票数据
        fetcher = StockDataFetcher()
        stock_data = fetcher.get_stock_data(symbol, start_date, end_date)
        
        if stock_data.empty:
            return jsonify({'error': '无法获取股票数据'}), 400
        
        # 创建策略实例
        strategy = strategy_registry.create_strategy(strategy_name, **strategy_params)
        if not strategy:
            return jsonify({'error': '无效的策略类型'}), 400
        
        # 运行回测
        engine = BacktestEngine(initial_capital)
        results = engine.run_backtest(stock_data, strategy)
        
        return jsonify(results)
    
    except Exception as e:
        return jsonify({'error': str(e)}), 500

@app.route('/api/stock/<symbol>')
def get_stock_info(symbol):
    """获取单只股票基本信息"""
    try:
        fetcher = StockDataFetcher()
        info = fetcher.get_real_time_price(symbol)
        return jsonify(info or {})
    except Exception as e:
        return jsonify({'error': str(e)}), 500

if __name__ == '__main__':
    app.run(debug=True, host='127.0.0.1', port=8080)
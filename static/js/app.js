// A股量化策略回测平台前端逻辑

class BacktestApp {
    constructor() {
        this.apiBase = '/api';
        this.currentResults = null;
        this.strategies = {};
        
        this.initializeApp();
        this.bindEvents();
        this.loadInitialData();
    }

    initializeApp() {
        // 设置默认日期
        const endDate = new Date();
        const startDate = new Date();
        startDate.setFullYear(endDate.getFullYear() - 1);
        
        document.getElementById('endDate').valueAsDate = endDate;
        document.getElementById('startDate').valueAsDate = startDate;
    }

    bindEvents() {
        // 表单提交事件
        document.getElementById('backtestForm').addEventListener('submit', (e) => {
            e.preventDefault();
            this.runBacktest();
        });

        // 策略选择事件
        document.getElementById('strategySelect').addEventListener('change', (e) => {
            this.onStrategyChange(e.target.value);
        });

        // 股票选择事件
        document.getElementById('stockSelect').addEventListener('change', (e) => {
            this.onStockChange(e.target.value);
        });
    }

    async loadInitialData() {
        try {
            // 加载股票列表
            await this.loadStockList();
            
            // 加载策略列表
            await this.loadStrategies();
        } catch (error) {
            console.error('初始化数据加载失败:', error);
            this.showError('初始化失败，请刷新页面重试');
        }
    }

    async loadStockList() {
        try {
            const response = await fetch(`${this.apiBase}/stocks`);
            const stocks = await response.json();
            
            const stockSelect = document.getElementById('stockSelect');
            stockSelect.innerHTML = '<option value="">请选择股票...</option>';
            
            stocks.forEach(stock => {
                const option = document.createElement('option');
                option.value = stock.code;
                option.textContent = `${stock.name} (${stock.code})`;
                stockSelect.appendChild(option);
            });
        } catch (error) {
            console.error('加载股票列表失败:', error);
            throw error;
        }
    }

    async loadStrategies() {
        try {
            const response = await fetch(`${this.apiBase}/strategies`);
            this.strategies = await response.json();
            
            const strategySelect = document.getElementById('strategySelect');
            strategySelect.innerHTML = '<option value="">请选择策略...</option>';
            
            Object.entries(this.strategies).forEach(([key, strategy]) => {
                const option = document.createElement('option');
                option.value = key;
                option.textContent = strategy.name;
                strategySelect.appendChild(option);
            });
        } catch (error) {
            console.error('加载策略列表失败:', error);
            throw error;
        }
    }

    onStrategyChange(strategyKey) {
        const strategy = this.strategies[strategyKey];
        const descriptionEl = document.getElementById('strategyDescription');
        const paramsContainer = document.getElementById('strategyParams');
        
        if (!strategy) {
            descriptionEl.textContent = '';
            paramsContainer.innerHTML = '';
            return;
        }
        
        // 显示策略描述
        descriptionEl.textContent = strategy.description;
        
        // 生成策略参数输入框
        paramsContainer.innerHTML = '';
        if (strategy.parameters && strategy.parameters.length > 0) {
            const title = document.createElement('h6');
            title.textContent = '策略参数';
            title.className = 'mt-3 mb-2';
            paramsContainer.appendChild(title);
            
            strategy.parameters.forEach(param => {
                const div = document.createElement('div');
                div.className = 'mb-3';
                
                const label = document.createElement('label');
                label.className = 'form-label';
                label.textContent = param.label;
                
                const input = document.createElement('input');
                input.type = param.type === 'float' ? 'number' : param.type;
                input.className = 'form-control';
                input.name = `param_${param.name}`;
                input.id = `param_${param.name}`;
                input.value = param.default;
                
                if (param.min !== undefined) input.min = param.min;
                if (param.max !== undefined) input.max = param.max;
                if (param.type === 'float') input.step = '0.1';
                
                div.appendChild(label);
                div.appendChild(input);
                paramsContainer.appendChild(div);
            });
        }
    }

    async onStockChange(stockCode) {
        const infoEl = document.getElementById('stockInfo');
        
        if (!stockCode) {
            infoEl.textContent = '';
            return;
        }
        
        try {
            const response = await fetch(`${this.apiBase}/stock/${stockCode}`);
            const info = await response.json();
            
            if (info && info.price) {
                infoEl.innerHTML = `
                    当前价格: ¥${info.price} 
                    <span class="${info.change >= 0 ? 'positive' : 'negative'}">
                        ${info.change >= 0 ? '+' : ''}${info.change_pct}%
                    </span>
                `;
            } else {
                infoEl.textContent = '无法获取实时信息';
            }
        } catch (error) {
            console.error('获取股票信息失败:', error);
            infoEl.textContent = '';
        }
    }

    async runBacktest() {
        // 构建请求数据
        const data = {
            symbol: document.getElementById('stockSelect').value,
            start_date: document.getElementById('startDate').value,
            end_date: document.getElementById('endDate').value,
            strategy: document.getElementById('strategySelect').value,
            initial_capital: parseFloat(document.getElementById('initialCapital').value),
            strategy_params: {}
        };
        
        // 获取策略参数
        const strategyKey = data.strategy;
        const strategy = this.strategies[strategyKey];
        if (strategy && strategy.parameters) {
            strategy.parameters.forEach(param => {
                const input = document.getElementById(`param_${param.name}`);
                if (input) {
                    const value = param.type === 'float' ? parseFloat(input.value) : parseInt(input.value);
                    data.strategy_params[param.name] = value;
                }
            });
        }
        
        // 验证数据
        if (!data.symbol || !data.strategy || !data.start_date || !data.end_date) {
            this.showError('请填写所有必需的参数');
            return;
        }
        
        if (new Date(data.start_date) >= new Date(data.end_date)) {
            this.showError('开始日期必须早于结束日期');
            return;
        }
        
        try {
            this.showLoading();
            
            const response = await fetch(`${this.apiBase}/backtest`, {
                method: 'POST',
                headers: {
                    'Content-Type': 'application/json',
                },
                body: JSON.stringify(data)
            });
            
            const result = await response.json();
            
            if (!response.ok) {
                throw new Error(result.error || '回测失败');
            }
            
            this.currentResults = result;
            this.displayResults(result);
            
        } catch (error) {
            console.error('回测失败:', error);
            this.showError(error.message || '回测过程中发生错误');
        } finally {
            this.hideLoading();
        }
    }

    displayResults(results) {
        // 隐藏欢迎页面，显示结果
        document.getElementById('welcomeCard').classList.add('d-none');
        document.getElementById('resultsContainer').classList.remove('d-none');
        
        // 显示统计指标
        this.displayStatistics(results.stats);
        
        // 显示图表
        this.displayCharts(results);
        
        // 显示交易记录
        this.displayTrades(results);
        
        // 添加动画效果
        document.getElementById('resultsContainer').classList.add('fade-in');
    }

    displayStatistics(stats) {
        document.getElementById('totalReturn').textContent = `${stats.total_return}%`;
        document.getElementById('totalReturn').className = `card-text ${stats.total_return >= 0 ? 'positive' : 'negative'}`;
        
        document.getElementById('annualReturn').textContent = `${stats.annual_return}%`;
        document.getElementById('annualReturn').className = `card-text ${stats.annual_return >= 0 ? 'positive' : 'negative'}`;
        
        document.getElementById('sharpeRatio').textContent = stats.sharpe_ratio;
        document.getElementById('sharpeRatio').className = `card-text ${stats.sharpe_ratio >= 0 ? 'positive' : 'negative'}`;
        
        document.getElementById('maxDrawdown').textContent = `${stats.max_drawdown}%`;
        document.getElementById('maxDrawdown').className = 'card-text negative';
    }

    displayCharts(results) {
        this.displayPriceChart(results);
        this.displayPortfolioChart(results);
    }

    displayPriceChart(results) {
        const signals = results.signals;
        const dates = results.dates;
        
        // 价格线
        const priceTrace = {
            x: dates,
            y: signals.map(s => s.price),
            type: 'scatter',
            mode: 'lines',
            name: '股价',
            line: { color: 'black', width: 1 }
        };
        
        const traces = [priceTrace];
        
        // 如果是双均线策略，显示均线
        if (signals[0].short_mavg !== undefined) {
            traces.push({
                x: dates,
                y: signals.map(s => s.short_mavg),
                type: 'scatter',
                mode: 'lines',
                name: '短期均线',
                line: { color: 'blue', width: 1 }
            });
            
            traces.push({
                x: dates,
                y: signals.map(s => s.long_mavg),
                type: 'scatter',
                mode: 'lines',
                name: '长期均线',
                line: { color: 'red', width: 1 }
            });
        }
        
        // 如果是RSI策略，在副图显示RSI
        if (signals[0].rsi !== undefined) {
            // 主图只显示价格和交易信号
        }
        
        // 添加交易信号
        const buySignals = signals
            .map((s, i) => ({ ...s, date: dates[i], index: i }))
            .filter(s => s.positions === 1);
        
        const sellSignals = signals
            .map((s, i) => ({ ...s, date: dates[i], index: i }))
            .filter(s => s.positions === -1);
        
        if (buySignals.length > 0) {
            traces.push({
                x: buySignals.map(s => s.date),
                y: buySignals.map(s => s.price),
                type: 'scatter',
                mode: 'markers',
                name: '买入信号',
                marker: { color: 'green', size: 10, symbol: 'triangle-up' }
            });
        }
        
        if (sellSignals.length > 0) {
            traces.push({
                x: sellSignals.map(s => s.date),
                y: sellSignals.map(s => s.price),
                type: 'scatter',
                mode: 'markers',
                name: '卖出信号',
                marker: { color: 'red', size: 10, symbol: 'triangle-down' }
            });
        }
        
        const layout = {
            title: '价格走势与交易信号',
            xaxis: { title: '日期' },
            yaxis: { title: '价格 (元)' },
            hovermode: 'x unified',
            showlegend: true
        };
        
        Plotly.newPlot('priceChart', traces, layout, { responsive: true });
    }

    displayPortfolioChart(results) {
        const portfolio = results.portfolio;
        const dates = results.dates;
        
        const trace = {
            x: dates,
            y: portfolio.map(p => p.total),
            type: 'scatter',
            mode: 'lines',
            name: '总资产',
            line: { color: 'green', width: 2 },
            fill: 'tonexty'
        };
        
        const layout = {
            title: '投资组合价值变化',
            xaxis: { title: '日期' },
            yaxis: { title: '资产价值 (元)' },
            hovermode: 'x unified',
            shapes: [{
                type: 'line',
                x0: dates[0],
                x1: dates[dates.length - 1],
                y0: results.stats.initial_capital || 100000,
                y1: results.stats.initial_capital || 100000,
                line: { color: 'red', width: 2, dash: 'dash' }
            }]
        };
        
        Plotly.newPlot('portfolioChart', [trace], layout, { responsive: true });
    }

    displayTrades(results) {
        const signals = results.signals;
        const dates = results.dates;
        const tbody = document.querySelector('#tradesTable tbody');
        
        tbody.innerHTML = '';
        
        const trades = signals
            .map((s, i) => ({ ...s, date: dates[i] }))
            .filter(s => s.positions !== 0);
        
        if (trades.length === 0) {
            tbody.innerHTML = '<tr><td colspan="4" class="text-center text-muted">无交易记录</td></tr>';
            return;
        }
        
        trades.forEach(trade => {
            const row = document.createElement('tr');
            const tradeType = trade.positions > 0 ? '买入' : '卖出';
            const typeClass = trade.positions > 0 ? 'text-success' : 'text-danger';
            
            row.innerHTML = `
                <td>${trade.date}</td>
                <td><span class="${typeClass}">${tradeType}</span></td>
                <td>¥${trade.price.toFixed(2)}</td>
                <td>${Math.abs(trade.positions).toFixed(2)}</td>
            `;
            
            tbody.appendChild(row);
        });
    }

    showLoading() {
        document.getElementById('loadingCard').classList.remove('d-none');
        document.getElementById('welcomeCard').classList.add('d-none');
        document.getElementById('resultsContainer').classList.add('d-none');
        document.getElementById('errorCard').classList.add('d-none');
        document.getElementById('runBacktest').disabled = true;
    }

    hideLoading() {
        document.getElementById('loadingCard').classList.add('d-none');
        document.getElementById('runBacktest').disabled = false;
    }

    showError(message) {
        document.getElementById('errorMessage').textContent = message;
        document.getElementById('errorCard').classList.remove('d-none');
        document.getElementById('welcomeCard').classList.add('d-none');
        document.getElementById('resultsContainer').classList.add('d-none');
    }
}

// 页面加载完成后初始化应用
document.addEventListener('DOMContentLoaded', function() {
    window.app = new BacktestApp();
});
// 简化版调试应用
document.addEventListener('DOMContentLoaded', function() {
    console.log('页面加载完成');
    
    // 设置默认日期
    const endDate = new Date();
    const startDate = new Date();
    startDate.setFullYear(endDate.getFullYear() - 1);
    
    const endDateInput = document.getElementById('endDate');
    const startDateInput = document.getElementById('startDate');
    
    if (endDateInput) {
        endDateInput.valueAsDate = endDate;
        console.log('设置结束日期:', endDate.toISOString().split('T')[0]);
    }
    if (startDateInput) {
        startDateInput.valueAsDate = startDate;
        console.log('设置开始日期:', startDate.toISOString().split('T')[0]);
    }
    
    // 测试API连接
    fetch('/api/stocks')
        .then(response => response.json())
        .then(data => {
            console.log('股票数据:', data);
            const stockSelect = document.getElementById('stockSelect');
            if (stockSelect) {
                stockSelect.innerHTML = '<option value="">请选择股票...</option>';
                data.forEach(stock => {
                    const option = document.createElement('option');
                    option.value = stock.code;
                    option.textContent = `${stock.name} (${stock.code})`;
                    stockSelect.appendChild(option);
                });
                console.log('股票列表加载完成');
            }
        })
        .catch(error => {
            console.error('加载股票数据失败:', error);
            showError('股票数据加载失败，请刷新页面重试');
        });
    
    // 测试策略API
    fetch('/api/strategies')
        .then(response => response.json())
        .then(data => {
            console.log('策略数据:', data);
            const strategySelect = document.getElementById('strategySelect');
            if (strategySelect) {
                strategySelect.innerHTML = '<option value="">请选择策略...</option>';
                Object.entries(data).forEach(([key, strategy]) => {
                    const option = document.createElement('option');
                    option.value = key;
                    option.textContent = strategy.name;
                    strategySelect.appendChild(option);
                });
                console.log('策略列表加载完成');
                
                // 默认选择双均线策略
                strategySelect.value = 'double_ma';
                onStrategyChange('double_ma', data);
            }
        })
        .catch(error => {
            console.error('加载策略数据失败:', error);
        });
    
    // 策略改变事件处理
    function onStrategyChange(strategyKey, strategies) {
        const strategy = strategies[strategyKey];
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
    
    // 绑定策略选择事件
    const strategySelect = document.getElementById('strategySelect');
    if (strategySelect) {
        strategySelect.addEventListener('change', (e) => {
            fetch('/api/strategies')
                .then(response => response.json())
                .then(strategies => {
                    onStrategyChange(e.target.value, strategies);
                });
        });
    }
    
    // 绑定回测表单提交
    const backtestForm = document.getElementById('backtestForm');
    if (backtestForm) {
        backtestForm.addEventListener('submit', async (e) => {
            e.preventDefault();
            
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
            const strategyResponse = await fetch('/api/strategies');
            const strategies = await strategyResponse.json();
            const strategy = strategies[strategyKey];
            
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
                alert('请填写所有必需的参数');
                return;
            }
            
            if (new Date(data.start_date) >= new Date(data.end_date)) {
                alert('开始日期必须早于结束日期');
                return;
            }
            
            console.log('提交回测数据:', data);
            
            try {
                const response = await fetch('/api/backtest', {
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
                
                console.log('回测结果:', result);
                displayResults(result);
                
            } catch (error) {
                console.error('回测失败:', error);
                alert('回测失败: ' + error.message);
            }
        });
    }

    // 显示回测结果函数
    function displayResults(results) {
        // 隐藏欢迎页面，显示结果
        document.getElementById('welcomeCard').classList.add('d-none');
        document.getElementById('resultsContainer').classList.remove('d-none');
        
        // 显示统计指标
        displayStatistics(results.stats);
        
        // 显示图表
        displayCharts(results);
        
        // 显示交易记录
        displayTrades(results);
    }

    function displayStatistics(stats) {
        document.getElementById('totalReturn').textContent = `${stats.total_return}%`;
        document.getElementById('totalReturn').className = `card-text ${stats.total_return >= 0 ? 'text-success' : 'text-danger'}`;
        
        document.getElementById('annualReturn').textContent = `${stats.annual_return}%`;
        document.getElementById('annualReturn').className = `card-text ${stats.annual_return >= 0 ? 'text-success' : 'text-danger'}`;
        
        document.getElementById('sharpeRatio').textContent = stats.sharpe_ratio;
        document.getElementById('sharpeRatio').className = `card-text ${stats.sharpe_ratio >= 0 ? 'text-success' : 'text-danger'}`;
        
        document.getElementById('maxDrawdown').textContent = `${stats.max_drawdown}%`;
        document.getElementById('maxDrawdown').className = 'card-text text-danger';
    }

    function displayCharts(results) {
        displayPriceChart(results);
        displayPortfolioChart(results);
    }

    function displayPriceChart(results) {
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

    function displayPortfolioChart(results) {
        const portfolio = results.portfolio;
        const dates = results.dates;
        const initialCapital = results.stats.final_value - (results.stats.total_return / 100) * results.stats.final_value;
        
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
                y0: initialCapital,
                y1: initialCapital,
                line: { color: 'red', width: 2, dash: 'dash' }
            }]
        };
        
        Plotly.newPlot('portfolioChart', [trace], layout, { responsive: true });
    }

    function displayTrades(results) {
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

    // 显示数据源信息
    function showDataSourceInfo(source) {
        const dataSourceInfo = document.getElementById('dataSourceInfo');
        const dataSourceText = document.getElementById('dataSourceText');
        if (dataSourceInfo && dataSourceText) {
            dataSourceText.textContent = source;
            dataSourceInfo.classList.remove('d-none');
        }
    }

    // 显示错误信息
    function showError(message) {
        const errorDiv = document.createElement('div');
        errorDiv.className = 'alert alert-danger small mb-3';
        errorDiv.innerHTML = `<i class="bi bi-exclamation-triangle"></i> ${message}`;
        
        const form = document.getElementById('backtestForm');
        if (form) {
            form.insertBefore(errorDiv, form.firstChild);
            
            // 3秒后自动隐藏
            setTimeout(() => {
                if (errorDiv.parentNode) {
                    errorDiv.parentNode.removeChild(errorDiv);
                }
            }, 3000);
        }
    }
});
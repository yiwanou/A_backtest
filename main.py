import streamlit as st
import pandas as pd
import plotly.graph_objects as go
import plotly.express as px
from datetime import datetime, timedelta
import numpy as np

from data_fetcher import StockDataFetcher
from strategy import DoubleMovingAverageStrategy
from backtest_engine import BacktestEngine

st.set_page_config(
    page_title="A股双均线策略回测工具",
    page_icon="📈",
    layout="wide",
    initial_sidebar_state="expanded"
)

st.title("📈 A股双均线策略回测工具")
st.markdown("基于真实A股数据的量化策略回测平台")

@st.cache_data
def load_stock_list():
    fetcher = StockDataFetcher()
    return fetcher.get_stock_list()

@st.cache_data
def load_stock_data(symbol, start_date, end_date):
    fetcher = StockDataFetcher()
    return fetcher.get_stock_data(symbol, start_date, end_date)

with st.sidebar:
    st.header("策略参数设置")
    
    stock_list = load_stock_list()
    stock_options = {f"{stock['name']} ({stock['code']})": stock['code'] for stock in stock_list}
    
    selected_stock = st.selectbox(
        "选择股票",
        options=list(stock_options.keys()),
        index=0
    )
    symbol = stock_options[selected_stock]
    
    col1, col2 = st.columns(2)
    with col1:
        start_date = st.date_input(
            "开始日期",
            value=datetime.now() - timedelta(days=365),
            max_value=datetime.now()
        )
    
    with col2:
        end_date = st.date_input(
            "结束日期",
            value=datetime.now(),
            max_value=datetime.now()
        )
    
    st.subheader("均线参数")
    short_window = st.slider("短期均线天数", min_value=3, max_value=30, value=5)
    long_window = st.slider("长期均线天数", min_value=10, max_value=100, value=20)
    
    initial_capital = st.number_input(
        "初始资金 (元)",
        min_value=10000,
        max_value=10000000,
        value=100000,
        step=10000
    )
    
    run_backtest = st.button("开始回测", type="primary", use_container_width=True)

if run_backtest:
    if start_date >= end_date:
        st.error("开始日期必须早于结束日期")
    elif short_window >= long_window:
        st.error("短期均线天数必须小于长期均线天数")
    else:
        with st.spinner("正在获取数据并执行回测..."):
            stock_data = load_stock_data(
                symbol, 
                start_date.strftime('%Y-%m-%d'), 
                end_date.strftime('%Y-%m-%d')
            )
            
            if stock_data.empty:
                st.error("无法获取股票数据，请检查股票代码和日期范围")
            else:
                strategy = DoubleMovingAverageStrategy(short_window, long_window)
                engine = BacktestEngine(initial_capital)
                
                results = engine.run_backtest(stock_data, strategy)
                
                st.session_state['results'] = results
                st.session_state['stock_data'] = stock_data
                st.session_state['symbol'] = symbol
                st.session_state['selected_stock'] = selected_stock

if 'results' in st.session_state:
    results = st.session_state['results']
    stock_data = st.session_state['stock_data']
    symbol = st.session_state['symbol']
    selected_stock = st.session_state['selected_stock']
    
    st.success("回测完成！")
    
    col1, col2, col3, col4 = st.columns(4)
    with col1:
        st.metric(
            "总收益率", 
            f"{results['stats']['total_return']:.2f}%",
            delta=f"{results['stats']['total_return']:.2f}%"
        )
    with col2:
        st.metric(
            "年化收益率", 
            f"{results['stats']['annual_return']:.2f}%"
        )
    with col3:
        st.metric(
            "夏普比率", 
            f"{results['stats']['sharpe_ratio']:.2f}"
        )
    with col4:
        st.metric(
            "最大回撤", 
            f"{results['stats']['max_drawdown']:.2f}%",
            delta=f"{results['stats']['max_drawdown']:.2f}%"
        )
    
    tab1, tab2, tab3, tab4 = st.tabs(["📊 价格走势与信号", "💰 资金曲线", "📈 统计指标", "📋 详细数据"])
    
    with tab1:
        st.subheader(f"{selected_stock} 价格走势与交易信号")
        
        fig = go.Figure()
        
        fig.add_trace(go.Scatter(
            x=stock_data.index,
            y=stock_data['close'],
            mode='lines',
            name='股价',
            line=dict(color='black', width=1)
        ))
        
        signals_df = pd.DataFrame(results['signals'])
        signals_df.index = stock_data.index
        
        fig.add_trace(go.Scatter(
            x=stock_data.index,
            y=signals_df['short_mavg'],
            mode='lines',
            name=f'{short_window}日均线',
            line=dict(color='blue', width=1)
        ))
        
        fig.add_trace(go.Scatter(
            x=stock_data.index,
            y=signals_df['long_mavg'],
            mode='lines',
            name=f'{long_window}日均线',
            line=dict(color='red', width=1)
        ))
        
        buy_points = signals_df[signals_df['positions'] == 1.0]
        sell_points = signals_df[signals_df['positions'] == -1.0]
        
        if not buy_points.empty:
            fig.add_trace(go.Scatter(
                x=buy_points.index,
                y=buy_points['price'],
                mode='markers',
                name='买入信号',
                marker=dict(color='green', size=10, symbol='triangle-up')
            ))
        
        if not sell_points.empty:
            fig.add_trace(go.Scatter(
                x=sell_points.index,
                y=sell_points['price'],
                mode='markers',
                name='卖出信号',
                marker=dict(color='red', size=10, symbol='triangle-down')
            ))
        
        fig.update_layout(
            title=f"{selected_stock} 双均线策略交易信号",
            xaxis_title="日期",
            yaxis_title="价格 (元)",
            height=600,
            hovermode='x unified'
        )
        
        st.plotly_chart(fig, use_container_width=True)
    
    with tab2:
        st.subheader("资金曲线")
        
        portfolio_df = pd.DataFrame(results['portfolio'])
        portfolio_df.index = stock_data.index
        
        fig2 = go.Figure()
        
        fig2.add_trace(go.Scatter(
            x=stock_data.index,
            y=portfolio_df['total'],
            mode='lines',
            name='总资产',
            line=dict(color='green', width=2),
            fill='tonexty'
        ))
        
        fig2.add_hline(
            y=initial_capital,
            line_dash="dash",
            line_color="red",
            annotation_text="初始资金"
        )
        
        fig2.update_layout(
            title="投资组合价值变化",
            xaxis_title="日期",
            yaxis_title="资产价值 (元)",
            height=500,
            hovermode='x unified'
        )
        
        st.plotly_chart(fig2, use_container_width=True)
    
    with tab3:
        st.subheader("详细统计指标")
        
        col1, col2 = st.columns(2)
        
        with col1:
            st.info("**收益指标**")
            st.write(f"- 总收益率: {results['stats']['total_return']:.2f}%")
            st.write(f"- 年化收益率: {results['stats']['annual_return']:.2f}%")
            st.write(f"- 最终资产: ¥{results['stats']['final_value']:,.2f}")
            st.write(f"- 盈亏金额: ¥{results['stats']['final_value'] - initial_capital:,.2f}")
        
        with col2:
            st.info("**风险指标**")
            st.write(f"- 年化波动率: {results['stats']['volatility']:.2f}%")
            st.write(f"- 夏普比率: {results['stats']['sharpe_ratio']:.2f}")
            st.write(f"- 最大回撤: {results['stats']['max_drawdown']:.2f}%")
        
        col3, col4 = st.columns(2)
        
        with col3:
            st.info("**交易统计**")
            st.write(f"- 买入次数: {results['stats']['buy_signals']}")
            st.write(f"- 卖出次数: {results['stats']['sell_signals']}")
        
        with col4:
            st.info("**策略参数**")
            st.write(f"- 短期均线: {short_window}天")
            st.write(f"- 长期均线: {long_window}天")
            st.write(f"- 回测周期: {(end_date - start_date).days}天")
    
    with tab4:
        st.subheader("交易记录")
        
        signals_df = pd.DataFrame(results['signals'])
        signals_df.index = stock_data.index
        
        trade_records = signals_df[signals_df['positions'] != 0].copy()
        
        if not trade_records.empty:
            trade_records['交易类型'] = trade_records['positions'].map({1.0: '买入', -1.0: '卖出'})
            trade_records = trade_records[['price', '交易类型', 'short_mavg', 'long_mavg']]
            trade_records.columns = ['价格', '交易类型', f'{short_window}日均线', f'{long_window}日均线']
            
            st.dataframe(
                trade_records.round(2),
                use_container_width=True
            )
        else:
            st.warning("在选定时间范围内没有产生交易信号")
        
        st.subheader("原始数据")
        display_data = stock_data.copy()
        display_data.columns = ['开盘价', '最高价', '最低价', '收盘价', '成交量']
        st.dataframe(display_data.round(2), use_container_width=True)

st.sidebar.markdown("---")
st.sidebar.info(
    "💡 **使用说明**\n\n"
    "1. 选择要分析的股票\n"
    "2. 设置回测时间范围\n"
    "3. 调整双均线参数\n"
    "4. 点击开始回测\n"
    "5. 查看详细结果"
)
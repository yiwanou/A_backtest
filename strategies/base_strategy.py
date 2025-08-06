from abc import ABC, abstractmethod
import pandas as pd
import numpy as np

class BaseStrategy(ABC):
    """策略基类，所有策略都应该继承此类"""
    
    def __init__(self, **kwargs):
        self.name = self.__class__.__name__
        self.parameters = kwargs
    
    @abstractmethod
    def generate_signals(self, data):
        """
        生成交易信号
        
        Args:
            data: DataFrame，包含股票数据 (open, high, low, close, volume)
            
        Returns:
            DataFrame，包含交易信号
        """
        pass
    
    def validate_parameters(self):
        """验证策略参数是否有效"""
        return True
    
    def get_description(self):
        """返回策略描述"""
        return self.__doc__ or "无描述"

class StrategyRegistry:
    """策略注册器，用于管理所有可用策略"""
    
    def __init__(self):
        self._strategies = {}
        self._strategy_info = {}
    
    def register(self, name, strategy_class, info):
        """
        注册策略
        
        Args:
            name: 策略名称
            strategy_class: 策略类
            info: 策略信息字典，包含name, description, parameters等
        """
        if not issubclass(strategy_class, BaseStrategy):
            raise ValueError(f"策略类 {strategy_class.__name__} 必须继承 BaseStrategy")
        
        self._strategies[name] = strategy_class
        self._strategy_info[name] = info
    
    def create_strategy(self, name, **kwargs):
        """
        创建策略实例
        
        Args:
            name: 策略名称
            **kwargs: 策略参数
            
        Returns:
            策略实例
        """
        if name not in self._strategies:
            return None
        
        strategy_class = self._strategies[name]
        return strategy_class(**kwargs)
    
    def get_all_strategies_info(self):
        """获取所有策略信息"""
        return self._strategy_info
    
    def get_strategy_info(self, name):
        """获取特定策略信息"""
        return self._strategy_info.get(name)
    
    def list_strategies(self):
        """列出所有可用策略名称"""
        return list(self._strategies.keys())
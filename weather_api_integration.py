#!/usr/bin/env python3
"""
Weather Underground API集成模块
用于获取真实天气预报数据，改进方案2套利策略
"""

import requests
import pandas as pd
import json
from datetime import datetime, timedelta
import time
import os

class WeatherUndergroundAPI:
    """Weather Underground API封装"""

    def __init__(self, api_key=None):
        """
        初始化API客户端

        Args:
            api_key: Weather Underground API密钥
                    可从 https://www.wunderground.com/weather/api 获取
        """
        self.api_key = api_key or os.getenv('WU_API_KEY')
        self.base_url = "https://api.weather.com/v3"

        if not self.api_key:
            print("[WARNING] 警告: 未设置API密钥")
            print("请设置环境变量 WU_API_KEY 或在初始化时传入")
            print("获取密钥: https://www.wunderground.com/weather/api")

    def get_forecast(self, location, days=10):
        """
        获取天气预报

        Args:
            location: 位置（城市名、邮编或坐标）
            days: 预报天数（1-10）

        Returns:
            dict: 天气预报数据
        """
        if not self.api_key:
            return self._mock_forecast(location, days)

        try:
            # 10天预报端点
            url = f"{self.base_url}/wx/forecast/daily/10day"
            params = {
                'geocode': self._geocode_location(location),
                'format': 'json',
                'units': 'e',  # 英制单位（华氏度）
                'language': 'en-US',
                'apiKey': self.api_key
            }

            response = requests.get(url, params=params, timeout=10)
            response.raise_for_status()

            data = response.json()
            return self._parse_forecast(data)

        except Exception as e:
            print(f"API请求失败: {e}")
            return self._mock_forecast(location, days)

    def get_hourly_forecast(self, location, hours=240):
        """
        获取小时级预报（最多240小时=10天）

        Args:
            location: 位置
            hours: 小时数

        Returns:
            list: 小时级预报数据
        """
        if not self.api_key:
            return self._mock_hourly_forecast(location, hours)

        try:
            url = f"{self.base_url}/wx/forecast/hourly/10day"
            params = {
                'geocode': self._geocode_location(location),
                'format': 'json',
                'units': 'e',
                'language': 'en-US',
                'apiKey': self.api_key
            }

            response = requests.get(url, params=params, timeout=10)
            response.raise_for_status()

            data = response.json()
            return self._parse_hourly_forecast(data)

        except Exception as e:
            print(f"API请求失败: {e}")
            return self._mock_hourly_forecast(location, hours)

    def _geocode_location(self, location):
        """
        将位置转换为经纬度坐标

        示例:
            "New York, NY" -> "40.7,-74.0"
            "10001" -> "40.75,-73.99"
        """
        # 常用城市坐标映射
        city_coords = {
            'new york': '40.7128,-74.0060',
            'los angeles': '34.0522,-118.2437',
            'chicago': '41.8781,-87.6298',
            'miami': '25.7617,-80.1918',
            'seattle': '47.6062,-122.3321',
            'boston': '42.3601,-71.0589',
            'san francisco': '37.7749,-122.4194',
            'denver': '39.7392,-104.9903',
            'phoenix': '33.4484,-112.0740',
            'dallas': '32.7767,-96.7970'
        }

        location_lower = location.lower()
        for city, coords in city_coords.items():
            if city in location_lower:
                return coords

        # 默认返回纽约坐标
        return '40.7128,-74.0060'

    def _parse_forecast(self, data):
        """解析10天预报数据"""
        forecasts = []

        for i in range(len(data.get('dayOfWeek', []))):
            forecast = {
                'date': data['validTimeLocal'][i] if 'validTimeLocal' in data else None,
                'day_of_week': data['dayOfWeek'][i] if 'dayOfWeek' in data else None,
                'temp_high': data['temperatureMax'][i] if 'temperatureMax' in data else None,
                'temp_low': data['temperatureMin'][i] if 'temperatureMin' in data else None,
                'precip_chance': data['precipChance'][i] if 'precipChance' in data else None,
                'snow_chance': data.get('snowRange', [''])[i],
                'condition': data['narrative'][i] if 'narrative' in data else None
            }
            forecasts.append(forecast)

        return forecasts

    def _parse_hourly_forecast(self, data):
        """解析小时级预报"""
        forecasts = []

        for i in range(len(data.get('validTimeLocal', []))):
            forecast = {
                'timestamp': data['validTimeLocal'][i],
                'temperature': data['temperature'][i] if 'temperature' in data else None,
                'precip_chance': data['precipChance'][i] if 'precipChance' in data else None,
                'condition': data.get('wxPhraseLong', [''])[i]
            }
            forecasts.append(forecast)

        return forecasts

    def _mock_forecast(self, location, days):
        """
        模拟预报数据（用于测试/无API密钥时）
        基于历史平均值生成合理的预报
        """
        import random

        print(f"[模拟模式] 生成 {location} 的 {days} 天预报")

        base_date = datetime.now()
        forecasts = []

        for i in range(days):
            date = base_date + timedelta(days=i)

            # 基于季节生成合理的温度范围
            month = date.month
            if month in [12, 1, 2]:  # 冬季
                temp_high = random.randint(30, 50)
                temp_low = random.randint(20, 40)
                snow_chance = random.randint(10, 40)
            elif month in [6, 7, 8]:  # 夏季
                temp_high = random.randint(75, 95)
                temp_low = random.randint(65, 80)
                snow_chance = 0
            else:  # 春秋季
                temp_high = random.randint(55, 75)
                temp_low = random.randint(45, 65)
                snow_chance = random.randint(0, 15)

            forecast = {
                'date': date.strftime('%Y-%m-%d'),
                'day_of_week': date.strftime('%A'),
                'temp_high': temp_high,
                'temp_low': temp_low,
                'precip_chance': random.randint(10, 60),
                'snow_chance': f"{snow_chance}%",
                'condition': random.choice(['Sunny', 'Partly Cloudy', 'Cloudy', 'Rain', 'Snow'])
            }
            forecasts.append(forecast)

        return forecasts

    def _mock_hourly_forecast(self, location, hours):
        """模拟小时级预报"""
        import random

        print(f"[模拟模式] 生成 {location} 的 {hours} 小时预报")

        base_time = datetime.now()
        forecasts = []

        for i in range(min(hours, 240)):
            timestamp = base_time + timedelta(hours=i)

            forecast = {
                'timestamp': timestamp.strftime('%Y-%m-%d %H:%M:%S'),
                'temperature': random.randint(40, 80),
                'precip_chance': random.randint(0, 100),
                'condition': random.choice(['Clear', 'Cloudy', 'Rain', 'Snow'])
            }
            forecasts.append(forecast)

        return forecasts

    def match_market_to_forecast(self, market_question, forecasts):
        """
        将市场问题与天气预报匹配

        Args:
            market_question: Polymarket问题文本
            forecasts: 天气预报列表

        Returns:
            dict: 匹配结果，包含预测置信度
        """
        question_lower = market_question.lower()

        # 提取温度范围
        temp_range = self._extract_temperature_range(question_lower)

        # 提取日期
        target_date = self._extract_date(question_lower)

        # 提取位置
        location = self._extract_location(question_lower)

        # 查找最匹配的预报
        matching_forecast = None
        for forecast in forecasts:
            if target_date and forecast.get('date'):
                if target_date in forecast['date']:
                    matching_forecast = forecast
                    break

        if not matching_forecast and len(forecasts) > 0:
            matching_forecast = forecasts[0]  # 默认用第一天

        # 计算预测置信度
        confidence = self._calculate_confidence(
            temp_range,
            matching_forecast
        )

        return {
            'market_question': market_question,
            'target_date': target_date,
            'location': location,
            'temp_range': temp_range,
            'forecast': matching_forecast,
            'confidence': confidence,
            'predicted_outcome': self._determine_outcome(temp_range, matching_forecast)
        }

    def _extract_temperature_range(self, text):
        """从问题中提取温度范围"""
        import re

        # 匹配模式: "50-60°F", "above 70°", "below 32°"
        patterns = [
            r'(\d+)\s*-\s*(\d+)\s*°?[fF]?',  # 50-60°F
            r'above\s+(\d+)\s*°?[fF]?',       # above 70°
            r'below\s+(\d+)\s*°?[fF]?',       # below 32°
            r'over\s+(\d+)\s*°?[fF]?',        # over 80°
            r'under\s+(\d+)\s*°?[fF]?'        # under 50°
        ]

        for pattern in patterns:
            match = re.search(pattern, text)
            if match:
                if len(match.groups()) == 2:
                    return {'min': int(match.group(1)), 'max': int(match.group(2)), 'type': 'range'}
                elif 'above' in text or 'over' in text:
                    return {'min': int(match.group(1)), 'max': 999, 'type': 'above'}
                else:
                    return {'min': -999, 'max': int(match.group(1)), 'type': 'below'}

        return None

    def _extract_date(self, text):
        """从问题中提取日期"""
        import re

        # 匹配日期模式
        date_patterns = [
            r'(\d{4})-(\d{2})-(\d{2})',  # 2025-01-15
            r'(january|february|march|april|may|june|july|august|september|october|november|december)\s+(\d{1,2})',
            r'(\d{1,2})/(\\d{1,2})/(\d{4})'  # 01/15/2025
        ]

        for pattern in date_patterns:
            match = re.search(pattern, text, re.IGNORECASE)
            if match:
                return match.group(0)

        return None

    def _extract_location(self, text):
        """从问题中提取位置"""
        common_cities = [
            'new york', 'los angeles', 'chicago', 'miami', 'seattle',
            'boston', 'san francisco', 'denver', 'phoenix', 'dallas'
        ]

        for city in common_cities:
            if city in text:
                return city.title()

        return 'Unknown'

    def _calculate_confidence(self, temp_range, forecast):
        """
        计算预测置信度（0-100%）

        基于:
        1. 预报的确定性
        2. 温度范围的宽度
        3. 距离预报日期的天数
        """
        if not temp_range or not forecast:
            return 0

        confidence = 50  # 基础置信度

        # 温度范围越窄，置信度越高
        if temp_range.get('type') == 'range':
            range_width = temp_range['max'] - temp_range['min']
            if range_width <= 10:
                confidence += 20
            elif range_width <= 20:
                confidence += 10

        # 预报温度的确定性
        if forecast.get('temp_high') and forecast.get('temp_low'):
            temp_certainty = abs(forecast['temp_high'] - forecast['temp_low'])
            if temp_certainty <= 15:
                confidence += 15
            elif temp_certainty <= 25:
                confidence += 10

        return min(100, confidence)

    def _determine_outcome(self, temp_range, forecast):
        """
        根据预报确定最可能的结果

        Returns:
            str: 'YES' 或 'NO'
        """
        if not temp_range or not forecast:
            return 'UNKNOWN'

        if not forecast.get('temp_high'):
            return 'UNKNOWN'

        predicted_temp = forecast['temp_high']

        if temp_range.get('type') == 'range':
            if temp_range['min'] <= predicted_temp <= temp_range['max']:
                return 'YES'
            else:
                return 'NO'
        elif temp_range.get('type') == 'above':
            if predicted_temp >= temp_range['min']:
                return 'YES'
            else:
                return 'NO'
        elif temp_range.get('type') == 'below':
            if predicted_temp <= temp_range['max']:
                return 'YES'
            else:
                return 'NO'

        return 'UNKNOWN'


class WeatherArbitrageEnhanced:
    """增强版天气套利策略（集成真实天气数据）"""

    def __init__(self, api_key=None):
        self.weather_api = WeatherUndergroundAPI(api_key)
        self.predictions = []

    def analyze_market(self, market_data):
        """
        分析单个市场的套利机会

        Args:
            market_data: 包含market_id, question, price等信息的字典

        Returns:
            dict: 套利分析结果
        """
        question = market_data.get('question', '')

        # 获取天气预报
        location = self._extract_location(question)
        forecasts = self.weather_api.get_forecast(location, days=10)

        # 匹配市场到预报
        prediction = self.weather_api.match_market_to_forecast(question, forecasts)

        # 计算套利机会
        arbitrage = self._calculate_arbitrage_opportunity(
            market_data,
            prediction
        )

        return {
            'market_id': market_data.get('market_id'),
            'question': question,
            'prediction': prediction,
            'arbitrage': arbitrage,
            'recommendation': self._make_recommendation(arbitrage)
        }

    def _extract_location(self, question):
        """从问题提取位置（复用API方法）"""
        return self.weather_api._extract_location(question.lower())

    def _calculate_arbitrage_opportunity(self, market_data, prediction):
        """
        计算套利机会

        考虑因素:
        1. 预测置信度
        2. 市场价格偏差
        3. 合成成本 vs 直接成本
        """
        confidence = prediction.get('confidence', 0)
        predicted_outcome = prediction.get('predicted_outcome', 'UNKNOWN')

        if predicted_outcome == 'UNKNOWN' or confidence < 60:
            return {
                'opportunity': False,
                'reason': '预测置信度不足'
            }

        # 模拟市场价格（实际应从market_data获取）
        market_yes_price = market_data.get('yes_price', 0.5)
        market_no_price = 1 - market_yes_price

        # 计算隐含概率偏差
        if predicted_outcome == 'YES':
            # 预测YES，但市场价格低估
            bias = confidence / 100 - market_yes_price
        else:
            # 预测NO，市场高估YES
            bias = (100 - confidence) / 100 - market_no_price

        # 套利阈值：偏差>20%
        if bias > 0.20:
            return {
                'opportunity': True,
                'direction': predicted_outcome,
                'bias': bias,
                'confidence': confidence,
                'expected_roi': bias * 100,
                'kelly_fraction': self._kelly_criterion(bias, confidence)
            }

        return {
            'opportunity': False,
            'reason': f'偏差不足({bias*100:.1f}% < 20%)'
        }

    def _kelly_criterion(self, bias, confidence):
        """
        凯利准则计算仓位

        f = (bp - q) / b
        其中:
        b = 赔率 (1.0 for binary markets)
        p = 胜率
        q = 1 - p
        """
        p = confidence / 100
        q = 1 - p
        b = 1.0

        f = (b * p - q) / b

        # 半凯利（更保守）
        return max(0, min(0.25, f / 2))

    def _make_recommendation(self, arbitrage):
        """生成交易建议"""
        if not arbitrage.get('opportunity'):
            return {
                'action': 'SKIP',
                'reason': arbitrage.get('reason', '无套利机会')
            }

        return {
            'action': 'TRADE',
            'direction': arbitrage['direction'],
            'confidence': arbitrage['confidence'],
            'expected_roi': arbitrage['expected_roi'],
            'position_size': arbitrage['kelly_fraction'],
            'reason': f"预测{arbitrage['direction']}，置信度{arbitrage['confidence']}%，预期ROI{arbitrage['expected_roi']:.1f}%"
        }


def demo():
    """演示API使用"""
    print("=" * 80)
    print("Weather Underground API 集成演示")
    print("=" * 80)

    # 初始化API（无密钥时使用模拟模式）
    weather = WeatherUndergroundAPI()

    # 示例1: 获取10天预报
    print("\n示例1: 获取纽约10天天气预报")
    print("-" * 80)
    forecasts = weather.get_forecast('New York', days=10)

    for i, forecast in enumerate(forecasts[:5]):  # 只显示前5天
        print(f"\n{i+1}. {forecast['day_of_week']} ({forecast['date']})")
        print(f"   温度: {forecast['temp_low']}°F - {forecast['temp_high']}°F")
        print(f"   降水概率: {forecast['precip_chance']}%")
        print(f"   天气: {forecast['condition']}")

    # 示例2: 匹配Polymarket问题
    print("\n" + "=" * 80)
    print("示例2: 匹配Polymarket市场问题")
    print("-" * 80)

    sample_questions = [
        "Will New York temperature be between 60-70°F on January 15, 2025?",
        "Will it snow in Boston on February 1, 2025?",
        "Will Miami temperature exceed 80°F on March 10, 2025?"
    ]

    for question in sample_questions:
        print(f"\n问题: {question}")
        match = weather.match_market_to_forecast(question, forecasts)

        print(f"  预测结果: {match['predicted_outcome']}")
        print(f"  置信度: {match['confidence']}%")
        print(f"  目标日期: {match['target_date']}")
        print(f"  温度范围: {match['temp_range']}")

    # 示例3: 套利分析
    print("\n" + "=" * 80)
    print("示例3: 天气套利分析")
    print("-" * 80)

    arbitrage = WeatherArbitrageEnhanced()

    sample_market = {
        'market_id': 12345,
        'question': 'Will New York temperature be above 70°F on July 4, 2025?',
        'yes_price': 0.35,  # 市场认为35%概率
        'no_price': 0.65
    }

    result = arbitrage.analyze_market(sample_market)

    print(f"\n市场: {result['question']}")
    print(f"预测: {result['prediction']['predicted_outcome']}")
    print(f"置信度: {result['prediction']['confidence']}%")

    if result['arbitrage'].get('opportunity'):
        print(f"\n[OK] 发现套利机会!")
        print(f"  方向: {result['arbitrage']['direction']}")
        print(f"  偏差: {result['arbitrage']['bias']*100:.1f}%")
        print(f"  预期ROI: {result['arbitrage']['expected_roi']:.1f}%")
        print(f"  建议仓位: {result['arbitrage']['kelly_fraction']*100:.1f}%")
    else:
        print(f"\n[SKIP] 无套利机会: {result['arbitrage']['reason']}")

    print("\n" + "=" * 80)
    print("演示完成")
    print("=" * 80)


if __name__ == "__main__":
    demo()

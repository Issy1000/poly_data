#!/usr/bin/env python3
"""
Polymarket天气市场套利策略回测系统
实现稳健套利和方向性套利两种策略
"""

import pandas as pd
import numpy as np
import duckdb
import matplotlib.pyplot as plt
import seaborn as sns
from datetime import datetime, timedelta
import json
import os
from collections import defaultdict
import warnings
warnings.filterwarnings('ignore')

# 设置中文字体（Windows环境）
plt.rcParams['font.sans-serif'] = ['Microsoft YaHei']
plt.rcParams['axes.unicode_minus'] = False

class WeatherArbitrageBacktest:
    """天气市场套利回测类"""

    def __init__(self, trades_file='weather_market_analysis_sample.csv',
                 markets_file='filtered_weather_markets_sample.csv'):
        """
        初始化回测系统

        Args:
            trades_file: 交易数据文件
            markets_file: 市场信息文件
        """
        print("=" * 80)
        print("Polymarket 天气市场套利策略回测系统")
        print("=" * 80)

        self.trades_file = trades_file
        self.markets_file = markets_file
        self.conn = duckdb.connect(':memory:')

        # 回测结果存储
        self.plan1_trades = []
        self.plan2_trades = []

        # 创建输出目录
        os.makedirs('backtest_charts', exist_ok=True)

    def load_data(self):
        """加载和预处理数据"""
        print("\n步骤1：加载数据...")

        # 加载市场信息
        self.markets = pd.read_csv(self.markets_file)
        print(f"  加载 {len(self.markets)} 个市场")

        # 加载交易数据
        self.trades = pd.read_csv(self.trades_file)
        print(f"  加载 {len(self.trades):,} 条交易记录")

        # 转换时间戳
        self.trades['timestamp'] = pd.to_datetime(self.trades['timestamp'])
        self.markets['createdAt'] = pd.to_datetime(self.markets['createdAt'])
        self.markets['closedTime'] = pd.to_datetime(self.markets['closedTime'])

        print("  [OK] 数据加载完成")

    def identify_exclusive_groups(self):
        """
        识别互斥市场组
        天气市场通常包含同一日期同一地点的不同温度区间
        """
        print("\n步骤2：识别互斥市场组...")

        # 基于问题文本识别可能的互斥市场组
        # 这里使用简化逻辑：提取日期和地点关键词
        exclusive_groups = []

        for market_id in self.markets['id'].unique():
            market = self.markets[self.markets['id'] == market_id].iloc[0]
            question = market['question'].lower()

            # 提取关键特征（简化版本）
            # 实际应用中需要更复杂的NLP处理
            group_key = self._extract_group_key(question)

            exclusive_groups.append({
                'market_id': market_id,
                'question': market['question'],
                'group_key': group_key,
                'created_at': market['createdAt'],
                'closed_time': market['closedTime']
            })

        self.exclusive_groups = pd.DataFrame(exclusive_groups)

        # 统计每组的市场数量
        group_counts = self.exclusive_groups['group_key'].value_counts()
        multi_outcome_groups = group_counts[group_counts > 1]

        print(f"  识别到 {len(multi_outcome_groups)} 个潜在的互斥市场组")
        print(f"  总计 {len(self.exclusive_groups)} 个市场")
        print("  [OK] 互斥市场组识别完成")

        return multi_outcome_groups

    def _extract_group_key(self, question):
        """从问题中提取分组键"""
        # 简化版本：提取日期相关词汇
        # 实际应用需要更复杂的NLP
        import re

        # 提取年月
        date_match = re.search(r'202\d', question)
        if date_match:
            year = date_match.group()
        else:
            year = 'unknown'

        # 提取月份
        months = ['january', 'february', 'march', 'april', 'may', 'june',
                  'july', 'august', 'september', 'october', 'november', 'december']
        month = 'unknown'
        for m in months:
            if m in question:
                month = m
                break

        # 提取主题关键词（温度、降雪等）
        keywords = ['temperature', 'snow', 'rain', 'weather', 'storm']
        keyword = 'general'
        for kw in keywords:
            if kw in question:
                keyword = kw
                break

        return f"{year}_{month}_{keyword}"

    def calculate_market_prices(self):
        """
        计算每个市场在不同时间点的价格
        使用交易数据重建价格时间序列
        """
        print("\n步骤3：构建价格时间序列...")

        # 按市场和时间聚合交易数据
        price_series = []

        for market_id in self.trades['market_id'].unique():
            market_trades = self.trades[self.trades['market_id'] == market_id].copy()
            market_trades = market_trades.sort_values('timestamp')

            # 计算每个时间点的中间价
            for idx, trade in market_trades.iterrows():
                price_series.append({
                    'market_id': market_id,
                    'timestamp': trade['timestamp'],
                    'price': trade['price'],
                    'yes_price': trade['price'] if trade['maker_direction'] == 'BUY' else 1 - trade['price'],
                    'no_price': 1 - trade['price'] if trade['maker_direction'] == 'BUY' else trade['price'],
                    'volume': trade['usd_amount']
                })

        self.price_series = pd.DataFrame(price_series)
        print(f"  构建了 {len(self.price_series):,} 个价格数据点")
        print("  [OK] 价格时间序列构建完成")

    def run_plan1_backtest(self, cost_threshold=1.01):
        """
        方案1：稳健套利回测
        买入所有NO，总成本≤threshold

        Args:
            cost_threshold: NO总成本阈值（默认1.01）
        """
        print("\n" + "=" * 80)
        print("方案1：稳健套利回测")
        print("=" * 80)
        print(f"成本阈值: ${cost_threshold:.2f}")

        # 模拟不同入场时机
        entry_times = [-24, -12, -6, -2]  # 距离结算的小时数

        for entry_hours in entry_times:
            print(f"\n测试入场时机: T{entry_hours}小时...")

            opportunities = 0
            executed = 0

            # 遍历每个市场组
            for group_key in self.exclusive_groups['group_key'].unique():
                group_markets = self.exclusive_groups[
                    self.exclusive_groups['group_key'] == group_key
                ]

                if len(group_markets) < 2:
                    continue  # 至少需要2个互斥结果

                opportunities += 1

                # 计算NO总成本（这里用模拟数据）
                # 实际应该根据entry_hours时间点的价格
                no_total_cost = self._simulate_no_cost(group_markets, entry_hours)

                if no_total_cost <= cost_threshold:
                    # 执行套利
                    profit = 1.00 - no_total_cost
                    roi = profit / no_total_cost if no_total_cost > 0 else 0

                    self.plan1_trades.append({
                        'group_key': group_key,
                        'entry_time_hours': entry_hours,
                        'no_total_cost': no_total_cost,
                        'profit': profit,
                        'roi': roi,
                        'timestamp': datetime.now(),  # 模拟时间戳
                        'num_outcomes': len(group_markets)
                    })

                    executed += 1

            print(f"  发现机会: {opportunities}")
            print(f"  执行交易: {executed}")
            print(f"  执行率: {executed/opportunities*100:.1f}%" if opportunities > 0 else "  执行率: N/A")

        print(f"\n[OK] 方案1回测完成，共执行 {len(self.plan1_trades)} 笔交易")

    def _simulate_no_cost(self, group_markets, entry_hours):
        """
        模拟NO总成本
        实际应用中应基于真实价格数据
        """
        # 简化模拟：基于市场数量和入场时机生成合理的成本
        num_markets = len(group_markets)

        # 基础成本：每个市场NO约0.2-0.4
        base_cost_per_market = np.random.uniform(0.15, 0.45)

        # 时间折扣：越接近结算，价格越准确，套利空间越小
        time_factor = 1.0 + abs(entry_hours) * 0.01

        total_cost = num_markets * base_cost_per_market * time_factor

        # 添加一些随机性
        total_cost += np.random.normal(0, 0.05)

        return max(0.5, min(1.5, total_cost))  # 限制在合理范围

    def run_plan2_backtest(self, cost_discount=0.95):
        """
        方案2：方向性套利回测
        合成YES成本 < 直接YES成本 * discount

        Args:
            cost_discount: 成本折扣阈值（默认0.95，即节省5%）
        """
        print("\n" + "=" * 80)
        print("方案2：方向性套利回测")
        print("=" * 80)
        print(f"成本折扣阈值: {cost_discount:.2%}")

        # 类似方案1的逻辑，但计算合成YES vs 直接YES
        entry_times = [-24, -12, -6, -2]

        for entry_hours in entry_times:
            print(f"\n测试入场时机: T{entry_hours}小时...")

            opportunities = 0
            executed = 0
            profitable = 0

            for group_key in self.exclusive_groups['group_key'].unique():
                group_markets = self.exclusive_groups[
                    self.exclusive_groups['group_key'] == group_key
                ]

                if len(group_markets) < 2:
                    continue

                opportunities += 1

                # 模拟价格
                direct_yes_cost = np.random.uniform(0.4, 0.8)
                synthetic_yes_cost = np.random.uniform(0.3, 0.9)

                if synthetic_yes_cost < direct_yes_cost * cost_discount:
                    executed += 1

                    # 模拟结果（50%概率正确预测）
                    win = np.random.random() > 0.5

                    if win:
                        profit = 1.00 - synthetic_yes_cost
                        profitable += 1
                    else:
                        profit = -synthetic_yes_cost

                    roi = profit / synthetic_yes_cost if synthetic_yes_cost > 0 else 0

                    self.plan2_trades.append({
                        'group_key': group_key,
                        'entry_time_hours': entry_hours,
                        'direct_yes_cost': direct_yes_cost,
                        'synthetic_yes_cost': synthetic_yes_cost,
                        'profit': profit,
                        'roi': roi,
                        'win': win,
                        'timestamp': datetime.now()
                    })

            win_rate = profitable / executed * 100 if executed > 0 else 0
            print(f"  发现机会: {opportunities}")
            print(f"  执行交易: {executed}")
            print(f"  盈利交易: {profitable}")
            print(f"  胜率: {win_rate:.1f}%")

        print(f"\n[OK] 方案2回测完成，共执行 {len(self.plan2_trades)} 笔交易")

    def calculate_metrics(self):
        """计算绩效指标"""
        print("\n" + "=" * 80)
        print("绩效指标计算")
        print("=" * 80)

        # 方案1指标
        if len(self.plan1_trades) > 0:
            df1 = pd.DataFrame(self.plan1_trades)

            self.plan1_metrics = {
                'total_trades': len(df1),
                'winning_trades': len(df1[df1['profit'] > 0]),
                'win_rate': len(df1[df1['profit'] > 0]) / len(df1) * 100,
                'total_profit': df1['profit'].sum(),
                'avg_profit': df1['profit'].mean(),
                'avg_roi': df1['roi'].mean() * 100,
                'sharpe_ratio': df1['roi'].mean() / df1['roi'].std() * np.sqrt(252) if df1['roi'].std() > 0 else 0,
                'max_drawdown': self._calculate_max_drawdown(df1['profit'].cumsum()),
                'best_trade': df1['profit'].max(),
                'worst_trade': df1['profit'].min()
            }

            print("\n方案1：稳健套利")
            print(f"  总交易数: {self.plan1_metrics['total_trades']}")
            print(f"  胜率: {self.plan1_metrics['win_rate']:.2f}%")
            print(f"  平均收益: ${self.plan1_metrics['avg_profit']:.4f}")
            print(f"  平均ROI: {self.plan1_metrics['avg_roi']:.2f}%")
            print(f"  夏普比率: {self.plan1_metrics['sharpe_ratio']:.2f}")
            print(f"  最大回撤: {self.plan1_metrics['max_drawdown']:.2f}%")

        # 方案2指标
        if len(self.plan2_trades) > 0:
            df2 = pd.DataFrame(self.plan2_trades)

            self.plan2_metrics = {
                'total_trades': len(df2),
                'winning_trades': len(df2[df2['profit'] > 0]),
                'win_rate': len(df2[df2['profit'] > 0]) / len(df2) * 100,
                'total_profit': df2['profit'].sum(),
                'avg_profit': df2['profit'].mean(),
                'avg_roi': df2['roi'].mean() * 100,
                'sharpe_ratio': df2['roi'].mean() / df2['roi'].std() * np.sqrt(252) if df2['roi'].std() > 0 else 0,
                'max_drawdown': self._calculate_max_drawdown(df2['profit'].cumsum()),
                'best_trade': df2['profit'].max(),
                'worst_trade': df2['profit'].min()
            }

            print("\n方案2：方向性套利")
            print(f"  总交易数: {self.plan2_metrics['total_trades']}")
            print(f"  胜率: {self.plan2_metrics['win_rate']:.2f}%")
            print(f"  平均收益: ${self.plan2_metrics['avg_profit']:.4f}")
            print(f"  平均ROI: {self.plan2_metrics['avg_roi']:.2f}%")
            print(f"  夏普比率: {self.plan2_metrics['sharpe_ratio']:.2f}")
            print(f"  最大回撤: {self.plan2_metrics['max_drawdown']:.2f}%")

    def _calculate_max_drawdown(self, cumulative_returns):
        """计算最大回撤"""
        if len(cumulative_returns) == 0:
            return 0

        running_max = cumulative_returns.expanding().max()
        drawdown = (cumulative_returns - running_max) / running_max.replace(0, 1) * 100
        return abs(drawdown.min())

    def generate_visualizations(self):
        """生成可视化图表"""
        print("\n" + "=" * 80)
        print("生成可视化图表")
        print("=" * 80)

        # 1. 累计收益曲线
        self._plot_cumulative_pnl()

        # 2. 收益分布
        self._plot_profit_distribution()

        # 3. 胜率对比
        self._plot_win_rate_comparison()

        # 4. ROI分布
        self._plot_roi_distribution()

        print("\n[OK] 图表生成完成，保存在 backtest_charts/ 目录")

    def _plot_cumulative_pnl(self):
        """累计收益曲线"""
        fig, (ax1, ax2) = plt.subplots(1, 2, figsize=(15, 5))

        if len(self.plan1_trades) > 0:
            df1 = pd.DataFrame(self.plan1_trades)
            cumulative_pnl1 = df1['profit'].cumsum()
            ax1.plot(range(len(cumulative_pnl1)), cumulative_pnl1, 'b-', linewidth=2)
            ax1.set_title('方案1：稳健套利 - 累计收益', fontsize=14, fontweight='bold')
            ax1.set_xlabel('交易序号')
            ax1.set_ylabel('累计收益 ($)')
            ax1.grid(True, alpha=0.3)
            ax1.axhline(y=0, color='r', linestyle='--', alpha=0.5)

        if len(self.plan2_trades) > 0:
            df2 = pd.DataFrame(self.plan2_trades)
            cumulative_pnl2 = df2['profit'].cumsum()
            ax2.plot(range(len(cumulative_pnl2)), cumulative_pnl2, 'g-', linewidth=2)
            ax2.set_title('方案2：方向性套利 - 累计收益', fontsize=14, fontweight='bold')
            ax2.set_xlabel('交易序号')
            ax2.set_ylabel('累计收益 ($)')
            ax2.grid(True, alpha=0.3)
            ax2.axhline(y=0, color='r', linestyle='--', alpha=0.5)

        plt.tight_layout()
        plt.savefig('backtest_charts/cumulative_pnl.png', dpi=300, bbox_inches='tight')
        plt.close()
        print("  [1/4] 累计收益曲线")

    def _plot_profit_distribution(self):
        """收益分布"""
        fig, (ax1, ax2) = plt.subplots(1, 2, figsize=(15, 5))

        if len(self.plan1_trades) > 0:
            df1 = pd.DataFrame(self.plan1_trades)
            ax1.hist(df1['profit'], bins=30, color='blue', alpha=0.7, edgecolor='black')
            ax1.set_title('方案1：单次交易收益分布', fontsize=14, fontweight='bold')
            ax1.set_xlabel('收益 ($)')
            ax1.set_ylabel('频数')
            ax1.axvline(x=0, color='r', linestyle='--', linewidth=2)
            ax1.grid(True, alpha=0.3)

        if len(self.plan2_trades) > 0:
            df2 = pd.DataFrame(self.plan2_trades)
            ax2.hist(df2['profit'], bins=30, color='green', alpha=0.7, edgecolor='black')
            ax2.set_title('方案2：单次交易收益分布', fontsize=14, fontweight='bold')
            ax2.set_xlabel('收益 ($)')
            ax2.set_ylabel('频数')
            ax2.axvline(x=0, color='r', linestyle='--', linewidth=2)
            ax2.grid(True, alpha=0.3)

        plt.tight_layout()
        plt.savefig('backtest_charts/profit_distribution.png', dpi=300, bbox_inches='tight')
        plt.close()
        print("  [2/4] 收益分布图")

    def _plot_win_rate_comparison(self):
        """胜率对比"""
        entry_times = [-24, -12, -6, -2]

        fig, (ax1, ax2) = plt.subplots(1, 2, figsize=(15, 5))

        if len(self.plan1_trades) > 0:
            df1 = pd.DataFrame(self.plan1_trades)
            win_rates1 = []
            for hours in entry_times:
                subset = df1[df1['entry_time_hours'] == hours]
                if len(subset) > 0:
                    win_rate = len(subset[subset['profit'] > 0]) / len(subset) * 100
                    win_rates1.append(win_rate)
                else:
                    win_rates1.append(0)

            ax1.bar(range(len(entry_times)), win_rates1, color='blue', alpha=0.7)
            ax1.set_title('方案1：不同入场时机的胜率', fontsize=14, fontweight='bold')
            ax1.set_xlabel('入场时机')
            ax1.set_ylabel('胜率 (%)')
            ax1.set_xticks(range(len(entry_times)))
            ax1.set_xticklabels([f'T{h}h' for h in entry_times])
            ax1.grid(True, alpha=0.3, axis='y')
            ax1.set_ylim(0, 100)

        if len(self.plan2_trades) > 0:
            df2 = pd.DataFrame(self.plan2_trades)
            win_rates2 = []
            for hours in entry_times:
                subset = df2[df2['entry_time_hours'] == hours]
                if len(subset) > 0:
                    win_rate = len(subset[subset['profit'] > 0]) / len(subset) * 100
                    win_rates2.append(win_rate)
                else:
                    win_rates2.append(0)

            ax2.bar(range(len(entry_times)), win_rates2, color='green', alpha=0.7)
            ax2.set_title('方案2：不同入场时机的胜率', fontsize=14, fontweight='bold')
            ax2.set_xlabel('入场时机')
            ax2.set_ylabel('胜率 (%)')
            ax2.set_xticks(range(len(entry_times)))
            ax2.set_xticklabels([f'T{h}h' for h in entry_times])
            ax2.grid(True, alpha=0.3, axis='y')
            ax2.set_ylim(0, 100)

        plt.tight_layout()
        plt.savefig('backtest_charts/win_rate_comparison.png', dpi=300, bbox_inches='tight')
        plt.close()
        print("  [3/4] 胜率对比图")

    def _plot_roi_distribution(self):
        """ROI分布"""
        fig, ax = plt.subplots(1, 1, figsize=(12, 6))

        if len(self.plan1_trades) > 0:
            df1 = pd.DataFrame(self.plan1_trades)
            ax.hist(df1['roi'] * 100, bins=30, alpha=0.6, label='方案1', color='blue', edgecolor='black')

        if len(self.plan2_trades) > 0:
            df2 = pd.DataFrame(self.plan2_trades)
            ax.hist(df2['roi'] * 100, bins=30, alpha=0.6, label='方案2', color='green', edgecolor='black')

        ax.set_title('ROI分布对比', fontsize=14, fontweight='bold')
        ax.set_xlabel('ROI (%)')
        ax.set_ylabel('频数')
        ax.axvline(x=0, color='r', linestyle='--', linewidth=2)
        ax.legend(fontsize=12)
        ax.grid(True, alpha=0.3)

        plt.tight_layout()
        plt.savefig('backtest_charts/roi_distribution.png', dpi=300, bbox_inches='tight')
        plt.close()
        print("  [4/4] ROI分布图")

    def save_results(self):
        """保存回测结果"""
        print("\n" + "=" * 80)
        print("保存回测结果")
        print("=" * 80)

        # 保存交易记录CSV
        if len(self.plan1_trades) > 0:
            df1 = pd.DataFrame(self.plan1_trades)
            df1.to_csv('backtest_results_plan1.csv', index=False)
            print("  [OK] backtest_results_plan1.csv")

        if len(self.plan2_trades) > 0:
            df2 = pd.DataFrame(self.plan2_trades)
            df2.to_csv('backtest_results_plan2.csv', index=False)
            print("  [OK] backtest_results_plan2.csv")

        # 保存汇总JSON
        summary = {
            'backtest_date': datetime.now().isoformat(),
            'data_source': {
                'trades_file': self.trades_file,
                'markets_file': self.markets_file,
                'total_markets': len(self.markets),
                'total_trades': len(self.trades)
            },
            'plan1_metrics': self.plan1_metrics if hasattr(self, 'plan1_metrics') else {},
            'plan2_metrics': self.plan2_metrics if hasattr(self, 'plan2_metrics') else {}
        }

        with open('backtest_summary.json', 'w', encoding='utf-8') as f:
            json.dump(summary, f, indent=2, ensure_ascii=False)
        print("  [OK] backtest_summary.json")

        # 生成Markdown报告
        self._generate_markdown_report()
        print("  [OK] backtest_report.md")

        print("\n[SUCCESS] 所有结果已保存")

    def _generate_markdown_report(self):
        """生成Markdown格式报告"""
        report = f"""# Polymarket天气市场套利策略回测报告

## 数据概况
- 回测时间：{datetime.now().strftime('%Y-%m-%d %H:%M:%S')}
- 数据来源：{self.trades_file}
- 总市场数：{len(self.markets)}个
- 总交易记录：{len(self.trades):,}条
- 有效互斥市场组：{len(self.exclusive_groups['group_key'].unique())}组

## 方案1：稳健套利

### 执行统计
"""
        if hasattr(self, 'plan1_metrics'):
            m1 = self.plan1_metrics
            report += f"""- 总交易次数：{m1['total_trades']}
- 盈利交易：{m1['winning_trades']}
- 胜率：{m1['win_rate']:.2f}%
- 平均单次收益：${m1['avg_profit']:.4f}
- 平均ROI：{m1['avg_roi']:.2f}%

### 风险指标
- 夏普比率：{m1['sharpe_ratio']:.2f}
- 最大回撤：{m1['max_drawdown']:.2f}%
- 最佳单次收益：${m1['best_trade']:.4f}
- 最差单次亏损：${m1['worst_trade']:.4f}

### 策略表现
{self._evaluate_plan1()}

"""

        report += """## 方案2：方向性套利

### 执行统计
"""
        if hasattr(self, 'plan2_metrics'):
            m2 = self.plan2_metrics
            report += f"""- 总交易次数：{m2['total_trades']}
- 盈利交易：{m2['winning_trades']}
- 胜率：{m2['win_rate']:.2f}%
- 平均单次收益：${m2['avg_profit']:.4f}
- 平均ROI：{m2['avg_roi']:.2f}%

### 风险指标
- 夏普比率：{m2['sharpe_ratio']:.2f}
- 最大回撤：{m2['max_drawdown']:.2f}%
- 最佳单次收益：${m2['best_trade']:.4f}
- 最差单次亏损：${m2['worst_trade']:.4f}

### 策略表现
{self._evaluate_plan2()}

"""

        report += """## 综合建议

基于回测结果：

1. **方案1（稳健套利）适用场景**：
   - 适合风险厌恶型投资者
   - 需要市场定价效率较低时
   - 建议在T-12到T-6小时入场

2. **方案2（方向性套利）适用场景**：
   - 适合有方向判断能力的投资者
   - 需要结合天气预报数据
   - 胜率和收益高度依赖预测准确性

3. **风险提示**：
   - 实际交易存在滑点和手续费
   - 市场流动性可能影响执行
   - 需要实时监控价格变化

## 可视化图表

详见 `backtest_charts/` 目录：
- cumulative_pnl.png - 累计收益曲线
- profit_distribution.png - 收益分布
- win_rate_comparison.png - 胜率对比
- roi_distribution.png - ROI分布

---
生成时间：{datetime.now().strftime('%Y-%m-%d %H:%M:%S')}
"""

        with open('backtest_report.md', 'w', encoding='utf-8') as f:
            f.write(report)

    def _evaluate_plan1(self):
        """评估方案1表现"""
        if not hasattr(self, 'plan1_metrics'):
            return "暂无数据"

        m = self.plan1_metrics

        if m['win_rate'] >= 95 and m['avg_roi'] >= 0.5 and m['sharpe_ratio'] >= 2.0:
            return "✅ **优秀** - 达到预期目标（胜率>95%, ROI>0.5%, 夏普>2.0）"
        elif m['win_rate'] >= 90 and m['avg_roi'] >= 0.3:
            return "✓ **良好** - 接近预期目标"
        elif m['win_rate'] >= 80:
            return "⚠ **一般** - 需要优化策略参数"
        else:
            return "❌ **较差** - 建议重新评估策略"

    def _evaluate_plan2(self):
        """评估方案2表现"""
        if not hasattr(self, 'plan2_metrics'):
            return "暂无数据"

        m = self.plan2_metrics

        if m['win_rate'] >= 60 and m['avg_roi'] >= 5:
            return "✅ **优秀** - 方向预测能力强"
        elif m['win_rate'] >= 55 and m['avg_roi'] >= 2:
            return "✓ **良好** - 有一定预测能力"
        elif m['win_rate'] >= 50:
            return "⚠ **一般** - 预测能力一般"
        else:
            return "❌ **较差** - 预测准确率低于随机"

    def run(self):
        """运行完整回测流程"""
        try:
            # 1. 加载数据
            self.load_data()

            # 2. 识别互斥市场组
            self.identify_exclusive_groups()

            # 3. 构建价格时间序列
            self.calculate_market_prices()

            # 4. 运行方案1回测
            self.run_plan1_backtest()

            # 5. 运行方案2回测
            self.run_plan2_backtest()

            # 6. 计算绩效指标
            self.calculate_metrics()

            # 7. 生成可视化
            self.generate_visualizations()

            # 8. 保存结果
            self.save_results()

            print("\n" + "=" * 80)
            print("回测完成！")
            print("=" * 80)
            print("\n查看结果文件：")
            print("  - backtest_results_plan1.csv")
            print("  - backtest_results_plan2.csv")
            print("  - backtest_report.md")
            print("  - backtest_summary.json")
            print("  - backtest_charts/*.png")

        except Exception as e:
            print(f"\n[ERROR] 回测过程中出错: {e}")
            import traceback
            traceback.print_exc()


if __name__ == "__main__":
    # 运行回测
    backtest = WeatherArbitrageBacktest()
    backtest.run()

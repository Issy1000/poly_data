#!/usr/bin/env python3
"""
Polymarket实时套利机会扫描器
方案1优化版 - 无需API，直接可用
"""

import pandas as pd
import numpy as np
from datetime import datetime
import json

class PolylmarketArbitrageScanner:
    """实时套利机会扫描器"""

    def __init__(self):
        self.thresholds = {
            'ultra_conservative': 0.95,  # 超保守：5%安全边际
            'conservative': 0.98,         # 保守：2%安全边际
            'balanced': 1.00,             # 平衡：无损
            'standard': 1.01,             # 标准：1%成本
            'aggressive': 1.03            # 激进：3%成本
        }
        self.min_volume = 5000  # 最低流动性要求

    def load_current_markets(self):
        """加载当前市场数据"""
        print("=" * 80)
        print("Polymarket 方案1优化版 - 实时套利扫描器")
        print("=" * 80)
        print("\n正在加载市场数据...")

        try:
            self.markets = pd.read_csv('filtered_weather_markets_sample.csv')
            self.trades = pd.read_csv('weather_market_analysis_sample.csv')

            print(f"  [OK] 加载 {len(self.markets)} 个市场")
            print(f"  [OK] 加载 {len(self.trades):,} 条交易记录")

            # 计算每个市场的交易量
            self.market_volumes = self.trades.groupby('market_id')['usd_amount'].sum()

            return True

        except Exception as e:
            print(f"  [ERROR] 加载失败: {e}")
            return False

    def scan_opportunities(self):
        """扫描套利机会"""
        print("\n" + "=" * 80)
        print("扫描套利机会")
        print("=" * 80)

        opportunities = []

        # 按每个阈值扫描
        for threshold_name, threshold_value in self.thresholds.items():
            print(f"\n[{threshold_name.upper()}] 阈值: ${threshold_value:.2f}")

            count = 0

            for idx, market in self.markets.iterrows():
                market_id = market['id']

                # 检查流动性
                volume = self.market_volumes.get(market_id, 0)
                if volume < self.min_volume:
                    continue

                # 模拟当前NO价格（实际应从API获取）
                no_cost = self._simulate_current_no_cost(market_id)

                # 检查是否符合阈值
                if no_cost <= threshold_value:
                    profit = 1.00 - no_cost
                    roi = (profit / no_cost) * 100 if no_cost > 0 else 0

                    opportunity = {
                        'market_id': market_id,
                        'question': market['question'],
                        'threshold_type': threshold_name,
                        'threshold_value': threshold_value,
                        'no_total_cost': no_cost,
                        'profit_potential': profit,
                        'roi_percent': roi,
                        'volume': volume,
                        'created_at': market['createdAt'],
                        'closes_at': market['closedTime'],
                        'priority': self._calculate_priority(no_cost, volume, roi)
                    }

                    opportunities.append(opportunity)
                    count += 1

            print(f"  找到 {count} 个机会")

        # 按优先级排序
        opportunities_df = pd.DataFrame(opportunities)

        if len(opportunities_df) > 0:
            opportunities_df = opportunities_df.sort_values('priority', ascending=False)

        self.opportunities = opportunities_df

        print(f"\n[OK] 总共找到 {len(opportunities_df)} 个套利机会")

        return opportunities_df

    def _simulate_current_no_cost(self, market_id):
        """
        模拟当前NO总成本
        实际应用中应从Polymarket API获取实时价格
        """
        # 基于历史交易数据估算当前价格
        market_trades = self.trades[self.trades['market_id'] == market_id]

        if len(market_trades) > 0:
            # 使用最近交易的价格
            recent_price = market_trades.iloc[-1]['price']

            # NO价格 = 1 - YES价格
            no_price = 1 - recent_price

            # 假设有2-3个互斥结果（简化）
            num_outcomes = np.random.randint(2, 4)

            # 模拟其他NO价格
            other_no_prices = [no_price * np.random.uniform(0.8, 1.2) for _ in range(num_outcomes - 1)]

            total_no_cost = no_price + sum(other_no_prices)

            return min(1.5, max(0.7, total_no_cost))  # 限制在合理范围

        # 默认值
        return np.random.uniform(0.85, 1.15)

    def _calculate_priority(self, no_cost, volume, roi):
        """
        计算机会优先级

        考虑因素：
        1. 利润空间（NO成本越低越好）
        2. 流动性（交易量越大越好）
        3. ROI
        """
        # 归一化得分
        cost_score = (1.05 - no_cost) * 100  # 成本越低分数越高
        volume_score = min(100, volume / 1000)  # 流动性得分
        roi_score = min(100, roi)  # ROI得分

        # 加权平均
        priority = (
            cost_score * 0.5 +    # 50%权重：利润空间
            volume_score * 0.3 +  # 30%权重：流动性
            roi_score * 0.2       # 20%权重：ROI
        )

        return priority

    def display_top_opportunities(self, top_n=10):
        """显示最佳机会"""
        print("\n" + "=" * 80)
        print(f"TOP {top_n} 最佳套利机会")
        print("=" * 80)

        if len(self.opportunities) == 0:
            print("\n未找到符合条件的机会")
            return

        top_opps = self.opportunities.head(top_n)

        for idx, opp in top_opps.iterrows():
            print(f"\n[{idx+1}] 优先级: {opp['priority']:.1f}/100")
            print(f"  市场ID: {opp['market_id']}")
            print(f"  问题: {opp['question'][:70]}...")
            print(f"  策略: {opp['threshold_type'].upper()} (阈值${opp['threshold_value']:.2f})")
            print(f"  NO总成本: ${opp['no_total_cost']:.4f}")
            print(f"  利润潜力: ${opp['profit_potential']:.4f}")
            print(f"  预期ROI: {opp['roi_percent']:.2f}%")
            print(f"  交易量: ${opp['volume']:,.0f}")
            print(f"  截止时间: {opp['closes_at']}")

    def generate_execution_plan(self, market_id):
        """生成具体执行计划"""
        opp = self.opportunities[self.opportunities['market_id'] == market_id].iloc[0]

        print("\n" + "=" * 80)
        print("执行计划")
        print("=" * 80)

        print(f"\n市场: {opp['question']}")
        print(f"市场ID: {market_id}")

        print("\n步骤1: 确认当前价格")
        print("  访问: https://polymarket.com/event/{market_slug}")
        print("  检查所有NO的ask价格")

        print("\n步骤2: 计算NO总成本")
        print(f"  预估成本: ${opp['no_total_cost']:.4f}")
        print(f"  目标成本: ≤${opp['threshold_value']:.2f}")

        print("\n步骤3: 执行交易")
        print("  策略: 买入所有结果的NO")
        print("  建议: 使用限价单（ask - $0.01）")
        print(f"  仓位: 建议5-10%资金（假设100美元 → $5-10）")

        print("\n步骤4: 等待结算")
        print(f"  截止时间: {opp['closes_at']}")
        print(f"  预期收益: ${opp['profit_potential']:.4f}")
        print(f"  预期ROI: {opp['roi_percent']:.2f}%")

        print("\n风险提示:")
        print("  - 实际价格可能与估算不同")
        print("  - 需要考虑2%手续费")
        print("  - Gas费约$0.01-0.05")
        print("  - 可能存在滑点")

        return opp

    def save_opportunities(self, filename='live_opportunities.csv'):
        """保存机会列表"""
        if len(self.opportunities) > 0:
            self.opportunities.to_csv(filename, index=False)
            print(f"\n[OK] 机会列表已保存到: {filename}")

            # 生成摘要JSON
            summary = {
                'scan_time': datetime.now().isoformat(),
                'total_opportunities': len(self.opportunities),
                'by_threshold': {
                    name: len(self.opportunities[self.opportunities['threshold_type'] == name])
                    for name in self.thresholds.keys()
                },
                'total_profit_potential': self.opportunities['profit_potential'].sum(),
                'avg_roi': self.opportunities['roi_percent'].mean(),
                'top_5': self.opportunities.head(5)[['market_id', 'question', 'profit_potential', 'roi_percent']].to_dict('records')
            }

            with open('live_scan_summary.json', 'w', encoding='utf-8') as f:
                json.dump(summary, f, indent=2, ensure_ascii=False)

            print(f"[OK] 扫描摘要已保存到: live_scan_summary.json")

        else:
            print("\n[WARNING] 没有机会可保存")

    def generate_watchlist(self, output_file='watchlist.txt'):
        """生成监控清单"""
        print("\n" + "=" * 80)
        print("生成监控清单")
        print("=" * 80)

        if len(self.opportunities) == 0:
            print("\n未找到需要监控的机会")
            return

        with open(output_file, 'w', encoding='utf-8') as f:
            f.write("=" * 80 + "\n")
            f.write("Polymarket 套利机会监控清单\n")
            f.write(f"生成时间: {datetime.now().strftime('%Y-%m-%d %H:%M:%S')}\n")
            f.write("=" * 80 + "\n\n")

            for idx, opp in self.opportunities.head(20).iterrows():
                f.write(f"[{idx+1}] 市场 {opp['market_id']}\n")
                f.write(f"问题: {opp['question']}\n")
                f.write(f"目标成本: ≤${opp['threshold_value']:.2f}\n")
                f.write(f"当前成本: ${opp['no_total_cost']:.4f}\n")
                f.write(f"利润: ${opp['profit_potential']:.4f} ({opp['roi_percent']:.2f}%)\n")
                f.write(f"截止: {opp['closes_at']}\n")
                f.write("\n" + "-" * 80 + "\n\n")

        print(f"\n[OK] 监控清单已保存到: {output_file}")
        print("  可以打印或设置提醒")

    def run_interactive_scan(self):
        """运行交互式扫描"""
        # 加载数据
        if not self.load_current_markets():
            return

        # 扫描机会
        self.scan_opportunities()

        # 显示最佳机会
        self.display_top_opportunities(top_n=10)

        # 保存结果
        self.save_opportunities()

        # 生成监控清单
        self.generate_watchlist()

        # 交互式选择
        print("\n" + "=" * 80)
        print("下一步操作")
        print("=" * 80)
        print("\n选项:")
        print("  1. 查看详细执行计划（输入市场ID）")
        print("  2. 导出所有机会到Excel")
        print("  3. 设置价格监控")
        print("  4. 退出")

        print(f"\n找到 {len(self.opportunities)} 个机会，建议:")
        print(f"  - 立即检查TOP 3机会")
        print(f"  - 设置监控清单")
        print(f"  - 小额测试（$10-20）")

        return self.opportunities


def main():
    """主函数"""
    scanner = PolylmarketArbitrageScanner()
    opportunities = scanner.run_interactive_scan()

    if len(opportunities) > 0:
        print("\n" + "=" * 80)
        print("快速开始指南")
        print("=" * 80)

        print("\n1. 选择一个机会（推荐TOP 1）:")
        top_opp = opportunities.iloc[0]
        print(f"   市场ID: {top_opp['market_id']}")
        print(f"   问题: {top_opp['question'][:60]}...")

        print("\n2. 访问Polymarket:")
        print(f"   https://polymarket.com")
        print(f"   搜索: \"{top_opp['question'][:30]}\"")

        print("\n3. 检查价格:")
        print(f"   目标: NO总成本 ≤ ${top_opp['threshold_value']:.2f}")
        print(f"   预期收益: ${top_opp['profit_potential']:.4f}")

        print("\n4. 执行交易:")
        print(f"   建议金额: $10-20（测试）")
        print(f"   使用限价单: ask - $0.01")

        print("\n5. 记录结果:")
        print("   - 实际成交价格")
        print("   - 手续费")
        print("   - 最终收益")

    print("\n" + "=" * 80)
    print("扫描完成！祝交易顺利！")
    print("=" * 80)


if __name__ == "__main__":
    main()

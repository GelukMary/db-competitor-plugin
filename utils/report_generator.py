"""
报告生成器模块
生成日报、周报等分析报告
"""

from datetime import datetime, timedelta
from typing import List, Dict, Optional
import json


class ReportGenerator:
    """竞品分析报告生成器"""
    
    VENDOR_NAMES = {
        "dameng": "达梦数据库",
        "kingbase": "人大金仓",
        "xugu": "虚谷伟业"
    }
    
    def __init__(self):
        pass
    
    def generate_daily(self, data: Dict) -> str:
        """
        生成每日分析报告
        
        Args:
            data: 采集的数据
        
        Returns:
            Markdown格式的报告
        """
        report_date = datetime.now().strftime("%Y年%m月%d日")
        
        report = f"""# 国产数据库竞品分析日报

**报告日期**: {report_date}  
**数据采集时间**: {data.get('collect_time', 'N/A')}

---

## 一、执行摘要

"""
        # 生成摘要
        news_count = sum(len(v.get('news', [])) for v in data.get('official_news', []))
        bidding_count = len(data.get('bidding_info', []))
        
        report += f"""本日共采集 **{news_count}** 条官网动态、**{bidding_count}** 条招标信息。

"""
        
        # 官网动态部分
        report += "## 二、官网动态\n\n"
        
        for vendor_data in data.get('official_news', []):
            vendor_name = vendor_data.get('vendor', '未知')
            news_list = vendor_data.get('news', [])
            
            report += f"### {vendor_name}\n\n"
            
            if news_list:
                for news in news_list[:5]:  # 每个厂商最多显示5条
                    title = news.get('title', '')
                    date = news.get('date', '')
                    url = news.get('url', '')
                    report += f"- **{title}** ({date})\n"
                report += "\n"
            else:
                report += "暂无新动态\n\n"
        
        # 招投标信息部分
        report += "## 三、招投标信息\n\n"
        
        bidding_info = data.get('bidding_info', [])
        if bidding_info:
            # 按厂商分类
            by_vendor = {}
            for item in bidding_info:
                vendor = item.get('vendor', 'unknown')
                if vendor not in by_vendor:
                    by_vendor[vendor] = []
                by_vendor[vendor].append(item)
            
            # 统计表格
            report += "### 招标统计\n\n"
            report += "| 厂商 | 相关公告数 | 中标公告 | 预估金额(万元) |\n"
            report += "|------|-----------|---------|---------------|\n"
            
            for vendor, items in by_vendor.items():
                vendor_name = self.VENDOR_NAMES.get(vendor, vendor)
                total = len(items)
                winning = sum(1 for i in items if i.get('notice_type') == 'winning')
                amount = sum(i.get('amount', 0) or 0 for i in items)
                report += f"| {vendor_name} | {total} | {winning} | {amount:.1f} |\n"
            
            report += "\n### 重点项目\n\n"
            
            # 列出金额最大的几个项目
            sorted_bidding = sorted(
                [b for b in bidding_info if b.get('amount')],
                key=lambda x: x.get('amount', 0),
                reverse=True
            )
            
            for item in sorted_bidding[:10]:
                title = item.get('title', '')[:50]
                amount = item.get('amount', 0)
                buyer = item.get('buyer', '')
                vendor = self.VENDOR_NAMES.get(item.get('vendor', ''), '')
                report += f"- **{title}...** - {amount}万元 ({buyer})\n"
            
            if not sorted_bidding:
                report += "暂无金额信息的项目\n"
        else:
            report += "暂无招标信息\n"
        
        report += "\n"
        
        # 社区排名部分
        report += "## 四、社区热度\n\n"
        
        ranking_data = data.get('community_ranking', {})
        target_rankings = ranking_data.get('target_rankings', [])
        
        if target_rankings:
            report += "### 墨天轮排名\n\n"
            report += "| 产品 | 当前排名 | 得分 |\n"
            report += "|------|---------|------|\n"
            
            for item in target_rankings:
                name = item.get('name', '')
                rank = item.get('rank', 'N/A')
                score = item.get('score', 'N/A')
                report += f"| {name} | {rank} | {score} |\n"
        else:
            report += "暂无排名数据\n"
        
        report += "\n"
        
        # 错误信息
        errors = data.get('errors', [])
        if errors:
            report += "## 五、采集异常\n\n"
            for error in errors:
                report += f"- ⚠️ {error}\n"
            report += "\n"
        
        # 结束
        report += f"""---

*报告由国产数据库竞品分析插件自动生成*  
*生成时间: {datetime.now().strftime('%Y-%m-%d %H:%M:%S')}*
"""
        
        return report
    
    def generate_weekly(self, data: List[Dict]) -> str:
        """
        生成每周分析报告
        
        Args:
            data: 一周的数据列表
        
        Returns:
            Markdown格式的周报
        """
        end_date = datetime.now()
        start_date = end_date - timedelta(days=7)
        
        report = f"""# 国产数据库竞品分析周报

**报告周期**: {start_date.strftime('%Y/%m/%d')} - {end_date.strftime('%Y/%m/%d')}

---

## 一、本周概览

"""
        
        # 统计汇总
        total_news = 0
        total_bidding = 0
        vendor_bidding = {"dameng": 0, "kingbase": 0, "xugu": 0}
        vendor_amount = {"dameng": 0.0, "kingbase": 0.0, "xugu": 0.0}
        
        for day_data in data:
            for vendor_data in day_data.get('official_news', []):
                total_news += len(vendor_data.get('news', []))
            
            for bidding in day_data.get('bidding_info', []):
                total_bidding += 1
                vendor = bidding.get('vendor', '')
                if vendor in vendor_bidding:
                    vendor_bidding[vendor] += 1
                    vendor_amount[vendor] += bidding.get('amount', 0) or 0
        
        report += f"""### 数据统计

- 官网动态: **{total_news}** 条
- 招标信息: **{total_bidding}** 条

### 厂商招标对比

| 厂商 | 相关公告数 | 预估总金额(万元) | 市场份额估算 |
|------|-----------|-----------------|-------------|
"""
        
        total_amount = sum(vendor_amount.values())
        for vendor, count in vendor_bidding.items():
            name = self.VENDOR_NAMES.get(vendor, vendor)
            amount = vendor_amount[vendor]
            share = (amount / total_amount * 100) if total_amount > 0 else 0
            report += f"| {name} | {count} | {amount:.1f} | {share:.1f}% |\n"
        
        report += "\n"
        
        # 趋势分析
        report += """## 二、市场趋势分析

### 观察要点

1. **达梦数据库**: 作为上市公司，在政务和金融领域持续保持领先地位
2. **人大金仓**: 凭借央企背景，在政务云和国企市场有稳定份额
3. **虚谷伟业**: 规模相对较小，聚焦细分市场

### 行业动态

*（基于本周采集数据分析）*

---

"""
        
        # 建议
        report += """## 三、竞争策略建议

1. 持续关注头部厂商的产品更新和市场动作
2. 跟踪重点行业（政务、金融、能源）的招标趋势
3. 监控技术社区的用户反馈和痛点

---

*报告由国产数据库竞品分析插件自动生成*
"""
        
        return report
    
    def calculate_market_share(self, bidding_data: List[Dict]) -> Dict:
        """
        基于招标数据估算市场份额
        
        Args:
            bidding_data: 招标数据列表
        
        Returns:
            市场份额分析结果
        """
        result = {
            "analysis_time": datetime.now().isoformat(),
            "data_period": "近30天",
            "by_vendor": {},
            "by_industry": {},
            "total_projects": 0,
            "total_amount": 0
        }
        
        vendor_stats = {}
        industry_stats = {}
        
        for item in bidding_data:
            vendor = item.get('vendor', 'unknown')
            amount = item.get('amount', 0) or 0
            buyer = item.get('buyer', '')
            
            # 厂商统计
            if vendor not in vendor_stats:
                vendor_stats[vendor] = {"count": 0, "amount": 0, "projects": []}
            vendor_stats[vendor]["count"] += 1
            vendor_stats[vendor]["amount"] += amount
            if len(vendor_stats[vendor]["projects"]) < 5:
                vendor_stats[vendor]["projects"].append(item.get('title', ''))
            
            # 行业分类（基于采购单位关键词）
            industry = self._classify_industry(buyer)
            if industry not in industry_stats:
                industry_stats[industry] = {"count": 0, "amount": 0}
            industry_stats[industry]["count"] += 1
            industry_stats[industry]["amount"] += amount
            
            result["total_projects"] += 1
            result["total_amount"] += amount
        
        # 计算份额
        for vendor, stats in vendor_stats.items():
            result["by_vendor"][self.VENDOR_NAMES.get(vendor, vendor)] = {
                "project_count": stats["count"],
                "total_amount": stats["amount"],
                "share_by_count": (stats["count"] / result["total_projects"] * 100) if result["total_projects"] > 0 else 0,
                "share_by_amount": (stats["amount"] / result["total_amount"] * 100) if result["total_amount"] > 0 else 0,
                "sample_projects": stats["projects"]
            }
        
        result["by_industry"] = industry_stats
        
        return result
    
    def _classify_industry(self, buyer: str) -> str:
        """根据采购单位分类行业"""
        if not buyer:
            return "其他"
        
        keywords = {
            "政务": ["政府", "政务", "机关", "委员会", "局", "厅", "办公室", "大数据中心"],
            "金融": ["银行", "保险", "证券", "金融", "基金"],
            "能源": ["电力", "电网", "能源", "石油", "石化", "煤炭"],
            "交通": ["交通", "铁路", "航空", "港口", "公路"],
            "医疗": ["医院", "卫生", "医疗", "健康"],
            "教育": ["大学", "学院", "学校", "教育"],
            "通信": ["电信", "移动", "联通", "通信"]
        }
        
        for industry, kws in keywords.items():
            if any(kw in buyer for kw in kws):
                return industry
        
        return "其他"
    
    def format_for_knowledge_base(self, data: Dict) -> Dict:
        """
        格式化数据用于导入知识库
        
        Args:
            data: 原始数据
        
        Returns:
            适合知识库导入的格式
        """
        kb_data = {
            "type": "competitor_analysis",
            "date": datetime.now().isoformat(),
            "vendors": [],
            "bidding_summary": {},
            "key_insights": []
        }
        
        # 处理官网数据
        for vendor_data in data.get('official_news', []):
            vendor_entry = {
                "name": vendor_data.get('vendor'),
                "latest_news": vendor_data.get('news', [])[:5],
                "news_count": len(vendor_data.get('news', []))
            }
            kb_data["vendors"].append(vendor_entry)
        
        # 处理招标数据
        bidding_info = data.get('bidding_info', [])
        kb_data["bidding_summary"] = {
            "total": len(bidding_info),
            "by_vendor": {}
        }
        
        for item in bidding_info:
            vendor = item.get('vendor', 'unknown')
            if vendor not in kb_data["bidding_summary"]["by_vendor"]:
                kb_data["bidding_summary"]["by_vendor"][vendor] = 0
            kb_data["bidding_summary"]["by_vendor"][vendor] += 1
        
        return kb_data


# 独立测试
if __name__ == "__main__":
    generator = ReportGenerator()
    
    # 模拟数据
    test_data = {
        "collect_time": datetime.now().isoformat(),
        "official_news": [
            {
                "vendor": "达梦数据库",
                "news": [
                    {"title": "达梦数据库与某银行达成战略合作", "date": "2024-01-15"},
                    {"title": "DM8新版本发布", "date": "2024-01-14"}
                ]
            }
        ],
        "bidding_info": [
            {"title": "某省政务云数据库采购", "vendor": "dameng", "amount": 580, "buyer": "某省大数据局"}
        ],
        "community_ranking": {
            "target_rankings": [
                {"name": "达梦", "rank": "1", "score": "95.2"}
            ]
        },
        "errors": []
    }
    
    report = generator.generate_daily(test_data)
    print(report)

"""
国产数据库竞品分析爬虫插件 - Coze Plugin
MVP版本 v1.0

支持厂商：达梦、人大金仓、虚谷伟业
数据源：官网动态、政府采购网、墨天轮社区
"""

import json
from datetime import datetime
from typing import Optional
from crawlers.official_sites_v3 import OfficialSiteCrawlerV3 as OfficialSiteCrawler
from crawlers.bidding import BiddingCrawler
from crawlers.modb import MoDBCrawler
from utils.report_generator import ReportGenerator
from utils.data_store import DataStore


class DBCompetitorPlugin:
    """国产数据库竞品分析插件主类"""
    
    def __init__(self):
        self.official_crawler = OfficialSiteCrawler()
        self.bidding_crawler = BiddingCrawler()
        self.modb_crawler = MoDBCrawler()
        self.report_generator = ReportGenerator()
        self.data_store = DataStore()
    
    def collect_all_data(self) -> dict:
        """
        采集所有数据源
        Coze调用入口1:全量数据采集
        """
        result = {
            "collect_time": datetime.now().isoformat(),
            "official_news": [],
            "bidding_info": [],
            "community_ranking": [],
            "errors": []
        }
        
        # 1. 采集官网动态
        try:
            result["official_news"] = self.official_crawler.crawl_all()
        except Exception as e:
            result["errors"].append(f"官网采集失败: {str(e)}")
        
        # 2. 采集招标信息
        try:
            result["bidding_info"] = self.bidding_crawler.crawl_recent(days=7)
        except Exception as e:
            result["errors"].append(f"招标采集失败: {str(e)}")
        
        # 3. 采集墨天轮排名
        try:
            result["community_ranking"] = self.modb_crawler.get_ranking()
        except Exception as e:
            result["errors"].append(f"社区采集失败: {str(e)}")
        
        # 存储数据
        self.data_store.save(result)
        
        return result
    
    def get_vendor_news(self, vendor: str) -> dict:
        """
        获取指定厂商的最新动态
        Coze调用入口2:单厂商查询
        
        Args:
            vendor: 厂商名称 (dameng/kingbase/xugu)
        """
        return self.official_crawler.crawl_vendor(vendor)
    
    def search_bidding(self, keyword: str, days: int = 30) -> list:
        """
        搜索招标信息
        Coze调用入口3:招标搜索
        
        Args:
            keyword: 搜索关键词
            days: 搜索最近N天
        """
        return self.bidding_crawler.search(keyword, days)
    
    def generate_daily_report(self) -> str:
        """
        生成每日竞品分析报告
        Coze调用入口4:报告生成
        """
        # 先采集数据
        data = self.collect_all_data()
        # 生成报告
        report = self.report_generator.generate_daily(data)
        return report
    
    def generate_weekly_report(self) -> str:
        """
        生成每周竞品分析报告
        Coze调用入口5:周报生成
        """
        data = self.data_store.get_week_data()
        report = self.report_generator.generate_weekly(data)
        return report
    
    def get_market_share_estimate(self) -> dict:
        """
        基于招标数据估算市场份额
        Coze调用入口6:市场份额分析
        """
        bidding_data = self.data_store.get_all_bidding()
        return self.report_generator.calculate_market_share(bidding_data)


# ============ Coze Plugin API 接口定义 ============

def coze_collect_data() -> str:
    """
    [Coze插件接口] 采集所有竞品数据
    
    Returns:
        JSON格式的采集结果
    """
    plugin = DBCompetitorPlugin()
    result = plugin.collect_all_data()
    return json.dumps(result, ensure_ascii=False, indent=2)


def coze_get_vendor_info(vendor: str) -> str:
    """
    [Coze插件接口] 获取指定厂商信息
    
    Args:
        vendor: 厂商标识 (dameng/kingbase/xugu)
    
    Returns:
        JSON格式的厂商信息
    """
    plugin = DBCompetitorPlugin()
    result = plugin.get_vendor_news(vendor)
    return json.dumps(result, ensure_ascii=False, indent=2)


def coze_search_bidding(keyword: str, days: int = 30) -> str:
    """
    [Coze插件接口] 搜索招标信息
    
    Args:
        keyword: 搜索关键词
        days: 搜索天数范围
    
    Returns:
        JSON格式的招标列表
    """
    plugin = DBCompetitorPlugin()
    result = plugin.search_bidding(keyword, days)
    return json.dumps(result, ensure_ascii=False, indent=2)


def coze_daily_report() -> str:
    """
    [Coze插件接口] 生成每日报告
    
    Returns:
        Markdown格式的日报
    """
    plugin = DBCompetitorPlugin()
    return plugin.generate_daily_report()


def coze_weekly_report() -> str:
    """
    [Coze插件接口] 生成每周报告
    
    Returns:
        Markdown格式的周报
    """
    plugin = DBCompetitorPlugin()
    return plugin.generate_weekly_report()


def coze_market_analysis() -> str:
    """
    [Coze插件接口] 市场份额分析
    
    Returns:
        JSON格式的市场分析数据
    """
    plugin = DBCompetitorPlugin()
    result = plugin.get_market_share_estimate()
    return json.dumps(result, ensure_ascii=False, indent=2)


if __name__ == "__main__":
    # 本地测试
    print("=== 国产数据库竞品分析插件测试 ===")
    print(coze_daily_report())

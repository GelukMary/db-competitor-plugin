#!/usr/bin/env python3
"""
本地测试脚本
用于验证插件各模块是否正常工作
"""

import sys
import json
from datetime import datetime


def test_official_crawler():
    """测试官网爬虫"""
    print("\n" + "="*50)
    print("测试官网爬虫")
    print("="*50)
    
    from crawlers.official_sites import OfficialSiteCrawler
    
    crawler = OfficialSiteCrawler()
    
    # 测试获取厂商列表
    vendors = crawler.get_vendor_list()
    print(f"\n支持的厂商: {len(vendors)} 个")
    for v in vendors:
        print(f"  - {v['name']} ({v['key']})")
    
    # 测试单个厂商爬取（选择一个测试，避免请求过多）
    print("\n测试爬取达梦官网...")
    result = crawler.crawl_vendor("dameng")
    print(f"状态: {result.get('status')}")
    print(f"新闻数量: {len(result.get('news', []))}")
    
    if result.get('news'):
        print("最新新闻:")
        for news in result['news'][:3]:
            print(f"  - {news.get('title', '')[:40]}...")
    
    return True


def test_bidding_crawler():
    """测试招标爬虫"""
    print("\n" + "="*50)
    print("测试招标爬虫")
    print("="*50)
    
    from crawlers.bidding import BiddingCrawler
    
    crawler = BiddingCrawler()
    
    print("\n搜索关键词: 达梦数据库")
    results = crawler.search("达梦数据库", days=30)
    print(f"搜索结果: {len(results)} 条")
    
    if results:
        print("示例结果:")
        for item in results[:3]:
            print(f"  - {item.get('title', '')[:50]}...")
            print(f"    来源: {item.get('source')}, 日期: {item.get('date')}")
    
    return True


def test_modb_crawler():
    """测试墨天轮爬虫"""
    print("\n" + "="*50)
    print("测试墨天轮爬虫")
    print("="*50)
    
    from crawlers.modb import MoDBCrawler
    
    crawler = MoDBCrawler()
    
    print("\n获取排行榜...")
    ranking = crawler.get_ranking()
    print(f"状态: {ranking.get('status')}")
    print(f"目标产品数量: {len(ranking.get('target_rankings', []))}")
    
    if ranking.get('target_rankings'):
        print("目标产品排名:")
        for item in ranking['target_rankings']:
            print(f"  - {item.get('name')}: 第{item.get('rank')}名, 得分{item.get('score')}")
    
    return True


def test_report_generator():
    """测试报告生成器"""
    print("\n" + "="*50)
    print("测试报告生成器")
    print("="*50)
    
    from utils.report_generator import ReportGenerator
    
    generator = ReportGenerator()
    
    # 模拟数据
    test_data = {
        "collect_time": datetime.now().isoformat(),
        "official_news": [
            {
                "vendor": "达梦数据库",
                "news": [
                    {"title": "达梦数据库与某银行达成战略合作", "date": "2024-01-15", "url": ""},
                    {"title": "DM8新版本发布", "date": "2024-01-14", "url": ""}
                ],
                "status": "success"
            },
            {
                "vendor": "人大金仓",
                "news": [
                    {"title": "金仓中标某政务云项目", "date": "2024-01-15", "url": ""}
                ],
                "status": "success"
            }
        ],
        "bidding_info": [
            {
                "title": "某省政务云数据库采购", 
                "vendor": "dameng", 
                "amount": 580, 
                "buyer": "某省大数据局",
                "notice_type": "winning"
            },
            {
                "title": "某市电子政务系统", 
                "vendor": "kingbase", 
                "amount": 320, 
                "buyer": "某市政务服务局",
                "notice_type": "winning"
            }
        ],
        "community_ranking": {
            "target_rankings": [
                {"name": "达梦", "rank": "1", "score": "95.2"},
                {"name": "金仓", "rank": "3", "score": "88.5"}
            ]
        },
        "errors": []
    }
    
    print("\n生成日报...")
    report = generator.generate_daily(test_data)
    print(f"报告长度: {len(report)} 字符")
    print("\n报告预览（前500字）:")
    print("-" * 40)
    print(report[:500])
    print("-" * 40)
    
    return True


def test_data_store():
    """测试数据存储"""
    print("\n" + "="*50)
    print("测试数据存储")
    print("="*50)
    
    from utils.data_store import DataStore
    
    store = DataStore("./test_data")
    
    # 测试保存
    test_data = {
        "collect_time": datetime.now().isoformat(),
        "test": True,
        "items": [1, 2, 3]
    }
    
    path = store.save(test_data, "daily")
    print(f"保存到: {path}")
    
    # 测试加载
    loaded = store.load(path)
    print(f"加载成功: {loaded is not None}")
    
    # 测试统计
    stats = store.get_statistics()
    print(f"存储统计: {stats}")
    
    return True


def test_main_plugin():
    """测试主插件类"""
    print("\n" + "="*50)
    print("测试主插件类")
    print("="*50)
    
    from main import DBCompetitorPlugin
    
    plugin = DBCompetitorPlugin()
    
    print("\n获取厂商信息（达梦）...")
    result = plugin.get_vendor_news("dameng")
    print(f"状态: {result.get('status')}")
    print(f"新闻数: {len(result.get('news', []))}")
    
    return True


def run_all_tests():
    """运行所有测试"""
    print("\n" + "#"*60)
    print("# 国产数据库竞品分析插件 - 本地测试")
    print("# " + datetime.now().strftime("%Y-%m-%d %H:%M:%S"))
    print("#"*60)
    
    tests = [
        ("官网爬虫", test_official_crawler),
        ("招标爬虫", test_bidding_crawler),
        ("墨天轮爬虫", test_modb_crawler),
        ("报告生成器", test_report_generator),
        ("数据存储", test_data_store),
        ("主插件类", test_main_plugin),
    ]
    
    results = []
    
    for name, test_func in tests:
        try:
            success = test_func()
            results.append((name, "✅ 通过" if success else "❌ 失败"))
        except Exception as e:
            results.append((name, f"❌ 错误: {str(e)[:50]}"))
    
    # 打印测试结果汇总
    print("\n" + "="*60)
    print("测试结果汇总")
    print("="*60)
    
    for name, status in results:
        print(f"  {name}: {status}")
    
    passed = sum(1 for _, s in results if "✅" in s)
    total = len(results)
    print(f"\n总计: {passed}/{total} 通过")
    
    return passed == total


if __name__ == "__main__":
    success = run_all_tests()
    sys.exit(0 if success else 1)

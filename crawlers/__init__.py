"""
爬虫模块
"""

from .official_sites_v3 import OfficialSiteCrawlerV3 as OfficialSiteCrawler
from .bidding import BiddingCrawler
from .modb import MoDBCrawler

# 实时爬虫（可选，需要安装playwright）
try:
    from .live_crawler import LiveCrawler
    LIVE_CRAWLER_AVAILABLE = True
except ImportError:
    LIVE_CRAWLER_AVAILABLE = False
    LiveCrawler = None

# v3实时爬虫
try:
    from .official_sites_v3 import OfficialSiteCrawlerV3
except ImportError:
    OfficialSiteCrawlerV3 = None

__all__ = [
    'OfficialSiteCrawler',
    'BiddingCrawler', 
    'MoDBCrawler',
    'LiveCrawler',
    'OfficialSiteCrawlerV3',
    'LIVE_CRAWLER_AVAILABLE'
]

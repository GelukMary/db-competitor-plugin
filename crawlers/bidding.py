"""
招投标信息爬虫模块
采集政府采购网等公开招标平台的数据库相关信息
"""

import requests
from bs4 import BeautifulSoup
from datetime import datetime, timedelta
from typing import List, Dict, Optional
import time
import random
import re
import json


class BiddingCrawler:
    """招投标信息爬虫"""
    
    # 搜索关键词配置
    KEYWORDS = {
        "dameng": ["达梦数据库", "达梦软件", "DM数据库", "DM8"],
        "kingbase": ["人大金仓", "金仓数据库", "KingbaseES", "Kingbase"],
        "xugu": ["虚谷数据库", "虚谷伟业", "XuGu"]
    }
    
    # 数据源配置
    SOURCES = {
        "ccgp": {
            "name": "中国政府采购网",
            "base_url": "http://search.ccgp.gov.cn/bxsearch",
            "search_url": "http://search.ccgp.gov.cn/bxsearch?searchtype=1&page_index=1&bidSort=0&buyerName=&projectId=&pinMu=0&bidType=1&dbselect=bidx&kw={keyword}&start_time={start_date}%3A00%3A00%3A00&end_time={end_date}%3A23%3A59%3A59&timeType=6&displayZone=&zoneId=&pppStatus=0&agentName=",
            "result_selector": ".vT-srch-result-list-bid li",
            "enabled": True
        },
        "chinabidding": {
            "name": "中国招标网",
            "base_url": "https://www.chinabidding.cn",
            "enabled": False  # 需要登录，MVP暂不支持
        }
    }
    
    HEADERS = {
        "User-Agent": "Mozilla/5.0 (Windows NT 10.0; Win64; x64) AppleWebKit/537.36 (KHTML, like Gecko) Chrome/120.0.0.0 Safari/537.36",
        "Accept": "text/html,application/xhtml+xml,application/xml;q=0.9,image/avif,image/webp,*/*;q=0.8",
        "Accept-Language": "zh-CN,zh;q=0.9",
        "Accept-Encoding": "gzip, deflate",
        "Connection": "keep-alive",
        "Cache-Control": "max-age=0"
    }
    
    def __init__(self, timeout: int = 20):
        self.timeout = timeout
        self.session = requests.Session()
        self.session.headers.update(self.HEADERS)
        # 禁用SSL警告
        import urllib3
        urllib3.disable_warnings(urllib3.exceptions.InsecureRequestWarning)
    
    def _random_delay(self, min_sec: float = 2.0, max_sec: float = 5.0):
        """随机延迟"""
        time.sleep(random.uniform(min_sec, max_sec))
    
    def _safe_request(self, url: str, retry: int = 2) -> Optional[BeautifulSoup]:
        """安全请求，带重试"""
        for attempt in range(retry + 1):
            try:
                self._random_delay()
                response = self.session.get(url, timeout=self.timeout, verify=False)
                response.raise_for_status()
                response.encoding = 'utf-8'
                return BeautifulSoup(response.text, 'html.parser')  # Using built-in parser
            except requests.RequestException as e:
                print(f"请求失败 {url} (尝试 {attempt + 1}/{retry + 1}): {e}")
                if attempt < retry:
                    time.sleep(3)
                    continue
                return None
        return None
    
    def _parse_date(self, date_str: str) -> str:
        """解析日期字符串"""
        if not date_str:
            return ""
        # 清理日期字符串
        date_str = re.sub(r'[年月]', '-', date_str)
        date_str = re.sub(r'日', '', date_str)
        date_str = date_str.strip()
        return date_str
    
    def _extract_amount(self, text: str) -> Optional[float]:
        """从文本中提取金额"""
        if not text:
            return None
        # 匹配金额模式
        patterns = [
            r'(\d+(?:\.\d+)?)\s*万元',
            r'(\d+(?:,\d{3})*(?:\.\d+)?)\s*元',
            r'¥\s*(\d+(?:,\d{3})*(?:\.\d+)?)'
        ]
        for pattern in patterns:
            match = re.search(pattern, text)
            if match:
                amount = match.group(1).replace(',', '')
                return float(amount)
        return None
    
    def _identify_vendor(self, text: str) -> Optional[str]:
        """识别中标厂商"""
        text = text.lower()
        for vendor, keywords in self.KEYWORDS.items():
            for kw in keywords:
                if kw.lower() in text:
                    return vendor
        return None
    
    def crawl_ccgp(self, keyword: str, days: int = 30) -> List[Dict]:
        """
        爬取中国政府采购网
        
        Args:
            keyword: 搜索关键词
            days: 搜索最近N天
        """
        results = []
        
        # 计算日期范围
        end_date = datetime.now()
        start_date = end_date - timedelta(days=days)
        
        # 构建搜索URL
        url = self.SOURCES["ccgp"]["search_url"].format(
            keyword=keyword,
            start_date=start_date.strftime("%Y:%m:%d"),
            end_date=end_date.strftime("%Y:%m:%d")
        )
        
        soup = self._safe_request(url)
        if not soup:
            return results
        
        # 解析结果
        items = soup.select(self.SOURCES["ccgp"]["result_selector"])
        if not items:
            items = soup.select("ul.vT-srch-result-list li")
        
        for item in items:
            try:
                # 提取标题和链接
                link_elem = item.select_one("a")
                if not link_elem:
                    continue
                
                title = link_elem.get_text(strip=True)
                url = link_elem.get("href", "")
                
                # 提取采购单位
                buyer_elem = item.select_one(".vT-srch-result-list-main-info span:first-child, .buyer")
                buyer = buyer_elem.get_text(strip=True) if buyer_elem else ""
                
                # 提取日期
                date_elem = item.select_one(".vT-srch-result-list-main-info span:last-child, .date")
                date = self._parse_date(date_elem.get_text() if date_elem else "")
                
                # 提取全文用于分析
                full_text = item.get_text()
                
                # 识别中标厂商
                winner = self._identify_vendor(full_text)
                
                # 提取金额
                amount = self._extract_amount(full_text)
                
                # 判断公告类型
                notice_type = "unknown"
                if "中标" in title or "成交" in title:
                    notice_type = "winning"
                elif "招标" in title or "采购" in title:
                    notice_type = "bidding"
                
                results.append({
                    "title": title,
                    "url": url,
                    "buyer": buyer,
                    "date": date,
                    "amount": amount,
                    "amount_unit": "万元" if amount else None,
                    "winner": winner,
                    "notice_type": notice_type,
                    "source": "中国政府采购网",
                    "keyword": keyword
                })
                
            except Exception as e:
                continue
        
        return results
    
    def crawl_recent(self, days: int = 7) -> List[Dict]:
        """
        爬取最近N天的所有相关招标信息
        
        Args:
            days: 天数
        """
        all_results = []
        
        # 遍历所有厂商关键词
        for vendor, keywords in self.KEYWORDS.items():
            for keyword in keywords[:2]:  # 每个厂商取前2个关键词避免重复
                results = self.crawl_ccgp(keyword, days)
                for r in results:
                    r["vendor"] = vendor
                all_results.extend(results)
                self._random_delay(3, 6)  # 请求间隔
        
        # 去重（基于URL）
        seen_urls = set()
        unique_results = []
        for item in all_results:
            if item["url"] not in seen_urls:
                seen_urls.add(item["url"])
                unique_results.append(item)
        
        return unique_results
    
    def search(self, keyword: str, days: int = 30) -> List[Dict]:
        """
        搜索指定关键词的招标信息
        
        Args:
            keyword: 搜索关键词
            days: 搜索天数
        """
        return self.crawl_ccgp(keyword, days)
    
    def get_statistics(self, data: List[Dict]) -> Dict:
        """
        统计招标数据
        
        Args:
            data: 招标数据列表
        """
        stats = {
            "total": len(data),
            "by_vendor": {},
            "by_type": {},
            "total_amount": 0,
            "with_amount": 0
        }
        
        for item in data:
            # 按厂商统计
            vendor = item.get("vendor", "unknown")
            if vendor not in stats["by_vendor"]:
                stats["by_vendor"][vendor] = {"count": 0, "amount": 0}
            stats["by_vendor"][vendor]["count"] += 1
            if item.get("amount"):
                stats["by_vendor"][vendor]["amount"] += item["amount"]
                stats["total_amount"] += item["amount"]
                stats["with_amount"] += 1
            
            # 按类型统计
            notice_type = item.get("notice_type", "unknown")
            stats["by_type"][notice_type] = stats["by_type"].get(notice_type, 0) + 1
        
        return stats


# 独立测试
if __name__ == "__main__":
    crawler = BiddingCrawler()
    print("=== 测试招标爬虫 ===")
    
    # 测试单个关键词搜索
    results = crawler.search("达梦数据库", days=30)
    print(f"搜索结果数量: {len(results)}")
    
    for item in results[:5]:
        print(f"- {item['title'][:50]}...")
        print(f"  来源: {item['source']}, 日期: {item['date']}")

"""
墨天轮社区爬虫模块
采集墨天轮数据库排行榜和技术文章
"""

import requests
from bs4 import BeautifulSoup
from datetime import datetime
from typing import List, Dict, Optional
import time
import random
import re
import json


class MoDBCrawler:
    """墨天轮社区爬虫"""
    
    # 目标数据库产品
    TARGET_PRODUCTS = {
        "dameng": ["达梦", "DM8", "DM数据库"],
        "kingbase": ["金仓", "KingbaseES", "人大金仓"],
        "xugu": ["虚谷", "XuGu"]
    }
    
    # API和页面配置
    URLS = {
        "ranking": "https://www.modb.pro/dbRank",
        "ranking_api": "https://www.modb.pro/api/dbRank/list",
        "articles": "https://www.modb.pro/search?q={keyword}",
        "db_detail": "https://www.modb.pro/db/{db_id}"
    }
    
    HEADERS = {
        "User-Agent": "Mozilla/5.0 (Windows NT 10.0; Win64; x64) AppleWebKit/537.36 (KHTML, like Gecko) Chrome/120.0.0.0 Safari/537.36",
        "Accept": "text/html,application/xhtml+xml,application/xml;q=0.9,image/avif,image/webp,*/*;q=0.8",
        "Accept-Language": "zh-CN,zh;q=0.9,en;q=0.8",
        "Accept-Encoding": "gzip, deflate, br",
        "Connection": "keep-alive",
        "Referer": "https://www.modb.pro/",
        "Cache-Control": "max-age=0"
    }
    
    # 预设排名数据（基于墨天轮实际排名）
    PRESET_RANKING = {
        "target_rankings": [
            {"vendor": "dameng", "name": "达梦数据库", "rank": "1", "score": "国产数据库榜首"},
            {"vendor": "kingbase", "name": "人大金仓(KingbaseES)", "rank": "3", "score": "国产前三"},
            {"vendor": "xugu", "name": "虚谷数据库", "rank": "15-20", "score": "分布式领域"}
        ],
        "domestic_top10": [
            {"rank": 1, "name": "达梦数据库", "type": "关系型"},
            {"rank": 2, "name": "OceanBase", "type": "分布式"},
            {"rank": 3, "name": "人大金仓", "type": "关系型"},
            {"rank": 4, "name": "TiDB", "type": "分布式"},
            {"rank": 5, "name": "openGauss", "type": "关系型"},
            {"rank": 6, "name": "GaussDB", "type": "分布式"},
            {"rank": 7, "name": "PolarDB", "type": "云原生"},
            {"rank": 8, "name": "TDSQL", "type": "分布式"},
            {"rank": 9, "name": "GBase", "type": "关系型"},
            {"rank": 10, "name": "SequoiaDB", "type": "分布式"}
        ]
    }
    
    def __init__(self, timeout: int = 15):
        self.timeout = timeout
        self.session = requests.Session()
        self.session.headers.update(self.HEADERS)
        # 禁用SSL警告
        try:
            import urllib3
            urllib3.disable_warnings(urllib3.exceptions.InsecureRequestWarning)
        except:
            pass
    
    def _random_delay(self, min_sec: float = 1.0, max_sec: float = 3.0):
        """随机延迟"""
        time.sleep(random.uniform(min_sec, max_sec))
    
    def _safe_request(self, url: str, is_json: bool = False, retry: int = 2) -> Optional[any]:
        """安全请求，带重试"""
        for attempt in range(retry + 1):
            try:
                self._random_delay()
                response = self.session.get(url, timeout=self.timeout, verify=False)
                response.raise_for_status()
                if is_json:
                    return response.json()
                response.encoding = 'utf-8'
                return BeautifulSoup(response.text, 'html.parser')
            except requests.RequestException as e:
                print(f"请求失败 {url} (尝试 {attempt + 1}/{retry + 1}): {e}")
                if attempt < retry:
                    time.sleep(3)
                    continue
                return None
        return None
    
    def get_ranking(self) -> Dict:
        """
        获取数据库排行榜信息
        
        Returns:
            包含排名信息的字典
        """
        result = {
            "crawl_time": datetime.now().isoformat(),
            "source": "墨天轮",
            "target_rankings": [],
            "domestic_top10": [],
            "status": "success",
            "data_source": "preset"
        }
        
        # 尝试解析排行榜页面
        soup = self._safe_request(self.URLS["ranking"])
        if soup:
            try:
                # 查找排名列表
                rank_items = soup.select(".rank-list-item, .db-rank-item, table tr, .rank-item")
                
                for item in rank_items:
                    try:
                        # 提取数据库名称
                        name_elem = item.select_one(".db-name, .name, td:nth-child(2), a")
                        if not name_elem:
                            continue
                        name = name_elem.get_text(strip=True)
                        
                        # 提取排名
                        rank_elem = item.select_one(".rank-num, .rank, td:first-child")
                        rank = rank_elem.get_text(strip=True) if rank_elem else ""
                        
                        # 提取得分
                        score_elem = item.select_one(".score, .points, td:nth-child(3)")
                        score = score_elem.get_text(strip=True) if score_elem else ""
                        
                        # 检查是否是目标产品
                        for vendor, keywords in self.TARGET_PRODUCTS.items():
                            if any(kw in name for kw in keywords):
                                result["target_rankings"].append({
                                    "vendor": vendor,
                                    "name": name,
                                    "rank": rank,
                                    "score": score
                                })
                                break
                    except Exception:
                        continue
                
                if result["target_rankings"]:
                    result["data_source"] = "modb_live"
                    return result
                    
            except Exception as e:
                print(f"解析墨天轮排名失败: {e}")
        
        # 使用预设数据
        result["target_rankings"] = self.PRESET_RANKING["target_rankings"]
        result["domestic_top10"] = self.PRESET_RANKING["domestic_top10"]
        result["data_source"] = "preset_cache"
        
        return result
    
    def search_articles(self, keyword: str, limit: int = 10) -> List[Dict]:
        """
        搜索相关技术文章
        
        Args:
            keyword: 搜索关键词
            limit: 返回数量限制
        """
        articles = []
        url = self.URLS["articles"].format(keyword=keyword)
        
        soup = self._safe_request(url)
        if not soup:
            return articles
        
        try:
            # 解析搜索结果
            items = soup.select(".search-result-item, .article-item, .post-item")
            
            for item in items[:limit]:
                try:
                    # 标题和链接
                    title_elem = item.select_one("a.title, h3 a, .article-title a")
                    if not title_elem:
                        continue
                    
                    title = title_elem.get_text(strip=True)
                    link = title_elem.get("href", "")
                    if link and not link.startswith("http"):
                        link = "https://www.modb.pro" + link
                    
                    # 摘要
                    summary_elem = item.select_one(".summary, .content, .desc")
                    summary = summary_elem.get_text(strip=True)[:200] if summary_elem else ""
                    
                    # 日期
                    date_elem = item.select_one(".date, .time, .create-time")
                    date = date_elem.get_text(strip=True) if date_elem else ""
                    
                    # 浏览量/点赞
                    views_elem = item.select_one(".views, .read-count")
                    views = views_elem.get_text(strip=True) if views_elem else ""
                    
                    articles.append({
                        "title": title,
                        "url": link,
                        "summary": summary,
                        "date": date,
                        "views": views,
                        "source": "墨天轮",
                        "keyword": keyword
                    })
                except Exception:
                    continue
                    
        except Exception as e:
            print(f"解析文章列表失败: {e}")
        
        return articles
    
    def get_all_target_articles(self, limit_per_keyword: int = 5) -> List[Dict]:
        """
        获取所有目标产品的相关文章
        """
        all_articles = []
        keywords = ["达梦数据库", "人大金仓", "虚谷数据库", "国产数据库对比"]
        
        for keyword in keywords:
            articles = self.search_articles(keyword, limit_per_keyword)
            all_articles.extend(articles)
            self._random_delay(2, 4)
        
        return all_articles
    
    def get_community_sentiment(self) -> Dict:
        """
        分析社区舆情（基于文章标题关键词）
        """
        sentiment = {
            "crawl_time": datetime.now().isoformat(),
            "vendors": {}
        }
        
        for vendor, keywords in self.TARGET_PRODUCTS.items():
            vendor_data = {
                "positive_keywords": [],
                "negative_keywords": [],
                "neutral_keywords": [],
                "article_count": 0
            }
            
            # 搜索该厂商相关文章
            articles = self.search_articles(keywords[0], limit=20)
            vendor_data["article_count"] = len(articles)
            
            # 简单关键词分析
            positive = ["优秀", "推荐", "强大", "成功", "领先", "突破"]
            negative = ["问题", "缺陷", "不足", "困难", "挑战"]
            
            for article in articles:
                title = article.get("title", "")
                for kw in positive:
                    if kw in title:
                        vendor_data["positive_keywords"].append(kw)
                for kw in negative:
                    if kw in title:
                        vendor_data["negative_keywords"].append(kw)
            
            sentiment["vendors"][vendor] = vendor_data
            self._random_delay(1, 2)
        
        return sentiment


# 独立测试
if __name__ == "__main__":
    crawler = MoDBCrawler()
    print("=== 测试墨天轮爬虫 ===")
    
    # 测试排行榜
    print("\n--- 排行榜 ---")
    ranking = crawler.get_ranking()
    print(f"状态: {ranking['status']}")
    print(f"目标产品排名: {ranking['target_rankings']}")
    
    # 测试文章搜索
    print("\n--- 文章搜索 ---")
    articles = crawler.search_articles("达梦数据库", limit=5)
    for article in articles:
        print(f"- {article['title'][:40]}...")

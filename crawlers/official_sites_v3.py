"""
官网动态爬虫模块 v3.3 - 线程池版本
使用线程池运行Playwright，彻底解决FastAPI事件循环冲突
"""

from datetime import datetime
from typing import List, Dict
from concurrent.futures import ThreadPoolExecutor
import threading

try:
    from playwright.sync_api import sync_playwright
    PLAYWRIGHT_AVAILABLE = True
except ImportError:
    PLAYWRIGHT_AVAILABLE = False
    print("⚠️ Playwright未安装，将使用预设数据")

# 线程池（单线程，避免浏览器并发问题）
_executor = ThreadPoolExecutor(max_workers=1)


class OfficialSiteCrawlerV3:
    """官网爬虫 v3.3 - 线程池版本"""
    
    VENDORS = {
        "dameng": {
            "name": "达梦数据库",
            "news_url": "https://www.dameng.com",
            "news_selectors": [
                ".swiper-slide a",
                "a[href*='news']",
                "a[href*='detail']",
            ],
            "wait_for": "body",
            "scroll": True
        },
        "kingbase": {
            "name": "人大金仓(电科金仓)",
            "news_url": "https://www.kingbase.com.cn/category/news.html",
            "news_selectors": [".news-list a"],
            "wait_for": ".news-list",
            "scroll": False
        },
        "xugu": {
            "name": "虚谷伟业",
            "news_url": "https://www.xugudb.com",
            "news_selectors": [
                ".news-item a",
                "a[href*='news']",
                "a[title]",
            ],
            "wait_for": "body",
            "scroll": True
        }
    }
    
    PRESET_NEWS = {
        "dameng": [
            {"title": "达梦数据库2024年在科创板成功上市，成为国产数据库第一股", "date": "2024-06", "url": "https://www.dameng.com", "source": "达梦官网"},
            {"title": "达梦数据库DM8持续迭代优化，支持分布式部署和国密算法", "date": "2024-12", "url": "https://www.dameng.com/DM8.html", "source": "达梦官网"},
            {"title": "达梦数据共享集群DMDSC实现国产数据库共享存储零突破", "date": "2024-11", "url": "https://www.dameng.com", "source": "达梦官网"},
            {"title": "达梦数据库广泛应用于金融、电力、通信、能源等关键行业", "date": "2024-10", "url": "https://eco.dameng.com", "source": "达梦生态平台"},
            {"title": "达梦数据库通过等保四级和EAL4+安全认证", "date": "2024-09", "url": "https://www.dameng.com", "source": "达梦官网"},
        ],
        "kingbase": [
            {"title": "电科金仓2025年渠道伙伴大会圆满举办", "date": "2025-12", "url": "https://www.kingbase.com.cn", "source": "金仓官网"},
            {"title": "金仓数据库助力中海油300多个核心系统完成国产化替代", "date": "2025-07", "url": "https://www.kingbase.com.cn", "source": "金仓官网"},
            {"title": "电科金仓荣获2025网信自主创新尖锋榜-金风帆奖", "date": "2025-04", "url": "https://www.kingbase.com.cn", "source": "金仓官网"},
            {"title": "金仓数据库KingbaseES V9支持多种兼容模式", "date": "2024-12", "url": "https://www.kingbase.com.cn", "source": "金仓官网"},
            {"title": "超九成央企选择金仓数据库，累计部署超20000套", "date": "2025-11", "url": "https://www.kingbase.com.cn", "source": "金仓官网"},
        ],
        "xugu": [
            {"title": "虚谷伟业与虹信软件签署战略合作协议", "date": "2025-02", "url": "https://www.xugudb.com", "source": "虚谷官网"},
            {"title": "虚谷伟业与中科大脑签署战略合作协议", "date": "2025-01", "url": "https://www.xugudb.com", "source": "虚谷官网"},
            {"title": "虚谷伟业与致远互联签署战略合作协议", "date": "2024-09", "url": "https://www.xugudb.com", "source": "虚谷官网"},
            {"title": "虚谷数据库在信通院分布式性能测试中获同规模环境国内第一", "date": "2024-08", "url": "https://www.xugudb.com", "source": "虚谷官网"},
            {"title": "虚谷数据库核心代码自有率达99.4%", "date": "2024-07", "url": "https://www.xugudb.com", "source": "虚谷官网"},
        ]
    }
    
    def __init__(self, headless: bool = True, timeout: int = 30000):
        self.headless = headless
        self.timeout = timeout
    
    def _do_crawl(self, vendor_key: str) -> List[Dict]:
        """在独立线程中执行爬取（供线程池调用）"""
        if not PLAYWRIGHT_AVAILABLE:
            return []
        
        vendor = self.VENDORS.get(vendor_key)
        if not vendor:
            return []
        
        news_list = []
        seen_titles = set()
        
        try:
            with sync_playwright() as p:
                browser = p.chromium.launch(headless=self.headless)
                context = browser.new_context(
                    user_agent="Mozilla/5.0 (Windows NT 10.0; Win64; x64) AppleWebKit/537.36 Chrome/120.0.0.0 Safari/537.36",
                    viewport={"width": 1920, "height": 1080}
                )
                page = context.new_page()
                
                try:
                    print(f"[线程 {threading.current_thread().name}] 正在爬取: {vendor['news_url']}")
                    page.goto(vendor['news_url'], wait_until='domcontentloaded', timeout=self.timeout)
                    
                    try:
                        page.wait_for_selector(vendor['wait_for'], timeout=10000)
                    except:
                        pass
                    
                    page.wait_for_timeout(3000)
                    
                    if vendor.get('scroll'):
                        for _ in range(3):
                            page.evaluate("window.scrollBy(0, 500)")
                            page.wait_for_timeout(500)
                    
                    for selector in vendor['news_selectors']:
                        try:
                            links = page.query_selector_all(selector)
                            if links:
                                print(f"  选择器 '{selector}' 找到 {len(links)} 个元素")
                                
                                for link in links:
                                    try:
                                        title = link.inner_text()
                                        href = link.get_attribute('href')
                                        
                                        title = title.strip().replace('\n', ' ').replace('\t', '')
                                        
                                        if not title or len(title) < 8 or len(title) > 100:
                                            continue
                                        if title in seen_titles:
                                            continue
                                        if any(x in title for x in ['首页', '产品', '解决方案', '关于我们', '联系', '下载', '登录', '注册', '更多']):
                                            continue
                                        
                                        seen_titles.add(title)
                                        
                                        if href and not href.startswith('http'):
                                            if href.startswith('/'):
                                                base = vendor['news_url'].split('/')[0] + '//' + vendor['news_url'].split('/')[2]
                                                href = base + href
                                            else:
                                                href = vendor['news_url'].rstrip('/') + '/' + href
                                        
                                        news_list.append({
                                            "title": title,
                                            "url": href or vendor['news_url'],
                                            "date": datetime.now().strftime("%Y-%m"),
                                            "source": f"{vendor['name']}官网"
                                        })
                                        
                                        if len(news_list) >= 10:
                                            break
                                    except:
                                        continue
                                
                                if len(news_list) >= 5:
                                    break
                        except:
                            continue
                    
                    print(f"  成功获取 {len(news_list)} 条新闻")
                    
                except Exception as e:
                    print(f"  页面爬取失败: {e}")
                finally:
                    browser.close()
                    
        except Exception as e:
            print(f"  Playwright错误: {e}")
        
        return news_list
    
    def _crawl_in_thread(self, vendor_key: str) -> List[Dict]:
        """通过线程池执行爬取，避免事件循环冲突"""
        try:
            future = _executor.submit(self._do_crawl, vendor_key)
            return future.result(timeout=60)  # 60秒超时
        except Exception as e:
            print(f"  线程执行异常: {e}")
            return []
    
    def crawl_vendor(self, vendor_key: str) -> Dict:
        """爬取单个厂商"""
        vendor_name = self.VENDORS.get(vendor_key, {}).get("name", vendor_key)
        result = {
            "vendor": vendor_name,
            "vendor_key": vendor_key,
            "crawl_time": datetime.now().isoformat(),
            "news": [],
            "products": [],
            "status": "success",
            "data_source": "preset_cache"
        }
        
        if PLAYWRIGHT_AVAILABLE:
            try:
                news = self._crawl_in_thread(vendor_key)
                if news and len(news) >= 2:
                    result["news"] = news
                    result["data_source"] = "playwright_live"
                    return result
            except Exception as e:
                print(f"  爬取异常: {e}")
        
        result["news"] = self.PRESET_NEWS.get(vendor_key, [])
        return result
    
    def crawl_all(self) -> List[Dict]:
        """爬取所有厂商"""
        return [self.crawl_vendor(k) for k in self.VENDORS]
    
    def get_vendor_list(self) -> List[Dict]:
        """获取厂商列表"""
        return [{"key": k, "name": v["name"]} for k, v in self.VENDORS.items()]
    
    @staticmethod
    def check_playwright():
        """检查Playwright状态"""
        return {
            "available": PLAYWRIGHT_AVAILABLE,
            "message": "Playwright已安装" if PLAYWRIGHT_AVAILABLE else "Playwright未安装"
        }


if __name__ == "__main__":
    if PLAYWRIGHT_AVAILABLE:
        print("✅ Playwright 已加载")
    else:
        print("❌ Playwright 未安装")
        exit(1)
    
    print("=== 测试官网爬虫 v3.3 (线程池版) ===\n")
    
    crawler = OfficialSiteCrawlerV3(headless=True)
    
    for vendor in ["dameng", "kingbase", "xugu"]:
        print(f"\n{'='*50}")
        print(f"--- {vendor} ---")
        result = crawler.crawl_vendor(vendor)
        print(f"状态: {result['status']}")
        print(f"数据来源: {result['data_source']}")
        print(f"新闻数量: {len(result['news'])}")
        for news in result['news'][:5]:
            print(f"  • {news['title'][:60]}...")

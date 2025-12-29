"""
实时爬虫模块 - 基于 Playwright 无头浏览器
可以执行JavaScript，获取动态渲染的内容
"""

import asyncio
from datetime import datetime
from typing import List, Dict, Optional
import re

# Playwright 是可选依赖
try:
    from playwright.async_api import async_playwright
    PLAYWRIGHT_AVAILABLE = True
except ImportError:
    PLAYWRIGHT_AVAILABLE = False
    print("提示: 未安装 Playwright，将使用预设数据")
    print("安装方法: pip install playwright && playwright install chromium")


class LiveCrawler:
    """实时爬虫 - 使用无头浏览器"""
    
    # 厂商配置
    VENDORS = {
        "dameng": {
            "name": "达梦数据库",
            "news_url": "https://www.dameng.com/list_103.html",
            "news_selector": ".news-list a, .list-content a, article a",
            "wait_selector": ".news-list, .list-content, article"
        },
        "kingbase": {
            "name": "人大金仓(电科金仓)", 
            "news_url": "https://www.kingbase.com.cn/category/news.html",
            "news_selector": ".news-item a, .list-item a, .news-list a",
            "wait_selector": ".news-item, .list-item, .news-list"
        },
        "xugu": {
            "name": "虚谷伟业",
            "news_url": "https://www.xugudb.com",
            "news_selector": ".news a, article a, .item a",
            "wait_selector": ".news, article, .item"
        }
    }
    
    def __init__(self, headless: bool = True, timeout: int = 30000):
        self.headless = headless
        self.timeout = timeout
    
    async def crawl_vendor_async(self, vendor_key: str) -> Dict:
        """
        异步爬取单个厂商新闻
        
        Args:
            vendor_key: 厂商标识
            
        Returns:
            包含新闻的字典
        """
        if not PLAYWRIGHT_AVAILABLE:
            return {
                "vendor": vendor_key,
                "status": "error",
                "error": "Playwright未安装",
                "news": []
            }
        
        if vendor_key not in self.VENDORS:
            return {"error": f"未知厂商: {vendor_key}"}
        
        vendor = self.VENDORS[vendor_key]
        result = {
            "vendor": vendor["name"],
            "vendor_key": vendor_key,
            "crawl_time": datetime.now().isoformat(),
            "news": [],
            "status": "success",
            "data_source": "playwright_live"
        }
        
        try:
            async with async_playwright() as p:
                # 启动浏览器
                browser = await p.chromium.launch(headless=self.headless)
                context = await browser.new_context(
                    user_agent="Mozilla/5.0 (Windows NT 10.0; Win64; x64) AppleWebKit/537.36 (KHTML, like Gecko) Chrome/120.0.0.0 Safari/537.36",
                    viewport={"width": 1920, "height": 1080}
                )
                page = await context.new_page()
                
                # 访问页面
                print(f"正在访问: {vendor['news_url']}")
                await page.goto(vendor["news_url"], wait_until="networkidle", timeout=self.timeout)
                
                # 等待内容加载
                try:
                    await page.wait_for_selector(vendor["wait_selector"], timeout=10000)
                except:
                    print(f"等待选择器超时，尝试继续解析...")
                
                # 额外等待JS执行
                await page.wait_for_timeout(2000)
                
                # 获取页面内容
                content = await page.content()
                
                # 使用 Playwright 的选择器提取新闻
                news_elements = await page.query_selector_all(vendor["news_selector"])
                
                for elem in news_elements[:15]:  # 限制数量
                    try:
                        title = await elem.inner_text()
                        href = await elem.get_attribute("href")
                        
                        # 清理标题
                        title = title.strip()
                        if not title or len(title) < 5:
                            continue
                        
                        # 处理相对URL
                        if href and not href.startswith("http"):
                            href = vendor["news_url"].rsplit("/", 1)[0] + "/" + href.lstrip("/")
                        
                        # 过滤无关链接
                        if any(skip in title.lower() for skip in ["登录", "注册", "首页", "more", "更多"]):
                            continue
                        
                        result["news"].append({
                            "title": title[:100],
                            "url": href or vendor["news_url"],
                            "date": datetime.now().strftime("%Y-%m"),
                            "source": f"{vendor['name']}官网"
                        })
                    except Exception as e:
                        continue
                
                await browser.close()
                
                # 去重
                seen = set()
                unique_news = []
                for news in result["news"]:
                    if news["title"] not in seen:
                        seen.add(news["title"])
                        unique_news.append(news)
                result["news"] = unique_news[:10]
                
                if not result["news"]:
                    result["status"] = "no_data"
                    result["note"] = "页面已加载但未找到新闻元素，可能需要调整选择器"
                    
        except Exception as e:
            result["status"] = "error"
            result["error"] = str(e)
            print(f"Playwright爬取失败 ({vendor_key}): {e}")
        
        return result
    
    def crawl_vendor(self, vendor_key: str) -> Dict:
        """同步包装器"""
        return asyncio.run(self.crawl_vendor_async(vendor_key))
    
    async def crawl_all_async(self) -> List[Dict]:
        """异步爬取所有厂商"""
        results = []
        for vendor_key in self.VENDORS:
            result = await self.crawl_vendor_async(vendor_key)
            results.append(result)
        return results
    
    def crawl_all(self) -> List[Dict]:
        """同步爬取所有厂商"""
        return asyncio.run(self.crawl_all_async())
    
    @staticmethod
    def check_available() -> bool:
        """检查Playwright是否可用"""
        return PLAYWRIGHT_AVAILABLE


# 命令行测试
if __name__ == "__main__":
    print("=== 实时爬虫测试 ===")
    
    if not PLAYWRIGHT_AVAILABLE:
        print("\n❌ Playwright 未安装!")
        print("请执行以下命令安装:")
        print("  pip install playwright")
        print("  playwright install chromium")
        exit(1)
    
    crawler = LiveCrawler(headless=True)
    
    for vendor in ["dameng", "kingbase", "xugu"]:
        print(f"\n--- 测试 {vendor} ---")
        result = crawler.crawl_vendor(vendor)
        print(f"状态: {result['status']}")
        print(f"数据来源: {result.get('data_source', 'N/A')}")
        print(f"新闻数量: {len(result.get('news', []))}")
        for news in result.get("news", [])[:3]:
            print(f"  • {news['title'][:50]}...")

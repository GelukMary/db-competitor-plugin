"""
FastAPI 服务器
提供 REST API 接口，供 Coze 插件调用
"""

from fastapi import FastAPI, HTTPException, Query
from fastapi.middleware.cors import CORSMiddleware
from fastapi.responses import PlainTextResponse
from typing import Optional
import uvicorn

from main import DBCompetitorPlugin

# 创建 FastAPI 应用
app = FastAPI(
    title="国产数据库竞品分析插件",
    description="采集达梦、金仓、虚谷等国产数据库厂商的竞品信息",
    version="1.0.0"
)

# 配置 CORS（允许 Coze 跨域调用）
app.add_middleware(
    CORSMiddleware,
    allow_origins=["*"],
    allow_credentials=True,
    allow_methods=["*"],
    allow_headers=["*"],
)

# 创建插件实例
plugin = DBCompetitorPlugin()


@app.get("/")
async def root():
    """健康检查"""
    return {
        "status": "running",
        "service": "国产数据库竞品分析插件",
        "version": "1.0.0"
    }


@app.post("/api/collect")
async def collect_all_data():
    """
    采集所有竞品数据
    
    一键采集三家厂商的官网动态、招标信息、社区排名
    """
    try:
        result = plugin.collect_all_data()
        return result
    except Exception as e:
        raise HTTPException(status_code=500, detail=str(e))


@app.get("/api/vendor/{vendor_id}")
async def get_vendor_info(vendor_id: str):
    """
    获取指定厂商信息
    
    Args:
        vendor_id: 厂商标识 (dameng/kingbase/xugu)
    """
    valid_vendors = ["dameng", "kingbase", "xugu"]
    if vendor_id not in valid_vendors:
        raise HTTPException(
            status_code=400, 
            detail=f"无效的厂商标识，可选值: {valid_vendors}"
        )
    
    try:
        result = plugin.get_vendor_news(vendor_id)
        return result
    except Exception as e:
        raise HTTPException(status_code=500, detail=str(e))


@app.get("/api/bidding/search")
async def search_bidding(
    keyword: str = Query(..., description="搜索关键词"),
    days: int = Query(30, description="搜索最近N天")
):
    """
    搜索招标信息
    
    Args:
        keyword: 搜索关键词
        days: 搜索天数范围
    """
    if not keyword or len(keyword) < 2:
        raise HTTPException(status_code=400, detail="关键词至少2个字符")
    
    if days < 1 or days > 365:
        raise HTTPException(status_code=400, detail="天数范围: 1-365")
    
    try:
        result = plugin.search_bidding(keyword, days)
        return result
    except Exception as e:
        raise HTTPException(status_code=500, detail=str(e))


@app.get("/api/report/daily", response_class=PlainTextResponse)
async def generate_daily_report():
    """
    生成每日报告
    
    返回 Markdown 格式的日报
    """
    try:
        report = plugin.generate_daily_report()
        return report
    except Exception as e:
        raise HTTPException(status_code=500, detail=str(e))


@app.get("/api/report/weekly", response_class=PlainTextResponse)
async def generate_weekly_report():
    """
    生成每周报告
    
    返回 Markdown 格式的周报
    """
    try:
        report = plugin.generate_weekly_report()
        return report
    except Exception as e:
        raise HTTPException(status_code=500, detail=str(e))


@app.get("/api/analysis/market-share")
async def get_market_analysis():
    """
    市场份额分析
    
    基于招标数据估算各厂商市场份额
    """
    try:
        result = plugin.get_market_share_estimate()
        return result
    except Exception as e:
        raise HTTPException(status_code=500, detail=str(e))


# ============ 额外的辅助接口 ============

@app.get("/api/vendors")
async def list_vendors():
    """获取支持的厂商列表"""
    return {
        "vendors": [
            {"key": "dameng", "name": "达梦数据库", "url": "https://www.dameng.com"},
            {"key": "kingbase", "name": "人大金仓", "url": "https://www.kingbase.com.cn"},
            {"key": "xugu", "name": "虚谷伟业", "url": "https://www.xugu.cn"}
        ]
    }


@app.get("/api/stats")
async def get_statistics():
    """获取数据统计信息"""
    stats = plugin.data_store.get_statistics()
    return stats


@app.post("/api/collect/live")
async def collect_live_data(vendor_id: Optional[str] = None):
    """
    实时爬取数据（使用无头浏览器）
    
    需要先安装 Playwright:
    - pip install playwright
    - playwright install chromium
    
    Args:
        vendor_id: 可选，指定厂商 (dameng/kingbase/xugu)，不指定则爬取全部
    """
    try:
        from crawlers import LiveCrawler, LIVE_CRAWLER_AVAILABLE
        
        if not LIVE_CRAWLER_AVAILABLE:
            return {
                "status": "error",
                "error": "Playwright 未安装",
                "install_guide": [
                    "pip install playwright",
                    "playwright install chromium"
                ]
            }
        
        crawler = LiveCrawler(headless=True)
        
        if vendor_id:
            valid_vendors = ["dameng", "kingbase", "xugu"]
            if vendor_id not in valid_vendors:
                return {
                    "status": "error",
                    "error": f"无效的厂商标识，可选值: {valid_vendors}"
                }
            result = crawler.crawl_vendor(vendor_id)
            return {"status": "success", "data": [result]}
        else:
            results = crawler.crawl_all()
            return {"status": "success", "data": results}
            
    except Exception as e:
        return {
            "status": "error",
            "error": str(e)
        }


@app.get("/api/system/check")
async def system_check():
    """
    系统检查 - 查看各模块状态
    """
    try:
        from crawlers import LIVE_CRAWLER_AVAILABLE
        live_available = LIVE_CRAWLER_AVAILABLE
    except:
        live_available = False
    
    return {
        "status": "ok",
        "modules": {
            "official_crawler": "ready",
            "bidding_crawler": "ready",
            "modb_crawler": "ready",
            "live_crawler": "ready" if live_available else "not_installed",
            "report_generator": "ready",
            "data_store": "ready"
        },
        "live_crawler_info": {
            "available": live_available,
            "install_command": "pip install playwright && playwright install chromium" if not live_available else None
        }
    }


if __name__ == "__main__":
    uvicorn.run(
        "server:app",
        host="0.0.0.0",
        port=8000,
        reload=True
    )

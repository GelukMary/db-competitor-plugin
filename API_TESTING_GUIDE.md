# 国产数据库竞品分析插件 - 完整指南

## 一、快速开始

### 1.1 基础安装
```bash
pip install -r requirements.txt
python server.py
```

### 1.2 启用实时爬取（可选但推荐）
```bash
# Windows: 双击运行 install_playwright.bat
# 或手动执行:
pip install playwright
playwright install chromium
```

安装后重启服务，即可使用 `/api/collect/live` 实时爬取。

---

## 二、API 测试教程

### 1.1 如何判断 API 是否正常工作

#### 检查清单

| 检查项 | 正常状态 | 异常状态 |
|--------|----------|----------|
| HTTP状态码 | 200 OK | 4xx/5xx 错误 |
| response body | 有 JSON 数据 | 空或错误信息 |
| `status` 字段 | `"success"` | `"failed"` |
| `news` 数组 | 有数据 `[...]` | 空 `[]` |
| 控制台日志 | 无错误 | 有 "请求失败" 等 |

#### 判断依据

```json
// ✅ 正常响应示例
{
  "status": "success",
  "news": [
    {"title": "达梦数据库...", "date": "2025-12", ...},
    {"title": "...", ...}
  ],
  "data_source": "preset_cache"  // 数据来源
}

// ❌ 异常响应示例
{
  "status": "failed",
  "news": [],
  "error": "请求超时"
}
```

### 1.2 测试步骤

#### 步骤1：访问 Swagger UI

打开浏览器访问：`http://localhost:8000/docs`

你会看到一个交互式 API 文档界面。

#### 步骤2：测试各接口

**测试采集接口：**
1. 找到 `POST /api/collect`
2. 点击 "Try it out"
3. 点击 "Execute"
4. 查看 Response body

**测试厂商查询：**
1. 找到 `GET /api/vendor/{vendor_id}`
2. 点击 "Try it out"
3. 输入 `dameng` 或 `kingbase` 或 `xugu`
4. 点击 "Execute"

**测试日报生成：**
1. 找到 `GET /api/report/daily`
2. 点击 "Try it out"
3. 点击 "Execute"
4. 查看返回的 Markdown 格式报告

### 1.3 使用 curl 测试（命令行）

```bash
# 健康检查
curl http://localhost:8000/

# 采集所有数据（使用预设+搜索引擎）
curl -X POST http://localhost:8000/api/collect

# 实时爬取所有厂商（需要安装Playwright）
curl -X POST http://localhost:8000/api/collect/live

# 实时爬取指定厂商
curl -X POST "http://localhost:8000/api/collect/live?vendor_id=dameng"

# 系统检查（查看模块状态）
curl http://localhost:8000/api/system/check

# 获取达梦动态
curl http://localhost:8000/api/vendor/dameng

# 生成日报
curl http://localhost:8000/api/report/daily

# 搜索招标（需URL编码中文）
curl "http://localhost:8000/api/bidding/search?keyword=数据库&days=30"
```

### 1.4 查看控制台日志

运行 `python server.py` 后，控制台会显示：

```
INFO:     Uvicorn running on http://0.0.0.0:8000
INFO:     127.0.0.1:xxx - "POST /api/collect HTTP/1.1" 200 OK
```

如果有爬取错误，会显示：
```
请求失败 https://xxx (尝试 1/3): Connection timeout
搜狗新闻搜索失败: ...
```

---

## 二、代码框架详解

### 2.1 整体架构

```
┌─────────────────────────────────────────────────────────────┐
│                        用户请求                              │
│                           ↓                                  │
├─────────────────────────────────────────────────────────────┤
│                   server.py (FastAPI)                        │
│         提供 REST API 接口，处理 HTTP 请求                   │
│                           ↓                                  │
├─────────────────────────────────────────────────────────────┤
│                    main.py (业务逻辑)                        │
│         DBCompetitorPlugin 类，整合各模块                    │
│                           ↓                                  │
├─────────────────────────────────────────────────────────────┤
│  ┌─────────────┐  ┌─────────────┐  ┌─────────────────────┐  │
│  │ crawlers/   │  │ crawlers/   │  │ crawlers/           │  │
│  │ official_   │  │ bidding.py  │  │ modb.py             │  │
│  │ sites.py    │  │             │  │                     │  │
│  │ 官网爬虫    │  │ 招标爬虫    │  │ 墨天轮爬虫          │  │
│  └─────────────┘  └─────────────┘  └─────────────────────┘  │
│                           ↓                                  │
├─────────────────────────────────────────────────────────────┤
│  ┌─────────────────────┐  ┌─────────────────────────────┐   │
│  │ utils/              │  │ utils/                      │   │
│  │ report_generator.py │  │ data_store.py               │   │
│  │ 报告生成器          │  │ 数据存储                    │   │
│  └─────────────────────┘  └─────────────────────────────┘   │
├─────────────────────────────────────────────────────────────┤
│                     data/ (数据目录)                         │
│              存储采集的数据和生成的报告                      │
└─────────────────────────────────────────────────────────────┘
```

### 2.2 各文件职责

#### `server.py` - API 服务器

```python
# 作用：提供 HTTP 接口
# 框架：FastAPI

@app.post("/api/collect")      # 采集所有数据
@app.get("/api/vendor/{id}")   # 获取厂商信息
@app.get("/api/report/daily")  # 生成日报
# ...
```

#### `main.py` - 业务逻辑层

```python
class DBCompetitorPlugin:
    """主插件类，整合各爬虫模块"""
    
    def __init__(self):
        self.official_crawler = OfficialSiteCrawler()  # 官网爬虫
        self.bidding_crawler = BiddingCrawler()        # 招标爬虫
        self.modb_crawler = MoDBCrawler()              # 墨天轮爬虫
        self.report_generator = ReportGenerator()      # 报告生成
        self.data_store = DataStore()                  # 数据存储
    
    def collect_all_data(self):
        """核心方法：采集所有数据"""
        # 1. 调用各爬虫
        # 2. 合并结果
        # 3. 存储数据
        # 4. 返回结果
```

#### `crawlers/official_sites.py` - 官网爬虫

```python
class OfficialSiteCrawler:
    """官网爬虫 v2.0"""
    
    VENDORS = {...}        # 厂商配置
    PRESET_NEWS = {...}    # 预设新闻数据（MVP备用）
    
    def crawl_vendor(self, vendor_key):
        """
        爬取策略：
        1. 尝试搜索引擎获取实时新闻
        2. 失败则使用预设数据
        """
        # 方案1: 尝试 Bing 搜索
        news = self._search_news_bing(keyword)
        if news:
            return news
        
        # 方案2: 使用预设数据
        return self.PRESET_NEWS[vendor_key]
```

#### `crawlers/bidding.py` - 招标爬虫

```python
class BiddingCrawler:
    """招标信息爬虫"""
    
    def crawl_ccgp(self, keyword, days):
        """从政府采购网获取招标信息"""
        # 1. 构建搜索URL
        # 2. 解析HTML
        # 3. 提取标题、金额、采购单位等
        # 4. 识别中标厂商
```

#### `crawlers/modb.py` - 墨天轮爬虫

```python
class MoDBCrawler:
    """墨天轮社区爬虫"""
    
    PRESET_RANKING = {...}  # 预设排名数据
    
    def get_ranking(self):
        """获取数据库排行榜"""
        # 尝试实时爬取，失败则用预设数据
```

#### `utils/report_generator.py` - 报告生成

```python
class ReportGenerator:
    """报告生成器"""
    
    def generate_daily(self, data):
        """生成 Markdown 格式日报"""
        report = f"# 国产数据库竞品分析日报\n\n"
        report += "## 一、执行摘要\n"
        # ... 组装报告内容
        return report
```

#### `utils/data_store.py` - 数据存储

```python
class DataStore:
    """数据存储管理"""
    
    def save(self, data, data_type):
        """保存数据到 JSON 文件"""
    
    def get_week_data(self):
        """获取最近一周数据"""
```

### 2.3 数据流向

```
用户请求 "/api/collect"
       ↓
    server.py 接收请求
       ↓
    main.py DBCompetitorPlugin.collect_all_data()
       ↓
    ┌───────────────────────────────────────┐
    │ 并行调用各爬虫：                       │
    │ • official_crawler.crawl_all()        │
    │ • bidding_crawler.crawl_recent()      │
    │ • modb_crawler.get_ranking()          │
    └───────────────────────────────────────┘
       ↓
    合并结果 → data_store.save() → 返回 JSON
```

---

## 三、数据来源说明

### 3.1 当前 MVP 版本的数据策略

由于达梦、金仓、虚谷等官网都是**JavaScript动态渲染**，普通HTTP请求无法获取内容。

**MVP版本采用以下策略：**

| 数据类型 | 主方案 | 备用方案 | 说明 |
|----------|--------|----------|------|
| 官网新闻 | Bing搜索 | 预设数据 | 预设数据基于真实搜索结果整理 |
| 招标信息 | 政府采购网 | 无 | 需要网络可访问 |
| 社区排名 | 墨天轮爬取 | 预设数据 | 预设了国产前10排名 |

### 3.2 预设数据的价值

预设数据不是"假数据"，而是基于实际搜索结果整理的**真实新闻**：

```python
PRESET_NEWS = {
    "dameng": [
        {
            "title": "达梦数据库2024年在科创板成功上市",  # 真实新闻
            "date": "2024-06",
            "source": "达梦官网"
        },
        # ...
    ]
}
```

### 3.3 后续优化方向

1. **使用 Playwright/Selenium** - 可解析JS动态页面
2. **找到官网API接口** - 某些网站有隐藏的JSON API
3. **接入RSS订阅** - 如果官网提供RSS
4. **付费数据源** - 艾瑞、IDC等专业数据

---

## 四、常见问题

### Q1: news数组为空是什么原因？

**可能原因：**
1. 网络无法访问目标网站
2. 网站结构变化，CSS选择器失效
3. 被反爬机制拦截

**解决方案：**
- 当前版本已添加预设数据作为备用
- 更新后应该能返回预设新闻

### Q2: 招标信息为空？

政府采购网有时会：
- 临时维护
- 反爬限制
- 网络不通

请检查是否能正常访问：http://search.ccgp.gov.cn

### Q3: 如何添加新的厂商？

1. 在 `crawlers/official_sites.py` 的 `VENDORS` 添加配置
2. 在 `PRESET_NEWS` 添加预设新闻
3. 在 `utils/report_generator.py` 的 `VENDOR_NAMES` 添加映射

### Q4: 如何部署到公网？

推荐方案：
1. **Railway** - 免费额度，GitHub自动部署
2. **Render** - 免费方案
3. **阿里云函数计算** - 按量付费

部署后获取公网URL，配置到Coze插件即可。

---

## 六、实时爬取功能（Playwright）

### 6.1 为什么需要 Playwright？

**问题**：达梦、金仓、虚谷官网都是 JavaScript 动态渲染

```
普通HTTP请求获取的:              实际需要的:
┌─────────────────────┐        ┌─────────────────────┐
│ <html>              │        │ 新闻列表            │
│   <div id="app">    │   ≠    │ • 达梦发布新版本    │
│   </div>            │        │ • 获得XX认证        │
│   <script src=".."> │        │ • 签约XX客户        │
└─────────────────────┘        └─────────────────────┘
     (空壳HTML)                    (JS执行后的内容)
```

**Playwright 解决方案**：启动真实浏览器，执行 JavaScript，获取渲染后的内容。

### 6.2 安装步骤

**Windows**：
```bash
# 方法1: 双击运行 install_playwright.bat

# 方法2: 手动安装
pip install playwright
playwright install chromium
```

**Linux/Mac**：
```bash
pip install playwright
playwright install chromium
```

### 6.3 使用方法

安装完成后，重启服务：
```bash
python server.py
```

然后访问新的 API：

| 端点 | 方法 | 说明 |
|------|------|------|
| `/api/collect/live` | POST | 实时爬取所有厂商 |
| `/api/collect/live?vendor_id=dameng` | POST | 实时爬取指定厂商 |
| `/api/system/check` | GET | 检查 Playwright 是否可用 |

### 6.4 数据来源对比

| 方式 | API | 数据来源 | 实时性 | 稳定性 |
|------|-----|----------|--------|--------|
| 普通采集 | `/api/collect` | 预设数据 | ⭐⭐ | ⭐⭐⭐⭐⭐ |
| 实时爬取 | `/api/collect/live` | 官网实时 | ⭐⭐⭐⭐⭐ | ⭐⭐⭐ |

**建议**：
- 日常使用普通采集（稳定）
- 需要最新数据时使用实时爬取
- 两种方式可以互补使用

### 6.5 注意事项

1. **首次运行较慢**：需要启动浏览器，约3-5秒
2. **资源占用**：会占用约200MB内存
3. **可能失败**：网站结构变化时需要更新选择器
4. **服务器部署**：Linux服务器需要安装额外依赖

---

## 七、下一步：部署到 Coze

### 7.1 关于修改

**重要**：Coze 插件只是调用你的 API，代码在你的服务器上！

```
┌─────────┐      HTTP请求      ┌─────────────┐
│  Coze   │ =================> │ 你的服务器   │
│  插件   │ <================= │ (可随时修改) │
└─────────┘      JSON响应      └─────────────┘
```

所以：
- ✅ 可以随时更新服务器代码
- ✅ 可以添加新功能
- ✅ 可以修复bug
- ❌ 不能修改 Coze 中的 API 定义（需要重新导入）

### 7.2 部署方案

1. **本地测试**：使用 ngrok 临时暴露到公网
   ```bash
   ngrok http 8000
   ```

2. **正式部署**：推荐 Railway / Render
   - 免费额度足够测试
   - 支持 GitHub 自动部署

### 7.3 导入 Coze

1. 部署后获取公网 URL（如 `https://xxx.railway.app`）
2. 登录 Coze → 创建插件 → 通过 OpenAPI 导入
3. 上传 `openapi.json`
4. 修改服务器地址为你的公网 URL
5. 测试并发布

# 国产数据库竞品分析插件

## 📋 项目概述

这是一个用于采集和分析国产数据库（达梦、金仓、虚谷）竞品信息的 Coze 插件。

### 支持的功能

| 功能 | 描述 | API端点 |
|------|------|---------|
| 全量采集 | 一键采集所有厂商数据 | `POST /api/collect` |
| 厂商查询 | 获取单个厂商最新动态 | `GET /api/vendor/{id}` |
| 招标搜索 | 按关键词搜索招标信息 | `GET /api/bidding/search` |
| 日报生成 | 生成每日分析报告 | `GET /api/report/daily` |
| 周报生成 | 生成每周趋势报告 | `GET /api/report/weekly` |
| 市场分析 | 基于招标估算份额 | `GET /api/analysis/market-share` |

### 数据源

- ✅ 官方网站（达梦、金仓、虚谷）
- ✅ 中国政府采购网
- ✅ 墨天轮社区
- ⏸️ 艾瑞咨询（需付费，暂不支持）
- ⏸️ 七麦数据（需付费，暂不支持）

---

## 🚀 快速开始

### 方式一：本地部署

#### 1. 安装依赖

```bash
cd db_competitor_plugin
pip install -r requirements.txt
```

#### 2. 启动服务

```bash
python server.py
```

服务将在 `http://localhost:8000` 启动。

#### 3. 测试API

```bash
# 健康检查
curl http://localhost:8000/

# 采集数据
curl -X POST http://localhost:8000/api/collect

# 获取日报
curl http://localhost:8000/api/report/daily
```

### 方式二：云服务部署

推荐使用以下平台部署：

- **Railway** (推荐)
- **Render**
- **Vercel** (需要适配)
- **阿里云函数计算**
- **腾讯云云函数**

#### Railway 部署示例

1. 在 Railway 创建新项目
2. 连接 GitHub 仓库
3. 添加环境变量（如需要）
4. 部署后获取公网 URL

---

## 📦 导入 Coze

### 步骤 1：准备 API 服务

确保你的 API 服务已部署并可公网访问，例如：
```
https://your-app.railway.app
```

### 步骤 2：创建 Coze 插件

1. 登录 [Coze 平台](https://www.coze.cn/)
2. 进入「插件」->「创建插件」
3. 选择「通过 OpenAPI 导入」
4. 上传 `openapi.json` 文件
5. 配置服务器地址为你的 API URL

### 步骤 3：配置插件信息

```yaml
插件名称: 国产数据库竞品分析
插件描述: 采集达梦、金仓、虚谷等国产数据库厂商的竞品信息，生成分析报告
图标: 📊 (或上传自定义图标)
```

### 步骤 4：测试插件

在 Coze 的插件测试面板中测试各个接口：

```
测试 collectAllData:
- 无需参数，直接调用

测试 getVendorInfo:
- vendor_id: dameng

测试 searchBidding:
- keyword: 数据库
- days: 30
```

---

## 🤖 创建智能体

### 推荐的智能体配置

```yaml
名称: 数据库竞品分析助手

人设提示词: |
  你是一个专业的数据库行业分析师，专注于国产数据库市场研究。
  你可以使用「国产数据库竞品分析」插件来：
  1. 采集达梦、金仓、虚谷三家厂商的最新动态
  2. 搜索政府采购和招标信息
  3. 生成日报/周报分析报告
  4. 分析市场份额趋势
  
  当用户询问数据库相关问题时，主动调用插件获取最新数据。

开场白: |
  您好！我是数据库竞品分析助手。
  我可以帮您：
  📰 查看达梦、金仓、虚谷的最新动态
  📊 分析市场份额和招标趋势
  📝 生成竞品分析报告
  
  请问有什么需要了解的？
```

### 定时任务配置

如需每日自动生成报告，可配置定时任务：

1. 在 Coze 中创建工作流
2. 设置触发器为「定时触发」
3. 配置执行时间（如每天 9:00）
4. 添加步骤：调用插件 -> 生成报告 -> 发送通知

---

## 📁 项目结构

```
db_competitor_plugin/
├── main.py                 # 主入口，Coze接口定义
├── server.py               # FastAPI服务器
├── openapi.json            # OpenAPI规范（导入Coze用）
├── requirements.txt        # Python依赖
├── README.md               # 使用说明
│
├── crawlers/               # 爬虫模块
│   ├── __init__.py
│   ├── official_sites.py   # 官网爬虫
│   ├── bidding.py          # 招标信息爬虫
│   └── modb.py             # 墨天轮爬虫
│
├── utils/                  # 工具模块
│   ├── __init__.py
│   ├── report_generator.py # 报告生成器
│   └── data_store.py       # 数据存储
│
└── data/                   # 数据目录（运行时生成）
    ├── daily/              # 每日数据
    ├── bidding/            # 招标数据
    └── reports/            # 生成的报告
```

---

## ⚙️ 配置说明

### 爬虫配置

在 `crawlers/` 目录下的各文件中可调整：

```python
# 请求超时时间
timeout = 10

# 请求间隔（秒）
min_delay = 1.0
max_delay = 3.0

# 最大结果数
max_results = 20
```

### 添加新的数据源

1. 在 `crawlers/` 目录创建新的爬虫类
2. 在 `main.py` 中导入并集成
3. 更新 `openapi.json` 添加新接口
4. 重新导入 Coze 插件

---

## 🔧 常见问题

### Q: 爬虫被封怎么办？

A: 
- 增加请求间隔时间
- 使用代理池
- 减少请求频率

### Q: 如何添加更多厂商？

A: 在 `crawlers/official_sites.py` 的 `VENDORS` 字典中添加新厂商配置。

### Q: 招标数据不准确？

A: 招标信息基于公开数据爬取，可能存在遗漏。建议结合多个数据源验证。

### Q: 如何接入付费数据源？

A: 
1. 购买相应平台的API服务
2. 创建新的爬虫模块
3. 集成到主程序中

---

## 📈 后续优化方向

- [ ] 支持更多数据源（艾瑞、IDC报告）
- [ ] 添加数据可视化图表
- [ ] 支持自定义报告模板
- [ ] 添加邮件/钉钉通知
- [ ] 历史数据趋势分析
- [ ] 竞品功能对比矩阵

---

## 📄 许可证

MIT License

---

## 🤝 贡献

欢迎提交 Issue 和 Pull Request！

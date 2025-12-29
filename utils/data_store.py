"""
数据存储模块
管理采集数据的本地存储和历史数据查询
"""

import json
import os
from datetime import datetime, timedelta
from typing import List, Dict, Optional
from pathlib import Path


class DataStore:
    """数据存储管理器"""
    
    def __init__(self, data_dir: str = "./data"):
        """
        初始化数据存储
        
        Args:
            data_dir: 数据存储目录
        """
        self.data_dir = Path(data_dir)
        self.data_dir.mkdir(parents=True, exist_ok=True)
        
        # 子目录
        self.daily_dir = self.data_dir / "daily"
        self.bidding_dir = self.data_dir / "bidding"
        self.reports_dir = self.data_dir / "reports"
        
        for dir_path in [self.daily_dir, self.bidding_dir, self.reports_dir]:
            dir_path.mkdir(exist_ok=True)
    
    def save(self, data: Dict, data_type: str = "daily") -> str:
        """
        保存数据
        
        Args:
            data: 要保存的数据
            data_type: 数据类型 (daily/bidding/report)
        
        Returns:
            保存的文件路径
        """
        timestamp = datetime.now().strftime("%Y%m%d_%H%M%S")
        date_str = datetime.now().strftime("%Y%m%d")
        
        if data_type == "daily":
            file_path = self.daily_dir / f"daily_{date_str}.json"
        elif data_type == "bidding":
            file_path = self.bidding_dir / f"bidding_{timestamp}.json"
        elif data_type == "report":
            file_path = self.reports_dir / f"report_{timestamp}.md"
        else:
            file_path = self.data_dir / f"{data_type}_{timestamp}.json"
        
        with open(file_path, 'w', encoding='utf-8') as f:
            if file_path.suffix == '.md':
                f.write(data if isinstance(data, str) else json.dumps(data, ensure_ascii=False))
            else:
                json.dump(data, f, ensure_ascii=False, indent=2)
        
        return str(file_path)
    
    def load(self, file_path: str) -> Optional[Dict]:
        """
        加载数据文件
        
        Args:
            file_path: 文件路径
        
        Returns:
            数据字典，加载失败返回None
        """
        try:
            with open(file_path, 'r', encoding='utf-8') as f:
                return json.load(f)
        except Exception as e:
            print(f"加载文件失败 {file_path}: {e}")
            return None
    
    def get_today_data(self) -> Optional[Dict]:
        """获取今日数据"""
        date_str = datetime.now().strftime("%Y%m%d")
        file_path = self.daily_dir / f"daily_{date_str}.json"
        
        if file_path.exists():
            return self.load(str(file_path))
        return None
    
    def get_week_data(self) -> List[Dict]:
        """获取最近一周的数据"""
        result = []
        
        for i in range(7):
            date = datetime.now() - timedelta(days=i)
            date_str = date.strftime("%Y%m%d")
            file_path = self.daily_dir / f"daily_{date_str}.json"
            
            if file_path.exists():
                data = self.load(str(file_path))
                if data:
                    result.append(data)
        
        return result
    
    def get_all_bidding(self, days: int = 30) -> List[Dict]:
        """
        获取所有招标数据
        
        Args:
            days: 获取最近N天的数据
        
        Returns:
            招标数据列表
        """
        all_bidding = []
        cutoff_date = datetime.now() - timedelta(days=days)
        
        # 从每日数据中提取招标信息
        for file_path in self.daily_dir.glob("daily_*.json"):
            try:
                # 解析文件名中的日期
                date_str = file_path.stem.split("_")[1]
                file_date = datetime.strptime(date_str, "%Y%m%d")
                
                if file_date >= cutoff_date:
                    data = self.load(str(file_path))
                    if data and 'bidding_info' in data:
                        all_bidding.extend(data['bidding_info'])
            except Exception:
                continue
        
        # 去重
        seen_urls = set()
        unique_bidding = []
        for item in all_bidding:
            url = item.get('url', '')
            if url and url not in seen_urls:
                seen_urls.add(url)
                unique_bidding.append(item)
        
        return unique_bidding
    
    def get_vendor_history(self, vendor: str, days: int = 30) -> Dict:
        """
        获取指定厂商的历史数据
        
        Args:
            vendor: 厂商标识
            days: 天数
        
        Returns:
            厂商历史数据汇总
        """
        history = {
            "vendor": vendor,
            "period_days": days,
            "news_timeline": [],
            "bidding_count": 0,
            "total_amount": 0
        }
        
        week_data = self.get_week_data()
        
        for day_data in week_data:
            # 提取新闻
            for vendor_data in day_data.get('official_news', []):
                if vendor in vendor_data.get('vendor', '').lower():
                    history['news_timeline'].extend(vendor_data.get('news', []))
            
            # 统计招标
            for bidding in day_data.get('bidding_info', []):
                if bidding.get('vendor') == vendor:
                    history['bidding_count'] += 1
                    history['total_amount'] += bidding.get('amount', 0) or 0
        
        return history
    
    def export_to_csv(self, data: List[Dict], output_path: str) -> str:
        """
        导出数据为CSV格式
        
        Args:
            data: 数据列表
            output_path: 输出路径
        
        Returns:
            导出的文件路径
        """
        import csv
        
        if not data:
            return ""
        
        # 获取所有可能的字段
        fieldnames = set()
        for item in data:
            fieldnames.update(item.keys())
        fieldnames = sorted(list(fieldnames))
        
        with open(output_path, 'w', newline='', encoding='utf-8-sig') as f:
            writer = csv.DictWriter(f, fieldnames=fieldnames)
            writer.writeheader()
            writer.writerows(data)
        
        return output_path
    
    def cleanup_old_data(self, keep_days: int = 90):
        """
        清理旧数据
        
        Args:
            keep_days: 保留最近N天的数据
        """
        cutoff_date = datetime.now() - timedelta(days=keep_days)
        
        for dir_path in [self.daily_dir, self.bidding_dir]:
            for file_path in dir_path.glob("*.json"):
                try:
                    # 获取文件修改时间
                    mtime = datetime.fromtimestamp(file_path.stat().st_mtime)
                    if mtime < cutoff_date:
                        file_path.unlink()
                        print(f"已删除旧文件: {file_path}")
                except Exception as e:
                    print(f"清理文件失败 {file_path}: {e}")
    
    def get_statistics(self) -> Dict:
        """获取存储统计信息"""
        stats = {
            "daily_files": len(list(self.daily_dir.glob("*.json"))),
            "bidding_files": len(list(self.bidding_dir.glob("*.json"))),
            "report_files": len(list(self.reports_dir.glob("*.md"))),
            "total_size_mb": 0
        }
        
        for dir_path in [self.daily_dir, self.bidding_dir, self.reports_dir]:
            for file_path in dir_path.glob("*"):
                stats["total_size_mb"] += file_path.stat().st_size / (1024 * 1024)
        
        stats["total_size_mb"] = round(stats["total_size_mb"], 2)
        
        return stats


# 独立测试
if __name__ == "__main__":
    store = DataStore("./test_data")
    
    # 测试保存
    test_data = {
        "collect_time": datetime.now().isoformat(),
        "test": "data"
    }
    
    path = store.save(test_data, "daily")
    print(f"保存到: {path}")
    
    # 测试加载
    loaded = store.load(path)
    print(f"加载数据: {loaded}")
    
    # 测试统计
    stats = store.get_statistics()
    print(f"存储统计: {stats}")

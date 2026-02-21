# 后台数据下载服务使用指南

**版本**: 1.0
**创建时间**: 2026-02-08

---

## 📋 功能概述

24小时持续运行的后台数据下载服务，自动下载和更新股票历史数据。

### 核心功能

- ✅ 下载2020-2025年历史数据
- ✅ 每日15:30自动更新最新数据
- ✅ 支持多只股票并发下载
- ✅ 完整的错误处理和重试
- ✅ 详细的日志记录
- ✅ 优雅的启动/停止
- ✅ 断点续传（保存下载状态）

---

## 🚀 快速开始

### Windows系统

**方法1: 双击启动**
```
双击 start_background_service.bat
```

**方法2: 命令行启动**
```cmd
cd C:\Users\55155\quant_trading_pdf
python background_data_service.py
```

### Linux/Mac系统

```bash
cd /path/to/quant_trading_pdf
chmod +x start_background_service.sh
./start_background_service.sh
```

---

## ⚙️ 配置说明

### 1. 股票池配置

**文件**: `data/stock_pool.txt`

**格式**: 每行一个股票代码（Tushare格式）
```
600000.SH
600036.SH
000001.SZ
510300.SH
```

**默认股票池**: 如果文件不存在，使用内置的12只股票

**自定义股票池**:
1. 编辑 `data/stock_pool.txt`
2. 添加你想下载的股票代码
3. 保存文件
4. 重启服务

### 2. 数据范围配置

**修改文件**: `background_data_service.py`

```python
# 在 __init__ 方法中修改
self.start_date = '20200101'  # 开始日期
self.end_date = '20251231'    # 结束日期
```

### 3. 并发数配置

```python
# 修改并发数（默认10）
self.fetcher = AsyncTushareDataFetcher(max_concurrent=10)

# 修改批次大小（默认10）
batch_size = 10
```

### 4. 更新时间配置

```python
# 修改每日更新时间（默认15:30）
if now.hour >= 15 and now.minute >= 30:
```

---

## 📁 文件结构

```
quant_trading_pdf/
├── background_data_service.py      # 主服务脚本
├── start_background_service.bat    # Windows启动脚本
├── start_background_service.sh     # Linux/Mac启动脚本
├── data/
│   ├── stock_pool.txt             # 股票池配置
│   ├── download_status.json       # 下载状态（自动生成）
│   └── historical/                # 历史数据目录（自动生成）
│       ├── 600000_SH_20200101_20251231.csv
│       ├── 600036_SH_20200101_20251231.csv
│       └── ...
└── logs/
    └── background_service_20260208.log  # 日志文件（自动生成）
```

---

## 📊 运行流程

### 首次启动

1. **加载配置**
   - 读取股票池（`data/stock_pool.txt`）
   - 加载下载状态（`data/download_status.json`）

2. **批量下载历史数据**
   - 分批下载（每批10只股票）
   - 并发下载提高效率
   - 保存到 `data/historical/` 目录

3. **进入持续运行模式**
   - 等待到每日15:30
   - 自动更新最新数据

### 持续运行

```
[15:30] 检测到收盘时间
  ↓
[15:30-16:00] 增量更新最新数据
  ↓
[16:00] 更新完成，保存状态
  ↓
[等待] 等待到第二天15:30
  ↓
[循环] 重复上述流程
```

---

## 📈 下载进度

### 查看实时进度

**方法1: 查看控制台输出**
```
批次 1: 下载 10 只股票
✓ 600000.SH 下载完成: 1234 条记录
✓ 600036.SH 下载完成: 1234 条记录
...
批量下载完成: 成功 10, 失败 0
```

**方法2: 查看状态文件**
```bash
cat data/download_status.json
```

**方法3: 查看日志文件**
```bash
tail -f logs/background_service_20260208.log
```

### 下载状态说明

```json
{
  "600000.SH": {
    "last_update": "2026-02-08 13:30:00",
    "records": 1234,
    "start_date": "20200101",
    "end_date": "20251231",
    "status": "success"
  }
}
```

**状态值**:
- `success`: 下载成功
- `error`: 下载失败
- `no_data`: 无数据

---

## 🔧 高级功能

### 1. 后台运行（Linux/Mac）

**使用 nohup**:
```bash
nohup python3 background_data_service.py > output.log 2>&1 &
```

**使用 screen**:
```bash
screen -S data_service
python3 background_data_service.py
# 按 Ctrl+A, D 分离会话
# screen -r data_service 重新连接
```

**使用 systemd**:
```bash
# 创建服务文件
sudo nano /etc/systemd/system/stock-data-service.service

[Unit]
Description=Stock Data Download Service
After=network.target

[Service]
Type=simple
User=your_username
WorkingDirectory=/path/to/quant_trading_pdf
ExecStart=/usr/bin/python3 background_data_service.py
Restart=always

[Install]
WantedBy=multi-user.target

# 启动服务
sudo systemctl start stock-data-service
sudo systemctl enable stock-data-service  # 开机自启
```

### 2. 后台运行（Windows）

**使用 pythonw**:
```cmd
pythonw background_data_service.py
```

**使用任务计划程序**:
1. 打开"任务计划程序"
2. 创建基本任务
3. 触发器: 系统启动时
4. 操作: 启动程序
   - 程序: `python.exe`
   - 参数: `background_data_service.py`
   - 起始于: `C:\Users\55155\quant_trading_pdf`

### 3. 断点续传

服务会自动保存下载状态到 `data/download_status.json`。

如果服务中断：
1. 重新启动服务
2. 服务会自动加载上次的状态
3. 跳过已下载的股票
4. 继续下载未完成的股票

### 4. 数据验证

**检查数据完整性**:
```python
import pandas as pd
from pathlib import Path

data_dir = Path('data/historical')
for file in data_dir.glob('*.csv'):
    df = pd.read_csv(file)
    print(f"{file.name}: {len(df)} 条记录")
```

---

## 📝 日志说明

### 日志文件位置

```
logs/background_service_20260208.log
```

### 日志级别

- `INFO`: 正常信息
- `WARNING`: 警告信息
- `ERROR`: 错误信息

### 日志示例

```
2026-02-08 13:30:00 - INFO - 后台数据下载服务初始化完成
2026-02-08 13:30:01 - INFO - 开始批量下载 12 只股票
2026-02-08 13:30:05 - INFO - ✓ 600000.SH 下载完成: 1234 条记录
2026-02-08 13:35:00 - INFO - 批量下载完成: 成功 12, 失败 0
2026-02-08 13:35:01 - INFO - 等待到 2026-02-09 15:30:00 进行更新
```

---

## ⚠️ 注意事项

### 1. API限制

- Tushare Pro免费版: 500次/天
- 建议使用积分版或付费版
- 合理设置并发数避免触发限流

### 2. 磁盘空间

- 每只股票约1-2MB数据
- 100只股票约100-200MB
- 确保有足够的磁盘空间

### 3. 网络连接

- 需要稳定的网络连接
- 建议使用有线网络
- 服务会自动重试失败的请求

### 4. 系统资源

- CPU: 低占用（< 10%）
- 内存: 约100-500MB
- 网络: 下载时约1-5Mbps

### 5. Tushare Token

确保在 `config.py` 中配置了有效的Token:
```python
TUSHARE_TOKEN = 'your_token_here'
```

---

## 🐛 故障排除

### 问题1: 服务无法启动

**症状**: 运行后立即退出

**解决方案**:
1. 检查Python版本（需要3.8+）
2. 检查依赖包是否安装
3. 检查Tushare Token是否配置
4. 查看日志文件了解详细错误

### 问题2: 下载失败

**症状**: 所有股票都下载失败

**解决方案**:
1. 检查网络连接
2. 检查Tushare Token是否有效
3. 检查是否触发API限流
4. 查看日志文件了解具体错误

### 问题3: 数据不完整

**症状**: 下载的数据条数少于预期

**解决方案**:
1. 检查股票是否在指定日期范围内上市
2. 检查是否有停牌期
3. 重新下载该股票数据

### 问题4: 服务占用资源过高

**症状**: CPU或内存占用过高

**解决方案**:
1. 减少并发数（max_concurrent）
2. 减少批次大小（batch_size）
3. 增加批次间延迟时间

---

## 📞 控制命令

### 启动服务
```bash
python background_data_service.py
```

### 停止服务
```
按 Ctrl+C
```

### 查看状态
```bash
# 查看日志
tail -f logs/background_service_*.log

# 查看下载状态
cat data/download_status.json

# 查看数据文件
ls -lh data/historical/
```

### 清理数据
```bash
# 删除所有下载的数据
rm -rf data/historical/*

# 删除状态文件（重新开始）
rm data/download_status.json

# 删除日志文件
rm logs/*.log
```

---

## 📊 性能指标

### 下载速度

- 单只股票: 2-5秒
- 10只股票（并发）: 10-20秒
- 100只股票: 2-5分钟

### 数据量

- 单只股票（2020-2025）: 约1200条记录
- 文件大小: 约1-2MB
- 100只股票: 约100-200MB

### 资源占用

- CPU: < 10%
- 内存: 100-500MB
- 网络: 1-5Mbps（下载时）

---

## 🎯 最佳实践

### 1. 合理设置股票池

- 不要一次下载太多股票（建议< 100只）
- 优先下载常用的股票
- 定期更新股票池

### 2. 定期检查日志

- 每天检查一次日志
- 关注错误和警告信息
- 及时处理异常情况

### 3. 备份数据

- 定期备份 `data/historical/` 目录
- 备份 `data/download_status.json`
- 使用版本控制或云存储

### 4. 监控服务状态

- 使用监控工具（如Supervisor）
- 设置告警通知
- 定期检查服务是否运行

---

## 📚 相关文档

- `ASYNC_FETCHER_GUIDE.md` - 异步数据获取指南
- `DATA_SPECIFICATION.md` - 数据规格说明
- `SYSTEM_STATUS_REPORT.md` - 系统状态报告

---

## ✅ 总结

### 优势

- ✅ 24小时自动运行
- ✅ 自动更新最新数据
- ✅ 完整的错误处理
- ✅ 断点续传支持
- ✅ 详细的日志记录

### 适用场景

- ✅ 需要大量历史数据
- ✅ 需要每日自动更新
- ✅ 长期运行的量化系统
- ✅ 数据备份和归档

### 下一步

1. 配置股票池
2. 启动服务
3. 监控下载进度
4. 验证数据完整性

---

**创建时间**: 2026-02-08
**版本**: 1.0
**状态**: ✅ 可用

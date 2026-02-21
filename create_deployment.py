"""
创建系统部署包
将所有核心文件打包，便于备份和部署
"""

import os
import shutil
import zipfile
from datetime import datetime


def create_deployment_package():
    """创建部署包"""

    print("=" * 80)
    print("量化交易系统 - 部署包创建工具")
    print("=" * 80)
    print()

    # 创建部署目录
    timestamp = datetime.now().strftime('%Y%m%d_%H%M%S')
    deploy_dir = f'deployment_package_{timestamp}'

    print(f"创建部署目录: {deploy_dir}")
    os.makedirs(deploy_dir, exist_ok=True)

    # 定义需要打包的文件
    core_files = [
        # 主程序文件
        'main.py',
        'config.py',
        'strategy.py',
        'strategy_with_news.py',
        'backtest.py',
        'learn.py',

        # 新闻爬虫模块
        'news_spider_v2.py',
        'news_analyzer.py',
        'news_integration_example.py',

        # 数据采集
        'tushare_data.py',
        'sina_data_fetcher.py',
        'async_data_fetcher.py',

        # 深度学习
        'deep_learning_models.py',
        'continuous_deep_learning.py',

        # 工具脚本
        'system_status.py',
        'demo_complete_workflow.py',
        'test_news_integration.py',

        # 启动脚本
        'START.bat',
        'start_trading_system.bat',
        'run_news_crawler.bat',
        'start_integrated_system.bat',

        # 配置文件
        'requirements.txt',
    ]

    # 文档文件
    doc_files = [
        'START_HERE.md',
        'QUICKSTART.md',
        'NEWS_SYSTEM_SUMMARY.md',
        'NEWS_INTEGRATION_COMPLETE.md',
        'NEWS_CRAWLER_DEPLOYMENT.md',
        'NEWS_SPIDER_GUIDE.md',
        'QUICK_START_GUIDE.md',
        '使用指南.md',
        'README.md',
    ]

    # 复制核心文件
    print("\n复制核心文件...")
    copied_count = 0
    for file in core_files:
        if os.path.exists(file):
            shutil.copy2(file, deploy_dir)
            print(f"  [OK] {file}")
            copied_count += 1
        else:
            print(f"  [SKIP] {file} (不存在)")

    # 复制文档文件
    print("\n复制文档文件...")
    doc_dir = os.path.join(deploy_dir, 'docs')
    os.makedirs(doc_dir, exist_ok=True)

    for file in doc_files:
        if os.path.exists(file):
            shutil.copy2(file, doc_dir)
            print(f"  [OK] {file}")
            copied_count += 1

    # 创建必要的目录结构
    print("\n创建目录结构...")
    dirs_to_create = [
        'data/news',
        'data/learning_results',
        'data/historical',
        'data/models',
        'data/dl_models',
        'logs',
        'reports',
        'results',
    ]

    for dir_path in dirs_to_create:
        full_path = os.path.join(deploy_dir, dir_path)
        os.makedirs(full_path, exist_ok=True)
        print(f"  [OK] {dir_path}/")

    # 复制示例数据
    print("\n复制示例数据...")
    if os.path.exists('data/learning_results/best_parameters.json'):
        shutil.copy2(
            'data/learning_results/best_parameters.json',
            os.path.join(deploy_dir, 'data/learning_results/')
        )
        print("  [OK] best_parameters.json")

    # 创建安装说明
    print("\n创建安装说明...")
    create_installation_guide(deploy_dir)

    # 创建快速启动指南
    create_quick_start(deploy_dir)

    # 创建压缩包
    print("\n创建压缩包...")
    zip_filename = f'{deploy_dir}.zip'

    with zipfile.ZipFile(zip_filename, 'w', zipfile.ZIP_DEFLATED) as zipf:
        for root, dirs, files in os.walk(deploy_dir):
            for file in files:
                file_path = os.path.join(root, file)
                arcname = os.path.relpath(file_path, deploy_dir)
                zipf.write(file_path, arcname)

    zip_size = os.path.getsize(zip_filename) / (1024 * 1024)

    print("\n" + "=" * 80)
    print("部署包创建完成！")
    print("=" * 80)
    print(f"\n部署目录: {deploy_dir}")
    print(f"压缩包: {zip_filename}")
    print(f"压缩包大小: {zip_size:.2f} MB")
    print(f"包含文件: {copied_count} 个")
    print("\n部署包内容:")
    print("  - 核心程序文件")
    print("  - 新闻爬虫系统")
    print("  - 深度学习模块")
    print("  - 启动脚本")
    print("  - 完整文档")
    print("  - 目录结构")
    print("\n使用方法:")
    print(f"  1. 解压 {zip_filename}")
    print("  2. 阅读 INSTALLATION.md")
    print("  3. 运行 START.bat")
    print("\n" + "=" * 80)

    return deploy_dir, zip_filename


def create_installation_guide(deploy_dir):
    """创建安装说明"""

    content = """# 量化交易系统 - 安装部署指南

## 📦 部署包内容

本部署包包含完整的量化交易系统，包括：
- 核心交易引擎
- 新闻爬虫和情绪分析
- 深度学习模块
- 持续学习系统
- 完整文档

## 🔧 系统要求

### 必需环境
- Windows 10/11
- Python 3.8 或更高版本
- 至少 2GB 可用内存
- 至少 5GB 可用磁盘空间

### 可选环境
- Tushare账号（用于获取股票数据）
- 微信Server酱（用于推送通知）

## 📥 安装步骤

### 第一步：解压文件
将部署包解压到目标目录，例如：
```
C:\\Users\\YourName\\quant_trading_system\\
```

### 第二步：安装Python依赖
打开命令提示符，进入解压目录：
```bash
cd C:\\Users\\YourName\\quant_trading_system
pip install -r requirements.txt
```

主要依赖包括：
- backtrader (回测框架)
- pandas, numpy (数据处理)
- scikit-learn (机器学习)
- tensorflow (深度学习)
- beautifulsoup4 (网页解析)
- requests (HTTP请求)

### 第三步：配置系统
编辑 `config.py` 文件，设置：
- 初始资金
- 交易参数
- Tushare Token (可选)
- 微信推送Token (可选)

### 第四步：测试运行
```bash
# 测试新闻爬虫
python news_spider_v2.py

# 测试情绪分析
python news_analyzer.py

# 查看系统状态
python system_status.py
```

### 第五步：启动系统
```bash
START.bat
```

## 🚀 快速开始

### 方式1：使用启动脚本（推荐）
双击 `START.bat`，选择相应功能

### 方式2：命令行
```bash
# 查看系统状态
python system_status.py

# 查看交易建议
python demo_complete_workflow.py

# 更新新闻
python news_spider_v2.py
python news_analyzer.py
```

## 📁 目录结构

```
quant_trading_system/
├── START.bat                    # 主启动脚本
├── config.py                    # 配置文件
├── main.py                      # 主程序
├── strategy.py                  # 交易策略
├── strategy_with_news.py        # 增强策略
├── news_spider_v2.py           # 新闻爬虫
├── news_analyzer.py            # 情绪分析
├── system_status.py            # 系统状态
├── requirements.txt            # 依赖列表
├── data/                       # 数据目录
│   ├── news/                  # 新闻数据
│   ├── learning_results/      # 学习结果
│   ├── historical/            # 历史数据
│   ├── models/                # 机器学习模型
│   └── dl_models/             # 深度学习模型
├── logs/                       # 日志目录
├── reports/                    # 报告目录
└── docs/                       # 文档目录
```

## ⚙️ 配置说明

### 基础配置 (config.py)
```python
# 初始资金
INITIAL_CASH = 1000000

# 交易参数
SHORT_MA_PERIOD = 5      # 短期均线
LONG_MA_PERIOD = 20      # 长期均线
STOP_LOSS_PCT = 0.05     # 止损5%
TAKE_PROFIT_PCT = 0.15   # 止盈15%
```

### Tushare配置（可选）
1. 注册Tushare账号: https://tushare.pro/register
2. 获取Token
3. 在config.py中设置：
```python
TUSHARE_TOKEN = "your_token_here"
```

### 微信推送配置（可选）
1. 注册Server酱: https://sct.ftqq.com/
2. 获取SendKey
3. 在config.py中设置：
```python
WECHAT_SENDKEY = "your_sendkey_here"
```

## 🔍 验证安装

运行测试脚本验证安装：
```bash
python system_status.py
```

应该看到：
- 市场情绪分析结果
- 交易建议
- 学习结果
- 系统状态

## 🆘 常见问题

### Q: pip install 失败
A: 尝试使用国内镜像：
```bash
pip install -r requirements.txt -i https://pypi.tuna.tsinghua.edu.cn/simple
```

### Q: 找不到模块
A: 确保在正确的目录下运行，并且已安装所有依赖

### Q: 新闻爬虫无数据
A: 正常，系统会使用示例数据。真实数据源可能需要额外配置

### Q: 深度学习模型加载失败
A: 首次运行会自动训练模型，需要一些时间

## 📞 获取帮助

- 查看文档: docs/目录
- 查看日志: logs/目录
- 运行诊断: python system_status.py

## 🎉 开始使用

安装完成后，运行：
```bash
START.bat
```

选择 [2] 查看市场情绪和交易建议，开始你的量化交易之旅！

---

**版本**: 1.0
**更新时间**: 2026-02-13
**支持**: 查看docs/目录获取更多文档
"""

    with open(os.path.join(deploy_dir, 'INSTALLATION.md'), 'w', encoding='utf-8') as f:
        f.write(content)

    print("  [OK] INSTALLATION.md")


def create_quick_start(deploy_dir):
    """创建快速启动指南"""

    content = """# 快速启动指南

## 🚀 三步开始使用

### 第一步：安装依赖
```bash
pip install -r requirements.txt
```

### 第二步：启动系统
```bash
START.bat
```

### 第三步：查看建议
选择 [2] 查看市场情绪和交易建议

## 📊 主要功能

1. **市场情绪分析** - 自动分析财经新闻，判断市场情绪
2. **动态仓位管理** - 根据情绪自动调整仓位
3. **智能止损止盈** - 动态调整风险参数
4. **持续学习** - 自动优化策略参数

## 💡 使用建议

- 每天早上运行一次新闻更新
- 根据系统建议调整交易策略
- 定期查看学习结果
- 保持风险控制意识

## 📁 重要文件

- `START.bat` - 主启动脚本
- `system_status.py` - 系统状态
- `INSTALLATION.md` - 详细安装说明
- `docs/` - 完整文档

---

**立即开始**: 运行 `START.bat`
"""

    with open(os.path.join(deploy_dir, 'QUICK_START.txt'), 'w', encoding='utf-8') as f:
        f.write(content)

    print("  [OK] QUICK_START.txt")


if __name__ == '__main__':
    try:
        deploy_dir, zip_file = create_deployment_package()
        print(f"\n[SUCCESS] 部署包已创建: {zip_file}")
    except Exception as e:
        print(f"\n[ERROR] 创建失败: {e}")
        import traceback
        traceback.print_exc()

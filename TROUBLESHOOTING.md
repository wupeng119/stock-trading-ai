"""
量化交易系统 - 运行状态监控和故障排除指南

如果您在运行 python main.py --mode backtest 时遇到问题，
请参考以下故障排除方案。
"""

print("=" * 70)
print("量化交易系统 - 故障排除指南".center(70))
print("=" * 70)
print()

# 常见问题和解决方案
problems = {
    "1": {
        "问题": "ModuleNotFoundError: No module named 'xxx'",
        "原因": "缺少依赖库",
        "解决方案": [
            "运行: pip install -r requirements.txt",
            "或单独安装: pip install 库名",
            "如果是TA-Lib，可以跳过（系统会自动使用pandas替代）"
        ]
    },
    "2": {
        "问题": "数据获取失败 / akshare错误",
        "原因": "网络问题或akshare接口不稳定",
        "解决方案": [
            "系统会自动使用模拟数据",
            "或稍后重试",
            "或更新akshare: pip install --upgrade akshare"
        ]
    },
    "3": {
        "问题": "backtrader相关错误",
        "原因": "backtrader版本问题",
        "解决方案": [
            "重新安装: pip uninstall backtrader",
            "然后: pip install backtrader",
            "或使用特定版本: pip install backtrader==1.9.78.123"
        ]
    },
    "4": {
        "问题": "matplotlib中文显示问题",
        "原因": "缺少中文字体",
        "解决方案": [
            "Windows: 系统自带SimHei字体，应该正常",
            "Linux: sudo apt-get install fonts-wqy-zenhei",
            "Mac: 使用系统自带的中文字体"
        ]
    },
    "5": {
        "问题": "运行很慢 / 卡住不动",
        "原因": "首次运行需要下载数据",
        "解决方案": [
            "请耐心等待3-5分钟",
            "查看日志文件了解进度: logs/trading_*.log",
            "如果超过10分钟，按Ctrl+C中断，检查网络"
        ]
    },
    "6": {
        "问题": "Permission denied / 权限错误",
        "原因": "文件权限问题",
        "解决方案": [
            "Windows: 以管理员身份运行命令行",
            "Linux/Mac: 使用 sudo 或修改文件权限"
        ]
    },
    "7": {
        "问题": "内存不足 / MemoryError",
        "原因": "数据量太大",
        "解决方案": [
            "减少回测时间范围",
            "修改config.py中的日期范围",
            "关闭其他占用内存的程序"
        ]
    }
}

print("常见问题快速索引：")
print()
for key, value in problems.items():
    print(f"{key}. {value['问题']}")
print()
print("=" * 70)
print()

# 详细解决方案
for key, value in problems.items():
    print(f"【问题{key}】{value['问题']}")
    print(f"原因: {value['原因']}")
    print("解决方案:")
    for i, solution in enumerate(value['解决方案'], 1):
        print(f"  {i}) {solution}")
    print()

print("=" * 70)
print()
print("如果您的问题不在上述列表中，请检查：")
print()
print("1. Python版本是否 >= 3.8")
print("   检查: python --version")
print()
print("2. 依赖是否全部安装")
print("   检查: pip list | grep -E 'pandas|numpy|backtrader|akshare'")
print()
print("3. 查看详细错误日志")
print("   位置: logs/trading_*.log")
print()
print("4. 查看系统测试结果")
print("   运行: python test_system.py")
print()
print("=" * 70)
print()
print("预期的正常运行流程：")
print()
print("1. 系统启动")
print("   ✓ 加载配置...")
print("   ✓ 验证参数...")
print()
print("2. 数据获取（首次运行需要3-5分钟）")
print("   ✓ 从akshare获取数据...")
print("   ✓ 数据清洗...")
print("   ✓ 计算技术指标...")
print("   ✓ 数据已缓存")
print()
print("3. 回测执行")
print("   ✓ 初始化回测引擎...")
print("   ✓ 加载策略...")
print("   ✓ 运行回测...")
print("   ✓ 计算性能指标...")
print()
print("4. 生成报告")
print("   ✓ 生成Excel报告...")
print("   ✓ 绘制图表...")
print("   ✓ 保存结果...")
print()
print("5. 完成")
print("   ✓ 回测完成！")
print("   ✓ 报告位置: reports/")
print("   ✓ 图表位置: charts/")
print()
print("=" * 70)
print()
print("成功运行后，您应该看到类似以下的输出：")
print()
print("""
╔═══════════════════════════════════════════════════════════╗
║                                                           ║
║           量化交易系统 v1.0                               ║
║           Quantitative Trading System                     ║
║                                                           ║
║           交易标的: 沪深300ETF (510300)                   ║
║           策略类型: 均线交叉 + 成交量验证                 ║
║                                                           ║
╚═══════════════════════════════════════════════════════════╝

============================================================
回测模式
============================================================

开始回测...
✓ 数据获取完成，共1234条记录
✓ 策略初始化完成
✓ 回测执行中...

============================================================
回测性能指标
============================================================

【资金情况】
初始资金: 100,000.00元
最终资金: 115,500.00元
总收益: 15,500.00元
总收益率: 15.50%
年化收益率: 12.35%

【风险指标】
夏普比率: 1.85
最大回撤: -8.20%
最大回撤持续天数: 45天

【交易统计】
总交易次数: 45次
盈利次数: 25次
亏损次数: 20次
胜率: 55.56%
盈亏比: 1.80
月均交易次数: 7.50次

============================================================

回测完成！
报告已保存至: reports/
图表已保存至: charts/
""")
print()
print("=" * 70)
print()
print("如果您看到上述输出，恭喜！系统运行成功！")
print()
print("接下来您可以：")
print("1. 打开 reports/ 目录查看Excel报告")
print("2. 打开 charts/ 目录查看净值曲线图")
print("3. 尝试参数优化: python main.py --mode optimize")
print("4. 尝试模拟交易: python main.py --mode live --simulation")
print()
print("=" * 70)

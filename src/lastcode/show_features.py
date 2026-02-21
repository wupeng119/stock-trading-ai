"""
查看模型使用的特征 - 快速查询脚本
"""

from config import Config
from deep_model import FeatureEngineer
import pandas as pd
import numpy as np


def show_features():
    """显示所有特征及其说明"""
    print("\n" + "=" * 70)
    print("深度学习模型使用的数据特征")
    print("=" * 70)

    features_info = [
        ("收益率特征", [
            ("returns", "简单收益率", "(close - close_前日) / close_前日"),
            ("log_returns", "对数收益率", "ln(close / close_前日)"),
        ]),
        ("均线特征", [
            ("ma_5", "5日均线偏离度", "(MA5 - close) / close"),
            ("ma_10", "10日均线偏离度", "(MA10 - close) / close"),
            ("ma_20", "20日均线偏离度", "(MA20 - close) / close"),
            ("ma_60", "60日均线偏离度", "(MA60 - close) / close"),
        ]),
        ("技术指标", [
            ("rsi_14", "14日RSI", "相对强弱指标 (0-100)"),
            ("macd", "MACD线", "EMA12 - EMA26"),
            ("macd_signal", "MACD信号线", "MACD的9日EMA"),
            ("macd_hist", "MACD柱", "MACD - 信号线"),
        ]),
        ("布林带", [
            ("bb_upper", "上轨偏离度", "(上轨 - close) / close"),
            ("bb_lower", "下轨偏离度", "(close - 下轨) / close"),
            ("bb_width", "带宽", "4 × std20 / MA20"),
        ]),
        ("波动率与成交量", [
            ("atr_14", "14日ATR", "平均真实波幅 / close"),
            ("volume_ratio", "量比", "当日量 / 5日平均量"),
        ]),
        ("价格位置", [
            ("price_position", "价格位置", "(close - L20) / (H20 - L20)"),
        ]),
    ]

    total_features = 0
    for category, features in features_info:
        print(f"\n【{category}】")
        print("-" * 70)
        for name, desc, formula in features:
            print(f"  {name:20s} - {desc:20s} | {formula}")
            total_features += 1

    print("\n" + "=" * 70)
    print(f"总计: {total_features} 个特征")
    print("=" * 70)


def show_data_example():
    """显示数据示例"""
    print("\n" + "=" * 70)
    print("数据示例")
    print("=" * 70)

    # 生成示例数据
    dates = pd.date_range('2023-01-01', periods=100, freq='D')
    np.random.seed(42)
    price = 100 * np.exp(np.cumsum(np.random.randn(100) * 0.02))

    df = pd.DataFrame({
        'date': dates,
        'open': price * (1 + np.random.randn(100) * 0.01),
        'high': price * (1 + abs(np.random.randn(100)) * 0.02),
        'low': price * (1 - abs(np.random.randn(100)) * 0.02),
        'close': price,
        'volume': np.random.randint(1000000, 10000000, 100)
    })

    print("\n原始数据 (OHLCV):")
    print(df.head(3).to_string(index=False))

    # 构建特征
    df_features = FeatureEngineer.build(df)

    print(f"\n特征工程后 (前3行, 显示部分特征):")
    cols_to_show = ['date', 'close', 'returns', 'ma_5', 'rsi_14', 'macd', 'volume_ratio']
    print(df_features[cols_to_show].head(3).to_string(index=False))

    print(f"\n特征总数: {len(df_features.columns) - 6} 个 (排除OHLCV和date)")
    print(f"数据行数: {len(df)} → {len(df_features)} (删除了含NaN的行)")


def show_config():
    """显示配置信息"""
    print("\n" + "=" * 70)
    print("深度学习配置")
    print("=" * 70)

    dl_config = Config.DEEP_LEARNING

    print(f"\n序列长度: {dl_config['sequence_length']} 天")
    print(f"预测目标: 未来 {dl_config['prediction_horizon']} 天涨跌")

    print(f"\n配置的特征列表 ({len(dl_config['features'])}个):")
    for i, feat in enumerate(dl_config['features'], 1):
        print(f"  {i:2d}. {feat}")

    print(f"\n数据集划分:")
    train_ratio = dl_config['training']['train_ratio']
    val_ratio = dl_config['training']['val_ratio']
    test_ratio = 1 - train_ratio - val_ratio
    print(f"  训练集: {train_ratio*100:.0f}%")
    print(f"  验证集: {val_ratio*100:.0f}%")
    print(f"  测试集: {test_ratio*100:.0f}%")


def main():
    """主函数"""
    print("\n" + "=" * 70)
    print("深度学习模型数据特征查询")
    print("=" * 70)

    # 1. 显示特征列表
    show_features()

    # 2. 显示配置
    show_config()

    # 3. 显示数据示例
    show_data_example()

    print("\n" + "=" * 70)
    print("查询完成")
    print("=" * 70)
    print("\n详细说明请查看: 数据说明.md")


if __name__ == '__main__':
    main()

"""
机器学习智能选股推荐系统
功能：
1. 加载训练好的ML模型
2. 获取实时股票数据
3. 使用模型预测潜力股
4. 推送TOP 10到微信
"""
import sys
import io
sys.stdout = io.TextIOWrapper(sys.stdout.buffer, encoding='utf-8')

import pickle
import pandas as pd
import numpy as np
from pathlib import Path
from datetime import datetime
import logging
import warnings
warnings.filterwarnings('ignore')

# 配置日志
logging.basicConfig(
    level=logging.INFO,
    format='%(asctime)s - %(levelname)s - %(message)s',
    handlers=[
        logging.FileHandler('logs/ml_recommender.log', encoding='utf-8'),
        logging.StreamHandler()
    ]
)
logger = logging.getLogger(__name__)

class MLStockRecommender:
    """机器学习智能选股推荐器"""

    def __init__(self):
        self.model_dir = Path('data/ml_models')
        self.models = {}
        self.scaler = None
        self.load_models()

    def load_models(self):
        """加载训练好的模型"""
        logger.info("=" * 60)
        logger.info("加载机器学习模型")
        logger.info("=" * 60)

        model_files = {
            'RandomForest': 'RandomForest_local_data.pkl',
            'GradientBoosting': 'GradientBoosting_local_data.pkl',
        }

        for name, filename in model_files.items():
            path = self.model_dir / filename
            if path.exists():
                try:
                    with open(path, 'rb') as f:
                        self.models[name] = pickle.load(f)
                    logger.info(f"✓ 加载模型: {name}")
                except Exception as e:
                    logger.warning(f"✗ 加载模型失败 {name}: {e}")

        # 加载scaler
        scaler_path = self.model_dir / 'scaler_main_local_data.pkl'
        if scaler_path.exists():
            try:
                with open(scaler_path, 'rb') as f:
                    self.scaler = pickle.load(f)
                logger.info("✓ 加载特征缩放器")
            except Exception as e:
                logger.warning(f"✗ 加载scaler失败: {e}")

        logger.info(f"总共加载模型: {len(self.models)} 个")
        logger.info("=" * 60)

    def get_stock_data(self):
        """获取股票数据 - 优先使用历史数据"""
        logger.info("加载历史股票数据...")

        data_dir = Path('data/historical_data')
        stock_data = []

        csv_files = list(data_dir.glob('*.csv'))[:500]  # 取500只
        logger.info(f"找到 {len(csv_files)} 个数据文件")

        for i, csv_file in enumerate(csv_files):
            try:
                code = csv_file.stem  # sh600000
                df = pd.read_csv(csv_file)

                if len(df) < 5:
                    continue

                # 取最近一天数据
                latest = df.iloc[-1]
                prev = df.iloc[-2] if len(df) > 1 else latest

                price = float(latest.get('close', latest.get('收盘', 0)))
                open_price = float(latest.get('open', latest.get('开盘', price)))
                high = float(latest.get('high', latest.get('最高', price)))
                low = float(latest.get('low', latest.get('最低', price)))
                volume = float(latest.get('volume', latest.get('成交量', 0)))
                amount = float(latest.get('amount', latest.get('成交额', 0)))

                prev_close = float(prev.get('close', prev.get('收盘', price)))
                change_pct = (price - prev_close) / prev_close * 100 if prev_close > 0 else 0

                if price > 0:
                    stock_data.append({
                        'code': code,
                        'name': str(latest.get('name', latest.get('名称', code))),
                        'price': price,
                        'open': open_price,
                        'high': high,
                        'low': low,
                        'volume': volume,
                        'amount': amount,
                        'change_pct': change_pct,
                        'turnover': float(latest.get('turnover', latest.get('换手率', 0))),
                    })
            except Exception as e:
                continue

            if (i + 1) % 100 == 0:
                logger.info(f"进度: {i+1}/{len(csv_files)}, 成功: {len(stock_data)}")

        logger.info(f"加载数据完成: {len(stock_data)} 只股票")
        return pd.DataFrame(stock_data)

    def extract_features(self, df):
        """提取特征"""
        features = pd.DataFrame()

        # 价格特征
        features['price_position'] = (df['price'] - df['low']) / (df['high'] - df['low'] + 0.001)
        features['price_change'] = df['change_pct']

        # 成交量特征
        features['volume_ratio'] = df['volume'] / (df['volume'].mean() + 1)
        features['amount_ratio'] = df['amount'] / (df['amount'].mean() + 1)

        # 振幅
        features['amplitude'] = (df['high'] - df['low']) / (df['open'] + 0.001) * 100

        # 换手率
        features['turnover'] = df['turnover'].fillna(0)

        # 开盘强度
        features['open_strength'] = (df['open'] - df['low']) / (df['high'] - df['low'] + 0.001)

        # 收盘强度
        features['close_strength'] = (df['price'] - df['open']) / (df['open'] + 0.001) * 100

        return features.fillna(0)

    def predict_potential(self, df):
        """使用模型预测潜力股"""
        if df.empty or not self.models:
            return df

        logger.info("使用ML模型预测...")

        # 提取特征
        features = self.extract_features(df)
        feature_cols = ['price_position', 'price_change', 'volume_ratio',
                       'amount_ratio', 'amplitude', 'turnover',
                       'open_strength', 'close_strength']

        X = features[feature_cols].values

        # 标准化
        if self.scaler:
            try:
                X = self.scaler.transform(X)
            except:
                from sklearn.preprocessing import StandardScaler
                scaler = StandardScaler()
                X = scaler.fit_transform(X)

        # 模型预测
        predictions = {}
        for name, model in self.models.items():
            try:
                # 获取预测概率
                if hasattr(model, 'predict_proba'):
                    proba = model.predict_proba(X)
                    if proba.shape[1] > 1:
                        predictions[name] = proba[:, 1]  # 正类概率
                    else:
                        predictions[name] = proba[:, 0]
                else:
                    predictions[name] = model.predict(X)
                logger.info(f"  {name} 预测完成")
            except Exception as e:
                logger.warning(f"  {name} 预测失败: {e}")

        # 综合评分
        if predictions:
            df['ml_score'] = np.mean(list(predictions.values()), axis=0) * 100
        else:
            df['ml_score'] = 50

        return df

    def calculate_comprehensive_score(self, df):
        """计算综合评分"""
        # ML模型分数 (40%)
        ml_weight = 0.4

        # 技术面分数 (30%)
        tech_score = pd.Series(0, index=df.index)
        # 价格在日内高位
        tech_score += (df['price_position'] > 0.7).astype(int) * 10
        # 涨幅适中 (1-5%)
        tech_score += ((df['change_pct'] > 1) & (df['change_pct'] < 5)).astype(int) * 10
        # 放量
        tech_score += (df['volume_ratio'] > 1.5).astype(int) * 10
        tech_weight = 0.3

        # 活跃度分数 (30%)
        active_score = pd.Series(0, index=df.index)
        # 换手率适中
        active_score += ((df['turnover'] > 1) & (df['turnover'] < 10)).astype(int) * 15
        # 成交额大
        active_score += (df['amount_ratio'] > 1).astype(int) * 15
        active_weight = 0.3

        # 综合评分
        df['total_score'] = (
            df['ml_score'] * ml_weight +
            tech_score * tech_weight +
            active_score * active_weight
        )

        return df

    def get_recommendations(self, top_n=10):
        """获取推荐股票"""
        logger.info("=" * 60)
        logger.info(f"开始智能选股 - {datetime.now().strftime('%Y-%m-%d %H:%M:%S')}")
        logger.info("=" * 60)

        # 获取数据
        df = self.get_stock_data()
        if df.empty:
            logger.error("获取股票数据失败")
            return []

        # 过滤条件
        df = df[df['price'] > 2]  # 价格大于2元
        df = df[df['price'] < 100]  # 价格小于100元
        df = df[df['volume'] > 0]  # 有成交

        logger.info(f"过滤后股票数: {len(df)}")

        # 提取特征
        features = self.extract_features(df)
        for col in features.columns:
            df[col] = features[col].values

        # ML预测
        df = self.predict_potential(df)

        # 综合评分
        df = self.calculate_comprehensive_score(df)

        # 排序
        df = df.sort_values('total_score', ascending=False)

        # 获取TOP N
        top_stocks = df.head(top_n)

        recommendations = []
        for _, row in top_stocks.iterrows():
            recommendations.append({
                'code': row['code'],
                'name': row['name'],
                'price': row['price'],
                'change_pct': row['change_pct'],
                'ml_score': row['ml_score'],
                'total_score': row['total_score'],
                'volume_ratio': row.get('volume_ratio', 1),
                'turnover': row.get('turnover', 0),
            })

        logger.info(f"选出TOP {len(recommendations)} 只潜力股")
        return recommendations

    def send_to_wechat(self, recommendations):
        """发送推荐到微信"""
        if not recommendations:
            logger.warning("没有推荐股票")
            return False

        try:
            from wechat_notifier import WeChatNotifier
            notifier = WeChatNotifier()

            # 构建消息
            title = f"🤖 ML智能选股 TOP10 ({datetime.now().strftime('%m-%d %H:%M')})"

            lines = []
            lines.append("=" * 35)
            lines.append("📈 机器学习潜力股推荐")
            lines.append("=" * 35)
            lines.append("")

            for i, stock in enumerate(recommendations, 1):
                code = stock['code']
                name = stock['name']
                price = stock['price']
                change = stock['change_pct']
                ml_score = stock['ml_score']
                total_score = stock['total_score']

                change_str = f"+{change:.2f}%" if change > 0 else f"{change:.2f}%"

                lines.append(f"{i}. {name} ({code})")
                lines.append(f"   💰 {price:.2f}元 ({change_str})")
                lines.append(f"   🎯 ML评分: {ml_score:.1f} | 综合: {total_score:.1f}")
                lines.append("")

            lines.append("=" * 35)
            lines.append("⚠️ 仅供参考，投资需谨慎")
            lines.append(f"🕐 生成时间: {datetime.now().strftime('%H:%M:%S')}")

            message = "\n".join(lines)

            # 发送
            success = notifier.send(title, message)

            if success:
                logger.info("✅ 推荐已发送到微信")
            else:
                logger.error("❌ 微信发送失败")

            # 打印到控制台
            print("\n" + message)

            return success

        except Exception as e:
            logger.error(f"发送微信失败: {e}")
            return False


def main():
    """主函数"""
    print("=" * 60)
    print("🤖 机器学习智能选股系统")
    print("=" * 60)

    recommender = MLStockRecommender()

    # 获取推荐
    recommendations = recommender.get_recommendations(top_n=10)

    # 发送到微信
    if recommendations:
        recommender.send_to_wechat(recommendations)

        # 保存推荐记录
        import json
        save_path = Path('data/ml_recommendations')
        save_path.mkdir(parents=True, exist_ok=True)

        filename = f"recommendations_{datetime.now().strftime('%Y%m%d_%H%M%S')}.json"
        with open(save_path / filename, 'w', encoding='utf-8') as f:
            json.dump({
                'time': datetime.now().isoformat(),
                'recommendations': recommendations
            }, f, ensure_ascii=False, indent=2)

        logger.info(f"推荐已保存: {filename}")
    else:
        logger.warning("没有生成推荐")


if __name__ == '__main__':
    main()

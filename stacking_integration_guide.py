"""
集成Stacking到现有系统 - 完整指南

这个文件展示如何将Stacking集成优化应用到您的stock_selector.py
"""

# ============================================================
# 步骤1：修改 stock_selector.py
# ============================================================

"""
在 stock_selector.py 的开头添加：
"""

from stacking_enhanced_predictor import StackingEnhancedPredictor

"""
在 StockSelector 类的 __init__ 方法中添加：
"""

class StockSelector:
    def __init__(self, stock_pool='hs300', use_ml=True, use_multi_source=True):
        # ... 您原有的代码 ...

        # 新增：Stacking增强预测器
        self.stacking_predictor = StackingEnhancedPredictor(
            use_stacking=True,  # 使用Stacking集成
            use_voting=False    # 不使用Voting
        )
        logger.info("✓ Stacking增强预测器已初始化")

"""
修改选股方法，使用Stacking预测：
"""

def select_stocks(self, top_n=10):
    """
    选股主函数（使用Stacking增强）
    """
    logger.info("=" * 80)
    logger.info("开始选股（Stacking增强版）")
    logger.info("=" * 80)

    # 1. 获取股票池
    stock_pool = self.get_stock_pool()

    # 2. 准备训练数据
    X_train, y_train = self.prepare_training_data(stock_pool)

    # 3. 训练Stacking模型
    if not hasattr(self.stacking_predictor, 'ensemble_model') or \
       self.stacking_predictor.ensemble_model is None:
        logger.info("训练Stacking模型...")
        self.stacking_predictor.train(X_train, y_train)

    # 4. 预测所有股票
    predictions = []
    for symbol in stock_pool:
        try:
            # 获取数据
            df = self.fetch_stock_data(symbol)

            # 计算特征
            features = self.extract_features(df)

            # Stacking预测
            pred_proba = self.stacking_predictor.predict(features)

            predictions.append({
                'symbol': symbol,
                'score': pred_proba * 100,  # 转换为0-100分
                'prediction': pred_proba
            })

        except Exception as e:
            logger.warning(f"预测 {symbol} 失败: {e}")
            continue

    # 5. 排序并返回Top N
    predictions.sort(key=lambda x: x['score'], reverse=True)
    top_stocks = predictions[:top_n]

    # 6. 输出结果
    self.print_results(top_stocks)

    return top_stocks


def prepare_training_data(self, stock_pool):
    """
    准备训练数据

    返回:
        X: 特征矩阵
        y: 标签（0或1）
    """
    X_list = []
    y_list = []

    for symbol in stock_pool[:100]:  # 使用前100只股票训练
        try:
            # 获取历史数据
            df = self.fetch_stock_data(symbol, days=120)

            # 计算特征
            features = self.extract_features(df)

            # 计算标签（未来5日收益率>0）
            future_return = (df['close'].iloc[-1] / df['close'].iloc[-6] - 1)
            label = 1 if future_return > 0 else 0

            X_list.append(features)
            y_list.append(label)

        except:
            continue

    X = np.array(X_list)
    y = np.array(y_list)

    logger.info(f"训练数据准备完成: {len(X)} 样本")
    return X, y


def extract_features(self, df):
    """
    提取特征向量

    返回:
        np.array: 特征向量
    """
    features = []

    # 价格特征
    features.append(df['close'].iloc[-1] / df['close'].rolling(20).mean().iloc[-1])  # 价格/MA20
    features.append(df['close'].iloc[-1] / df['close'].rolling(60).mean().iloc[-1])  # 价格/MA60

    # 动量特征
    features.append((df['close'].iloc[-1] / df['close'].iloc[-6] - 1) * 100)   # 5日动量
    features.append((df['close'].iloc[-1] / df['close'].iloc[-21] - 1) * 100)  # 20日动量

    # 技术指标
    ma5 = df['close'].rolling(5).mean().iloc[-1]
    ma10 = df['close'].rolling(10).mean().iloc[-1]
    ma20 = df['close'].rolling(20).mean().iloc[-1]
    features.append(1 if ma5 > ma10 > ma20 else 0)  # 多头排列

    # MACD
    ema12 = df['close'].ewm(span=12).mean().iloc[-1]
    ema26 = df['close'].ewm(span=26).mean().iloc[-1]
    macd = ema12 - ema26
    features.append(macd)

    # RSI
    delta = df['close'].diff()
    gain = (delta.where(delta > 0, 0)).rolling(14).mean().iloc[-1]
    loss = (-delta.where(delta < 0, 0)).rolling(14).mean().iloc[-1]
    rs = gain / (loss + 1e-10)
    rsi = 100 - (100 / (1 + rs))
    features.append(rsi)

    # 波动率
    volatility = df['close'].pct_change().rolling(20).std().iloc[-1] * np.sqrt(252)
    features.append(volatility)

    # 成交量
    volume_ratio = df['volume'].iloc[-1] / df['volume'].rolling(20).mean().iloc[-1]
    features.append(volume_ratio)

    return np.array(features)


def print_results(self, top_stocks):
    """
    打印选股结果
    """
    print("\n" + "=" * 80)
    print("Stacking集成选股结果".center(80))
    print("=" * 80)
    print()

    for i, stock in enumerate(top_stocks, 1):
        print(f"{i}. {stock['symbol']}")
        print(f"   评分: {stock['score']:.1f}/100")
        print(f"   预测概率: {stock['prediction']:.2%}")
        print()


# ============================================================
# 步骤2：测试Stacking集成
# ============================================================

def test_stacking_integration():
    """
    测试Stacking集成效果
    """
    print("=" * 80)
    print("测试Stacking集成".center(80))
    print("=" * 80)
    print()

    # 1. 初始化选股器
    selector = StockSelector(
        stock_pool='hs300',
        use_ml=True
    )

    # 2. 选股
    top_stocks = selector.select_stocks(top_n=10)

    # 3. 输出结果
    print("\n" + "=" * 80)
    print("测试完成".center(80))
    print("=" * 80)
    print(f"成功选出 {len(top_stocks)} 只股票")


# ============================================================
# 步骤3：对比测试（Stacking vs 原始方法）
# ============================================================

def compare_methods():
    """
    对比Stacking和原始方法的效果
    """
    print("=" * 80)
    print("方法对比测试".center(80))
    print("=" * 80)
    print()

    # 生成测试数据
    np.random.seed(42)
    n_samples = 1000
    n_features = 10

    X = np.random.randn(n_samples, n_features)
    y = (X[:, 0] + X[:, 1] > 0).astype(int)  # 简单的线性关系

    X_train, X_test, y_train, y_test = train_test_split(
        X, y, test_size=0.2, random_state=42
    )

    # 方法1：单一Random Forest
    print("方法1：单一Random Forest")
    rf = RandomForestClassifier(n_estimators=100, random_state=42)
    rf.fit(X_train, y_train)
    rf_score = rf.score(X_test, y_test)
    print(f"  准确率: {rf_score:.2%}")
    print()

    # 方法2：Stacking集成
    print("方法2：Stacking集成")
    stacking = StackingEnhancedPredictor(use_stacking=True)
    results = stacking.train(X, y, test_size=0.2)
    stacking_score = results['test']['accuracy']
    print(f"  准确率: {stacking_score:.2%}")
    print()

    # 对比
    print("=" * 80)
    print("对比结果".center(80))
    print("=" * 80)
    print(f"单一RF准确率: {rf_score:.2%}")
    print(f"Stacking准确率: {stacking_score:.2%}")
    print(f"提升: {(stacking_score - rf_score) * 100:.1f}个百分点")
    print()

    if stacking_score > rf_score:
        print("✓ Stacking集成效果更好！")
    else:
        print("⚠ 需要更多数据或调整参数")


# ============================================================
# 步骤4：完整使用示例
# ============================================================

def complete_example():
    """
    完整使用示例
    """
    print("=" * 80)
    print("Stacking集成 - 完整示例".center(80))
    print("=" * 80)
    print()

    # 1. 创建预测器
    predictor = StackingEnhancedPredictor(use_stacking=True)

    # 2. 准备数据（示例）
    print("准备训练数据...")
    np.random.seed(42)
    X = np.random.randn(1000, 10)
    y = (X[:, 0] + X[:, 1] > 0).astype(int)

    # 3. 训练模型
    print("\n训练Stacking模型...")
    results = predictor.train(X, y, test_size=0.2)

    # 4. 查看结果
    print("\n" + "=" * 80)
    print("训练结果".center(80))
    print("=" * 80)
    print(f"训练集准确率: {results['train']['accuracy']:.2%}")
    print(f"测试集准确率: {results['test']['accuracy']:.2%}")
    print(f"AUC: {results['test']['auc']:.3f}")
    print(f"F1分数: {results['test']['f1']:.3f}")

    # 5. 预测新数据
    print("\n预测新数据...")
    X_new = np.random.randn(5, 10)
    predictions = predictor.predict(X_new)

    print("\n预测结果:")
    for i, pred in enumerate(predictions, 1):
        print(f"  样本{i}: {pred:.2%}")

    # 6. 保存模型
    print("\n保存模型...")
    predictor.save_model('models/stacking_model.pkl')
    print("✓ 模型已保存")

    # 7. 加载模型
    print("\n加载模型...")
    predictor_loaded = StackingEnhancedPredictor()
    predictor_loaded.load_model('models/stacking_model.pkl')
    print("✓ 模型已加载")


# ============================================================
# 主程序
# ============================================================

if __name__ == '__main__':
    import sys

    if len(sys.argv) > 1:
        mode = sys.argv[1]

        if mode == 'test':
            test_stacking_integration()
        elif mode == 'compare':
            compare_methods()
        elif mode == 'example':
            complete_example()
        else:
            print(f"未知模式: {mode}")
            print("可用模式: test, compare, example")
    else:
        # 默认运行完整示例
        complete_example()

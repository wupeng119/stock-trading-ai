# -*- coding: utf-8 -*-
"""
优化1: DuckDB持久化数据库
- 把Parquet注册为DuckDB视图
- 支持SQL查询、索引、聚合
- 无需每次扫描全部文件
"""
import duckdb
from pathlib import Path
import time

DATA_DIR = Path('data/cleaned')
DB_PATH = Path('data/stock_data.duckdb')


def init_duckdb():
    """初始化DuckDB数据库"""
    print("Initializing DuckDB database...")

    # 创建持久化数据库
    con = duckdb.connect(str(DB_PATH))

    # 注册Parquet文件为视图
    parquet_file = DATA_DIR / 'cleaned_stocks.parquet'
    if parquet_file.exists():
        con.execute(f"""
            CREATE OR REPLACE VIEW stocks AS
            SELECT * FROM read_parquet('{parquet_file}')
        """)
        print(f"  Registered: cleaned_stocks.parquet")

    # 注册特征文件
    features_file = DATA_DIR / 'enhanced_features.parquet'
    if features_file.exists():
        con.execute(f"""
            CREATE OR REPLACE VIEW features AS
            SELECT * FROM read_parquet('{features_file}')
        """)
        print(f"  Registered: enhanced_features.parquet")

    # 创建索引表（物化视图）- 使用中文列名
    print("  Creating materialized indexes...")
    con.execute("""
        CREATE OR REPLACE TABLE stock_index AS
        SELECT DISTINCT "股票代码" as code,
               MIN("日期") as first_date,
               MAX("日期") as last_date,
               COUNT(*) as record_count
        FROM stocks
        GROUP BY "股票代码"
    """)

    con.close()
    print(f"  Database saved to: {DB_PATH}")
    return DB_PATH


class StockDB:
    """DuckDB股票数据查询类"""

    def __init__(self, db_path=None):
        self.db_path = db_path or DB_PATH
        self.con = None

    def connect(self):
        if self.con is None:
            self.con = duckdb.connect(str(self.db_path), read_only=True)
        return self.con

    def close(self):
        if self.con:
            self.con.close()
            self.con = None

    def query(self, sql):
        """执行SQL查询"""
        con = self.connect()
        return con.execute(sql).fetchdf()

    def get_stock(self, code, start_date=None, end_date=None):
        """获取单只股票数据"""
        sql = f"""SELECT * FROM stocks WHERE "股票代码" = '{code}'"""
        if start_date:
            sql += f""" AND "日期" >= '{start_date}'"""
        if end_date:
            sql += f""" AND "日期" <= '{end_date}'"""
        sql += """ ORDER BY "日期" """
        return self.query(sql)

    def get_stocks_by_date(self, date):
        """获取某日所有股票数据"""
        return self.query(f"""SELECT * FROM stocks WHERE "日期" = '{date}'""")

    def get_latest_data(self, limit=100):
        """获取最新数据"""
        return self.query(f"""
            SELECT * FROM stocks
            WHERE "日期" = (SELECT MAX("日期") FROM stocks)
            LIMIT {limit}
        """)

    def get_stock_list(self):
        """获取股票列表"""
        return self.query("SELECT * FROM stock_index ORDER BY code")

    def aggregate_by_date(self, agg_func='AVG', column='收盘价'):
        """按日期聚合"""
        return self.query(f"""
            SELECT "日期" as date, {agg_func}("{column}") as value
            FROM stocks
            GROUP BY "日期"
            ORDER BY "日期"
        """)


def benchmark_comparison():
    """对比DuckDB vs Pandas读取性能"""
    import pandas as pd

    parquet_file = DATA_DIR / 'cleaned_stocks.parquet'

    print("\n" + "=" * 60)
    print("Performance Benchmark: DuckDB vs Pandas")
    print("=" * 60)

    # Pandas读取
    start = time.time()
    df_pandas = pd.read_parquet(parquet_file)
    pandas_time = time.time() - start
    print(f"\nPandas read_parquet: {pandas_time:.2f}s ({len(df_pandas)} rows)")

    # DuckDB查询
    db = StockDB()

    start = time.time()
    df_duck = db.query("SELECT * FROM stocks")
    duck_time = time.time() - start
    print(f"DuckDB full scan: {duck_time:.2f}s ({len(df_duck)} rows)")

    # DuckDB条件查询
    start = time.time()
    df_filtered = db.query("""SELECT * FROM stocks WHERE "股票代码" = 'sh600519'""")
    filter_time = time.time() - start
    print(f"DuckDB filtered query: {filter_time:.3f}s ({len(df_filtered)} rows)")

    # DuckDB聚合
    start = time.time()
    df_agg = db.query("""
        SELECT "股票代码" as code, AVG("收盘价") as avg_close, MAX("收盘价") as max_close
        FROM stocks GROUP BY "股票代码"
    """)
    agg_time = time.time() - start
    print(f"DuckDB aggregation: {agg_time:.2f}s ({len(df_agg)} stocks)")

    db.close()

    print(f"\nSpeedup: {pandas_time/duck_time:.1f}x (full scan)")
    print(f"Filtered query: {filter_time*1000:.1f}ms")


if __name__ == '__main__':
    # 初始化数据库
    init_duckdb()

    # 运行性能对比
    benchmark_comparison()

    # 示例查询
    print("\n" + "=" * 60)
    print("Example Queries")
    print("=" * 60)

    db = StockDB()

    # 获取股票列表
    stock_list = db.get_stock_list()
    print(f"\nTotal stocks: {len(stock_list)}")
    print(stock_list.head())

    # 获取单只股票
    df = db.get_stock('sh600519', '2025-01-01')
    print(f"\nsh600519 data (2025+): {len(df)} rows")

    db.close()
    print("\nDuckDB optimization complete!")

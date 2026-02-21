"""
实盘交易配置向导

帮助您快速创建券商配置文件
"""

import os
import json

def main():
    print("=" * 60)
    print("实盘交易配置向导")
    print("=" * 60)
    print()

    print("请选择您的券商类型：")
    print("1. 同花顺")
    print("2. 通达信")
    print("3. 华西证券（需要先确认客户端类型）")
    print("4. 其他券商")
    print()

    choice = input("请输入选项（1-4）: ").strip()

    if choice == "1":
        create_ths_config()
    elif choice == "2":
        create_tdx_config()
    elif choice == "3":
        create_hx_config()
    elif choice == "4":
        print("\n其他券商请参考文档：")
        print("- EASYTRADER_实盘交易配置指南.md")
        print("- 华西证券对接方案.md")
    else:
        print("\n无效的选项！")

def create_ths_config():
    """创建同花顺配置"""
    print("\n" + "=" * 60)
    print("同花顺配置")
    print("=" * 60)
    print()

    print("请输入以下信息：")
    user = input("账号: ").strip()
    password = input("密码: ").strip()
    exe_path = input("客户端路径（如 C:\\同花顺\\xiadan.exe）: ").strip()
    comm_password = input("通讯密码（没有请直接回车）: ").strip()

    config = {
        "user": user,
        "password": password,
        "exe_path": exe_path,
        "comm_password": comm_password,
        "account_type": "0"
    }

    # 保存配置
    with open("ths.json", "w", encoding="utf-8") as f:
        json.dump(config, f, ensure_ascii=False, indent=2)

    print("\n✓ 配置文件已创建: ths.json")
    print("\n下一步：")
    print("1. 修改 config.py，确保 BROKER_API['type'] = 'ths'")
    print("2. 运行测试: python test_easytrader.py")

def create_tdx_config():
    """创建通达信配置"""
    print("\n" + "=" * 60)
    print("通达信配置")
    print("=" * 60)
    print()

    print("请输入以下信息：")
    user = input("账号: ").strip()
    password = input("密码: ").strip()
    exe_path = input("客户端路径（如 C:\\通达信\\TdxW.exe）: ").strip()
    comm_password = input("通讯密码（没有请直接回车）: ").strip()

    config = {
        "user": user,
        "password": password,
        "exe_path": exe_path,
        "comm_password": comm_password
    }

    # 保存配置
    with open("tdx.json", "w", encoding="utf-8") as f:
        json.dump(config, f, ensure_ascii=False, indent=2)

    print("\n✓ 配置文件已创建: tdx.json")
    print("\n下一步：")
    print("1. 修改 config.py，确保 BROKER_API['type'] = 'tdx'")
    print("2. 运行测试: python test_easytrader.py")

def create_hx_config():
    """创建华西证券配置"""
    print("\n" + "=" * 60)
    print("华西证券配置")
    print("=" * 60)
    print()

    print("华西证券通常使用通达信版或同花顺版客户端")
    print()
    print("请先确认您的华西证券客户端类型：")
    print("1. 通达信版")
    print("2. 同花顺版")
    print()

    client_type = input("请选择（1-2）: ").strip()

    if client_type == "1":
        print("\n使用通达信配置...")
        create_tdx_config()
    elif client_type == "2":
        print("\n使用同花顺配置...")
        create_ths_config()
    else:
        print("\n无效的选项！")
        print("请参考文档：华西证券对接方案.md")

if __name__ == "__main__":
    try:
        main()
    except KeyboardInterrupt:
        print("\n\n配置已取消")
    except Exception as e:
        print(f"\n\n配置出错: {e}")

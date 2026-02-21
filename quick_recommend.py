"""
快速推荐 - 使用已有的推荐数据发送微信通知
"""
import json
from wechat_notifier import WeChatNotifier
from datetime import datetime

def send_quick_recommendation():
    """发送快速推荐"""
    try:
        # 读取最新的推荐数据
        with open('data/recommendations.json', 'r', encoding='utf-8') as f:
            data = json.load(f)

        recommendations = data.get('recommendations', [])

        if not recommendations:
            print("没有找到推荐数据")
            return

        # 取前10只股票
        top_10 = recommendations[:10]

        # 构建推荐消息
        title = f"📈 今日股票推荐 ({datetime.now().strftime('%Y-%m-%d %H:%M')})"

        message_lines = []
        message_lines.append("=" * 40)
        message_lines.append("🎯 TOP 10 推荐股票")
        message_lines.append("=" * 40)
        message_lines.append("")

        for i, stock in enumerate(top_10, 1):
            code = stock.get('code', '')
            name = stock.get('name', '')
            score = stock.get('score', 0)
            reason = stock.get('reason', '')

            message_lines.append(f"{i}. {name} ({code})")
            message_lines.append(f"   评分: {score}/100")
            message_lines.append(f"   理由: {reason}")
            message_lines.append("")

        message_lines.append("=" * 40)
        message_lines.append("💡 仅供参考，投资需谨慎")

        message = "\n".join(message_lines)

        # 发送微信通知
        notifier = WeChatNotifier()
        success = notifier.send(title, message)

        if success:
            print("✅ 推荐已发送到微信")
        else:
            print("❌ 推荐发送失败")

        # 打印到控制台
        print(message)

    except FileNotFoundError:
        print("❌ 推荐数据文件不存在: data/recommendations.json")
    except Exception as e:
        print(f"❌ 发送推荐失败: {e}")

if __name__ == '__main__':
    send_quick_recommendation()

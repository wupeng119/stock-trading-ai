"""
发送今日推荐 - 读取已有推荐数据并发送微信通知
"""
import json
from wechat_notifier import WeChatNotifier
from datetime import datetime
import sys

def send_recommendations():
    """发送推荐到微信"""
    try:
        # 读取推荐数据
        with open('data/today_recommendations.json', 'r', encoding='utf-8') as f:
            data = json.load(f)

        recommendations = data.get('recommendations', [])

        if not recommendations:
            print("No recommendations found")
            return False

        # 构建推荐消息
        title = f"📊 今日股票推荐 ({datetime.now().strftime('%Y-%m-%d %H:%M')})"

        message_lines = []
        message_lines.append("=" * 40)
        message_lines.append("🎯 TOP 推荐股票")
        message_lines.append("=" * 40)
        message_lines.append("")

        for stock in recommendations:
            rank = stock.get('rank', 0)
            name = stock.get('name', '')
            code = stock.get('full_code', '')
            score = stock.get('score', 0)

            message_lines.append(f"{rank}. {name} ({code})")
            message_lines.append(f"   评分: {score}/100")
            message_lines.append("")

        message_lines.append("=" * 40)
        message_lines.append("💡 仅供参考，投资需谨慎")
        message_lines.append("")
        message_lines.append(f"更新时间: {data.get('date')} {data.get('time')}")

        message = "\n".join(message_lines)

        # 发送微信通知
        notifier = WeChatNotifier()
        success = notifier.send(title, message)

        if success:
            print("Recommendation sent successfully")
            return True
        else:
            print("Failed to send recommendation")
            return False

    except FileNotFoundError:
        print("Recommendation file not found")
        return False
    except Exception as e:
        print(f"Error: {e}")
        return False

if __name__ == '__main__':
    success = send_recommendations()
    sys.exit(0 if success else 1)

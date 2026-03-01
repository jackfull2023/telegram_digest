#!/usr/bin/env python3
"""
设置向导 - 帮助配置 Telegram Digest
"""

import os
import sys
import yaml
from pathlib import Path


def get_telegram_api_credentials():
    """引导用户获取 Telegram API 密钥"""
    print("\n=== Telegram API 配置 ===")
    print("\n首先需要获取 Telegram API 密钥：")
    print("1. 访问 https://my.telegram.org/apps")
    print("2. 登录你的 Telegram 账号")
    print("3. 点击 'API development tools'")
    print("4. 创建一个新的应用（如果没有）")
    print("5. 复制 api_id 和 api_hash")
    print()

    api_id = input("输入 api_id (纯数字): ").strip()
    api_hash = input("输入 api_hash (字符串): ").strip()
    phone = input("输入你的手机号 (带国家代码，如 +8613800138000): ").strip()

    return {
        "api_id": int(api_id) if api_id.isdigit() else api_id,
        "api_hash": api_hash,
        "phone": phone,
        "session_name": "telegram_digest"
    }


def get_email_config():
    """引导用户配置邮箱"""
    print("\n=== Gmail 配置 ===")
    print("\n需要创建 Gmail App Password：")
    print("1. 访问 https://myaccount.google.com/apppasswords")
    print("2. 选择 '邮件' 和你的设备")
    print("3. 复制生成的 16 位密码")
    print()

    sender = input("输入 Gmail 地址: ").strip()
    password = input("输入 App Password (16 位): ").strip()
    recipient = input("输入接收邮箱地址: ").strip()

    return {
        "sender": sender,
        "password": password,
        "recipient": recipient,
        "smtp_server": "smtp.gmail.com",
        "smtp_port": 587
    }


def get_channels_config():
    """配置订阅的频道"""
    print("\n=== 订阅频道配置 ===")
    print("\n输入要订阅的 Telegram 频道，每行一个")
    print("格式：@channelname 或频道链接")
    print("（留空跳过，稍后可在 config.yaml 中编辑）")
    print()

    channels = []
    while True:
        channel = input(f"频道 #{len(channels)+1}: ").strip()
        if not channel:
            break
        if channel.startswith("https://t.me/"):
            channel = "@" + channel.split("/")[-1]
        elif not channel.startswith("@"):
            channel = "@" + channel

        name = input(f"  频道名称 (可选，直接回车用 {channel}): ").strip()
        if not name:
            name = channel

        channels.append({
            "channel_id": channel,
            "name": name,
            "max_messages": 10
        })

    return channels


def create_config():
    """创建配置文件"""
    print("=" * 50)
    print("Telegram Digest 设置向导")
    print("=" * 50)

    config = {}

    # Telegram 配置
    config["telegram"] = get_telegram_api_credentials()

    # 频道配置
    channels = get_channels_config()
    if not channels:
        # 添加示例频道
        channels = [
            {"channel_id": "@example1", "name": "示例频道 1", "max_messages": 10},
            {"channel_id": "@example2", "name": "示例频道 2", "max_messages": 10}
        ]
    config["channels"] = channels

    # 邮箱配置
    config["email"] = get_email_config()

    # 汇总配置
    config["digest"] = {
        "time_range_hours": 24,
        "schedule": "0 8 * * *",  # 每天早上 8 点
        "language": "zh",
        "output_dir": "./output"
    }

    # 保存配置文件
    config_path = Path(__file__).parent / "config.yaml"
    with open(config_path, "w", encoding="utf-8") as f:
        yaml.dump(config, f, allow_unicode=True, default_flow_style=False)

    print(f"\n✓ 配置文件已保存：{config_path}")
    print("\n下一步:")
    print("1. 安装依赖：pip install -r requirements.txt")
    print("2. 运行一次测试：python telegram_digest.py")
    print("   - 首次运行需要输入 Telegram 验证码")
    print("3. 设置定时任务（可选）:")
    print("   crontab -e")
    print("   添加：0 8 * * * cd ~/telegram-digest && python telegram_digest.py")
    print()


if __name__ == "__main__":
    create_config()

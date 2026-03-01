#!/usr/bin/env python3
"""
Telegram Channel Digest
从指定的 Telegram 频道获取消息，汇总生成 PDF 并发送邮件
"""

import asyncio
import os
import smtplib
from datetime import datetime, timedelta
from email.mime.multipart import MIMEMultipart
from email.mime.text import MIMEText
from email.mime.application import MIMEApplication
from pathlib import Path

import yaml
from telethon import TelegramClient
from telethon.tl.types import Message
from reportlab.lib import colors
from reportlab.lib.pagesizes import A4
from reportlab.lib.styles import getSampleStyleSheet, ParagraphStyle
from reportlab.lib.units import inch
from reportlab.platypus import SimpleDocTemplate, Paragraph, Spacer, Table, TableStyle
from reportlab.pdfbase import pdfmetrics
from reportlab.pdfbase.ttfonts import TTFont

# 注册中文字体（macOS）
try:
    pdfmetrics.registerFont(TTFont('STHeiti', '/System/Library/Fonts/Supplemental/Heiti TC Medium.ttc'))
    pdfmetrics.registerFont(TTFont('STSong', '/System/Library/Fonts/Supplemental/Songti TC Regular.ttc'))
    CHINESE_FONT = 'STSong'
except:
    CHINESE_FONT = 'Helvetica'  # fallback


class TelegramDigest:
    def __init__(self, config_path: str = "config.yaml"):
        with open(config_path, "r", encoding="utf-8") as f:
            self.config = yaml.safe_load(f)

        self.telegram_config = self.config.get("telegram", {})
        self.channels = self.config.get("channels", [])
        self.email_config = self.config.get("email", {})
        self.digest_config = self.config.get("digest", {})

        # 初始化 Telegram 客户端
        self.client = TelegramClient(
            self.telegram_config.get("session_name", "telegram_digest"),
            self.telegram_config.get("api_id"),
            self.telegram_config.get("api_hash")
        )

        # 输出目录
        self.output_dir = Path(self.digest_config.get("output_dir", "./output"))
        self.pdf_dir = self.output_dir / "pdfs"
        self.pdf_dir.mkdir(parents=True, exist_ok=True)

    async def fetch_channel_messages(self, channel_id: str, max_messages: int = 10,
                                      time_range_hours: int = 24) -> list[Message]:
        """获取频道指定时间范围内的消息"""
        messages = []
        cutoff_time = datetime.now() - timedelta(hours=time_range_hours)

        try:
            entity = await self.client.get_entity(channel_id)
            async for message in self.client.iter_messages(entity, limit=max_messages * 2):
                if len(messages) >= max_messages:
                    break
                if message.date < cutoff_time:
                    continue
                if message.message:  # 只要有文本内容
                    messages.append({
                        "id": message.id,
                        "text": message.message,
                        "date": message.date,
                        "has_media": message.media is not None,
                        "link": f"https://t.me/{channel_id.replace('@', '')}/{message.id}"
                    })
        except Exception as e:
            print(f"获取频道 {channel_id} 消息失败：{e}")

        return messages

    def is_advertisement(self, text: str) -> bool:
        """判断消息是否为广告"""
        ad_keywords = [
            '推广', '广告', '赞助', '合作', '投放', '营销',
            '🔗', '📢', '📣', '🎁', '💰', '🧧',
            't.me/', 't.co/', '点击领取', '限时优惠',
            '扫码', '加微信', '私信', '下单', '购买',
            'discount', 'promo', 'coupon', 'sale',
        ]
        text_lower = text.lower()
        for keyword in ad_keywords:
            if keyword.lower() in text_lower:
                return True
        # 包含多个链接的可能是广告
        if text.count('http') > 2:
            return True
        return False

    def generate_pdf(self, all_messages: dict, output_path: str):
        """生成 PDF 汇总文档 - 保留原文，只剔除广告"""
        doc = SimpleDocTemplate(
            output_path,
            pagesize=A4,
            rightMargin=0.75 * inch,
            leftMargin=0.75 * inch,
            topMargin=0.75 * inch,
            bottomMargin=0.75 * inch
        )

        styles = getSampleStyleSheet()

        # 定义中文字体样式
        styles.add(ParagraphStyle(
            name='ChineseTitle',
            parent=styles['Heading1'],
            fontName=CHINESE_FONT,
            fontSize=18,
            spaceAfter=30,
            alignment=1
        ))
        styles.add(ParagraphStyle(
            name='ChineseHeading',
            parent=styles['Heading2'],
            fontName=CHINESE_FONT,
            fontSize=14,
            spaceAfter=12,
            spaceBefore=12
        ))
        styles.add(ParagraphStyle(
            name='ChineseBody',
            parent=styles['Normal'],
            fontName=CHINESE_FONT,
            fontSize=10,
            spaceAfter=6,
            leading=14
        ))
        styles.add(ParagraphStyle(
            name='ChannelName',
            parent=styles['Heading3'],
            fontName=CHINESE_FONT,
            fontSize=13,
            spaceAfter=10,
            spaceBefore=15,
            textColor=colors.darkblue
        ))
        styles.add(ParagraphStyle(
            name='MessageText',
            parent=styles['Normal'],
            fontName='Courier',  # 使用等宽字体保留原文格式
            fontSize=9,
            spaceAfter=10,
            leftIndent=10
        ))
        styles.add(ParagraphStyle(
            name='TimeStamp',
            parent=styles['Normal'],
            fontName=CHINESE_FONT,
            fontSize=8,
            textColor=colors.gray,
            spaceAfter=15
        ))

        content = []

        # 标题
        date_str = datetime.now().strftime("%Y-%m-%d")
        title = f"Telegram 频道消息汇总 - {date_str}"
        content.append(Paragraph(title, styles['ChineseTitle']))
        content.append(Spacer(1, 20))

        # 汇总统计
        total_messages = sum(len(msgs) for msgs in all_messages.values())
        filtered_count = sum(
            len([m for m in msgs if not self.is_advertisement(m.get('text', ''))])
            for msgs in all_messages.values()
        )
        stats_text = f"共 {len(all_messages)} 个频道，{filtered_count} 条消息（已过滤广告）"
        content.append(Paragraph(stats_text, styles['ChineseBody']))
        content.append(Spacer(1, 20))

        # 各频道内容
        for channel_name, messages in all_messages.items():
            content.append(Paragraph(f"📬 {channel_name}", styles['ChannelName']))

            if not messages:
                content.append(Paragraph("  今日无新消息", styles['ChineseBody']))
                content.append(Spacer(1, 10))
                continue

            for msg in messages:
                # 跳过广告
                if self.is_advertisement(msg['text']):
                    continue

                # 消息内容 - 保留原文
                text = msg['text']

                # 时间戳
                time_str = msg['date'].strftime("%Y-%m-%d %H:%M")
                content.append(Paragraph(f"[{time_str}]", styles['TimeStamp']))

                # 原文内容（使用 Preformatted 风格保留格式）
                # 转义 PDF 特殊字符
                text = text.replace('&', '&amp;').replace('<', '&lt;').replace('>', '&gt;')
                content.append(Paragraph(text, styles['MessageText']))

                content.append(Spacer(1, 5))

            content.append(Spacer(1, 20))

        doc.build(content)
        print(f"PDF 已生成：{output_path}")

    async def send_email(self, pdf_path: str):
        """发送带附件的邮件"""
        sender = self.email_config.get("sender")
        password = self.email_config.get("password")
        recipient = self.email_config.get("recipient")
        smtp_server = self.email_config.get("smtp_server", "smtp.gmail.com")
        smtp_port = self.email_config.get("smtp_port", 587)

        # 创建邮件
        msg = MIMEMultipart()
        date_str = datetime.now().strftime("%Y-%m-%d")
        msg['Subject'] = f"Telegram 频道日报 - {date_str}"
        msg['From'] = sender
        msg['To'] = recipient

        # 邮件正文
        body = f"""
你好！

这是今日的 Telegram 频道汇总，共 {len(self.channels)} 个频道。

请查看附件中的 PDF 文件。

祝好，
Telegram Digest Bot
        """
        msg.attach(MIMEText(body.strip(), 'plain', 'utf-8'))

        # 添加附件
        with open(pdf_path, 'rb') as f:
            attachment = MIMEApplication(f.read(), Name=os.path.basename(pdf_path))
        attachment['Content-Disposition'] = f'attachment; filename="{os.path.basename(pdf_path)}"'
        msg.attach(attachment)

        # 发送邮件
        try:
            with smtplib.SMTP(smtp_server, smtp_port) as server:
                server.starttls()
                server.login(sender, password)
                server.send_message(msg)
            print(f"邮件已发送至：{recipient}")
        except Exception as e:
            print(f"邮件发送失败：{e}")
            raise

    async def run(self):
        """执行完整的汇总流程"""
        print(f"开始获取消息... (时间范围：{self.digest_config.get('time_range_hours', 24)}小时)")

        all_messages = {}
        time_range = self.digest_config.get("time_range_hours", 24)

        # 连接到 Telegram
        await self.client.start()
        print("已连接到 Telegram")

        # 获取各频道消息
        for channel in self.channels:
            channel_id = channel.get("channel_id")
            name = channel.get("name", channel_id)
            max_messages = channel.get("max_messages", 10)

            print(f"正在获取：{name}...")
            messages = await self.fetch_channel_messages(
                channel_id,
                max_messages=max_messages,
                time_range_hours=time_range
            )
            all_messages[name] = messages
            print(f"  获取到 {len(messages)} 条消息")

        # 生成 PDF
        date_str = datetime.now().strftime("%Y%m%d")
        pdf_filename = f"telegram_digest_{date_str}.pdf"
        pdf_path = self.pdf_dir / pdf_filename

        print("正在生成 PDF...")
        self.generate_pdf(all_messages, str(pdf_path))

        # 发送邮件
        print("正在发送邮件...")
        await self.send_email(str(pdf_path))

        print("完成!")

        await self.client.disconnect()


async def main():
    """主函数"""
    config_path = Path(__file__).parent / "config.yaml"

    if not config_path.exists():
        print(f"配置文件不存在：{config_path}")
        print("请复制 config.example.yaml 为 config.yaml 并填写配置")
        return

    digest = TelegramDigest(str(config_path))
    await digest.run()


if __name__ == "__main__":
    asyncio.run(main())

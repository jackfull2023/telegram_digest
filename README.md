# Telegram Digest

从指定的 Telegram 频道获取消息，汇总生成 PDF 并发送邮件。

## 功能

- 从多个 Telegram 频道获取消息
- 自动汇总生成精美 PDF
- 通过 Gmail 发送汇总邮件
- 支持定时任务（cron）

## 快速开始

### 1. 安装依赖

```bash
cd ~/telegram-digest
pip3 install -r requirements.txt
```

### 2. 运行设置向导

```bash
python3 setup.py
```

设置向导会引导你：
1. 配置 Telegram API 密钥
2. 配置 Gmail
3. 添加订阅的频道

### 3. 测试运行

```bash
python3 telegram_digest.py
```

**首次运行**需要输入 Telegram 验证码（会发送到你填写的手机号）。

### 4. 设置定时任务（可选）

设置每天早上 8 点自动发送：

```bash
crontab -e
```

添加：
```
0 8 * * * cd ~/telegram-digest && /usr/bin/python3 telegram_digest.py
```

## 获取 Telegram API 密钥

1. 访问 https://my.telegram.org/apps
2. 登录你的 Telegram 账号
3. 点击 "API development tools"
4. 创建新应用，填写：
   - Application title: 随意
   - Short name: 随意
   - Platform: Desktop
5. 复制 `api_id` 和 `api_hash`

## 获取 Gmail App Password

1. 启用两步验证：https://myaccount.google.com/security
2. 访问 https://myaccount.google.com/apppasswords
3. 选择 "邮件" 和你的设备
4. 复制生成的 16 位密码

## 配置文件说明

编辑 `config.yaml`：

```yaml
telegram:
  api_id: 12345678
  api_hash: your_api_hash_here
  phone: +8613800138000

channels:
  - channel_id: "@zhihu"
    name: "知乎日报"
    max_messages: 10
  - channel_id: "@example"
    name: "示例频道"
    max_messages: 5

email:
  sender: your@gmail.com
  password: xxxx-xxxx-xxxx-xxxx  # Gmail App Password
  recipient: your@gmail.com

digest:
  time_range_hours: 24  # 获取多长时间内的消息
  schedule: "0 8 * * *"  # 定时发送时间（cron 格式）
```

## 注意事项

1. **首次运行**需要手机验证，之后会保存 session
2. **不要分享**你的 api_id、api_hash 和 session 文件
3. Gmail 每日发送限制约 500 封（免费账户）
4. 某些频道可能无法读取（需要订阅的私有频道）

## 故障排除

### 无法获取频道消息
- 确认频道是公开的或你已加入
- 确认频道 ID 格式正确（@channelname）

### 邮件发送失败
- 检查 Gmail App Password 是否正确
- 确保启用了两步验证

### 中文字体问题
ReportLab 可能需要中文字体支持，如遇到乱码：
```bash
# macOS 通常自带中文字体
# 如需要可以安装 wqz-zenhei 等字体
```

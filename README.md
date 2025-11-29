# Telegram 视频下载机器人 (Admin 版)

这是一个功能强大的 Telegram 机器人，支持磁力链接下载、大文件上传（2GB+），并配备了完善的用户权限管理系统。

## ✨ 核心功能

*   **磁力下载**: 支持 `magnet:` 链接，使用 `libtorrent` 高速下载。
*   **交互控制**: 下载过程中可随时 **暂停**、**继续** 或 **删除** 任务。
*   **权限管理**: 只有授权用户才能使用机器人。管理员可通过 `/admin` 面板管理用户。
*   **大文件支持**: 基于 Pyrogram，支持上传最大 **2GB** 的视频文件。
*   **VPS 管理**: 内置 `manage.sh` 脚本，轻松管理后台服务。

## 🚀 快速部署 (一键命令)

在您的 VPS (Ubuntu/Debian) 上，复制并运行以下命令即可完成安装和启动：

```bash
# 请先确保安装了 git 和 python3
sudo apt update && sudo apt install -y git python3-pip python3-libtorrent

# 克隆并运行
git clone https://github.com/您的用户名/tg-video-bot.git tg_bot && cd tg_bot && \
pip3 install -r requirements.txt && \
echo "请编辑 .env 文件配置 API 信息，然后运行 ./manage.sh 启动"
```

## ⚙️ 配置说明

在运行前，请务必编辑 `.env` 文件：

```ini
API_ID=123456              # Telegram API ID
API_HASH=your_api_hash     # Telegram API Hash
BOT_TOKEN=your_bot_token   # 机器人 Token
ADMIN_ID=123456789         # 管理员的 Telegram User ID (必须配置)
DOWNLOAD_PATH=./downloads  # 下载路径
```

## 📖 使用指南

### 管理员
1.  发送 `/admin` 打开管理面板。
2.  点击 **➕ 添加用户**，回复用户的 Telegram ID 即可授权。
3.  点击 **📋 用户列表** 查看所有授权用户。

### 普通用户
1.  发送 `/start` 检查是否已获授权。
2.  发送 `/download <磁力链接>` 开始下载。
3.  使用消息下方的按钮控制下载状态。

## 🛠️ 常用命令

*   启动机器人: `./manage.sh` -> 选择 1
*   查看日志: `./manage.sh` -> 选择 4
*   设置快捷别名: `echo "alias tg='bash $(pwd)/manage.sh'" >> ~/.bashrc && source ~/.bashrc`

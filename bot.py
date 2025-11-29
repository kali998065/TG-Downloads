import os
import uuid
import asyncio
from pyrogram import Client, filters
from pyrogram.types import Message, InlineKeyboardMarkup, InlineKeyboardButton, CallbackQuery, ForceReply
import config
from downloader import DownloadManager
from auth_manager import AuthManager

app = Client(
    "my_bot",
    api_id=config.API_ID,
    api_hash=config.API_HASH,
    bot_token=config.BOT_TOKEN
)

download_manager = DownloadManager()
auth_manager = AuthManager()

# --- 辅助函数 ---

def is_admin(user_id):
    return str(user_id) == str(config.ADMIN_ID)

def check_auth(func):
    async def wrapper(client, message):
        user_id = message.from_user.id
        if is_admin(user_id) or auth_manager.is_authorized(user_id):
            await func(client, message)
        else:
            await message.reply_text("⛔️ 您没有权限使用此机器人。")
    return wrapper

def get_control_keyboard(task_id, status):
    buttons = []
    if status == 'downloading':
        buttons.append(InlineKeyboardButton("⏸ 暂停", callback_data=f"pause:{task_id}"))
    elif status == 'paused':
        buttons.append(InlineKeyboardButton("▶️ 继续", callback_data=f"resume:{task_id}"))
    
    buttons.append(InlineKeyboardButton("❌ 删除", callback_data=f"cancel:{task_id}"))
    
    return InlineKeyboardMarkup([buttons])

def get_admin_keyboard():
    return InlineKeyboardMarkup([
        [InlineKeyboardButton("➕ 添加用户", callback_data="admin:add_user"),
         InlineKeyboardButton("➖ 删除用户", callback_data="admin:del_user")],
        [InlineKeyboardButton("📋 用户列表", callback_data="admin:list_users")]
    ])

# --- 命令处理 ---

@app.on_message(filters.command("start"))
@check_auth
async def start_command(client: Client, message: Message):
    await message.reply_text("你好！发送 /download <磁力链接> 来下载视频。")

@app.on_message(filters.command("admin"))
async def admin_command(client: Client, message: Message):
    if not is_admin(message.from_user.id):
        await message.reply_text("⛔️ 只有管理员可以使用此命令。")
        return
    
    await message.reply_text("👮‍♂️ **管理员面板**", reply_markup=get_admin_keyboard())

@app.on_message(filters.command("download"))
@check_auth
async def download_command(client: Client, message: Message):
    if len(message.command) < 2:
        await message.reply_text("请提供磁力链接，例如：\n/download magnet:?xt=urn:btih:...")
        return

    magnet_link = message.command[1]
    task_id = str(uuid.uuid4())[:8]
    status_msg = await message.reply_text("正在解析磁力链接...")

    try:
        # 定义进度回调函数
        async def progress_callback(status_text, video_name=None):
            try:
                # 获取当前状态以决定按钮显示
                current_status = download_manager.get_status(task_id)
                keyboard = get_control_keyboard(task_id, current_status)
                
                await status_msg.edit_text(status_text, reply_markup=keyboard)
            except Exception:
                pass 

        # 开始下载
        file_path = await download_manager.start_download(task_id, magnet_link, config.DOWNLOAD_PATH, progress_callback)
        
        if not file_path:
            await status_msg.edit_text("下载已取消或失败。")
            return

        await status_msg.edit_text("下载完成，正在上传...")

        # 上传视频
        def upload_progress(current, total):
            pass

        await client.send_video(
            chat_id=message.chat.id,
            video=file_path,
            caption="下载完成！",
            progress=upload_progress
        )
        
        await status_msg.delete()
        
        # 清理文件
        if os.path.exists(file_path):
            os.remove(file_path)

    except Exception as e:
        await status_msg.edit_text(f"发生错误: {str(e)}")

# --- 回调处理 ---

@app.on_callback_query(filters.regex(r"^admin:"))
async def handle_admin_callback(client: Client, callback_query: CallbackQuery):
    if not is_admin(callback_query.from_user.id):
        await callback_query.answer("无权操作", show_alert=True)
        return

    action = callback_query.data.split(":")[1]
    
    if action == "add_user":
        await callback_query.message.reply_text(
            "请回复此消息，发送要授权的 **用户 ID** (例如 `12345678`)。",
            reply_markup=ForceReply(selective=True)
        )
    elif action == "del_user":
        await callback_query.message.reply_text(
            "请回复此消息，发送要移除的 **用户 ID**。",
            reply_markup=ForceReply(selective=True)
        )
    elif action == "list_users":
        users = auth_manager.get_all_users()
        if not users:
            msg = "暂无授权用户。"
        else:
            msg = "**授权用户列表:**\n"
            for uid, info in users.items():
                name = info.get('username') or 'Unknown'
                msg += f"- `{uid}` ({name})\n"
        await callback_query.message.edit_text(msg, reply_markup=get_admin_keyboard())

@app.on_message(filters.reply & filters.user(int(config.ADMIN_ID) if config.ADMIN_ID else 0))
async def handle_admin_reply(client: Client, message: Message):
    # 简单的上下文判断，实际生产建议用状态机，这里靠 ForceReply 的引用文本判断
    reply_to = message.reply_to_message
    if not reply_to or not reply_to.text:
        return

    text = message.text.strip()
    
    if "发送要授权的" in reply_to.text:
        try:
            target_id = int(text)
            # 尝试获取用户信息（如果可能）
            try:
                user = await client.get_users(target_id)
                username = user.first_name
            except:
                username = "Unknown"
            
            auth_manager.add_user(target_id, username)
            await message.reply_text(f"✅ 已授权用户 `{target_id}` ({username})")
        except ValueError:
            await message.reply_text("❌ ID 格式错误，必须是数字。")

    elif "发送要移除的" in reply_to.text:
        if auth_manager.remove_user(text):
            await message.reply_text(f"✅ 已移除用户 `{text}`")
        else:
            await message.reply_text("❌ 用户不在列表中。")

@app.on_callback_query()
async def handle_callback(client: Client, callback_query: CallbackQuery):
    # 忽略 admin 回调，防止冲突
    if callback_query.data.startswith("admin:"):
        return

    data = callback_query.data
    try:
        action, task_id = data.split(":")
    except ValueError:
        return
    
    if action == "pause":
        if download_manager.pause_download(task_id):
            await callback_query.answer("已暂停下载")
            status = download_manager.get_status(task_id)
            await callback_query.message.edit_reply_markup(reply_markup=get_control_keyboard(task_id, status))
        else:
            await callback_query.answer("操作失败")
            
    elif action == "resume":
        if download_manager.resume_download(task_id):
            await callback_query.answer("已继续下载")
            status = download_manager.get_status(task_id)
            await callback_query.message.edit_reply_markup(reply_markup=get_control_keyboard(task_id, status))
        else:
            await callback_query.answer("操作失败")
            
    elif action == "cancel":
        if download_manager.cancel_download(task_id):
            await callback_query.answer("已取消下载")
            await callback_query.message.edit_text("❌ 下载已删除")
        else:
            await callback_query.answer("操作失败")

if __name__ == "__main__":
    app.run()

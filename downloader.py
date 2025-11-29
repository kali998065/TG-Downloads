import libtorrent as lt
import time
import os
import asyncio
import shutil

def format_speed(bytes_per_second: int) -> str:
    """把字节/秒格式化成 KB/MB/GB 单位"""
    if bytes_per_second <= 0:
        return "0 KB/s"

    kb = bytes_per_second / 1024
    if kb < 1000:
        return f"{kb:.1f} KB/s"

    mb = kb / 1024
    if mb < 1000:
        return f"{mb:.1f} MB/s"

    gb = mb / 1024
    return f"{gb:.2f} GB/s"

class DownloadManager:
    def __init__(self):
        self.sessions = {} # task_id -> {session, handle, status, save_path}
        
    def get_status(self, task_id):
        return self.sessions.get(task_id, {}).get('status', 'unknown')

    def pause_download(self, task_id):
        if task_id in self.sessions:
            handle = self.sessions[task_id]['handle']
            handle.pause()
            self.sessions[task_id]['status'] = 'paused'
            return True
        return False

    def resume_download(self, task_id):
        if task_id in self.sessions:
            handle = self.sessions[task_id]['handle']
            handle.resume()
            self.sessions[task_id]['status'] = 'downloading'
            return True
        return False

    def cancel_download(self, task_id):
        if task_id in self.sessions:
            session = self.sessions[task_id]['session']
            handle = self.sessions[task_id]['handle']
            save_path = self.sessions[task_id]['save_path']
            
            # 移除种子，同时删除文件
            session.remove_torrent(handle, option=lt.options_t.delete_files)
            self.sessions[task_id]['status'] = 'cancelled'
            
            # 确保目录也被清理（如果需要）
            # shutil.rmtree(save_path, ignore_errors=True) 
            return True
        return False

    async def start_download(self, task_id, magnet_uri, save_path, status_callback):
        if not os.path.exists(save_path):
            os.makedirs(save_path, exist_ok=True)

        ses = lt.session()
        ses.apply_settings({
            "download_rate_limit": 0,
            "upload_rate_limit": 0,
            "connections_limit": 500,
            "active_downloads": 20,
            "enable_outgoing_utp": True,
            "enable_incoming_utp": True,
            "enable_outgoing_tcp": True,
            "enable_incoming_tcp": True,
        })
        ses.listen_on(6881, 6891)
        ses.add_dht_router("router.bittorrent.com", 6881)
        ses.start_dht()

        params = {
            "save_path": save_path,
            "storage_mode": lt.storage_mode_t(2),
        }
        
        try:
            handle = lt.add_magnet_uri(ses, magnet_uri, params)
        except Exception as e:
            await status_callback(f"添加磁力链接失败: {e}")
            return None

        # 注册任务
        self.sessions[task_id] = {
            'session': ses,
            'handle': handle,
            'status': 'downloading',
            'save_path': save_path
        }

        await status_callback("正在获取种子信息 (Metadata)...")
        
        # 等待 Metadata
        timeout = 60
        start_time = time.time()
        while not handle.has_metadata():
            if self.sessions[task_id]['status'] == 'cancelled':
                return None
            if time.time() - start_time > timeout:
                await status_callback("获取种子信息超时。")
                return None
            await asyncio.sleep(1)

        # 获取种子信息
        info = handle.get_torrent_info()
        video_name = info.name()
        total_size = info.total_size()
        formatted_size = format_speed(total_size).replace("/s", "")

        await status_callback(f"🎬 开始下载: {video_name}\n📦 大小: {formatted_size}", video_name=video_name)

        # 开始下载循环
        last_alert_time = 0
        while not handle.is_seed():
            # 检查是否被取消
            if self.sessions[task_id]['status'] == 'cancelled':
                return None
            
            s = handle.status()
            
            # 每3秒更新一次状态
            if time.time() - last_alert_time > 3:
                progress = s.progress * 100
                speed = format_speed(s.download_rate)
                
                # 制作进度条
                bar_length = 10
                filled_length = int(bar_length * progress // 100)
                bar = '█' * filled_length + '░' * (bar_length - filled_length)
                
                status_text = "暂停中 ⏸️" if self.sessions[task_id]['status'] == 'paused' else f"🚀 速度: {speed}"
                
                msg = (
                    f"🎬 <b>{video_name}</b>\n"
                    f"📦 大小: {formatted_size}\n"
                    f"⬇️ 进度: {progress:.2f}%\n"
                    f"[{bar}]\n"
                    f"{status_text}"
                )
                await status_callback(msg)
                last_alert_time = time.time()

            await asyncio.sleep(1)

        # 下载完成
        if self.sessions[task_id]['status'] == 'cancelled':
            return None

        self.sessions[task_id]['status'] = 'finished'
        
        # 获取文件路径
        torrent_info = handle.get_torrent_info()
        target_file = None
        max_size = 0
        
        for i in range(torrent_info.num_files()):
            f_path = torrent_info.files().file_path(i)
            f_size = torrent_info.files().file_size(i)
            if f_path.lower().endswith(('.mp4', '.mkv', '.avi', '.mov')):
                if f_size > max_size:
                    max_size = f_size
                    target_file = os.path.join(save_path, f_path)

        if not target_file:
            target_file = os.path.join(save_path, torrent_info.files().file_path(0))

        return target_file

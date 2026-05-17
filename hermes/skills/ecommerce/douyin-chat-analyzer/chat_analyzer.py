#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""
Telegram聊天端抖音视频分析器
用法: python chat_analyzer.py <抖音URL> [输出JSON文件路径]
流程: 检测链接 → 豆包分析(并行) → Windows下载 → STT字幕 → MiniMax合并
"""
import sys
import os
import json
import time
import re
import subprocess
import requests
from pathlib import Path
from datetime import datetime

WORK_DIR = Path(__file__).parent.absolute()
LOG_FILE = WORK_DIR / "chat_analyzer.log"
COOKIE_FILE = Path.home() / "doubao" / "doubao_cookies.json"

# 豆包提示词
DOUBAO_PROMPT = "请参考这个抖音视频的音频和字幕，原文提取完整内容，不要概括不要省略。同时列出画面文字和高赞评论。请用中文回答。"

# MiniMax合并提示词


def log(msg):
    ts = datetime.now().strftime("%H:%M:%S")
    line = f"[{ts}] {msg}"
    print(line)
    with open(LOG_FILE, "a", encoding="utf-8") as f:
        f.write(line + "\n")


def extract_url(text):
    """从文本中提取第一个抖音URL"""
    patterns = [
        r'https?://[^\s<>"\']*douyin\.com[^\s<>"\']*',
        r'https?://v\.douyin\.com/[^\s<>"\']+',
    ]
    for p in patterns:
        m = re.search(p, text)
        if m:
            url = m.group(0)
            return url.rstrip('.,;:!?\'"、。；：！？』"')
    return None


def parse_aweme_id(url):
    """从URL解析aweme_id"""
    patterns = [r'/video/(\d+)', r'modal_id=(\d+)', r'aweme_id=(\d+)']
    for p in patterns:
        m = re.search(p, url)
        if m:
            return m.group(1)
    return None


def call_doubao(url, timeout=180):
    """通过SSH调用Linux端豆包分析视频URL"""
    doubao_script = Path.home() / "doubao" / "doubao_client.py"
    if not doubao_script.exists():
        return None, "豆包脚本不存在"
    
    prompt = f"{DOUBAO_PROMPT} 链接：{url}"
    
    # 使用JSON输入输出模式（2026-05-13验证通过）
    input_json = {
        "url": url,
        "prompt": prompt
    }
    input_file = WORK_DIR / "doubao_input.json"
    output_file = WORK_DIR / "doubao_output.json"
    
    input_file.write_text(json.dumps(input_json, ensure_ascii=False), encoding="utf-8")
    
    cmd = [
        "python3", str(doubao_script),
        "--input-json", str(input_file),
        "--output-json", str(output_file),
        "--timeout", str(timeout)
    ]
    
    log(f"[豆包] 启动分析: {url[:50]}...")
    try:
        result = subprocess.run(cmd, capture_output=True, timeout=timeout + 10)
        if output_file.exists():
            data = json.loads(output_file.read_text(encoding="utf-8"))
            if data.get("status") == "success":
                log(f"[豆包] 完成，{data.get('len', 0)}字符，耗时{time.time()-time.time()}s")
                return data.get("reply", ""), None
            else:
                return None, data.get("error", "未知错误")
        return None, f"执行失败: {result.stderr.decode('utf-8', errors='ignore')[:200]}"
    except subprocess.TimeoutExpired:
        return None, "豆包超时"
    except Exception as e:
        return None, str(e)


def trigger_windows_download(aweme_id, url):
    """SSH到Windows触发下载脚本"""
    download_script = "D:/SimonApp/douyin-downloader/download_video.py"
    
    # 检查脚本是否存在
    check = subprocess.run(
        ["ssh", "-o", "ConnectTimeout=10", "-o", "StrictHostKeyChecking=no",
         "Administrator@192.168.0.107",
         f'if exist "{download_script}" (echo EXISTS) else (echo MISSING)'],
        capture_output=True, timeout=15
    )
    
    if b"MISSING" in check.stdout:
        log("[下载] Windows端download_video.py不存在，跳过下载")
        return None
    
    cmd = f'python "{download_script}" "{url}"'
    log(f"[下载] 触发Windows下载: {url[:50]}...")
    
    try:
        result = subprocess.run(
            ["ssh", "-o", "ConnectTimeout=10", "-o", "StrictHostKeyChecking=no",
             "Administrator@192.168.0.107", cmd],
            capture_output=True, timeout=180
        )
        output = result.stdout.decode("utf-8", errors="ignore")
        try:
            data = json.loads(output.strip())
            if data.get("status") == "ok":
                log(f"[下载] 完成: {data.get('title', '')[:30]}...")
                return data
            else:
                log(f"[下载] 失败: {data.get('msg', output[:100])}")
                return None
        except json.JSONDecodeError:
            log(f"[下载] 输出解析失败: {output[:200]}")
            return None
    except subprocess.TimeoutExpired:
        log("[下载] 超时")
        return None
    except Exception as e:
        log(f"[下载] 异常: {e}")
        return None


def stt_transcribe(video_path, timeout=600):
    """调用本地STT服务转写字幕"""
    api = "http://127.0.0.1:9977"
    log(f"[STT] 开始识别: {video_path}")
    
    try:
        # 上传视频
        with open(video_path, "rb") as f:
            r = requests.post(f"{api}/upload", files={"audio": f}, timeout=timeout)
        data = r.json()
        if data.get("code") != 0:
            return None, f"上传失败: {data.get('msg')}"
        filename = data.get("msg", "")
        
        # 提交识别任务
        r = requests.post(f"{api}/process", data={
            "language": "zh",
            "model": "base",
            "data_type": "srt",
            "switch": "on",
            "isIndependent": "on",
            "wav_name": filename
        }, timeout=10)
        
        # 轮询进度
        for i in range(timeout // 10):
            time.sleep(10)
            r = requests.post(f"{api}/progressbar", data={
                "language": "zh",
                "model": "base",
                "data_type": "srt",
                "switch": "on",
                "isIndependent": "on",
                "wav_name": filename
            }, timeout=10)
            progress = r.json().get("data", 0)
            if progress >= 1.0:
                break
        
        # 获取结果
        r = requests.post(f"{api}/process", data={
            "language": "zh",
            "model": "base",
            "data_type": "srt",
            "switch": "on",
            "isIndependent": "on",
            "wav_name": filename
        }, timeout=30)
        result = r.json()
        
        if result.get("code") == 0:
            subtitle = result.get("result", "")
            log(f"[STT] 完成，{len(subtitle)}字符")
            return subtitle, None
        else:
            return None, f"识别失败: {result.get('msg')}"
    except Exception as e:
        return None, f"STT异常: {e}"


DEEPSEEK_API_KEY = os.environ.get("DEEPSEEK_API_KEY", "sk-c50990bd4d7a451bb3505e32d7d1ee66")


def _merge_prompt(whisper_subtitle, doubao_content):
    """构造合并prompt"""
    return f"""你是一个专业的视频内容编辑助手。将两个来源的信息合并成准确完整的视频内容描述。

**输入：**
1. 语音识别字幕(Whisper，可能有识别错误): 
---
{whisper_subtitle or "(无字幕)"}
---
2. AI内容提取(豆包，通常更准确): 
---
{doubao_content or "(无豆包内容)"}
---

**规则：**
1. 优先信任豆包内容，用字幕校正明显错误
2. 保留口语化表达和语气词
3. 标注豆包幻觉内容（如与字幕明显不符）
4. 格式输出(严格按此格式):
## 视频标题
[标题]

## 内容摘要
[100字内的摘要]

## 逐字稿/字幕
[完整内容]

## 画面文字
[所有可见文字]

## 亮点分析
[3-5个亮点]

请严格按此格式输出，不要省略任何部分。"""


def minimax_merge(whisper_subtitle, doubao_content):
    """用DeepSeek API合并字幕和豆包内容"""
    fallback = f"## 豆包分析\n{doubao_content}\n\n## 字幕\n{whisper_subtitle}"
    
    try:
        log("[合并] 调用DeepSeek合并...")
        prompt = _merge_prompt(whisper_subtitle, doubao_content)
        resp = requests.post(
            "https://api.deepseek.com/chat/completions",
            headers={
                "Authorization": f"Bearer {DEEPSEEK_API_KEY}",
                "Content-Type": "application/json"
            },
            json={
                "model": "deepseek-chat",
                "messages": [{"role": "user", "content": prompt}],
                "max_tokens": 4000,
                "temperature": 0.3
            },
            timeout=60
        )
        data = resp.json()
        result = data.get("choices", [{}])[0].get("message", {}).get("content", "")
        if result:
            log("[合并] DeepSeek完成")
            return result
        log(f"[合并] DeepSeek返回空: {data}")
    except Exception as e:
        log(f"[合并] DeepSeek失败: {e}")
    
    return fallback


def main(url, output_file=None):
    """主流程"""
    log(f"=== 开始分析: {url} ===")
    
    aweme_id = parse_aweme_id(url)
    if not aweme_id:
        return {"status": "error", "msg": "无法解析视频ID"}
    
    result = {
        "status": "ok",
        "url": url,
        "aweme_id": aweme_id,
        "video_path": None,
        "subtitle": None,
        "doubao_reply": None,
        "merged": None,
    }
    
    # 阶段1: 并行 - 豆包分析 + Windows下载触发
    log("[并行] 启动豆包分析 + Windows下载")
    import threading
    
    doubao_result = [None]  # [0] = (reply_text, error)
    download_result = [None]
    
    def run_doubao():
        reply, err = call_doubao(url, timeout=180)
        doubao_result[0] = (reply, err)
    
    def run_download():
        download_result[0] = trigger_windows_download(aweme_id, url)
    
    t_doubao = threading.Thread(target=run_doubao)
    t_download = threading.Thread(target=run_download)
    t_doubao.start()
    t_download.start()
    t_doubao.join()
    t_download.join()
    
    reply, err = doubao_result[0]
    if err:
        log(f"[豆包] 失败: {err}")
        result["doubao_reply"] = f"[豆包调用失败: {err}]"
    else:
        result["doubao_reply"] = reply
        log(f"[豆包] 收到 {len(reply)} 字符内容")
    
    download_data = download_result[0]
    video_path = None
    if download_data and download_data.get("video_path"):
        video_path = download_data["video_path"].replace("/", "\\")
        # 转换为Linux路径（如果有smb挂载）
        video_path_linux = video_path.replace("J:", "/mnt/hdd").replace("\\", "/")
        result["video_path"] = video_path
        result["title"] = download_data.get("title", "")
        result["author"] = download_data.get("author", "")
        log(f"[下载] 视频路径: {video_path}")
        
        # 阶段2: STT字幕（如果视频下载成功）
        # 尝试Linux路径
        stt_path = None
        for p in [video_path, video_path_linux]:
            if p and os.path.exists(p):
                stt_path = p
                break
        
        if stt_path:
            subtitle, err = stt_transcribe(stt_path, timeout=600)
            if err:
                log(f"[STT] 失败: {err}")
                result["subtitle"] = f"[STT失败: {err}]"
            else:
                result["subtitle"] = subtitle
        else:
            log(f"[STT] 视频文件不可访问: {video_path} / {video_path_linux}")
            result["subtitle"] = "[视频未下载，无法生成字幕]"
    else:
        result["subtitle"] = "[视频未下载，无法生成字幕]"
        log("[下载] 未获取到视频文件")
    
    # 阶段3: MiniMax合并
    merged = minimax_merge(result["subtitle"], result["doubao_reply"])
    result["merged"] = merged
    
    # 输出
    if output_file:
        Path(output_file).write_text(json.dumps(result, ensure_ascii=False, indent=2), encoding="utf-8")
        log(f"[完成] 结果已保存: {output_file}")
    
    log(f"=== 分析完成: {result.get('title', '')[:30] if result.get('title') else url} ===")
    return result


if __name__ == "__main__":
    url = sys.argv[1] if len(sys.argv) > 1 else ""
    output_file = sys.argv[2] if len(sys.argv) > 2 else None
    
    if not url:
        print(json.dumps({"status": "error", "msg": "请提供URL"}))
        sys.exit(1)
    
    result = main(url, output_file)
    print(json.dumps(result, ensure_ascii=False, indent=2))

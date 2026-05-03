"""
测试SRT字幕生成功能
"""

import sys
import os
from datetime import datetime

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))


def format_timestamp(seconds: float) -> str:
    hours = int(seconds // 3600)
    minutes = int((seconds % 3600) // 60)
    secs = int(seconds % 60)
    millis = int((seconds - int(seconds)) * 1000)
    return f"{hours:02d}:{minutes:02d}:{secs:02d},{millis:03d}"


def create_test_srt():
    print("=" * 50)
    print("测试SRT字幕生成")
    print("=" * 50)
    
    subtitles = [
        ("欢迎使用OBS字幕录制服务", 0.0, 3.0),
        ("这是一个演示字幕，用于测试SRT文件生成功能", 3.5, 7.0),
        ("当您在OBS中开始录制时", 7.5, 10.0),
        ("系统会自动捕获音频并进行语音识别", 10.5, 14.0),
        ("识别结果将保存为SRT格式的字幕文件", 14.5, 18.0),
        ("字幕文件与视频文件保存在同一目录", 18.5, 22.0),
        ("您可以使用任何支持SRT的播放器加载字幕", 22.5, 27.0),
        ("感谢使用OBS字幕录制服务！", 27.5, 30.0)
    ]
    
    srt_content = ""
    for i, (text, start, end) in enumerate(subtitles, 1):
        srt_content += f"{i}\n"
        srt_content += f"{format_timestamp(start)} --> {format_timestamp(end)}\n"
        srt_content += f"{text}\n\n"
        print(f"[字幕] #{i} {format_timestamp(start)} --> {format_timestamp(end)} | {text[:40]}...")
    
    output_path = os.path.join(
        os.path.dirname(os.path.abspath(__file__)),
        "test_output.srt"
    )
    
    with open(output_path, "w", encoding="utf-8") as f:
        f.write(srt_content)
    
    print(f"\n{'='*50}")
    print(f"SRT文件已生成: {output_path}")
    print(f"{'='*50}")
    print("\n文件内容:")
    print("-" * 50)
    print(srt_content)
    
    return output_path


def main():
    create_test_srt()
    
    print("\n使用方法:")
    print("  1. 配置OBS WebSocket密码:")
    print("     - 编辑 config_user.py 文件")
    print('     - 修改 OBS_WEBSOCKET_CONFIG["password"] = "你的密码"')
    print()
    print("  2. 启动OBS Studio")
    print("     - 确保 WebSocket 服务器已启用")
    print("     - 菜单: 工具 -> WebSocket服务器设置")
    print()
    print("  3. 运行字幕录制服务:")
    print("     python simple_recorder.py")
    print()
    print("  4. 在OBS中开始录制")
    print("     - 服务会自动检测录制开始")
    print("     - 自动捕获音频并识别")
    print("     - 生成SRT字幕文件")
    print()
    print("  5. 在OBS中停止录制")
    print("     - 服务自动保存字幕文件")
    print("     - 字幕文件与视频文件同目录")


if __name__ == "__main__":
    main()

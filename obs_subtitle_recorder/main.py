"""
OBS字幕录制服务启动脚本
"""

import sys
import os

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))

from obs_subtitle_recorder import OBSSubtitleRecorder


def main():
    print("=" * 50)
    print("OBS字幕录制服务")
    print("=" * 50)
    print()
    print("功能说明:")
    print("  - 自动监听OBS录制/直播事件")
    print("  - 实时捕获系统音频并进行语音识别")
    print("  - 将识别结果保存为SRT格式字幕文件")
    print("  - 字幕文件与视频文件保存在同一目录")
    print()
    print("使用方法:")
    print("  1. 确保OBS Studio已启动并启用WebSocket")
    print("  2. 配置OBS WebSocket端口和密码(如有)")
    print("  3. 开始OBS录制，字幕将自动生成")
    print("  4. 停止OBS录制，字幕文件将自动保存")
    print()
    print("按 Ctrl+C 停止服务")
    print("=" * 50)
    print()
    
    recorder = OBSSubtitleRecorder()
    
    try:
        recorder.start()
    except KeyboardInterrupt:
        print("\n收到停止信号，正在关闭服务...")
        recorder.stop()
        print("服务已关闭")
    except Exception as e:
        print(f"服务运行时发生错误: {e}")
        recorder.stop()
        sys.exit(1)


if __name__ == "__main__":
    main()

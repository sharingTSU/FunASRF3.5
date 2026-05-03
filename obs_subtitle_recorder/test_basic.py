"""
OBS字幕录制服务 - 快速测试脚本
用于测试各个模块是否正常工作
"""

import sys
import os
import io
import time

sys.stdout = io.TextIOWrapper(sys.stdout.buffer, encoding='utf-8', errors='replace')
sys.stderr = io.TextIOWrapper(sys.stderr.buffer, encoding='utf-8', errors='replace')

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))


def test_srt_generator():
    print("测试SRT字幕生成器...")
    try:
        from srt_generator import SRTGenerator
        
        srt = SRTGenerator(
            output_dir=os.path.dirname(os.path.abspath(__file__)),
            encoding="utf-8"
        )
        
        srt.start_new_subtitle_file("test_output")
        
        srt.add_subtitle("你好，这是第一条测试字幕", 0.0, 3.0)
        srt.add_subtitle("这是第二条测试字幕，稍微长一点用来测试换行功能", 3.5, 7.0)
        srt.add_subtitle("这是第三条测试字幕", 7.5, 10.0)
        
        output_path = srt.save()
        
        print(f"  [OK] SRT文件已生成: {output_path}")
        print(f"  [OK] 共 {srt.get_subtitle_count()} 条字幕")
        
        with open(output_path, "r", encoding="utf-8") as f:
            content = f.read()
            print(f"  [OK] 文件内容:")
            print(content)
            
        os.remove(output_path)
        print(f"  [OK] 测试文件已清理")
        
        return True
        
    except Exception as e:
        print(f"  [FAIL] SRT生成器测试失败: {e}")
        import traceback
        traceback.print_exc()
        return False


def test_config():
    print("\n测试配置加载...")
    try:
        from config import (
            OBS_WEBSOCKET_CONFIG,
            AUDIO_CAPTURE_CONFIG,
            FUNASR_CONFIG,
            SRT_CONFIG
        )
        
        print(f"  [OK] OBS WebSocket配置: {OBS_WEBSOCKET_CONFIG['host']}:{OBS_WEBSOCKET_CONFIG['port']}")
        print(f"  [OK] 音频配置: 采样率 {AUDIO_CAPTURE_CONFIG['sample_rate']}Hz")
        print(f"  [OK] FunASR配置: 模型 {FUNASR_CONFIG['model']}")
        print(f"  [OK] SRT配置: 编码 {SRT_CONFIG['encoding']}")
        
        return True
        
    except Exception as e:
        print(f"  [FAIL] 配置加载测试失败: {e}")
        import traceback
        traceback.print_exc()
        return False


def test_imports():
    print("测试模块导入...")
    try:
        from srt_generator import SRTGenerator, SubtitleEntry
        print("  [OK] srt_generator 导入成功")
        
        from config import OBS_WEBSOCKET_CONFIG
        print("  [OK] config 导入成功")
        
        try:
            from obs_integration import OBSWebSocketClient
            print("  [OK] obs_integration 导入成功")
        except ImportError as e:
            print(f"  [WARN] obs_integration 导入警告 (可能缺少obsws-python): {e}")
            
        try:
            from audio_capture import AudioCapture
            print("  [OK] audio_capture 导入成功")
        except ImportError as e:
            print(f"  [WARN] audio_capture 导入警告 (可能缺少pyaudio): {e}")
            
        try:
            from funasr_integration import FunASRRecognizer
            print("  [OK] funasr_integration 导入成功")
        except ImportError as e:
            print(f"  [WARN] funasr_integration 导入警告 (可能缺少funasr): {e}")
            
        try:
            from obs_subtitle_recorder import OBSSubtitleRecorder
            print("  [OK] obs_subtitle_recorder 导入成功")
        except ImportError as e:
            print(f"  [WARN] obs_subtitle_recorder 导入警告: {e}")
            
        return True
        
    except Exception as e:
        print(f"  [FAIL] 模块导入测试失败: {e}")
        import traceback
        traceback.print_exc()
        return False


def main():
    print("=" * 50)
    print("OBS字幕录制服务 - 快速测试")
    print("=" * 50)
    print()
    
    results = []
    
    results.append(("模块导入测试", test_imports()))
    results.append(("配置加载测试", test_config()))
    results.append(("SRT生成器测试", test_srt_generator()))
    
    print()
    print("=" * 50)
    print("测试结果汇总")
    print("=" * 50)
    
    all_passed = True
    for name, passed in results:
        status = "[OK] 通过" if passed else "[FAIL] 失败"
        print(f"  {name}: {status}")
        if not passed:
            all_passed = False
            
    print()
    
    if all_passed:
        print("所有基础测试通过！")
        print()
        print("下一步:")
        print("  1. 安装所有依赖: pip install -r requirements.txt")
        print("  2. 配置OBS WebSocket (工具 -> WebSocket服务器设置)")
        print("  3. 复制 config_user_example.py 为 config_user.py 并修改配置")
        print("  4. 运行 main.py 启动服务")
    else:
        print("部分测试失败，请检查错误信息并修复问题。")
        print()
        print("常见问题:")
        print("  - 缺少依赖: 运行 pip install -r requirements.txt")
        print("  - PyAudio安装失败: 可能需要安装pipwin然后 pipwin install pyaudio")
        print("  - FunASR安装失败: 需要安装torch和modelscope")


if __name__ == "__main__":
    main()

"""
OBS字幕录制服务 - 简化版
可以独立运行，自动监听OBS录制事件并生成SRT字幕
"""

import sys
import os
import time
import threading
import logging
from datetime import datetime
from typing import Optional, Callable
import numpy as np

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))

try:
    import obsws_python as obs
    OBS_AVAILABLE = True
except ImportError:
    OBS_AVAILABLE = False
    print("[WARNING] obsws_python 未安装，OBS集成功能不可用")
    print("          安装命令: pip install obsws-python")

try:
    from funasr import AutoModel
    from funasr.utils.postprocess_utils import rich_transcription_postprocess
    FUNASR_AVAILABLE = True
except ImportError:
    FUNASR_AVAILABLE = False
    print("[WARNING] FunASR 未安装，语音识别功能不可用")
    print("          安装命令: pip install funasr modelscope torch")

try:
    import pyaudio
    PYAUDIO_AVAILABLE = True
except ImportError:
    PYAUDIO_AVAILABLE = False
    print("[WARNING] pyaudio 未安装，音频捕获功能不可用")
    print("          安装命令: pip install pyaudio 或 pipwin install pyaudio")


class SRTGenerator:
    def __init__(self, output_dir: Optional[str] = None):
        self.subtitles = []
        self.output_dir = output_dir
        self.current_file_path = None
        
    def format_timestamp(self, seconds: float) -> str:
        hours = int(seconds // 3600)
        minutes = int((seconds % 3600) // 60)
        secs = int(seconds % 60)
        millis = int((seconds - int(seconds)) * 1000)
        return f"{hours:02d}:{minutes:02d}:{secs:02d},{millis:03d}"
        
    def add_subtitle(self, text: str, start_time: float, end_time: float):
        if not text or not text.strip():
            return
        index = len(self.subtitles) + 1
        self.subtitles.append({
            'index': index,
            'start': start_time,
            'end': end_time,
            'text': text.strip()
        })
        print(f"[字幕] #{index} {self.format_timestamp(start_time)} --> {self.format_timestamp(end_time)} | {text[:50]}...")
        
    def generate_content(self) -> str:
        content = ""
        for sub in self.subtitles:
            content += f"{sub['index']}\n"
            content += f"{self.format_timestamp(sub['start'])} --> {self.format_timestamp(sub['end'])}\n"
            content += f"{sub['text']}\n\n"
        return content
        
    def save(self, base_name: Optional[str] = None) -> str:
        if base_name is None:
            base_name = datetime.now().strftime("%Y%m%d_%H%M%S")
            
        if self.output_dir:
            os.makedirs(self.output_dir, exist_ok=True)
            self.current_file_path = os.path.join(self.output_dir, f"{base_name}.srt")
        else:
            self.current_file_path = f"{base_name}.srt"
            
        content = self.generate_content()
        with open(self.current_file_path, "w", encoding="utf-8") as f:
            f.write(content)
            
        print(f"[SRT] 字幕文件已保存: {self.current_file_path}")
        print(f"[SRT] 共 {len(self.subtitles)} 条字幕")
        return self.current_file_path
        
    def clear(self):
        self.subtitles = []


class SimpleASR:
    def __init__(self):
        self.model = None
        self.vad_model = None
        self.result_callback = None
        self.is_initialized = False
        
    def initialize(self):
        if not FUNASR_AVAILABLE:
            raise Exception("FunASR 未安装")
            
        print("[ASR] 正在加载语音识别模型...")
        print("[ASR] 首次加载需要下载模型，请耐心等待...")
        
        self.model = AutoModel(
            model="paraformer-zh",
            vad_model="fsmn-vad",
            punc_model="ct-punc",
            device="cpu"
        )
        self.is_initialized = True
        print("[ASR] 语音识别模型加载完成")
        
    def recognize_file(self, file_path: str) -> str:
        if not self.is_initialized:
            self.initialize()
            
        print(f"[ASR] 正在识别音频文件: {file_path}")
        result = self.model.generate(input=file_path, language="auto")
        
        if result and len(result) > 0:
            text = rich_transcription_postprocess(result[0]["text"])
            print(f"[ASR] 识别结果: {text}")
            return text
        return ""
        
    def recognize_audio(self, audio_data: np.ndarray, sample_rate: int = 16000) -> str:
        if not self.is_initialized:
            self.initialize()
            
        if len(audio_data) == 0:
            return ""
            
        audio_float = audio_data.astype(np.float32) / 32768.0
        
        result = self.model.generate(input=audio_float, language="auto")
        
        if result and len(result) > 0:
            text = rich_transcription_postprocess(result[0]["text"])
            return text
        return ""


class SimpleAudioCapture:
    def __init__(self, sample_rate: int = 16000, channels: int = 1, chunk_size: int = 1024):
        self.sample_rate = sample_rate
        self.channels = channels
        self.chunk_size = chunk_size
        self.pa = None
        self.stream = None
        self.is_capturing = False
        self.audio_callback = None
        self.audio_buffer = []
        
    def list_devices(self):
        if not PYAUDIO_AVAILABLE:
            print("[音频] pyaudio 未安装")
            return []
            
        pa = pyaudio.PyAudio()
        devices = []
        for i in range(pa.get_device_count()):
            info = pa.get_device_info_by_index(i)
            devices.append({
                'index': i,
                'name': info['name'],
                'input_channels': info['maxInputChannels'],
                'output_channels': info['maxOutputChannels'],
                'sample_rate': int(info['defaultSampleRate'])
            })
        pa.terminate()
        return devices
        
    def find_loopback_device(self) -> Optional[int]:
        devices = self.list_devices()
        if not devices:
            return None
            
        print("[音频] 可用音频设备:")
        for d in devices:
            print(f"  [{d['index']}] {d['name']} (输入: {d['input_channels']} 通道)")
            
        keywords = ['loopback', 'stereo mix', 'what u hear', 'virtual', 'cable output', '立体声混音']
        for d in devices:
            name_lower = d['name'].lower()
            for kw in keywords:
                if kw in name_lower and d['input_channels'] > 0:
                    print(f"[音频] 选中设备: {d['name']}")
                    return d['index']
                    
        for d in devices:
            if d['input_channels'] > 0:
                print(f"[音频] 使用默认输入设备: {d['name']}")
                return d['index']
                
        return None
        
    def start(self, callback: Optional[Callable] = None, device_index: Optional[int] = None):
        if not PYAUDIO_AVAILABLE:
            raise Exception("pyaudio 未安装")
            
        self.audio_callback = callback
        self.audio_buffer = []
        
        if device_index is None:
            device_index = self.find_loopback_device()
            
        if device_index is None:
            raise Exception("找不到可用的音频输入设备")
            
        self.pa = pyaudio.PyAudio()
        
        device_info = self.pa.get_device_info_by_index(device_index)
        actual_sample_rate = int(device_info['defaultSampleRate'])
        
        print(f"[音频] 打开音频流，采样率: {actual_sample_rate}")
        
        def audio_callback(in_data, frame_count, time_info, status):
            if status:
                print(f"[音频] 状态警告: {status}")
                
            audio_data = np.frombuffer(in_data, dtype=np.int16)
            self.audio_buffer.append(audio_data)
            
            if self.audio_callback:
                self.audio_callback(audio_data)
                
            return (in_data, pyaudio.paContinue)
            
        self.stream = self.pa.open(
            format=pyaudio.paInt16,
            channels=self.channels,
            rate=actual_sample_rate,
            input=True,
            input_device_index=device_index,
            frames_per_buffer=self.chunk_size,
            stream_callback=audio_callback
        )
        
        self.is_capturing = True
        print("[音频] 音频捕获已启动")
        
    def get_audio_data(self) -> np.ndarray:
        if len(self.audio_buffer) == 0:
            return np.array([], dtype=np.int16)
        combined = np.concatenate(self.audio_buffer)
        self.audio_buffer = []
        return combined
        
    def stop(self):
        self.is_capturing = False
        if self.stream:
            self.stream.stop_stream()
            self.stream.close()
            self.stream = None
        if self.pa:
            self.pa.terminate()
            self.pa = None
        print("[音频] 音频捕获已停止")


class OBSEventListener:
    def __init__(self, host: str = "localhost", port: int = 4455, password: str = ""):
        self.host = host
        self.port = port
        self.password = password
        self.req_client = None
        self.event_client = None
        self.connected = False
        
        self.on_recording_start = None
        self.on_recording_stop = None
        
    def connect(self) -> bool:
        if not OBS_AVAILABLE:
            print("[OBS] obsws_python 未安装，无法连接OBS")
            return False
            
        try:
            print(f"[OBS] 连接到 WebSocket: {self.host}:{self.port}")
            
            self.req_client = obs.ReqClient(
                host=self.host,
                port=self.port,
                password=self.password,
                timeout=3
            )
            
            version = self.req_client.get_version()
            print(f"[OBS] 成功连接到 OBS Studio，版本: {version.obs_version}")
            
            self.event_client = obs.EventClient(
                host=self.host,
                port=self.port,
                password=self.password
            )
            
            self.event_client.callback.register(self._on_event)
            self.connected = True
            print("[OBS] 事件监听已启动")
            return True
            
        except Exception as e:
            print(f"[OBS] 连接失败: {e}")
            return False
            
    def _on_event(self, data):
        try:
            event_type = data.get("eventType", "")
            event_data = data.get("eventData", {})
            
            print(f"[OBS] 收到事件: {event_type}")
            
            if event_type == "RecordStateChanged":
                output_state = event_data.get("outputState", "")
                output_path = event_data.get("outputPath", "")
                
                if output_state == "OBS_WEBSOCKET_OUTPUT_STARTED":
                    print(f"[OBS] 录制已开始，输出: {output_path}")
                    if self.on_recording_start:
                        self.on_recording_start(output_path)
                        
                elif output_state == "OBS_WEBSOCKET_OUTPUT_STOPPED":
                    print(f"[OBS] 录制已停止，输出: {output_path}")
                    if self.on_recording_stop:
                        self.on_recording_stop(output_path)
                        
        except Exception as e:
            print(f"[OBS] 处理事件出错: {e}")
            
    def get_record_status(self) -> dict:
        if not self.connected or not self.req_client:
            return {"is_recording": False, "output_path": ""}
            
        try:
            status = self.req_client.get_record_status()
            return {
                "is_recording": status.output_active,
                "output_path": status.output_path if hasattr(status, 'output_path') else ""
            }
        except:
            return {"is_recording": False, "output_path": ""}
            
    def disconnect(self):
        self.connected = False
        self.event_client = None
        self.req_client = None
        print("[OBS] 连接已断开")


class OBSCaptionRecorder:
    def __init__(self):
        self.obs_listener = None
        self.audio_capture = None
        self.asr = None
        self.srt_generator = None
        
        self.is_recording = False
        self.recording_start_time = None
        self.current_output_path = None
        
        self._lock = threading.Lock()
        self._processing_thread = None
        self._should_stop = False
        
        self._setup_logging()
        
    def _setup_logging(self):
        logging.basicConfig(
            level=logging.INFO,
            format='%(asctime)s - %(levelname)s - %(message)s'
        )
        
    def initialize(self, obs_host: str = "localhost", obs_port: int = 4455, obs_password: str = ""):
        print("=" * 50)
        print("OBS字幕录制服务 初始化")
        print("=" * 50)
        
        if FUNASR_AVAILABLE:
            self.asr = SimpleASR()
            self.asr.initialize()
        else:
            print("[警告] 语音识别功能不可用")
            
        if PYAUDIO_AVAILABLE:
            self.audio_capture = SimpleAudioCapture()
        else:
            print("[警告] 音频捕获功能不可用")
            
        if OBS_AVAILABLE:
            self.obs_listener = OBSEventListener(obs_host, obs_port, obs_password)
            self.obs_listener.on_recording_start = self._on_recording_start
            self.obs_listener.on_recording_stop = self._on_recording_stop
            
            if not self.obs_listener.connect():
                print("[警告] 无法连接到OBS，将运行在演示模式")
                self.obs_listener = None
        else:
            print("[警告] OBS集成功能不可用")
            
        self.srt_generator = SRTGenerator()
        
        print("\n初始化完成！等待OBS录制事件...")
        
    def _on_recording_start(self, output_path: str):
        with self._lock:
            if self.is_recording:
                return
                
            print(f"\n{'='*50}")
            print("检测到OBS开始录制！")
            print(f"{'='*50}")
            
            self.current_output_path = output_path
            self.recording_start_time = time.time()
            self.is_recording = True
            self._should_stop = False
            
            if output_path:
                base_name = os.path.splitext(os.path.basename(output_path))[0]
                output_dir = os.path.dirname(output_path)
                self.srt_generator = SRTGenerator(output_dir)
                print(f"字幕文件将保存到: {output_dir}\\{base_name}.srt")
            else:
                self.srt_generator = SRTGenerator()
                
            self.srt_generator.clear()
            
            if self.audio_capture:
                try:
                    self.audio_capture.start()
                except Exception as e:
                    print(f"启动音频捕获失败: {e}")
                    
            self._processing_thread = threading.Thread(target=self._processing_loop, daemon=True)
            self._processing_thread.start()
            
    def _on_recording_stop(self, output_path: str):
        with self._lock:
            if not self.is_recording:
                return
                
            print(f"\n{'='*50}")
            print("检测到OBS停止录制！")
            print(f"{'='*50}")
            
            self._should_stop = True
            self.is_recording = False
            
            if self.audio_capture:
                self.audio_capture.stop()
                
            if self._processing_thread:
                self._processing_thread.join(timeout=5.0)
                
            if self.current_output_path:
                base_name = os.path.splitext(os.path.basename(self.current_output_path))[0]
            else:
                base_name = datetime.now().strftime("%Y%m%d_%H%M%S")
                
            self.srt_generator.save(base_name)
            
            print(f"\n字幕录制完成！")
            
    def _processing_loop(self):
        last_process_time = time.time()
        segment_start_time = 0
        
        while not self._should_stop:
            try:
                time.sleep(0.5)
                
                if not self.is_recording:
                    continue
                    
                current_time = time.time()
                
                if current_time - last_process_time >= 3.0:
                    if self.audio_capture and self.asr:
                        audio_data = self.audio_capture.get_audio_data()
                        
                        if len(audio_data) > 0:
                            relative_start = segment_start_time
                            relative_end = current_time - self.recording_start_time
                            
                            text = self.asr.recognize_audio(audio_data)
                            
                            if text and len(text.strip()) > 0:
                                with self._lock:
                                    self.srt_generator.add_subtitle(text, relative_start, relative_end)
                                    
                            segment_start_time = relative_end
                            
                    last_process_time = current_time
                    
            except Exception as e:
                print(f"处理循环出错: {e}")
                
    def start_demo_mode(self, audio_file: Optional[str] = None):
        print("\n" + "=" * 50)
        print("演示模式 - 测试SRT字幕生成")
        print("=" * 50)
        
        self.srt_generator = SRTGenerator()
        
        demo_subtitles = [
            ("欢迎使用OBS字幕录制服务", 0.0, 3.0),
            ("这是一个演示字幕，用于测试SRT文件生成功能", 3.5, 7.0),
            ("当您在OBS中开始录制时", 7.5, 10.0),
            ("系统会自动捕获音频并进行语音识别", 10.5, 14.0),
            ("识别结果将保存为SRT格式的字幕文件", 14.5, 18.0),
            ("字幕文件与视频文件保存在同一目录", 18.5, 22.0),
            ("您可以使用任何支持SRT的播放器加载字幕", 22.5, 27.0),
            ("感谢使用OBS字幕录制服务！", 27.5, 30.0)
        ]
        
        for text, start, end in demo_subtitles:
            self.srt_generator.add_subtitle(text, start, end)
            
        output_path = self.srt_generator.save("demo_subtitles")
        
        print(f"\n{'='*50}")
        print("演示完成！")
        print(f"{'='*50}")
        print(f"\n生成的SRT文件内容:")
        print("-" * 50)
        with open(output_path, "r", encoding="utf-8") as f:
            print(f.read())
            
        if audio_file and self.asr:
            print(f"\n{'='*50}")
            print("测试音频识别")
            print(f"{'='*50}")
            text = self.asr.recognize_file(audio_file)
            if text:
                self.srt_generator.clear()
                self.srt_generator.add_subtitle(text, 0.0, 10.0)
                self.srt_generator.save("audio_recognition_result")
                
    def run(self):
        try:
            print("\n服务运行中... 按 Ctrl+C 停止")
            while True:
                time.sleep(1.0)
        except KeyboardInterrupt:
            print("\n收到停止信号")
        finally:
            self.stop()
            
    def stop(self):
        print("\n正在停止服务...")
        
        self._should_stop = True
        
        if self.is_recording:
            if self.audio_capture:
                self.audio_capture.stop()
                
        if self.obs_listener:
            self.obs_listener.disconnect()
            
        print("服务已停止")


def load_user_config():
    config = {
        "host": "localhost",
        "port": 4455,
        "password": ""
    }
    
    config_path = os.path.join(os.path.dirname(os.path.abspath(__file__)), "config_user.py")
    
    if os.path.exists(config_path):
        try:
            import importlib.util
            spec = importlib.util.spec_from_file_location("config_user", config_path)
            config_module = importlib.util.module_from_spec(spec)
            spec.loader.exec_module(config_module)
            
            if hasattr(config_module, "OBS_WEBSOCKET_CONFIG"):
                user_config = config_module.OBS_WEBSOCKET_CONFIG
                config.update(user_config)
                print(f"[配置] 已加载用户配置: {config_path}")
                
        except Exception as e:
            print(f"[配置] 加载用户配置失败: {e}")
    else:
        print(f"[配置] 使用默认配置 (未找到: {config_path})")
        
    return config


def main():
    print("=" * 50)
    print("OBS字幕录制服务 v1.0")
    print("=" * 50)
    print()
    
    config = load_user_config()
    
    recorder = OBSCaptionRecorder()
    
    import argparse
    parser = argparse.ArgumentParser(description="OBS字幕录制服务")
    parser.add_argument("--demo", action="store_true", help="运行演示模式")
    parser.add_argument("--audio", type=str, help="测试音频文件路径")
    parser.add_argument("--host", type=str, default=config["host"], help="OBS WebSocket主机")
    parser.add_argument("--port", type=int, default=config["port"], help="OBS WebSocket端口")
    parser.add_argument("--password", type=str, default=config["password"], help="OBS WebSocket密码")
    parser.add_argument("--list-devices", action="store_true", help="列出音频设备")
    
    args = parser.parse_args()
    
    if args.list_devices:
        if PYAUDIO_AVAILABLE:
            audio = SimpleAudioCapture()
            devices = audio.list_devices()
            print("\n音频设备列表:")
            for d in devices:
                print(f"  [{d['index']}] {d['name']}")
                print(f"      输入通道: {d['input_channels']}, 输出通道: {d['output_channels']}")
        else:
            print("pyaudio 未安装，无法列出音频设备")
        return
        
    if args.demo:
        recorder.initialize()
        recorder.start_demo_mode(args.audio)
    else:
        recorder.initialize(
            obs_host=args.host,
            obs_port=args.port,
            obs_password=args.password
        )
        recorder.run()


if __name__ == "__main__":
    main()

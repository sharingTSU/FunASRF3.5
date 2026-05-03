"""
音频捕获模块 - 用于捕获系统音频并传输给语音识别引擎
"""

import pyaudio
import numpy as np
import threading
import logging
from typing import Callable, Optional


class AudioCapture:
    def __init__(
        self,
        sample_rate: int = 16000,
        channels: int = 1,
        format: str = "paInt16",
        chunk_size: int = 1024,
        device_name: Optional[str] = None
    ):
        self.sample_rate = sample_rate
        self.channels = channels
        self.format = getattr(pyaudio, format)
        self.chunk_size = chunk_size
        self.device_name = device_name
        
        self.pa = None
        self.stream = None
        self.audio_callback: Optional[Callable] = None
        
        self.is_running = False
        self.is_capturing = False
        self._thread: Optional[threading.Thread] = None
        self._lock = threading.Lock()
        
        self.logger = logging.getLogger(__name__)
        
    def set_audio_callback(self, callback: Callable):
        self.audio_callback = callback
        
    def _get_loopback_device_index(self) -> Optional[int]:
        try:
            if self.pa is None:
                self.pa = pyaudio.PyAudio()
                
            device_count = self.pa.get_device_count()
            
            for i in range(device_count):
                try:
                    device_info = self.pa.get_device_info_by_index(i)
                    device_name = device_info.get("name", "").lower()
                    
                    if self.device_name:
                        if self.device_name.lower() in device_name:
                            self.logger.info(f"找到指定音频设备: {device_info['name']}")
                            return i
                    else:
                        if "loopback" in device_name or \
                           "stereo mix" in device_name or \
                           "what u hear" in device_name or \
                           "virtual" in device_name:
                            self.logger.info(f"找到音频环回设备: {device_info['name']}")
                            return i
                            
                except Exception as e:
                    self.logger.debug(f"检查设备 {i} 时出错: {e}")
                    
            self.logger.warning("未找到音频环回设备，将使用默认输入设备")
            return self.pa.get_default_input_device_info()["index"]
            
        except Exception as e:
            self.logger.error(f"获取音频设备索引失败: {e}")
            return None
            
    def list_audio_devices(self):
        try:
            if self.pa is None:
                self.pa = pyaudio.PyAudio()
                
            device_count = self.pa.get_device_count()
            
            self.logger.info("可用音频设备:")
            for i in range(device_count):
                try:
                    device_info = self.pa.get_device_info_by_index(i)
                    self.logger.info(
                        f"  [{i}] {device_info['name']} "
                        f"(输入通道: {device_info['maxInputChannels']}, "
                        f"输出通道: {device_info['maxOutputChannels']})"
                    )
                except Exception as e:
                    self.logger.debug(f"获取设备 {i} 信息失败: {e}")
                    
        except Exception as e:
            self.logger.error(f"列出音频设备失败: {e}")
            
    def initialize(self):
        try:
            self.logger.info("初始化音频捕获模块...")
            
            self.pa = pyaudio.PyAudio()
            
            device_index = self._get_loopback_device_index()
            
            if device_index is None:
                raise Exception("无法获取音频设备索引")
                
            self.logger.info(f"使用音频设备索引: {device_index}")
            
            device_info = self.pa.get_device_info_by_index(device_index)
            supported_sample_rates = [16000, 44100, 48000]
            actual_sample_rate = int(device_info.get("defaultSampleRate", 44100))
            
            if actual_sample_rate not in supported_sample_rates:
                self.logger.warning(f"设备默认采样率 {actual_sample_rate} 不在支持列表中，将尝试使用 16000")
                actual_sample_rate = 16000
                
            self.stream = self.pa.open(
                format=self.format,
                channels=self.channels,
                rate=actual_sample_rate,
                input=True,
                input_device_index=device_index,
                frames_per_buffer=self.chunk_size,
                stream_callback=self._audio_callback
            )
            
            self.logger.info(f"音频捕获模块初始化完成，采样率: {actual_sample_rate}")
            self.is_running = True
            
        except Exception as e:
            self.logger.error(f"初始化音频捕获模块失败: {e}")
            raise
            
    def _audio_callback(self, in_data, frame_count, time_info, status):
        try:
            if status:
                self.logger.warning(f"音频流状态: {status}")
                
            if self.is_capturing and self.audio_callback:
                audio_data = np.frombuffer(in_data, dtype=np.int16)
                self.audio_callback(audio_data)
                
        except Exception as e:
            self.logger.error(f"音频回调处理失败: {e}")
            
        return (in_data, pyaudio.paContinue)
        
    def start(self):
        try:
            with self._lock:
                if self.is_capturing:
                    self.logger.warning("音频捕获已在运行中")
                    return
                    
                if not self.is_running:
                    self.initialize()
                    
                if self.stream and not self.stream.is_active():
                    self.stream.start_stream()
                    
                self.is_capturing = True
                self.logger.info("音频捕获已启动")
                
        except Exception as e:
            self.logger.error(f"启动音频捕获失败: {e}")
            raise
            
    def stop(self):
        try:
            with self._lock:
                if not self.is_capturing:
                    return
                    
                self.is_capturing = False
                
                if self.stream and self.stream.is_active():
                    self.stream.stop_stream()
                    
                self.logger.info("音频捕获已停止")
                
        except Exception as e:
            self.logger.error(f"停止音频捕获失败: {e}")
            
    def close(self):
        try:
            self.logger.info("关闭音频捕获模块...")
            
            self.is_running = False
            self.is_capturing = False
            
            if self.stream:
                if self.stream.is_active():
                    self.stream.stop_stream()
                self.stream.close()
                self.stream = None
                
            if self.pa:
                self.pa.terminate()
                self.pa = None
                
            self.logger.info("音频捕获模块已关闭")
            
        except Exception as e:
            self.logger.error(f"关闭音频捕获模块失败: {e}")

"""
OBS字幕录制服务 - 主模块
"""

from obs_integration import OBSWebSocketClient
from audio_capture import AudioCapture
from funasr_integration import FunASRRecognizer
from srt_generator import SRTGenerator
from config import (
    OBS_WEBSOCKET_CONFIG,
    AUDIO_CAPTURE_CONFIG,
    FUNASR_CONFIG,
    SRT_CONFIG
)
import threading
import time
import logging
from datetime import datetime
import os


class OBSSubtitleRecorder:
    def __init__(self):
        self._setup_logging()
        
        self.obs_client = None
        self.audio_capture = None
        self.recognizer = None
        self.srt_generator = None
        
        self.is_recording = False
        self.is_running = True
        self.recording_start_time = None
        self.current_subtitle_text = ""
        self.last_subtitle_end_time = 0
        
        self._lock = threading.Lock()
        
    def _setup_logging(self):
        logging.basicConfig(
            level=logging.INFO,
            format='%(asctime)s - %(name)s - %(levelname)s - %(message)s',
            handlers=[
                logging.StreamHandler(),
                logging.FileHandler('obs_subtitle_recorder.log', encoding='utf-8')
            ]
        )
        self.logger = logging.getLogger(__name__)
        
    def initialize(self):
        try:
            self.logger.info("初始化OBS字幕录制服务...")
            
            self.obs_client = OBSWebSocketClient(
                host=OBS_WEBSOCKET_CONFIG["host"],
                port=OBS_WEBSOCKET_CONFIG["port"],
                password=OBS_WEBSOCKET_CONFIG["password"],
                timeout=OBS_WEBSOCKET_CONFIG["timeout"]
            )
            
            self.obs_client.set_recording_start_callback(self._on_recording_start)
            self.obs_client.set_recording_stop_callback(self._on_recording_stop)
            self.obs_client.set_recording_pause_callback(self._on_recording_pause)
            self.obs_client.set_recording_resume_callback(self._on_recording_resume)
            
            self.obs_client.connect()
            
            self.recognizer = FunASRRecognizer(
                model=FUNASR_CONFIG["model"],
                vad_model=FUNASR_CONFIG["vad_model"],
                punc_model=FUNASR_CONFIG["punc_model"],
                device=FUNASR_CONFIG["device"],
                hotword=FUNASR_CONFIG["hotword"]
            )
            self.recognizer.set_result_callback(self._on_recognition_result)
            
            self.audio_capture = AudioCapture(
                sample_rate=AUDIO_CAPTURE_CONFIG["sample_rate"],
                channels=AUDIO_CAPTURE_CONFIG["channels"],
                chunk_size=AUDIO_CAPTURE_CONFIG["chunk_size"],
                device_name=AUDIO_CAPTURE_CONFIG["device_name"]
            )
            self.audio_capture.set_audio_callback(self._on_audio_data)
            
            self.srt_generator = SRTGenerator(
                output_dir=SRT_CONFIG["output_dir"],
                encoding=SRT_CONFIG["encoding"],
                subtitle_duration=SRT_CONFIG["subtitle_duration"],
                max_characters_per_line=SRT_CONFIG["max_characters_per_line"],
                max_lines_per_subtitle=SRT_CONFIG["max_lines_per_subtitle"]
            )
            
            self.logger.info("OBS字幕录制服务初始化完成")
            
        except Exception as e:
            self.logger.error(f"初始化失败: {e}")
            raise
            
    def _on_recording_start(self, data):
        try:
            with self._lock:
                self.logger.info("检测到OBS开始录制")
                
                output_path = data.get("output_path", "")
                if output_path:
                    base_name = os.path.splitext(os.path.basename(output_path))[0]
                    output_dir = os.path.dirname(output_path)
                else:
                    base_name = datetime.now().strftime("%Y%m%d_%H%M%S")
                    output_dir = SRT_CONFIG["output_dir"]
                
                self.srt_generator.start_new_subtitle_file(base_name, output_dir)
                self.recording_start_time = time.time()
                self.current_subtitle_text = ""
                self.last_subtitle_end_time = 0
                self.is_recording = True
                
                self.audio_capture.start()
                
                self.logger.info(f"字幕录制已开始，输出文件: {self.srt_generator.current_file_path}")
                
        except Exception as e:
            self.logger.error(f"处理录制开始事件失败: {e}")
            
    def _on_recording_stop(self, data):
        try:
            with self._lock:
                if not self.is_recording:
                    return
                    
                self.logger.info("检测到OBS停止录制")
                
                self.is_recording = False
                self.audio_capture.stop()
                
                if self.current_subtitle_text:
                    current_time = time.time() - self.recording_start_time
                    self.srt_generator.add_subtitle(
                        self.current_subtitle_text,
                        self.last_subtitle_end_time,
                        current_time
                    )
                    self.current_subtitle_text = ""
                
                self.srt_generator.save()
                
                self.logger.info(f"字幕录制已完成，保存到: {self.srt_generator.current_file_path}")
                
        except Exception as e:
            self.logger.error(f"处理录制停止事件失败: {e}")
            
    def _on_recording_pause(self, data):
        try:
            with self._lock:
                if not self.is_recording:
                    return
                    
                self.logger.info("检测到OBS暂停录制")
                
                if self.current_subtitle_text:
                    current_time = time.time() - self.recording_start_time
                    self.srt_generator.add_subtitle(
                        self.current_subtitle_text,
                        self.last_subtitle_end_time,
                        current_time
                    )
                    self.current_subtitle_text = ""
                    self.last_subtitle_end_time = current_time
                
        except Exception as e:
            self.logger.error(f"处理录制暂停事件失败: {e}")
            
    def _on_recording_resume(self, data):
        try:
            with self._lock:
                if not self.is_recording:
                    return
                    
                self.logger.info("检测到OBS恢复录制")
                
        except Exception as e:
            self.logger.error(f"处理录制恢复事件失败: {e}")
            
    def _on_audio_data(self, audio_data):
        try:
            with self._lock:
                if not self.is_recording:
                    return
                    
                self.recognizer.feed_audio(audio_data)
                
        except Exception as e:
            self.logger.error(f"处理音频数据失败: {e}")
            
    def _on_recognition_result(self, text, is_final=False):
        try:
            with self._lock:
                if not self.is_recording:
                    return
                    
                current_time = time.time() - self.recording_start_time
                
                if is_final:
                    if self.current_subtitle_text:
                        self.srt_generator.add_subtitle(
                            self.current_subtitle_text,
                            self.last_subtitle_end_time,
                            current_time
                        )
                    
                    if text:
                        self.srt_generator.add_subtitle(
                            text,
                            self.last_subtitle_end_time,
                            current_time
                        )
                    
                    self.current_subtitle_text = ""
                    self.last_subtitle_end_time = current_time
                else:
                    self.current_subtitle_text = text
                    
        except Exception as e:
            self.logger.error(f"处理识别结果失败: {e}")
            
    def start(self):
        try:
            self.logger.info("启动OBS字幕录制服务...")
            self.initialize()
            
            self.logger.info("OBS字幕录制服务已启动，等待OBS录制事件...")
            self.logger.info("按 Ctrl+C 停止服务")
            
            while self.is_running:
                time.sleep(0.1)
                
        except KeyboardInterrupt:
            self.logger.info("收到停止信号")
        except Exception as e:
            self.logger.error(f"服务运行时错误: {e}")
        finally:
            self.stop()
            
    def stop(self):
        try:
            self.logger.info("停止OBS字幕录制服务...")
            
            self.is_running = False
            
            if self.is_recording:
                if self.current_subtitle_text and self.srt_generator.current_file_path:
                    current_time = time.time() - self.recording_start_time
                    self.srt_generator.add_subtitle(
                        self.current_subtitle_text,
                        self.last_subtitle_end_time,
                        current_time
                    )
                    self.srt_generator.save()
                    
                if self.audio_capture:
                    self.audio_capture.stop()
                    
                self.is_recording = False
                
            if self.audio_capture:
                self.audio_capture.close()
                
            if self.obs_client:
                self.obs_client.disconnect()
                
            self.logger.info("OBS字幕录制服务已停止")
            
        except Exception as e:
            self.logger.error(f"停止服务时发生错误: {e}")


def main():
    recorder = OBSSubtitleRecorder()
    recorder.start()


if __name__ == "__main__":
    main()

"""
FunASR集成模块 - 用于实时语音识别
"""

import logging
import threading
from typing import Callable, Optional, List
import numpy as np


class FunASRRecognizer:
    def __init__(
        self,
        model: str = "paraformer-zh",
        vad_model: str = "fsmn-vad",
        punc_model: str = "ct-punc",
        device: str = "cpu",
        hotword: str = ""
    ):
        self.model_name = model
        self.vad_model_name = vad_model
        self.punc_model_name = punc_model
        self.device = device
        self.hotword = hotword
        
        self.model = None
        self.vad_model = None
        self.punc_model = None
        
        self.result_callback: Optional[Callable] = None
        
        self._audio_buffer: List[np.ndarray] = []
        self._buffer_lock = threading.Lock()
        
        self._processing_thread: Optional[threading.Thread] = None
        self._is_processing = False
        self._should_stop = False
        
        self.logger = logging.getLogger(__name__)
        
    def set_result_callback(self, callback: Callable):
        self.result_callback = callback
        
    def initialize(self):
        try:
            self.logger.info("初始化FunASR语音识别模型...")
            
            try:
                from funasr import AutoModel
            except ImportError:
                self.logger.error("FunASR未安装，请运行: pip install funasr modelscope")
                raise
            
            self.logger.info(f"加载ASR模型: {self.model_name}")
            self.model = AutoModel(
                model=self.model_name,
                model_revision="v2.0.4",
                device=self.device,
                ncpu=4
            )
            
            self.logger.info(f"加载VAD模型: {self.vad_model_name}")
            self.vad_model = AutoModel(
                model=self.vad_model_name,
                model_revision="v2.0.4",
                device=self.device
            )
            
            if self.punc_model_name:
                self.logger.info(f"加载标点模型: {self.punc_model_name}")
                self.punc_model = AutoModel(
                    model=self.punc_model_name,
                    model_revision="v2.0.0",
                    device=self.device
                )
            
            self.logger.info("FunASR语音识别模型初始化完成")
            
            self._start_processing_thread()
            
        except Exception as e:
            self.logger.error(f"初始化FunASR模型失败: {e}")
            raise
            
    def _start_processing_thread(self):
        self._should_stop = False
        self._processing_thread = threading.Thread(
            target=self._processing_loop,
            daemon=True
        )
        self._processing_thread.start()
        self.logger.info("语音识别处理线程已启动")
        
    def _processing_loop(self):
        while not self._should_stop:
            try:
                with self._buffer_lock:
                    if len(self._audio_buffer) > 0:
                        audio_data = np.concatenate(self._audio_buffer)
                        self._audio_buffer = []
                    else:
                        audio_data = None
                        
                if audio_data is not None and len(audio_data) > 0:
                    self._process_audio(audio_data)
                    
                threading.Event().wait(0.1)
                
            except Exception as e:
                self.logger.error(f"语音识别处理循环出错: {e}")
                
    def _process_audio(self, audio_data: np.ndarray):
        try:
            if self.model is None:
                return
                
            audio_float = audio_data.astype(np.float32) / 32768.0
            
            if self.vad_model:
                vad_result = self.vad_model.generate(input=audio_float)
                if vad_result and len(vad_result) > 0:
                    segments = vad_result[0].get("value", [])
                    if not segments:
                        return
                        
            asr_result = self.model.generate(
                input=audio_float,
                cache={},
                is_final=False,
                hotword=self.hotword
            )
            
            if asr_result and len(asr_result) > 0:
                text = asr_result[0].get("text", "")
                
                if self.punc_model and text:
                    punc_result = self.punc_model.generate(input=text)
                    if punc_result and len(punc_result) > 0:
                        text = punc_result[0].get("text", text)
                        
                if text and self.result_callback:
                    self.result_callback(text, is_final=False)
                    
        except Exception as e:
            self.logger.error(f"处理音频数据失败: {e}")
            
    def feed_audio(self, audio_data: np.ndarray):
        try:
            with self._buffer_lock:
                self._audio_buffer.append(audio_data)
                
                if len(self._audio_buffer) > 100:
                    self._audio_buffer = self._audio_buffer[-50:]
                    self.logger.warning("音频缓冲区过大，已截断")
                    
        except Exception as e:
            self.logger.error(f"添加音频数据失败: {e}")
            
    def flush(self):
        try:
            with self._buffer_lock:
                if len(self._audio_buffer) > 0:
                    audio_data = np.concatenate(self._audio_buffer)
                    self._audio_buffer = []
                    
                    if self.model and len(audio_data) > 0:
                        audio_float = audio_data.astype(np.float32) / 32768.0
                        
                        asr_result = self.model.generate(
                            input=audio_float,
                            cache={},
                            is_final=True,
                            hotword=self.hotword
                        )
                        
                        if asr_result and len(asr_result) > 0:
                            text = asr_result[0].get("text", "")
                            
                            if self.punc_model and text:
                                punc_result = self.punc_model.generate(input=text)
                                if punc_result and len(punc_result) > 0:
                                    text = punc_result[0].get("text", text)
                                    
                            if text and self.result_callback:
                                self.result_callback(text, is_final=True)
                                
        except Exception as e:
            self.logger.error(f"刷新音频缓冲区失败: {e}")
            
    def reset(self):
        try:
            with self._buffer_lock:
                self._audio_buffer = []
                
            if self.model:
                self.model.generate(
                    input=np.zeros(0, dtype=np.float32),
                    cache={},
                    is_final=True
                )
                
            self.logger.info("语音识别器已重置")
            
        except Exception as e:
            self.logger.error(f"重置语音识别器失败: {e}")
            
    def close(self):
        try:
            self.logger.info("关闭FunASR语音识别模块...")
            
            self._should_stop = True
            
            if self._processing_thread:
                self._processing_thread.join(timeout=2.0)
                
            self.flush()
            
            self.model = None
            self.vad_model = None
            self.punc_model = None
            
            self.logger.info("FunASR语音识别模块已关闭")
            
        except Exception as e:
            self.logger.error(f"关闭FunASR模块失败: {e}")

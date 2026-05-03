"""
OBS WebSocket集成模块 - 用于监听OBS录制事件
"""

import obsws_python as obs
import logging
from typing import Callable, Optional


class OBSWebSocketClient:
    def __init__(
        self,
        host: str = "localhost",
        port: int = 4455,
        password: str = "",
        timeout: int = 3
    ):
        self.host = host
        self.port = port
        self.password = password
        self.timeout = timeout
        
        self.req_client = None
        self.event_client = None
        
        self._on_recording_start: Optional[Callable] = None
        self._on_recording_stop: Optional[Callable] = None
        self._on_recording_pause: Optional[Callable] = None
        self._on_recording_resume: Optional[Callable] = None
        
        self.logger = logging.getLogger(__name__)
        
    def set_recording_start_callback(self, callback: Callable):
        self._on_recording_start = callback
        
    def set_recording_stop_callback(self, callback: Callable):
        self._on_recording_stop = callback
        
    def set_recording_pause_callback(self, callback: Callable):
        self._on_recording_pause = callback
        
    def set_recording_resume_callback(self, callback: Callable):
        self._on_recording_resume = callback
        
    def connect(self):
        try:
            self.logger.info(f"连接到OBS WebSocket: {self.host}:{self.port}")
            
            self.req_client = obs.ReqClient(
                host=self.host,
                port=self.port,
                password=self.password,
                timeout=self.timeout
            )
            
            version = self.req_client.get_version()
            self.logger.info(f"成功连接到OBS Studio，版本: {version.obs_version}")
            
            self.event_client = obs.EventClient(
                host=self.host,
                port=self.port,
                password=self.password
            )
            
            self._register_event_callbacks()
            
            self.logger.info("OBS WebSocket连接成功")
            
        except Exception as e:
            self.logger.error(f"连接OBS WebSocket失败: {e}")
            raise
            
    def _register_event_callbacks(self):
        if self.event_client:
            self.event_client.callback.register(self._on_record_state_changed)
            self.logger.info("已注册OBS事件回调")
            
    def _on_record_state_changed(self, data):
        try:
            output_active = data.get("output_active", False)
            output_state = data.get("output_state", "")
            output_path = data.get("output_path", "")
            
            self.logger.debug(f"录制状态变更: active={output_active}, state={output_state}, path={output_path}")
            
            if output_state == "OBS_WEBSOCKET_OUTPUT_STARTED":
                self.logger.info("检测到录制开始事件")
                if self._on_recording_start:
                    self._on_recording_start({"output_path": output_path})
                    
            elif output_state == "OBS_WEBSOCKET_OUTPUT_STOPPED":
                self.logger.info("检测到录制停止事件")
                if self._on_recording_stop:
                    self._on_recording_stop({"output_path": output_path})
                    
            elif output_state == "OBS_WEBSOCKET_OUTPUT_PAUSED":
                self.logger.info("检测到录制暂停事件")
                if self._on_recording_pause:
                    self._on_recording_pause({})
                    
            elif output_state == "OBS_WEBSOCKET_OUTPUT_RESUMED":
                self.logger.info("检测到录制恢复事件")
                if self._on_recording_resume:
                    self._on_recording_resume({})
                    
        except Exception as e:
            self.logger.error(f"处理录制状态变更事件失败: {e}")
            
    def get_recording_status(self) -> dict:
        try:
            if self.req_client:
                status = self.req_client.get_record_status()
                return {
                    "is_recording": status.output_active,
                    "is_paused": status.output_paused,
                    "output_path": status.output_path if hasattr(status, 'output_path') else ""
                }
        except Exception as e:
            self.logger.error(f"获取录制状态失败: {e}")
            
        return {
            "is_recording": False,
            "is_paused": False,
            "output_path": ""
        }
        
    def start_recording(self):
        try:
            if self.req_client:
                self.req_client.start_record()
                self.logger.info("已发送开始录制命令")
        except Exception as e:
            self.logger.error(f"开始录制失败: {e}")
            
    def stop_recording(self):
        try:
            if self.req_client:
                result = self.req_client.stop_record()
                self.logger.info(f"已发送停止录制命令，输出路径: {result.output_path}")
                return result.output_path
        except Exception as e:
            self.logger.error(f"停止录制失败: {e}")
            return None
            
    def pause_recording(self):
        try:
            if self.req_client:
                self.req_client.pause_record()
                self.logger.info("已发送暂停录制命令")
        except Exception as e:
            self.logger.error(f"暂停录制失败: {e}")
            
    def resume_recording(self):
        try:
            if self.req_client:
                self.req_client.resume_record()
                self.logger.info("已发送恢复录制命令")
        except Exception as e:
            self.logger.error(f"恢复录制失败: {e}")
            
    def disconnect(self):
        try:
            if self.event_client:
                self.event_client = None
                self.logger.info("已断开OBS事件客户端")
                
            if self.req_client:
                self.req_client = None
                self.logger.info("已断开OBS请求客户端")
                
        except Exception as e:
            self.logger.error(f"断开OBS WebSocket连接失败: {e}")

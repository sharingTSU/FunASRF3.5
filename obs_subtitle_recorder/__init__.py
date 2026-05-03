"""
OBS字幕录制服务
自动将OBS直播/录制时的实时语音识别结果保存为SRT字幕文件
"""

from .config import (
    OBS_WEBSOCKET_CONFIG,
    AUDIO_CAPTURE_CONFIG,
    FUNASR_CONFIG,
    SRT_CONFIG,
    SERVICE_CONFIG
)
from .obs_integration import OBSWebSocketClient
from .audio_capture import AudioCapture
from .funasr_integration import FunASRRecognizer
from .srt_generator import SRTGenerator, SubtitleEntry
from .obs_subtitle_recorder import OBSSubtitleRecorder

__version__ = "1.0.0"
__author__ = "OBS Subtitle Recorder Team"

__all__ = [
    "OBS_WEBSOCKET_CONFIG",
    "AUDIO_CAPTURE_CONFIG",
    "FUNASR_CONFIG",
    "SRT_CONFIG",
    "SERVICE_CONFIG",
    "OBSWebSocketClient",
    "AudioCapture",
    "FunASRRecognizer",
    "SRTGenerator",
    "SubtitleEntry",
    "OBSSubtitleRecorder"
]

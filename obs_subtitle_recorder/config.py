"""
OBS字幕录制服务 - 配置文件
优先加载 config_user.py 中的用户配置，如果不存在则使用默认配置
"""

OBS_WEBSOCKET_CONFIG = {
    "host": "localhost",
    "port": 4455,
    "password": "",
    "timeout": 3
}

AUDIO_CAPTURE_CONFIG = {
    "sample_rate": 16000,
    "channels": 1,
    "format": "paInt16",
    "chunk_size": 1024,
    "device_name": None
}

FUNASR_CONFIG = {
    "model": "paraformer-zh",
    "vad_model": "fsmn-vad",
    "punc_model": "ct-punc",
    "device": "cpu",
    "hotword": ""
}

SRT_CONFIG = {
    "output_dir": None,
    "encoding": "utf-8",
    "subtitle_duration": 3.0,
    "max_characters_per_line": 40,
    "max_lines_per_subtitle": 2
}

SERVICE_CONFIG = {
    "log_level": "INFO",
    "auto_start": False
}

try:
    from config_user import (
        OBS_WEBSOCKET_CONFIG as USER_OBS_WEBSOCKET_CONFIG,
        AUDIO_CAPTURE_CONFIG as USER_AUDIO_CAPTURE_CONFIG,
        FUNASR_CONFIG as USER_FUNASR_CONFIG,
        SRT_CONFIG as USER_SRT_CONFIG,
        SERVICE_CONFIG as USER_SERVICE_CONFIG
    )
    
    OBS_WEBSOCKET_CONFIG.update(USER_OBS_WEBSOCKET_CONFIG)
    AUDIO_CAPTURE_CONFIG.update(USER_AUDIO_CAPTURE_CONFIG)
    FUNASR_CONFIG.update(USER_FUNASR_CONFIG)
    SRT_CONFIG.update(USER_SRT_CONFIG)
    SERVICE_CONFIG.update(USER_SERVICE_CONFIG)
    
    print("[INFO] 已加载用户配置: config_user.py")
    
except ImportError:
    print("[INFO] 未找到用户配置文件 config_user.py，使用默认配置")
except Exception as e:
    print(f"[WARNING] 加载用户配置时出错: {e}，使用默认配置")

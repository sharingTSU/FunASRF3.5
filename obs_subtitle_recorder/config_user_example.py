"""
OBS字幕录制服务 - 用户配置示例文件
使用前请复制此文件为 config_user.py，并根据实际情况修改配置
"""

OBS_WEBSOCKET_CONFIG = {
    "host": "localhost",
    "port": 4455,
    "password": "你的OBS WebSocket密码",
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

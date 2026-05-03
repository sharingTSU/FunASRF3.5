"""
SRT字幕生成器 - 用于生成SRT格式的字幕文件
"""

import os
import logging
from datetime import timedelta
from typing import List, Optional
import re


class SubtitleEntry:
    def __init__(self, index: int, start_time: float, end_time: float, text: str):
        self.index = index
        self.start_time = start_time
        self.end_time = end_time
        self.text = text
        
    def format_timestamp(self, seconds: float) -> str:
        td = timedelta(seconds=seconds)
        hours = int(td.total_seconds() // 3600)
        minutes = int((td.total_seconds() % 3600) // 60)
        secs = int(td.total_seconds() % 60)
        millis = int((td.total_seconds() - int(td.total_seconds())) * 1000)
        
        return f"{hours:02d}:{minutes:02d}:{secs:02d},{millis:03d}"
        
    def to_srt_string(self) -> str:
        start_str = self.format_timestamp(self.start_time)
        end_str = self.format_timestamp(self.end_time)
        
        return f"{self.index}\n{start_str} --> {end_str}\n{self.text}\n\n"


class SRTGenerator:
    def __init__(
        self,
        output_dir: Optional[str] = None,
        encoding: str = "utf-8",
        subtitle_duration: float = 3.0,
        max_characters_per_line: int = 40,
        max_lines_per_subtitle: int = 2
    ):
        self.output_dir = output_dir
        self.encoding = encoding
        self.subtitle_duration = subtitle_duration
        self.max_characters_per_line = max_characters_per_line
        self.max_lines_per_subtitle = max_lines_per_subtitle
        
        self.subtitles: List[SubtitleEntry] = []
        self.current_file_path: Optional[str] = None
        self.current_base_name: Optional[str] = None
        
        self.logger = logging.getLogger(__name__)
        
    def start_new_subtitle_file(self, base_name: str, output_dir: Optional[str] = None):
        try:
            self.subtitles = []
            self.current_base_name = base_name
            
            if output_dir:
                self.output_dir = output_dir
                
            if not self.output_dir:
                self.output_dir = os.getcwd()
                
            os.makedirs(self.output_dir, exist_ok=True)
            
            self.current_file_path = os.path.join(
                self.output_dir,
                f"{base_name}.srt"
            )
            
            self.logger.info(f"开始新的字幕文件: {self.current_file_path}")
            
        except Exception as e:
            self.logger.error(f"创建新字幕文件失败: {e}")
            raise
            
    def _split_text(self, text: str) -> List[str]:
        try:
            if len(text) <= self.max_characters_per_line:
                return [text]
                
            lines = []
            current_line = ""
            
            sentences = re.split(r'([。！？.!?])', text)
            
            i = 0
            while i < len(sentences):
                if i + 1 < len(sentences) and sentences[i + 1] in "。！？.!?":
                    sentence = sentences[i] + sentences[i + 1]
                    i += 2
                else:
                    sentence = sentences[i]
                    i += 1
                    
                if not sentence:
                    continue
                    
                if len(current_line) + len(sentence) <= self.max_characters_per_line:
                    current_line += sentence
                else:
                    if current_line:
                        lines.append(current_line)
                        
                    if len(sentence) > self.max_characters_per_line:
                        chunks = [
                            sentence[j:j+self.max_characters_per_line]
                            for j in range(0, len(sentence), self.max_characters_per_line)
                        ]
                        lines.extend(chunks[:-1])
                        current_line = chunks[-1]
                    else:
                        current_line = sentence
                        
            if current_line:
                lines.append(current_line)
                
            if len(lines) > self.max_lines_per_subtitle:
                self.logger.warning(f"字幕行数超过限制 ({self.max_lines_per_line})，已截断")
                lines = lines[:self.max_lines_per_subtitle]
                
            return lines
            
        except Exception as e:
            self.logger.error(f"分割文本失败: {e}")
            return [text]
            
    def add_subtitle(self, text: str, start_time: float, end_time: float):
        try:
            if not text or not text.strip():
                return
                
            text = text.strip()
            
            lines = self._split_text(text)
            formatted_text = "\n".join(lines)
            
            index = len(self.subtitles) + 1
            
            subtitle = SubtitleEntry(
                index=index,
                start_time=start_time,
                end_time=end_time,
                text=formatted_text
            )
            
            self.subtitles.append(subtitle)
            
            self.logger.debug(
                f"添加字幕 #{index}: "
                f"{subtitle.format_timestamp(start_time)} --> {subtitle.format_timestamp(end_time)} | "
                f"{text[:30]}..."
            )
            
        except Exception as e:
            self.logger.error(f"添加字幕失败: {e}")
            
    def generate_srt_content(self) -> str:
        try:
            content = ""
            
            for subtitle in self.subtitles:
                content += subtitle.to_srt_string()
                
            return content
            
        except Exception as e:
            self.logger.error(f"生成SRT内容失败: {e}")
            return ""
            
    def save(self, file_path: Optional[str] = None) -> str:
        try:
            if file_path:
                self.current_file_path = file_path
                
            if not self.current_file_path:
                raise Exception("未指定字幕文件路径")
                
            content = self.generate_srt_content()
            
            with open(self.current_file_path, "w", encoding=self.encoding) as f:
                f.write(content)
                
            self.logger.info(
                f"字幕文件已保存: {self.current_file_path} "
                f"({len(self.subtitles)} 条字幕)"
            )
            
            return self.current_file_path
            
        except Exception as e:
            self.logger.error(f"保存字幕文件失败: {e}")
            raise
            
    def get_subtitles(self) -> List[SubtitleEntry]:
        return self.subtitles.copy()
        
    def get_subtitle_count(self) -> int:
        return len(self.subtitles)
        
    def clear(self):
        self.subtitles = []
        self.logger.info("已清空字幕列表")
        
    def merge_subtitles(self, max_gap: float = 2.0):
        try:
            if len(self.subtitles) < 2:
                return
                
            merged = []
            current = self.subtitles[0]
            
            for i in range(1, len(self.subtitles)):
                next_sub = self.subtitles[i]
                
                gap = next_sub.start_time - current.end_time
                
                if gap <= max_gap:
                    current = SubtitleEntry(
                        index=current.index,
                        start_time=current.start_time,
                        end_time=next_sub.end_time,
                        text=f"{current.text} {next_sub.text}"
                    )
                else:
                    merged.append(current)
                    current = SubtitleEntry(
                        index=len(merged) + 1,
                        start_time=next_sub.start_time,
                        end_time=next_sub.end_time,
                        text=next_sub.text
                    )
                    
            merged.append(current)
            
            self.subtitles = merged
            self.logger.info(f"已合并字幕，剩余 {len(self.subtitles)} 条")
            
        except Exception as e:
            self.logger.error(f"合并字幕失败: {e}")
            
    def adjust_timing(self, offset: float):
        try:
            for subtitle in self.subtitles:
                subtitle.start_time = max(0, subtitle.start_time + offset)
                subtitle.end_time = max(0, subtitle.end_time + offset)
                
            self.logger.info(f"已调整字幕时间偏移: {offset} 秒")
            
        except Exception as e:
            self.logger.error(f"调整字幕时间失败: {e}")

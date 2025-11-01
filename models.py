from dataclasses import dataclass
from typing import List, Dict, Optional, Any
import json

@dataclass
class VideoFormat:
    format_id: str
    ext: str
    quality: str
    quality_label: str
    vcodec: str
    acodec: str
    filesize: int
    url: str
    format_note: str
    fps: int

@dataclass 
class VideoMetadata:
    video_id: str
    title: str
    duration: int
    uploader: str
    thumbnail: str
    view_count: Optional[int] = None
    upload_date: Optional[str] = None
    description: Optional[str] = None

class FormatSelector:
    """Handles format selection logic for different platforms"""
    
    @staticmethod
    def get_quality_order() -> List[str]:
        """Return quality options in order of preference"""
        return [
            '1080p60fps', '1080p', '720p60fps', '720p', '480p', '360p', '240p'
        ]
    
    @staticmethod
    def filter_video_formats(formats: List[VideoFormat], quality: str) -> List[VideoFormat]:
        """Filter video formats by quality preference"""
        if quality.endswith('p'):
            target_height = int(quality[:-1])
            return [fmt for fmt in formats if fmt.quality and fmt.quality <= target_height and fmt.vcodec != 'none']
        return formats
    
    @staticmethod
    def filter_audio_formats(formats: List[VideoFormat]) -> List[VideoFormat]:
        """Filter pure audio formats"""
        return [fmt for fmt in formats if fmt.acodec != 'none' and fmt.vcodec == 'none']
    
    @staticmethod
    def get_best_format(formats: List[VideoFormat]) -> Optional[VideoFormat]:
        """Get the best quality format from a list"""
        if not formats:
            return None
        
        # Sort by quality (height for video, bitrate for audio)
        def format_quality_score(fmt: VideoFormat) -> int:
            if fmt.quality:
                return fmt.quality
            return 0
        
        return max(formats, key=format_quality_score)

class DownloadOptions:
    """Manages download and conversion options"""
    
    def __init__(self):
        self.video_formats = ['mp4', 'mkv', 'webm', 'avi', 'mov', 'flv', 'wmv', 'm4v', '3gp']
        self.audio_formats = ['mp3', 'aac', 'wav', 'flac', 'ogg', 'm4a', 'wma', 'opus']
        self.quality_presets = {
            'high': ['1080p60fps', '1080p', '720p60fps', '720p'],
            'medium': ['720p', '480p', '360p'],
            'low': ['360p', '240p', '144p']
        }
    
    def get_format_compatibility(self, platform: str) -> Dict[str, List[str]]:
        """Get format compatibility for different platforms"""
        compatibility = {
            'youtube': {
                'video': ['mp4', 'webm'],
                'audio': ['mp3', 'aac', 'opus']
            },
            'vimeo': {
                'video': ['mp4', 'mov'],
                'audio': ['mp3', 'aac']
            },
            'default': {
                'video': self.video_formats,
                'audio': self.audio_formats
            }
        }
        return compatibility.get(platform, compatibility['default'])

class ConversionEngine:
    """Handles video/audio conversion using ffmpeg"""
    
    def __init__(self):
        self.supported_conversions = {
            'video': {
                'from': ['mp4', 'avi', 'mov', 'mkv', 'flv', 'wmv'],
                'to': self.video_formats
            },
            'audio': {
                'from': ['mp3', 'wav', 'aac', 'flac', 'ogg', 'm4a'],
                'to': self.audio_formats
            }
        }
    
    def get_quality_settings(self, target_format: str) -> Dict[str, Any]:
        """Get quality settings for different output formats"""
        quality_settings = {
            'mp4': {'video_codec': 'libx264', 'audio_codec': 'aac', 'crf': 23},
            'webm': {'video_codec': 'libvpx-vp9', 'audio_codec': 'opus', 'crf': 30},
            'mkv': {'video_codec': 'libx264', 'audio_codec': 'aac', 'crf': 23},
            'mp3': {'audio_codec': 'libmp3lame', 'bitrate': '192k'},
            'aac': {'audio_codec': 'aac', 'bitrate': '128k'},
            'opus': {'audio_codec': 'libopus', 'bitrate': '128k'},
            'flac': {'audio_codec': 'flac', 'compression': '0'}
        }
        return quality_settings.get(target_format, {})
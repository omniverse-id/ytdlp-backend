import yt_dlp
import json
import os
import tempfile
from typing import Dict, List, Any, Optional, Tuple
from urllib.parse import urlparse
import logging

# Set up logging
logging.basicConfig(level=logging.INFO)
logger = logging.getLogger(__name__)

class VideoInfo:
    def __init__(self, video_id: str, title: str, duration: int, formats: List[Dict], uploader: str = "", thumbnail: str = ""):
        self.video_id = video_id
        self.title = title
        self.duration = duration
        self.formats = formats
        self.uploader = uploader
        self.thumbnail = thumbnail

    def to_dict(self):
        return {
            'video_id': self.video_id,
            'title': self.title,
            'duration': self.duration,
            'uploader': self.uploader,
            'thumbnail': self.thumbnail,
            'format_count': len(self.formats)
        }

def validate_url(url: str) -> bool:
    """Validate if the URL is a supported video URL"""
    supported_domains = [
        'youtube.com', 'youtu.be', 'youtube-nocookie.com',
        'vimeo.com', 'dailymotion.com', 'twitch.tv',
        'instagram.com', 'tiktok.com', 'facebook.com',
        'twitter.com', 'x.com', 'reddit.com',
        'soundcloud.com', 'spotify.com', 'bandcamp.com'
    ]
    
    try:
        parsed = urlparse(url)
        domain = parsed.netloc.lower()
        return any(supported in domain for supported in supported_domains)
    except:
        return False

def get_video_info(url: str) -> Tuple[VideoInfo, List[Dict]]:
    """
    Fetch video information and available formats
    Returns: (VideoInfo object, List of format dictionaries)
    """
    ydl_opts = {
        'quiet': True,
        'no_warnings': True,
        'extract_flat': False,
        'writeinfojson': False,
    }
    
    try:
        with yt_dlp.YoutubeDL(ydl_opts) as ydl:
            info = ydl.extract_info(url, download=False)
            
            # Extract basic video info
            video_id = info.get('id', 'unknown')
            title = info.get('title', 'Unknown Title')
            duration = info.get('duration', 0)
            uploader = info.get('uploader', 'Unknown')
            thumbnail = info.get('thumbnail', '')
            
            # Get formats and categorize them
            formats = []
            raw_formats = info.get('formats', [])
            
            for fmt in raw_formats:
                format_info = {
                    'format_id': fmt.get('format_id', ''),
                    'ext': fmt.get('ext', ''),
                    'quality': fmt.get('height') or fmt.get('audio_bitrate') or 0,
                    'quality_label': '',
                    'vcodec': fmt.get('vcodec', 'none'),
                    'acodec': fmt.get('acodec', 'none'),
                    'filesize': fmt.get('filesize') or fmt.get('filesize_approx', 0),
                    'url': fmt.get('url', ''),
                    'format_note': fmt.get('format_note', ''),
                    'fps': fmt.get('fps', 0)
                }
                
                # Create quality label
                if fmt.get('height'):
                    format_info['quality_label'] = f"{fmt['height']}p"
                    if fmt.get('fps'):
                        format_info['quality_label'] += f"{fmt['fps']}fps"
                elif fmt.get('audio_bitrate'):
                    format_info['quality_label'] = f"{fmt['audio_bitrate']}kbps"
                else:
                    format_info['quality_label'] = format_info['format_note'] or 'unknown'
                
                formats.append(format_info)
            
            video_info = VideoInfo(video_id, title, duration, formats, uploader, thumbnail)
            return video_info, formats
            
    except Exception as e:
        logger.error(f"Error fetching video info: {str(e)}")
        raise Exception(f"Failed to fetch video information: {str(e)}")

def get_available_qualities(formats: List[Dict]) -> Tuple[List[str], List[str]]:
    """Extract available video and audio qualities from formats"""
    video_qualities = set()
    audio_qualities = set()
    
    for fmt in formats:
        if fmt['vcodec'] != 'none':  # Video format
            if fmt['quality_label']:
                video_qualities.add(fmt['quality_label'])
        elif fmt['acodec'] != 'none':  # Audio format
            if fmt['quality_label']:
                audio_qualities.add(fmt['quality_label'])
    
    return sorted(list(video_qualities)), sorted(list(audio_qualities))

def get_output_formats() -> Dict[str, List[str]]:
    """Get available output formats for conversion"""
    return {
        'video_formats': [
            'mp4', 'mkv', 'webm', 'avi', 'mov', 
            'flv', 'wmv', 'm4v', '3gp'
        ],
        'audio_formats': [
            'mp3', 'aac', 'wav', 'flac', 'ogg', 
            'm4a', 'wma', 'opus'
        ]
    }

def download_video(url: str, video_format: str, quality: str, output_dir: str, 
                  convert_format: Optional[str] = None, convert_audio: bool = False,
                  audio_format: Optional[str] = None, progress_callback=None) -> str:
    """
    Download video with specified format and quality
    Returns: Path to downloaded file
    """
    try:
        # Prepare output template
        output_template = os.path.join(output_dir, '%(title)s.%(ext)s')
        
        # Build format selector
        if convert_audio:
            # Audio-only download
            format_selector = 'bestaudio/best'
            ydl_opts = {
                'format': format_selector,
                'outtmpl': output_template,
                'noplaylist': True,
                'extractaudio': True,
                'audioformat': audio_format or 'mp3',
                'audioquality': '192',
                'progress_hooks': [],
            }
        else:
            # Video download with quality selector
            if quality.endswith('p'):
                height = int(quality[:-1])
                format_selector = f'best[height<={height}]/best'
            else:
                format_selector = 'best'
            
            ydl_opts = {
                'format': format_selector,
                'outtmpl': output_template,
                'noplaylist': True,
                'progress_hooks': [],
            }
            
            # Add conversion if requested
            if convert_format and convert_format != 'mp4':
                ydl_opts['postprocessors'] = [{
                    'key': 'FFmpegVideoConvertor',
                    'preferedformat': convert_format,
                }]
        
        # Add progress tracking
        if progress_callback:
            def progress_hook(d):
                if d['status'] == 'downloading':
                    progress = d.get('_percent_str', '0%')
                    speed = d.get('_speed_str', 'N/A')
                    eta = d.get('_eta_str', 'N/A')
                    progress_callback(progress, speed, eta)
            
            ydl_opts['progress_hooks'].append(progress_hook)
        
        with yt_dlp.YoutubeDL(ydl_opts) as ydl:
            info = ydl.extract_info(url, download=True)
            filename = ydl.prepare_filename(info)
            
            # Rename if converted
            if convert_format and not convert_audio:
                base_name = os.path.splitext(filename)[0]
                converted_filename = f"{base_name}.{convert_format}"
                if os.path.exists(converted_filename):
                    filename = converted_filename
            
            return filename
            
    except Exception as e:
        logger.error(f"Download error: {str(e)}")
        raise Exception(f"Download failed: {str(e)}")

def get_file_info(file_path: str) -> Dict[str, Any]:
    """Get information about downloaded file"""
    if not os.path.exists(file_path):
        return {}
    
    stat = os.stat(file_path)
    return {
        'filename': os.path.basename(file_path),
        'size': stat.st_size,
        'size_human': format_file_size(stat.st_size),
        'modified': stat.st_mtime
    }

def format_file_size(size_bytes: int) -> str:
    """Format file size in human readable format"""
    if size_bytes == 0:
        return "0 B"
    
    size_names = ["B", "KB", "MB", "GB", "TB"]
    import math
    i = int(math.floor(math.log(size_bytes, 1024)))
    p = math.pow(1024, i)
    s = round(size_bytes / p, 2)
    return f"{s} {size_names[i]}"

def cleanup_temp_files(directory: str, max_age_hours: int = 24):
    """Clean up temporary files older than specified hours"""
    import time
    
    current_time = time.time()
    max_age_seconds = max_age_hours * 3600
    
    for filename in os.listdir(directory):
        file_path = os.path.join(directory, filename)
        if os.path.isfile(file_path):
            file_age = current_time - os.path.getmtime(file_path)
            if file_age > max_age_seconds:
                try:
                    os.remove(file_path)
                    logger.info(f"Cleaned up old file: {filename}")
                except Exception as e:
                    logger.warning(f"Failed to remove {filename}: {str(e)}")
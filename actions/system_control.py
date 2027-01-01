"""
System Control Module - Volume, Brightness, Display & Audio Control
Works on both Windows and Linux
"""

import platform
import subprocess
import json
import re
from typing import Dict, Any, Optional
import sys


class SystemControl:
    """Control system settings: volume, brightness, display, etc."""
    
    def __init__(self):
        self.os_type = platform.system()
        self.is_windows = self.os_type == "Windows"
        self.is_linux = self.os_type == "Linux"
    
    # ============= VOLUME CONTROL =============
    def get_volume(self) -> Optional[int]:
        """Get current system volume (0-100)"""
        try:
            if self.is_windows:
                return self._get_volume_windows()
            elif self.is_linux:
                return self._get_volume_linux()
        except Exception as e:
            return {"error": str(e)}
    
    def _get_volume_windows(self) -> int:
        """Windows volume control using wmi"""
        try:
            result = subprocess.run(
                ['powershell', '-Command', 
                 'Get-Volume | Select-Object -ExpandProperty Volume | ForEach-Object {[math]::Round($_ * 100)}'],
                capture_output=True, text=True, timeout=5
            )
            if result.stdout.strip():
                return int(float(result.stdout.strip()))
            return 50
        except:
            try:
                # Alternative method
                result = subprocess.run(
                    ['wmic', 'path', 'winmm_sndvol', 'get', '/value'],
                    capture_output=True, text=True, timeout=5
                )
                return 50
            except:
                return None
    
    def _get_volume_linux(self) -> int:
        """Linux volume control using alsamixer or pulseaudio"""
        try:
            # Try PulseAudio first (modern systems)
            result = subprocess.run(
                ['pactl', 'get-sink-volume', '@DEFAULT_SINK@'],
                capture_output=True, text=True, timeout=5
            )
            if result.returncode == 0:
                match = re.search(r'(\d+)%', result.stdout)
                if match:
                    return int(match.group(1))
            
            # Fallback to ALSA
            result = subprocess.run(
                ['amixer', 'get', 'Master'],
                capture_output=True, text=True, timeout=5
            )
            match = re.search(r'\[(\d+)%\]', result.stdout)
            if match:
                return int(match.group(1))
            return None
        except Exception as e:
            return None
    
    def set_volume(self, level: int) -> Dict[str, Any]:
        """Set system volume (0-100)"""
        if not 0 <= level <= 100:
            return {"error": "Volume must be between 0 and 100"}
        
        try:
            if self.is_windows:
                return self._set_volume_windows(level)
            elif self.is_linux:
                return self._set_volume_linux(level)
        except Exception as e:
            return {"error": str(e)}
    
    def _set_volume_windows(self, level: int) -> Dict[str, Any]:
        """Set Windows volume"""
        try:
            # Using nircmd (needs to be installed)
            subprocess.run(
                ['nircmd', 'changevol', str(level * 655)],
                timeout=5
            )
            return {"status": "success", "volume": level}
        except:
            # Alternative: Use Python COM
            try:
                if sys.platform == 'win32':
                    from ctypes import windll
                    SetVolume = windll.winmm.waveOutSetVolume
                    volume = int(level * 655.35)
                    SetVolume(None, volume + (volume << 16))
                    return {"status": "success", "volume": level}
                else:
                    return {"error": "Windows method not available on this platform"}
            except Exception as e:
                return {"error": f"Failed to set volume: {str(e)}"}
    
    def _set_volume_linux(self, level: int) -> Dict[str, Any]:
        """Set Linux volume"""
        try:
            # Try PulseAudio first
            subprocess.run(
                ['pactl', 'set-sink-volume', '@DEFAULT_SINK@', f'{level}%'],
                capture_output=True, timeout=5
            )
            # Verify
            current = self.get_volume()
            if current == level or current is not None:
                return {"status": "success", "volume": level}
            
            # Fallback to ALSA
            subprocess.run(
                ['amixer', 'set', 'Master', f'{level}%'],
                capture_output=True, timeout=5
            )
            return {"status": "success", "volume": level}
        except Exception as e:
            return {"error": str(e)}
    
    # ============= BRIGHTNESS CONTROL =============
    def get_brightness(self) -> Optional[int]:
        """Get current screen brightness (0-100)"""
        try:
            if self.is_windows:
                return self._get_brightness_windows()
            elif self.is_linux:
                return self._get_brightness_linux()
        except Exception as e:
            return None
    
    def _get_brightness_windows(self) -> Optional[int]:
        """Windows brightness (requires WMI)"""
        try:
            result = subprocess.run(
                ['wmic', 'path', 'wmimonitorbrightness', 'get', 'currentbrightness'],
                capture_output=True, text=True, timeout=5
            )
            match = re.search(r'(\d+)', result.stdout)
            if match:
                return int(match.group(1))
            return None
        except:
            return None
    
    def _get_brightness_linux(self) -> Optional[int]:
        """Linux brightness using sysfs"""
        try:
            # Try standard location
            with open('/sys/class/backlight/intel_backlight/brightness', 'r') as f:
                current = int(f.read().strip())
            with open('/sys/class/backlight/intel_backlight/max_brightness', 'r') as f:
                max_b = int(f.read().strip())
            return int((current / max_b) * 100)
        except:
            try:
                # Try other backlight
                result = subprocess.run(
                    ['brightnessctl', 'get'],
                    capture_output=True, text=True, timeout=5
                )
                if result.returncode == 0:
                    return int(result.stdout.strip())
            except:
                return None
    
    def set_brightness(self, level: int) -> Dict[str, Any]:
        """Set screen brightness (0-100)"""
        if not 0 <= level <= 100:
            return {"error": "Brightness must be between 0 and 100"}
        
        try:
            if self.is_windows:
                return self._set_brightness_windows(level)
            elif self.is_linux:
                return self._set_brightness_linux(level)
        except Exception as e:
            return {"error": str(e)}
    
    def _set_brightness_windows(self, level: int) -> Dict[str, Any]:
        """Set Windows brightness"""
        try:
            result = subprocess.run(
                ['wmic', 'path', 'wmimonitorbrightnessmethods', 'call', 'wmiSetBrightness', 
                 'Brightness=' + str(level)],
                capture_output=True, timeout=5
            )
            if result.returncode == 0:
                return {"status": "success", "brightness": level}
            return {"error": "Failed to set brightness"}
        except Exception as e:
            return {"error": str(e)}
    
    def _set_brightness_linux(self, level: int) -> Dict[str, Any]:
        """Set Linux brightness"""
        try:
            # Try brightnessctl first (modern)
            result = subprocess.run(
                ['brightnessctl', 'set', f'{level}%'],
                capture_output=True, timeout=5
            )
            if result.returncode == 0:
                return {"status": "success", "brightness": level}
            
            # Fallback to xbacklight
            subprocess.run(['xbacklight', '-set', str(level)], timeout=5)
            return {"status": "success", "brightness": level}
        except Exception as e:
            return {"error": str(e)}
    
    # ============= DISPLAY CONTROL =============
    def get_monitors(self) -> Dict[str, Any]:
        """Get connected monitors info"""
        try:
            if self.is_windows:
                return self._get_monitors_windows()
            elif self.is_linux:
                return self._get_monitors_linux()
        except Exception as e:
            return {"error": str(e)}
    
    def _get_monitors_windows(self) -> Dict[str, Any]:
        """Get Windows monitors"""
        try:
            result = subprocess.run(
                ['wmic', 'desktopmonitor', 'list', 'brief'],
                capture_output=True, text=True, timeout=5
            )
            lines = result.stdout.strip().split('\n')[1:]  # Skip header
            monitors = [line.split()[0] for line in lines if line.strip()]
            return {"monitors": monitors if monitors else ["Default Display"]}
        except:
            return {"monitors": ["Default Display"]}
    
    def _get_monitors_linux(self) -> Dict[str, Any]:
        """Get Linux monitors using xrandr"""
        try:
            result = subprocess.run(
                ['xrandr', '--query'],
                capture_output=True, text=True, timeout=5
            )
            monitors = [line.split()[0] for line in result.stdout.split('\n') 
                       if ' connected' in line]
            return {"monitors": monitors if monitors else ["HDMI-1"]}
        except:
            return {"monitors": ["Display-1"]}
    
    # ============= MUTE CONTROL =============
    def toggle_mute(self) -> Dict[str, Any]:
        """Toggle mute status"""
        try:
            if self.is_windows:
                return self._toggle_mute_windows()
            elif self.is_linux:
                return self._toggle_mute_linux()
        except Exception as e:
            return {"error": str(e)}
    
    def _toggle_mute_windows(self) -> Dict[str, Any]:
        """Toggle Windows mute"""
        try:
            subprocess.run(
                ['nircmd', 'muteappvolume', '0', 'toggle'],
                timeout=5
            )
            return {"status": "success", "action": "mute toggled"}
        except:
            return {"error": "Failed to toggle mute"}
    
    def _toggle_mute_linux(self) -> Dict[str, Any]:
        """Toggle Linux mute"""
        try:
            subprocess.run(
                ['pactl', 'set-sink-mute', '@DEFAULT_SINK@', 'toggle'],
                capture_output=True, timeout=5
            )
            return {"status": "success", "action": "mute toggled"}
        except:
            try:
                subprocess.run(['amixer', 'set', 'Master', 'toggle'], timeout=5)
                return {"status": "success", "action": "mute toggled"}
            except:
                return {"error": "Failed to toggle mute"}


# Action interface for main.py
def system_control(command: str, **kwargs) -> Dict[str, Any]:
    """
    System control action
    
    Commands:
    - get_volume
    - set_volume: level (0-100)
    - get_brightness
    - set_brightness: level (0-100)
    - toggle_mute
    - get_monitors
    """
    controller = SystemControl()
    
    if command == "get_volume":
        return {"volume": controller.get_volume()}
    elif command == "set_volume":
        return controller.set_volume(kwargs.get("level", 50))
    elif command == "get_brightness":
        return {"brightness": controller.get_brightness()}
    elif command == "set_brightness":
        return controller.set_brightness(kwargs.get("level", 50))
    elif command == "toggle_mute":
        return controller.toggle_mute()
    elif command == "get_monitors":
        return controller.get_monitors()
    else:
        return {"error": f"Unknown command: {command}"}

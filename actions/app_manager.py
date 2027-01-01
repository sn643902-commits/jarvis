"""
Application Manager Module - Launch, manage, and control applications
Works on Windows and Linux
"""

import platform
import subprocess
import json
import os
from typing import Dict, List, Any, Optional
from pathlib import Path


class ApplicationManager:
    """Manage installed applications across platforms"""
    
    def __init__(self):
        self.os_type = platform.system()
        self.is_windows = self.os_type == "Windows"
        self.is_linux = self.os_type == "Linux"
        self.app_cache = {}
    
    # ============= LIST INSTALLED APPS =============
    def list_installed_apps(self, filter_by: Optional[str] = None) -> Dict[str, Any]:
        """List all installed applications"""
        try:
            if self.is_windows:
                apps = self._list_apps_windows()
            else:
                apps = self._list_apps_linux()
            
            if filter_by:
                apps = [app for app in apps if filter_by.lower() in app.lower()]
            
            return {
                "status": "success",
                "count": len(apps),
                "apps": apps
            }
        except Exception as e:
            return {"error": str(e)}
    
    def _list_apps_windows(self) -> List[str]:
        """List Windows installed applications"""
        apps = set()
        
        try:
            # Method 1: Registry
            result = subprocess.run(
                ['powershell', '-Command',
                 'Get-ItemProperty HKCU:\\Software\\Microsoft\\Windows\\CurrentVersion\\Explorer\\FileExts\\* | '
                 'ForEach-Object {$_.DisplayName}; '
                 'Get-ItemProperty HKLM:\\Software\\Microsoft\\Windows\\CurrentVersion\\Uninstall\\* | '
                 'Where-Object {$_.DisplayName -ne $null} | '
                 'Select-Object -ExpandProperty DisplayName'],
                capture_output=True, text=True, timeout=30
            )
            
            for line in result.stdout.split('\n'):
                if line.strip():
                    apps.add(line.strip())
            
            # Method 2: Start Menu shortcuts
            start_menu_paths = [
                Path.home() / 'AppData' / 'Roaming' / 'Microsoft' / 'Windows' / 'Start Menu' / 'Programs',
                Path('C:\\ProgramData\\Microsoft\\Windows\\Start Menu\\Programs')
            ]
            
            for base_path in start_menu_paths:
                if base_path.exists():
                    for shortcut in base_path.rglob('*.lnk'):
                        app_name = shortcut.stem
                        apps.add(app_name)
        
        except Exception as e:
            pass
        
        return sorted(list(apps))
    
    def _list_apps_linux(self) -> List[str]:
        """List Linux installed applications"""
        apps = set()
        
        try:
            # Method 1: Desktop files in .local/share/applications
            desktop_dirs = [
                Path.home() / '.local' / 'share' / 'applications',
                Path('/usr/share/applications'),
                Path('/usr/local/share/applications')
            ]
            
            for dir_path in desktop_dirs:
                if dir_path.exists():
                    for desktop_file in dir_path.glob('*.desktop'):
                        with open(desktop_file, 'r', encoding='utf-8', errors='ignore') as f:
                            content = f.read()
                            # Extract Name field
                            for line in content.split('\n'):
                                if line.startswith('Name=') and '[' not in line:
                                    app_name = line.split('=', 1)[1].strip()
                                    if app_name:
                                        apps.add(app_name)
                                    break
            
            # Method 2: Check installed packages
            try:
                result = subprocess.run(
                    ['dpkg', '-l'],
                    capture_output=True, text=True, timeout=30
                )
                for line in result.stdout.split('\n'):
                    if line.startswith('ii'):
                        parts = line.split()
                        if len(parts) > 1:
                            apps.add(parts[1])
            except:
                pass
        
        except Exception as e:
            pass
        
        return sorted(list(apps))
    
    # ============= LAUNCH APPLICATION =============
    def launch_app(self, app_name: str) -> Dict[str, Any]:
        """Launch an application by name"""
        try:
            if self.is_windows:
                return self._launch_app_windows(app_name)
            else:
                return self._launch_app_linux(app_name)
        except Exception as e:
            return {"error": str(e)}
    
    def _launch_app_windows(self, app_name: str) -> Dict[str, Any]:
        """Launch Windows application"""
        try:
            # Try direct execution first (for .exe files)
            if app_name.lower().endswith('.exe'):
                subprocess.Popen(app_name)
                return {"status": "success", "message": f"Launched {app_name}"}
            
            # Try Start-Process (searches in PATH and registry)
            result = subprocess.run(
                ['powershell', '-Command', f'Start-Process "{app_name}"'],
                capture_output=True, timeout=10
            )
            
            if result.returncode == 0:
                return {"status": "success", "message": f"Launched {app_name}"}
            
            # Try finding shortcut
            start_menu = Path.home() / 'AppData' / 'Roaming' / 'Microsoft' / 'Windows' / 'Start Menu' / 'Programs'
            for shortcut in start_menu.rglob(f'*{app_name}*.lnk'):
                os.startfile(str(shortcut))
                return {"status": "success", "message": f"Launched {app_name}"}
            
            return {"error": f"Application '{app_name}' not found"}
        
        except Exception as e:
            return {"error": str(e)}
    
    def _launch_app_linux(self, app_name: str) -> Dict[str, Any]:
        """Launch Linux application"""
        try:
            # Method 1: Run directly
            result = subprocess.run(
                [app_name],
                capture_output=True, timeout=5, start_new_session=True
            )
            if result.returncode == 0:
                return {"status": "success", "message": f"Launched {app_name}"}
        except (FileNotFoundError, subprocess.TimeoutExpired):
            pass
        
        try:
            # Method 2: Use 'which' to find binary
            result = subprocess.run(
                ['which', app_name],
                capture_output=True, text=True, timeout=5
            )
            if result.returncode == 0:
                binary_path = result.stdout.strip()
                subprocess.Popen([binary_path], start_new_session=True)
                return {"status": "success", "message": f"Launched {app_name}"}
        except Exception:
            pass
        
        try:
            # Method 3: Search desktop files and extract Exec
            desktop_dirs = [
                Path.home() / '.local' / 'share' / 'applications',
                Path('/usr/share/applications')
            ]
            
            for dir_path in desktop_dirs:
                if dir_path.exists():
                    for desktop_file in dir_path.glob('*.desktop'):
                        with open(desktop_file, 'r', encoding='utf-8', errors='ignore') as f:
                            content = f.read()
                            name_match = [l for l in content.split('\n') if l.startswith('Name=')]
                            exec_match = [l for l in content.split('\n') if l.startswith('Exec=')]
                            
                            if name_match and exec_match:
                                name = name_match[0].split('=', 1)[1].strip()
                                if name.lower() == app_name.lower():
                                    exec_cmd = exec_match[0].split('=', 1)[1].strip()
                                    # Clean up Exec field
                                    exec_cmd = exec_cmd.replace('%U', '').replace('%F', '').strip()
                                    subprocess.Popen(exec_cmd, shell=True, start_new_session=True)
                                    return {"status": "success", "message": f"Launched {app_name}"}
        except Exception:
            pass
        
        # Method 4: Fallback - Try launching via terminal with package manager
        try:
            from actions.system_detector import SystemDetector
            detector = SystemDetector()
            
            # Try common package manager commands
            pkg_managers = {
                'debian': f'apt-cache search {app_name}',
                'arch': f'pacman -Ss {app_name}',
                'fedora': f'dnf search {app_name}',
            }
            
            pkg_cmd = pkg_managers.get(detector.distro, f'which {app_name}')
            terminal_cmd = detector.terminal_command(pkg_cmd, hold=True)
            
            if terminal_cmd:
                subprocess.Popen(terminal_cmd, start_new_session=True)
                return {
                    "status": "partial",
                    "message": f"Launching {app_name} via terminal",
                    "note": "Opening terminal to search for and launch application"
                }
        except Exception:
            pass
        
        return {"error": f"Application '{app_name}' not found"}
    
    # ============= CLOSE APPLICATION =============
    def close_app(self, app_name: str) -> Dict[str, Any]:
        """Close a running application"""
        try:
            if self.is_windows:
                return self._close_app_windows(app_name)
            else:
                return self._close_app_linux(app_name)
        except Exception as e:
            return {"error": str(e)}
    
    def _close_app_windows(self, app_name: str) -> Dict[str, Any]:
        """Close Windows application"""
        try:
            # Add .exe if not present
            process_name = app_name if app_name.endswith('.exe') else f"{app_name}.exe"
            
            result = subprocess.run(
                ['taskkill', '/IM', process_name, '/F'],
                capture_output=True, timeout=10
            )
            
            if result.returncode == 0:
                return {"status": "success", "message": f"Closed {app_name}"}
            else:
                return {"error": f"Process '{app_name}' not found"}
        except Exception as e:
            return {"error": str(e)}
    
    def _close_app_linux(self, app_name: str) -> Dict[str, Any]:
        """Close Linux application"""
        try:
            result = subprocess.run(
                ['pkill', '-f', app_name],
                capture_output=True, timeout=5
            )
            
            if result.returncode == 0:
                return {"status": "success", "message": f"Closed {app_name}"}
            else:
                return {"error": f"Process '{app_name}' not found"}
        except Exception as e:
            return {"error": str(e)}
    
    # ============= GET RUNNING PROCESSES =============
    def get_running_processes(self) -> Dict[str, Any]:
        """Get list of running processes"""
        try:
            if self.is_windows:
                return self._get_processes_windows()
            else:
                return self._get_processes_linux()
        except Exception as e:
            return {"error": str(e)}
    
    def _get_processes_windows(self) -> Dict[str, Any]:
        """Get Windows processes"""
        try:
            result = subprocess.run(
                ['tasklist'],
                capture_output=True, text=True, timeout=10
            )
            
            processes = []
            for line in result.stdout.split('\n')[3:]:  # Skip header
                if line.strip():
                    parts = line.split()
                    if parts:
                        processes.append(parts[0])
            
            return {
                "status": "success",
                "count": len(processes),
                "processes": processes
            }
        except Exception as e:
            return {"error": str(e)}
    
    def _get_processes_linux(self) -> Dict[str, Any]:
        """Get Linux processes"""
        try:
            result = subprocess.run(
                ['ps', 'aux'],
                capture_output=True, text=True, timeout=10
            )
            
            processes = []
            for line in result.stdout.split('\n')[1:]:  # Skip header
                if line.strip():
                    parts = line.split()
                    if len(parts) > 10:
                        # Get the command name (usually the last part or first after user info)
                        cmd = ' '.join(parts[10:])
                        processes.append(cmd)
            
            return {
                "status": "success",
                "count": len(processes),
                "processes": processes
            }
        except Exception as e:
            return {"error": str(e)}


# Action interface for main.py
def app_manager(command: str, **kwargs) -> Dict[str, Any]:
    """
    Application manager action
    
    Commands:
    - list: filter_by (optional)
    - launch: app_name
    - close: app_name
    - running: (no arguments)
    """
    manager = ApplicationManager()
    
    if command == "list":
        return manager.list_installed_apps(kwargs.get("filter_by"))
    elif command == "launch":
        return manager.launch_app(kwargs.get("app_name", ""))
    elif command == "close":
        return manager.close_app(kwargs.get("app_name", ""))
    elif command == "running":
        return manager.get_running_processes()
    else:
        return {"error": f"Unknown command: {command}"}

"""
Package Manager Module - Works with different Linux distributions and Windows
Supports: Debian (apt), Arch (pacman), Fedora (dnf/yum), Windows (winget/choco)
"""

import platform
import subprocess
import json
import re
from typing import Dict, List, Any, Optional
from pathlib import Path


class PackageManager:
    """Unified package manager interface for cross-platform support"""
    
    def __init__(self):
        self.os_type = platform.system()
        self.is_windows = self.os_type == "Windows"
        self.is_linux = self.os_type == "Linux"
        self.distro = self._detect_distro()
        self.pkg_manager = self._detect_package_manager()
    
    def _detect_distro(self) -> str:
        """Detect Linux distribution"""
        if self.is_windows:
            return "windows"
        
        try:
            # Check /etc/os-release
            with open('/etc/os-release', 'r') as f:
                content = f.read().lower()
                if 'debian' in content or 'ubuntu' in content:
                    return 'debian'
                elif 'arch' in content or 'manjaro' in content:
                    return 'arch'
                elif 'fedora' in content or 'rhel' in content or 'centos' in content:
                    return 'fedora'
            
            # Fallback: check which package manager is available
            if subprocess.run(['which', 'apt'], capture_output=True).returncode == 0:
                return 'debian'
            elif subprocess.run(['which', 'pacman'], capture_output=True).returncode == 0:
                return 'arch'
            elif subprocess.run(['which', 'dnf'], capture_output=True).returncode == 0:
                return 'fedora'
        except:
            pass
        
        return 'unknown'
    
    def _detect_package_manager(self) -> str:
        """Detect which package manager is available"""
        if self.is_windows:
            # Check for winget or chocolatey
            if subprocess.run(['where', 'winget'], capture_output=True).returncode == 0:
                return 'winget'
            elif subprocess.run(['where', 'choco'], capture_output=True).returncode == 0:
                return 'choco'
            return 'windows'
        
        distro_map = {
            'debian': ['apt', 'apt-get'],
            'arch': ['pacman'],
            'fedora': ['dnf', 'yum']
        }
        
        managers = distro_map.get(self.distro, [])
        for manager in managers:
            if subprocess.run(['which', manager], capture_output=True).returncode == 0:
                return manager
        
        return 'unknown'
    
    # ============= LIST INSTALLED PACKAGES =============
    def list_installed(self, filter_by: Optional[str] = None) -> Dict[str, Any]:
        """List all installed packages"""
        try:
            if self.is_windows:
                packages = self._list_installed_windows()
            else:
                packages = self._list_installed_linux()
            
            if filter_by:
                packages = [p for p in packages if filter_by.lower() in p.lower()]
            
            return {
                "status": "success",
                "distro": self.distro,
                "manager": self.pkg_manager,
                "count": len(packages),
                "packages": packages
            }
        except Exception as e:
            return {"error": str(e)}
    
    def _list_installed_windows(self) -> List[str]:
        """List Windows installed apps"""
        packages = []
        try:
            # Method 1: winget (modern)
            if self.pkg_manager == 'winget':
                result = subprocess.run(
                    ['winget', 'list', '--accept-source-agreements'],
                    capture_output=True, text=True, timeout=30
                )
                if result.returncode == 0:
                    for line in result.stdout.split('\n')[1:]:  # Skip header
                        if line.strip():
                            parts = line.split()
                            if parts:
                                packages.append(parts[0])
            
            # Method 2: Registry (more reliable)
            result = subprocess.run(
                ['powershell', '-Command', 
                 'Get-ItemProperty HKLM:\\Software\\Microsoft\\Windows\\CurrentVersion\\Uninstall\\* | '
                 'Select-Object DisplayName | Where-Object {$_.DisplayName -ne $null} | '
                 'ForEach-Object {$_.DisplayName}'],
                capture_output=True, text=True, timeout=30
            )
            for line in result.stdout.split('\n'):
                if line.strip():
                    packages.append(line.strip())
        except Exception as e:
            pass
        
        return list(set(packages))  # Remove duplicates
    
    def _list_installed_linux(self) -> List[str]:
        """List Linux installed packages"""
        packages = []
        
        try:
            if self.pkg_manager in ['apt', 'apt-get']:
                result = subprocess.run(
                    ['apt', 'list', '--installed'],
                    capture_output=True, text=True, timeout=30
                )
                for line in result.stdout.split('\n'):
                    if '/' in line:
                        pkg = line.split('/')[0].strip()
                        if pkg:
                            packages.append(pkg)
            
            elif self.pkg_manager == 'pacman':
                result = subprocess.run(
                    ['pacman', '-Q'],
                    capture_output=True, text=True, timeout=30
                )
                for line in result.stdout.split('\n'):
                    if line.strip():
                        pkg = line.split()[0]
                        packages.append(pkg)
            
            elif self.pkg_manager in ['dnf', 'yum']:
                result = subprocess.run(
                    [self.pkg_manager, 'list', 'installed'],
                    capture_output=True, text=True, timeout=30
                )
                for line in result.stdout.split('\n'):
                    if line.strip() and '.' in line:
                        pkg = line.split('.')[0].strip()
                        if pkg:
                            packages.append(pkg)
        except Exception as e:
            pass
        
        return list(set(packages))
    
    # ============= INSTALL PACKAGE =============
    def install(self, package_name: str) -> Dict[str, Any]:
        """Install a package"""
        try:
            if self.is_windows:
                return self._install_windows(package_name)
            else:
                return self._install_linux(package_name)
        except Exception as e:
            return {"error": str(e)}
    
    def _install_windows(self, package_name: str) -> Dict[str, Any]:
        """Install package on Windows"""
        try:
            if self.pkg_manager == 'winget':
                result = subprocess.run(
                    ['winget', 'install', package_name, '--accept-package-agreements', 
                     '--accept-source-agreements'],
                    timeout=120
                )
            elif self.pkg_manager == 'choco':
                result = subprocess.run(
                    ['choco', 'install', package_name, '-y'],
                    timeout=120
                )
            else:
                return {"error": "No package manager found"}
            
            if result.returncode == 0:
                return {"status": "success", "message": f"Installed {package_name}"}
            else:
                return {"error": f"Failed to install {package_name}"}
        except subprocess.TimeoutExpired:
            return {"error": "Installation timeout"}
        except Exception as e:
            return {"error": str(e)}
    
    def _install_linux(self, package_name: str) -> Dict[str, Any]:
        """Install package on Linux"""
        try:
            if self.pkg_manager in ['apt', 'apt-get']:
                subprocess.run(['sudo', 'apt', 'update'], timeout=60)
                result = subprocess.run(
                    ['sudo', self.pkg_manager, 'install', '-y', package_name],
                    timeout=120
                )
            elif self.pkg_manager == 'pacman':
                result = subprocess.run(
                    ['sudo', 'pacman', '-S', '--noconfirm', package_name],
                    timeout=120
                )
            elif self.pkg_manager in ['dnf', 'yum']:
                result = subprocess.run(
                    ['sudo', self.pkg_manager, 'install', '-y', package_name],
                    timeout=120
                )
            else:
                return {"error": "Unknown package manager"}
            
            if result.returncode == 0:
                return {"status": "success", "message": f"Installed {package_name}"}
            else:
                return {"error": f"Failed to install {package_name}"}
        except subprocess.TimeoutExpired:
            return {"error": "Installation timeout"}
        except Exception as e:
            return {"error": str(e)}
    
    # ============= REMOVE PACKAGE =============
    def remove(self, package_name: str) -> Dict[str, Any]:
        """Remove a package"""
        try:
            if self.is_windows:
                return self._remove_windows(package_name)
            else:
                return self._remove_linux(package_name)
        except Exception as e:
            return {"error": str(e)}
    
    def _remove_windows(self, package_name: str) -> Dict[str, Any]:
        """Remove package on Windows"""
        try:
            if self.pkg_manager == 'winget':
                result = subprocess.run(
                    ['winget', 'uninstall', package_name],
                    timeout=60
                )
            elif self.pkg_manager == 'choco':
                result = subprocess.run(
                    ['choco', 'uninstall', package_name, '-y'],
                    timeout=60
                )
            else:
                return {"error": "No package manager found"}
            
            if result.returncode == 0:
                return {"status": "success", "message": f"Removed {package_name}"}
            else:
                return {"error": f"Failed to remove {package_name}"}
        except Exception as e:
            return {"error": str(e)}
    
    def _remove_linux(self, package_name: str) -> Dict[str, Any]:
        """Remove package on Linux"""
        try:
            if self.pkg_manager in ['apt', 'apt-get']:
                result = subprocess.run(
                    ['sudo', self.pkg_manager, 'remove', '-y', package_name],
                    timeout=60
                )
            elif self.pkg_manager == 'pacman':
                result = subprocess.run(
                    ['sudo', 'pacman', '-R', '--noconfirm', package_name],
                    timeout=60
                )
            elif self.pkg_manager in ['dnf', 'yum']:
                result = subprocess.run(
                    ['sudo', self.pkg_manager, 'remove', '-y', package_name],
                    timeout=60
                )
            else:
                return {"error": "Unknown package manager"}
            
            if result.returncode == 0:
                return {"status": "success", "message": f"Removed {package_name}"}
            else:
                return {"error": f"Failed to remove {package_name}"}
        except Exception as e:
            return {"error": str(e)}
    
    # ============= UPDATE PACKAGES =============
    def update_system(self) -> Dict[str, Any]:
        """Update all packages"""
        try:
            if self.is_windows:
                return self._update_windows()
            else:
                return self._update_linux()
        except Exception as e:
            return {"error": str(e)}
    
    def _update_windows(self) -> Dict[str, Any]:
        """Update Windows packages"""
        try:
            if self.pkg_manager == 'winget':
                result = subprocess.run(
                    ['winget', 'upgrade', '--all', '--accept-source-agreements'],
                    timeout=300
                )
            elif self.pkg_manager == 'choco':
                result = subprocess.run(
                    ['choco', 'upgrade', 'all', '-y'],
                    timeout=300
                )
            else:
                return {"error": "No package manager found"}
            
            if result.returncode == 0:
                return {"status": "success", "message": "System updated"}
            else:
                return {"error": "Update failed"}
        except subprocess.TimeoutExpired:
            return {"error": "Update timeout"}
        except Exception as e:
            return {"error": str(e)}
    
    def _update_linux(self) -> Dict[str, Any]:
        """Update Linux packages"""
        try:
            if self.pkg_manager in ['apt', 'apt-get']:
                subprocess.run(['sudo', 'apt', 'update'], timeout=120)
                result = subprocess.run(
                    ['sudo', self.pkg_manager, 'upgrade', '-y'],
                    timeout=300
                )
            elif self.pkg_manager == 'pacman':
                result = subprocess.run(
                    ['sudo', 'pacman', '-Syu', '--noconfirm'],
                    timeout=300
                )
            elif self.pkg_manager in ['dnf', 'yum']:
                result = subprocess.run(
                    ['sudo', self.pkg_manager, 'upgrade', '-y'],
                    timeout=300
                )
            else:
                return {"error": "Unknown package manager"}
            
            if result.returncode == 0:
                return {"status": "success", "message": "System updated"}
            else:
                return {"error": "Update failed"}
        except subprocess.TimeoutExpired:
            return {"error": "Update timeout"}
        except Exception as e:
            return {"error": str(e)}


# Action interface for main.py
def package_manager(command: str, **kwargs) -> Dict[str, Any]:
    """
    Package manager action
    
    Commands:
    - list: filter_by (optional)
    - install: package_name
    - remove: package_name
    - update: (no arguments)
    - info: (returns system info)
    """
    pm = PackageManager()
    
    if command == "list":
        return pm.list_installed(kwargs.get("filter_by"))
    elif command == "install":
        return pm.install(kwargs.get("package_name", ""))
    elif command == "remove":
        return pm.remove(kwargs.get("package_name", ""))
    elif command == "update":
        return pm.update_system()
    elif command == "info":
        return {
            "os": pm.os_type,
            "distro": pm.distro,
            "manager": pm.pkg_manager
        }
    else:
        return {"error": f"Unknown command: {command}"}

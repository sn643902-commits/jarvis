"""
System Detection Module - Detect Linux distro, desktop environment, available terminals
"""

import platform
import subprocess
import os
from typing import Dict, Any, Optional, List
from pathlib import Path


class SystemDetector:
    """Detect system information: distro, DE, terminals, package manager"""
    
    def __init__(self):
        self.os_type = platform.system()
        self.is_linux = self.os_type == "Linux"
        self._distro = None
        self._desktop_env = None
        self._terminals = None
        self._shell = None
    
    # ============= DISTRO DETECTION =============
    @property
    def distro(self) -> str:
        """Get Linux distribution"""
        if self._distro:
            return self._distro
        
        if not self.is_linux:
            return "windows"
        
        try:
            with open('/etc/os-release', 'r') as f:
                content = f.read().lower()
                
                if 'ubuntu' in content or 'debian' in content:
                    self._distro = 'debian'
                elif 'arch' in content or 'manjaro' in content:
                    self._distro = 'arch'
                elif 'fedora' in content:
                    self._distro = 'fedora'
                elif 'rhel' in content or 'centos' in content:
                    self._distro = 'rhel'
                elif 'opensuse' in content:
                    self._distro = 'opensuse'
                else:
                    self._distro = 'unknown'
        except:
            self._distro = 'unknown'
        
        return self._distro
    
    # ============= DESKTOP ENVIRONMENT DETECTION =============
    @property
    def desktop_environment(self) -> str:
        """Detect desktop environment (KDE, GNOME, XFCE, i3, etc.)"""
        if self._desktop_env:
            return self._desktop_env
        
        if not self.is_linux:
            return "windows"
        
        # Check XDG_CURRENT_DESKTOP
        xdg_de = os.environ.get('XDG_CURRENT_DESKTOP', '').lower()
        if xdg_de:
            if 'kde' in xdg_de or 'plasmadesktop' in xdg_de:
                self._desktop_env = 'kde'
            elif 'gnome' in xdg_de:
                self._desktop_env = 'gnome'
            elif 'xfce' in xdg_de:
                self._desktop_env = 'xfce'
            elif 'lxde' in xdg_de:
                self._desktop_env = 'lxde'
            elif 'mate' in xdg_de:
                self._desktop_env = 'mate'
            elif 'unity' in xdg_de:
                self._desktop_env = 'unity'
            elif 'cinnamon' in xdg_de:
                self._desktop_env = 'cinnamon'
            else:
                self._desktop_env = xdg_de.split(':')[0]
            
            if self._desktop_env:
                return self._desktop_env
        
        # Check DESKTOP_SESSION
        desktop_session = os.environ.get('DESKTOP_SESSION', '').lower()
        if desktop_session:
            self._desktop_env = desktop_session
            return self._desktop_env
        
        # Check for i3, bspwm, etc (window managers without DE)
        wm_check = {
            'i3': 'i3',
            'bspwm': 'bspwm',
            'openbox': 'openbox',
            'awesome': 'awesome',
            'dwm': 'dwm'
        }
        
        for wm, name in wm_check.items():
            if subprocess.run(['pgrep', '-x', wm], capture_output=True).returncode == 0:
                self._desktop_env = name
                return self._desktop_env
        
        # Default
        self._desktop_env = 'unknown'
        return self._desktop_env
    
    # ============= TERMINAL DETECTION =============
    @property
    def available_terminals(self) -> List[str]:
        """Get list of available terminals"""
        if self._terminals is not None:
            return self._terminals
        
        self._terminals = []
        
        if not self.is_linux:
            return self._terminals
        
        terminals = {
            'konsole': 'KDE Konsole',
            'gnome-terminal': 'GNOME Terminal',
            'xfce4-terminal': 'XFCE Terminal',
            'xterm': 'XTerm',
            'urxvt': 'URxvt',
            'alacritty': 'Alacritty',
            'kitty': 'Kitty',
            'tilix': 'Tilix',
            'terminator': 'Terminator',
            'guake': 'Guake',
            'yakuake': 'Yakuake',
            'lilyterm': 'LilyTerm',
            'rxvt-unicode': 'URxvt',
            'st': 'Simple Terminal'
        }
        
        for terminal, display_name in terminals.items():
            if subprocess.run(['which', terminal], capture_output=True).returncode == 0:
                self._terminals.append(terminal)
        
        return self._terminals
    
    @property
    def preferred_terminal(self) -> Optional[str]:
        """Get preferred terminal based on DE"""
        de = self.desktop_environment.lower()
        
        # Preference by DE
        de_terminals = {
            'kde': ['konsole', 'yakuake'],
            'gnome': ['gnome-terminal'],
            'xfce': ['xfce4-terminal'],
            'mate': ['mate-terminal'],
            'cinnamon': ['gnome-terminal'],
            'lxde': ['lxterminal'],
            'unity': ['gnome-terminal'],
        }
        
        preferred = de_terminals.get(de, [])
        
        # Check which one is available
        for term in preferred + self.available_terminals:
            if term in self.available_terminals:
                return term
        
        return self.available_terminals[0] if self.available_terminals else None
    
    # ============= SHELL DETECTION =============
    @property
    def shell(self) -> str:
        """Get current shell"""
        if self._shell:
            return self._shell
        
        shell = os.environ.get('SHELL', '/bin/bash')
        self._shell = Path(shell).name
        return self._shell
    
    # ============= FULL SYSTEM INFO =============
    def get_system_info(self) -> Dict[str, Any]:
        """Get complete system information"""
        return {
            "os": self.os_type,
            "distro": self.distro,
            "desktop_environment": self.desktop_environment,
            "available_terminals": self.available_terminals,
            "preferred_terminal": self.preferred_terminal,
            "shell": self.shell,
            "system_info": {
                "distro_name": self._get_distro_name(),
                "de_name": self._get_de_name(self.desktop_environment)
            }
        }
    
    def _get_distro_name(self) -> str:
        """Get human-readable distro name"""
        names = {
            'debian': 'Debian / Ubuntu',
            'arch': 'Arch Linux / Manjaro',
            'fedora': 'Fedora',
            'rhel': 'Red Hat / CentOS',
            'opensuse': 'openSUSE',
            'unknown': 'Unknown Linux'
        }
        return names.get(self.distro, 'Unknown')
    
    def _get_de_name(self, de: str) -> str:
        """Get human-readable DE name"""
        names = {
            'kde': 'KDE Plasma',
            'gnome': 'GNOME',
            'xfce': 'XFCE',
            'lxde': 'LXDE',
            'mate': 'MATE',
            'unity': 'Unity',
            'cinnamon': 'Cinnamon',
            'i3': 'i3 Window Manager',
            'bspwm': 'BSPWM Window Manager',
            'openbox': 'Openbox',
            'windows': 'Windows',
        }
        return names.get(de, de.upper() if de else 'Unknown')
    
    # ============= UTILITY METHODS =============
    def terminal_command(self, cmd: str, hold: bool = True) -> List[str]:
        """Get command to execute something in terminal
        
        Args:
            cmd: Command to execute
            hold: Keep terminal open after execution
        """
        terminal = self.preferred_terminal
        
        if not terminal:
            return None
        
        hold_arg = '--nofork' if hold else ''
        
        # Different terminal launch commands
        if terminal == 'konsole':
            return ['konsole', '-e', cmd] if not hold else ['konsole', '-e', f'{cmd}; read -p "Press enter..."']
        
        elif terminal == 'gnome-terminal':
            return ['gnome-terminal', '--', 'bash', '-c', f'{cmd}; read -p "Press enter..."']
        
        elif terminal == 'xfce4-terminal':
            return ['xfce4-terminal', '-x', cmd] if not hold else ['xfce4-terminal', '-x', 'bash', '-c', f'{cmd}; read -p "Press enter..."']
        
        elif terminal == 'xterm':
            return ['xterm', '-e', cmd] if not hold else ['xterm', '-e', 'bash', '-c', f'{cmd}; read -p "Press enter..."']
        
        elif terminal == 'urxvt':
            return ['urxvt', '-e', cmd] if not hold else ['urxvt', '-e', 'bash', '-c', f'{cmd}; read -p "Press enter..."']
        
        elif terminal == 'alacritty':
            return ['alacritty', '-e', 'bash', '-c', f'{cmd}; read -p "Press enter..."']
        
        elif terminal == 'kitty':
            return ['kitty', 'bash', '-c', f'{cmd}; read -p "Press enter..."']
        
        else:
            # Generic fallback
            return [terminal, '-e', cmd]


def get_system_detection() -> Dict[str, Any]:
    """Quick system detection function"""
    detector = SystemDetector()
    return detector.get_system_info()

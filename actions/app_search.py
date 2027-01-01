"""
Application Search Module - Fuzzy search for applications
Find apps even if user doesn't remember exact name
"""

import difflib
from typing import Dict, List, Any, Optional
from actions.app_manager import ApplicationManager


class ApplicationSearch:
    """Fuzzy search for installed applications"""
    
    def __init__(self):
        self.app_manager = ApplicationManager()
        self.installed_apps = None
        self.load_apps()
    
    def load_apps(self):
        """Load list of installed applications"""
        try:
            result = self.app_manager.list_installed_apps()
            if result.get("status") == "success":
                self.installed_apps = result.get("apps", [])
            else:
                self.installed_apps = []
        except:
            self.installed_apps = []
    
    def search(self, query: str, max_results: int = 10) -> Dict[str, Any]:
        """
        Search for applications using fuzzy matching
        
        Args:
            query: Partial or full application name
            max_results: Maximum number of results to return
        
        Returns:
            Dictionary with matching applications and similarity scores
        """
        if not self.installed_apps:
            return {"error": "No applications loaded"}
        
        query = query.lower().strip()
        
        if not query:
            return {
                "status": "success",
                "query": query,
                "results": [],
                "message": "Empty search query"
            }
        
        # Calculate similarity scores
        matches = []
        for app in self.installed_apps:
            app_lower = app.lower()
            
            # Method 1: Exact substring match (highest priority)
            if query in app_lower:
                score = 1.0
                position = app_lower.index(query)
                score -= (position / len(app_lower)) * 0.1  # Slightly lower if not at start
                matches.append((app, score, "exact_substring"))
            
            # Method 2: Fuzzy matching with difflib
            else:
                ratio = difflib.SequenceMatcher(None, query, app_lower).ratio()
                if ratio > 0.5:  # Only include if >50% similar
                    matches.append((app, ratio, "fuzzy"))
        
        # Sort by score (descending)
        matches.sort(key=lambda x: x[1], reverse=True)
        
        # Format results
        results = []
        for app, score, match_type in matches[:max_results]:
            results.append({
                "name": app,
                "score": round(score, 2),
                "match_type": match_type
            })
        
        return {
            "status": "success",
            "query": query,
            "results_count": len(results),
            "total_matches": len(matches),
            "results": results
        }
    
    def find_best_match(self, query: str) -> Optional[str]:
        """
        Find the single best matching application
        
        Args:
            query: Application name (partial or full)
        
        Returns:
            Best matching application name or None
        """
        search_result = self.search(query, max_results=1)
        
        if search_result.get("status") == "success" and search_result.get("results"):
            return search_result["results"][0]["name"]
        
        return None
    
    def smart_launch(self, query: str) -> Dict[str, Any]:
        """
        Smart launch: search for app and launch it
        
        Args:
            query: Application name (partial or full)
        
        Returns:
            Launch result
        """
        best_match = self.find_best_match(query)
        
        if best_match:
            return self.app_manager.launch_app(best_match)
        else:
            return {
                "error": f"Application matching '{query}' not found",
                "suggestion": "Try searching with more specific keywords"
            }
    
    def smart_close(self, query: str) -> Dict[str, Any]:
        """
        Smart close: search for app and close it
        
        Args:
            query: Application name (partial or full)
        
        Returns:
            Close result
        """
        best_match = self.find_best_match(query)
        
        if best_match:
            return self.app_manager.close_app(best_match)
        else:
            return {
                "error": f"Application matching '{query}' not found"
            }
    
    def search_category(self, category: str) -> Dict[str, Any]:
        """
        Search for applications in a category
        
        Categories: browser, editor, media, development, office, etc.
        """
        category_keywords = {
            "browser": ["chrome", "firefox", "safari", "edge", "opera", "vivaldi"],
            "editor": ["code", "vscode", "sublime", "atom", "gedit", "vim", "nano"],
            "media": ["vlc", "ffmpeg", "audacity", "blender", "gimp", "inkscape"],
            "development": ["python", "nodejs", "java", "git", "docker", "vscode"],
            "office": ["word", "excel", "powerpoint", "libreoffice", "writer", "calc"],
            "messaging": ["telegram", "discord", "slack", "whatsapp", "signal"],
            "gaming": ["steam", "epic", "launcher", "battle.net", "game"]
        }
        
        keywords = category_keywords.get(category.lower(), [])
        
        if not keywords:
            return {
                "error": f"Unknown category: {category}",
                "available_categories": list(category_keywords.keys())
            }
        
        # Find apps matching any keyword in category
        results = []
        for app in self.installed_apps:
            app_lower = app.lower()
            for keyword in keywords:
                if keyword in app_lower:
                    results.append(app)
                    break
        
        return {
            "status": "success",
            "category": category,
            "count": len(results),
            "apps": results
        }


# Action interface for main.py
def app_search(command: str, **kwargs) -> Dict[str, Any]:
    """
    Application search action
    
    Commands:
    - search: query, max_results (optional, default 10)
    - find_best: query
    - smart_launch: app_name
    - smart_close: app_name
    - category: category_name
    """
    searcher = ApplicationSearch()
    
    if command == "search":
        return searcher.search(
            kwargs.get("query", ""),
            kwargs.get("max_results", 10)
        )
    elif command == "find_best":
        best = searcher.find_best_match(kwargs.get("query", ""))
        return {"best_match": best} if best else {"error": "Not found"}
    elif command == "smart_launch":
        return searcher.smart_launch(kwargs.get("app_name", ""))
    elif command == "smart_close":
        return searcher.smart_close(kwargs.get("app_name", ""))
    elif command == "category":
        return searcher.search_category(kwargs.get("category", ""))
    else:
        return {"error": f"Unknown command: {command}"}

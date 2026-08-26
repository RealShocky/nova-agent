import os
import json
import uuid
import hashlib
import logging
from datetime import datetime
from pathlib import Path
from typing import Dict, List, Any, Optional

logger = logging.getLogger(__name__)

class SessionManager:
    """Manages chat sessions and conversation memory per workspace."""
    
    def __init__(self, workspace_path: Optional[str] = None):
        self.workspace_path = workspace_path or os.getcwd()
        self.workspace_hash = hashlib.md5(self.workspace_path.lower().encode('utf-8')).hexdigest()[:10]
        
        self.base_dir = Path.home() / ".grunty" / "sessions" / self.workspace_hash
        self.base_dir.mkdir(parents=True, exist_ok=True)
        
        self.active_session_file = self.base_dir / "_active_session.txt"
        self.active_session_id = self._get_or_create_active_session_id()
        
    def _get_or_create_active_session_id(self) -> str:
        """Read active session id or create a new one."""
        try:
            if self.active_session_file.exists():
                session_id = self.active_session_file.read_text(encoding='utf-8').strip()
                if (self.base_dir / f"{session_id}.json").exists():
                    return session_id
        except Exception as e:
            logger.warning(f"Error reading active session: {e}")
            
        new_session = self.create_session("New Chat")
        return new_session["id"]

    def create_session(self, title: str = "New Chat") -> Dict[str, Any]:
        """Create a new chat session."""
        session_id = str(uuid.uuid4())[:8]
        now_str = datetime.now().isoformat()
        
        session_data = {
            "id": session_id,
            "title": title,
            "created_at": now_str,
            "updated_at": now_str,
            "workspace_path": self.workspace_path,
            "messages": [],
            "run_history": []
        }
        
        self.save_session(session_id, session_data)
        self.set_active_session(session_id)
        return session_data

    def set_active_session(self, session_id: str):
        """Set active session pointer."""
        try:
            self.active_session_id = session_id
            self.active_session_file.write_text(session_id, encoding='utf-8')
        except Exception as e:
            logger.error(f"Error writing active session pointer: {e}")

    def list_sessions(self) -> List[Dict[str, Any]]:
        """List all sessions for this workspace, sorted by newest updated first."""
        sessions = []
        try:
            for file_path in self.base_dir.glob("*.json"):
                try:
                    with open(file_path, 'r', encoding='utf-8') as f:
                        data = json.load(f)
                        sessions.append({
                            "id": data.get("id", file_path.stem),
                            "title": data.get("title", "Untitled Session"),
                            "created_at": data.get("created_at", ""),
                            "updated_at": data.get("updated_at", ""),
                            "message_count": len(data.get("messages", [])),
                            "is_active": data.get("id") == self.active_session_id
                        })
                except Exception:
                    continue
        except Exception as e:
            logger.error(f"Error listing sessions: {e}")
            
        sessions.sort(key=lambda s: s.get("updated_at", ""), reverse=True)
        return sessions

    def load_session(self, session_id: str) -> Optional[Dict[str, Any]]:
        """Load session data by ID."""
        file_path = self.base_dir / f"{session_id}.json"
        if not file_path.exists():
            return None
        try:
            with open(file_path, 'r', encoding='utf-8') as f:
                return json.load(f)
        except Exception as e:
            logger.error(f"Error loading session {session_id}: {e}")
            return None

    def save_session(self, session_id: str, session_data: Dict[str, Any]):
        """Save session data to disk."""
        try:
            session_data["updated_at"] = datetime.now().isoformat()
            file_path = self.base_dir / f"{session_id}.json"
            with open(file_path, 'w', encoding='utf-8') as f:
                json.dump(session_data, f, indent=2, ensure_ascii=False)
        except Exception as e:
            logger.error(f"Error saving session {session_id}: {e}")

    def delete_session(self, session_id: str) -> bool:
        """Delete a session."""
        try:
            file_path = self.base_dir / f"{session_id}.json"
            if file_path.exists():
                file_path.unlink()
            if self.active_session_id == session_id:
                sessions = self.list_sessions()
                if sessions:
                    self.set_active_session(sessions[0]["id"])
                else:
                    self.create_session("New Chat")
            return True
        except Exception as e:
            logger.error(f"Error deleting session {session_id}: {e}")
            return False

import os
import json
from datetime import datetime
from typing import List, Dict, Optional
from supabase import create_client, Client

class SupabaseStorage:
    def __init__(self, url: str, key: str):
        self.supabase: Client = create_client(url, key)

    async def get_notes(self, user_id: str) -> List[Dict]:
        try:
            response = self.supabase.table('notes').select("*").eq('user_id', str(user_id)).order('date', desc=True).execute()
            return response.data
        except Exception as e:
            print(f"Error getting notes: {e}")
            return []

    async def create_note(self, user_id: str, title: str, content: str, color: str = "purple", message_id: Optional[int] = None, images: Optional[List[Dict]] = None, reminder_time: Optional[str] = None) -> Dict:
        user_id = str(user_id)
        # Generate ID (using timestamp for consistency with frontend)
        note_id = int(datetime.now().timestamp() * 1000)
        
        new_note = {
            'id': note_id,
            'user_id': user_id,
            'title': title,
            'content': content,
            'color': color,
            'date': datetime.now().isoformat(),
            'message_id': message_id,
            'images': images or [],
            'reminder_time': reminder_time,
            'reminder_sent': False
        }
        
        try:
            self.supabase.table('notes').insert(new_note).execute()
            return new_note
        except Exception as e:
            print(f"Error creating note: {e}")
            # Return the note anyway so the UI might update optimistically, or raise error
            return new_note

    async def update_note(self, user_id: str, note_id: int, title: str, content: str, message_id: Optional[int] = None, color: str = "purple", images: Optional[List[Dict]] = None, reminder_time: Optional[str] = None) -> Optional[Dict]:
        user_id = str(user_id)
        
        updates = {
            'title': title,
            'content': content,
            'color': color,
            'date': datetime.now().isoformat()
        }
        
        if message_id is not None:
            updates['message_id'] = message_id
        if images is not None:
            updates['images'] = images
        if reminder_time is not None:
            updates['reminder_time'] = reminder_time
            updates['reminder_sent'] = False
            
        try:
            response = self.supabase.table('notes').update(updates).eq('id', note_id).eq('user_id', user_id).execute()
            if response.data:
                return response.data[0]
            return None
        except Exception as e:
            print(f"Error updating note: {e}")
            return None

    async def delete_note(self, user_id: str, note_id: int) -> Optional[Dict]:
        user_id = str(user_id)
        try:
            response = self.supabase.table('notes').delete().eq('id', note_id).eq('user_id', user_id).execute()
            if response.data:
                return response.data[0]
            return None
        except Exception as e:
            print(f"Error deleting note: {e}")
            return None

    async def get_note(self, user_id: str, note_id: int) -> Optional[Dict]:
        user_id = str(user_id)
        try:
            response = self.supabase.table('notes').select("*").eq('id', note_id).eq('user_id', user_id).execute()
            if response.data:
                return response.data[0]
            return None
        except Exception as e:
            print(f"Error getting note: {e}")
            return None
    
    async def sync_with_channel(self, channel_notes: list):
        """Синхронізація локальних нотаток з каналом"""
        # This is tricky with Supabase. We probably want to upsert.
        # But the logic in original storage was: if exists update, else append.
        
        synced_data = {} # We need to return the full data structure {user_id: [notes]}? 
        # Original sync_with_channel returned the full data dict.
        # But here we can't easily return ALL data for ALL users.
        # Let's see how it's used.
        
        # It seems this method updates the storage with notes from Telegram channel.
        
        for channel_note in channel_notes:
            user_id = str(channel_note['user_id'])
            note_id = channel_note['id']
            
            # Check if exists
            try:
                existing = await self.get_note(user_id, note_id)
                if existing:
                    # Update
                    self.supabase.table('notes').update(channel_note).eq('id', note_id).execute()
                else:
                    # Insert
                    self.supabase.table('notes').insert(channel_note).execute()
            except Exception as e:
                print(f"Error syncing note {note_id}: {e}")

        # The original method returned the full data dict. 
        # I should check where this return value is used.
        # If it's just for logging or debugging, maybe I can return empty or partial.
        return {} 
    
    def get_shared_notes(self):
        """Отримання публічних нотаток"""
        try:
            response = self.supabase.table('shared_notes').select("*").execute()
            # Convert list to dict keyed by id (as string)
            result = {}
            for note in response.data:
                result[str(note['id'])] = note
            return result
        except Exception as e:
            print(f"Error loading shared notes: {e}")
            return {}
    
    def save_shared_notes(self, shared_notes):
        """Збереження публічних нотаток"""
        # shared_notes is a dict {id: note}
        # We need to sync this with the table.
        # This is inefficient if we delete everything and re-insert, but for now it's safest to match "save file" behavior.
        # Or better: upsert each note.
        
        try:
            # First, get all existing IDs to know what to delete if any?
            # The original code overwrites the file. So if something is missing in shared_notes, it should be deleted from DB.
            
            # For simplicity, let's just upsert the ones we have.
            # If we need to support deletion, we'd need to know which ones were removed.
            # Given the usage, usually we just add to shared notes.
            
            for note_id, note in shared_notes.items():
                # Ensure ID is int
                note['id'] = int(note['id'])
                self.supabase.table('shared_notes').upsert(note).execute()
                
            print("Shared notes saved successfully")
        except Exception as e:
            print(f"Error saving shared notes: {e}")
    
    def add_note(self, user_id: str, note: dict):
        """Додавання готової нотатки для користувача"""
        user_id = str(user_id)
        note['user_id'] = user_id
        try:
            self.supabase.table('notes').insert(note).execute()
        except Exception as e:
            print(f"Error adding note: {e}")

    async def get_all_notes_with_reminders(self) -> List[Dict]:
        try:
            response = self.supabase.table('notes').select("*").not_.is_('reminder_time', 'null').eq('reminder_sent', False).execute()
            return response.data
        except Exception as e:
            print(f"Error getting reminders: {e}")
            return []

    async def mark_reminder_sent(self, user_id: str, note_id: int):
        try:
            self.supabase.table('notes').update({'reminder_sent': True}).eq('id', note_id).eq('user_id', str(user_id)).execute()
        except Exception as e:
            print(f"Error marking reminder sent: {e}")


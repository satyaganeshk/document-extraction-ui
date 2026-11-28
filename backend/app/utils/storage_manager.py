"""
Storage Manager for PDF Comparison
Handles temporary file storage and cleanup
"""
import os
import shutil
import time
from datetime import datetime
from typing import Dict, Tuple


class StorageManager:
    def __init__(self, base_upload_dir: str = "uploads"):
        """
        Initialize storage manager
        
        Args:
            base_upload_dir: Base directory for uploads
        """
        self.base_upload_dir = base_upload_dir
        os.makedirs(base_upload_dir, exist_ok=True)
    
    def create_comparison_workspace(self) -> Tuple[str, Dict[str, str]]:
        """
        Create a new workspace for PDF comparison
        
        Returns:
            Tuple of (workspace_id, directory_paths)
        """
        # Generate unique workspace ID
        timestamp = datetime.now().strftime("%Y%m%d_%H%M%S")
        workspace_id = f"comparison_{timestamp}_{int(time.time() * 1000)}"
        
        # Create directory structure
        workspace_root = os.path.join(self.base_upload_dir, workspace_id)
        
        directories = {
            "root": workspace_root,
            "main_pdf": os.path.join(workspace_root, "main_pdf"),
            "reference_pdf": os.path.join(workspace_root, "reference_pdf"),
            "mappings": os.path.join(workspace_root, "mappings"),
            "temp": os.path.join(workspace_root, "temp")
        }
        
        # Create all directories
        for dir_path in directories.values():
            os.makedirs(dir_path, exist_ok=True)
        
        print(f"📁 Created workspace: {workspace_id}")
        
        return workspace_id, directories
    
    def save_uploaded_pdf(self, file_data, target_path: str) -> str:
        """
        Save uploaded PDF file
        
        Args:
            file_data: File data from upload
            target_path: Target file path
            
        Returns:
            Saved file path
        """
        try:
            # Ensure directory exists
            os.makedirs(os.path.dirname(target_path), exist_ok=True)
            
            # Save file
            with open(target_path, 'wb') as f:
                f.write(file_data)
            
            return target_path
            
        except Exception as e:
            raise Exception(f"Error saving PDF: {str(e)}")
    
    def cleanup_workspace(self, workspace_root: str):
        """
        Clean up workspace directory
        
        Args:
            workspace_root: Root directory of workspace
        """
        try:
            if os.path.exists(workspace_root):
                shutil.rmtree(workspace_root)
                print(f"🧹 Cleaned up workspace: {workspace_root}")
        except Exception as e:
            print(f"⚠️ Warning: Could not clean up workspace: {str(e)}")
    
    def cleanup_old_workspaces(self, max_age_hours: int = 24):
        """
        Clean up old comparison workspaces
        
        Args:
            max_age_hours: Maximum age in hours before cleanup
        """
        try:
            current_time = time.time()
            max_age_seconds = max_age_hours * 3600
            
            if not os.path.exists(self.base_upload_dir):
                return
            
            # Iterate through workspace directories
            for item in os.listdir(self.base_upload_dir):
                item_path = os.path.join(self.base_upload_dir, item)
                
                # Check if it's a comparison workspace directory
                if os.path.isdir(item_path) and item.startswith("comparison_"):
                    # Get directory creation time
                    dir_age = current_time - os.path.getctime(item_path)
                    
                    if dir_age > max_age_seconds:
                        shutil.rmtree(item_path)
                        print(f"🧹 Cleaned up old workspace: {item}")
                        
        except Exception as e:
            print(f"⚠️ Warning: Error during cleanup: {str(e)}")
    
    def save_metadata(self, workspace_root: str, metadata: Dict, filename: str = "metadata.json"):
        """
        Save metadata to workspace
        
        Args:
            workspace_root: Root directory of workspace
            metadata: Metadata dictionary
            filename: Filename for metadata
        """
        import json
        
        try:
            metadata_path = os.path.join(workspace_root, filename)
            with open(metadata_path, 'w') as f:
                json.dump(metadata, f, indent=2)
        except Exception as e:
            print(f"⚠️ Warning: Could not save metadata: {str(e)}")
    
    def get_workspace_size(self, workspace_root: str) -> int:
        """
        Calculate total size of workspace in bytes
        
        Args:
            workspace_root: Root directory of workspace
            
        Returns:
            Total size in bytes
        """
        total_size = 0
        
        try:
            for dirpath, dirnames, filenames in os.walk(workspace_root):
                for filename in filenames:
                    file_path = os.path.join(dirpath, filename)
                    if os.path.exists(file_path):
                        total_size += os.path.getsize(file_path)
        except Exception as e:
            print(f"⚠️ Warning: Error calculating workspace size: {str(e)}")
        
        return total_size


# Singleton instance
storage_manager = StorageManager()


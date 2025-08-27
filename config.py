import json
import os

class Config:
    def __init__(self, config_file='config.json'):
        self.config_file = config_file
        self.default_config = {
            "cameras": [
                {
                    "name": "Camera1",
                    "source": "0",
                    "type": "usb"
                }
            ],
            "motion_detection": {
                "threshold": 25,
                "min_area": 500,
                "sensitivity": "medium"
            },
            "recording": {
                "fps": 20,
                "codec": "mp4v",
                "quality": "medium"
            },
            "storage": {
                "max_days": 30,
                "auto_cleanup": True
            }
        }
        self.ensure_config_exists()
    
    def ensure_config_exists(self):
        """Create default config file if it doesn't exist"""
        if not os.path.exists(self.config_file):
            self.save_config(self.default_config)
    
    def load_config(self):
        """Load configuration from file"""
        try:
            with open(self.config_file, 'r') as f:
                return json.load(f)
        except (FileNotFoundError, json.JSONDecodeError) as e:
            print(f"Error loading config: {e}, using defaults")
            return self.default_config
    
    def save_config(self, config):
        """Save configuration to file"""
        try:
            with open(self.config_file, 'w') as f:
                json.dump(config, f, indent=4)
        except Exception as e:
            print(f"Error saving config: {e}")
    
    def get_cameras(self):
        """Get camera configurations (legacy method)"""
        config = self.load_config()
        return config.get('cameras', [])
    
    def save_cameras(self, cameras):
        """Save camera configurations (legacy method)"""
        config = self.load_config()
        config['cameras'] = cameras
        self.save_config(config)
    
    def get_user_cameras(self, user_id):
        """Get camera configurations for specific user"""
        config = self.load_config()
        user_cameras = config.get('user_cameras', {})
        return user_cameras.get(str(user_id), [])
    
    def save_user_cameras(self, user_id, cameras):
        """Save camera configurations for specific user"""
        config = self.load_config()
        if 'user_cameras' not in config:
            config['user_cameras'] = {}
        config['user_cameras'][str(user_id)] = cameras
        self.save_config(config)
    
    def add_camera(self, name, source, camera_type='rtsp'):
        """Add a new camera configuration"""
        cameras = self.get_cameras()
        cameras.append({
            'name': name,
            'source': source,
            'type': camera_type
        })
        self.save_cameras(cameras)
    
    def remove_camera(self, name):
        """Remove a camera configuration"""
        cameras = self.get_cameras()
        cameras = [cam for cam in cameras if cam['name'] != name]
        self.save_cameras(cameras)
    
    def get_motion_config(self):
        """Get motion detection configuration"""
        config = self.load_config()
        return config.get('motion_detection', self.default_config['motion_detection'])
    
    def get_recording_config(self):
        """Get recording configuration"""
        config = self.load_config()
        return config.get('recording', self.default_config['recording'])
    
    def get_storage_config(self):
        """Get storage configuration"""
        config = self.load_config()
        return config.get('storage', self.default_config['storage'])

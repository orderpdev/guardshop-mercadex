import cv2
import threading
import time
import os
from datetime import datetime
from motion_detector import MotionDetector

class CameraManager:
    def __init__(self, database, config):
        self.database = database
        self.config = config
        self.cameras = {}
        self.motion_detectors = {}
        self.recording_threads = {}
        self.active_visits = {}
        self.running = False
        self.load_cameras()
    
    def load_cameras(self):
        """Load cameras from configuration"""
        camera_configs = self.config.get_cameras()
        for camera_config in camera_configs:
            camera_id = camera_config['name']
            self.cameras[camera_id] = {
                'source': camera_config['source'],
                'capture': None,
                'status': 'disconnected'
            }
            self.motion_detectors[camera_id] = MotionDetector()
    
    def reload_cameras(self):
        """Reload cameras from configuration"""
        self.cleanup_cameras()
        self.load_cameras()
    
    def cleanup_cameras(self):
        """Clean up camera resources"""
        for camera_id, camera in self.cameras.items():
            if camera['capture'] is not None:
                camera['capture'].release()
        self.cameras.clear()
        self.motion_detectors.clear()
    
    def connect_camera(self, camera_id):
        """Connect to a specific camera"""
        if camera_id not in self.cameras:
            return False
        
        camera = self.cameras[camera_id]
        source = camera['source']
        
        try:
            # Try to parse as integer for USB cameras
            if source.isdigit():
                source = int(source)
            
            capture = cv2.VideoCapture(source)
            
            # Set buffer size to reduce delay
            capture.set(cv2.CAP_PROP_BUFFERSIZE, 1)
            
            if capture.isOpened():
                camera['capture'] = capture
                camera['status'] = 'connected'
                print(f"Camera {camera_id} connected successfully")
                return True
            else:
                camera['status'] = 'failed'
                print(f"Failed to connect to camera {camera_id}")
                return False
        except Exception as e:
            camera['status'] = 'error'
            print(f"Error connecting to camera {camera_id}: {str(e)}")
            return False
    
    def disconnect_camera(self, camera_id):
        """Disconnect a specific camera"""
        if camera_id in self.cameras:
            camera = self.cameras[camera_id]
            if camera['capture'] is not None:
                camera['capture'].release()
                camera['capture'] = None
            camera['status'] = 'disconnected'
    
    def start_monitoring(self):
        """Start monitoring all configured cameras"""
        self.running = True
        
        # Connect to all cameras
        for camera_id in self.cameras:
            self.connect_camera(camera_id)
        
        # Start monitoring threads for each camera
        for camera_id in self.cameras:
            if self.cameras[camera_id]['status'] == 'connected':
                thread = threading.Thread(target=self.monitor_camera, args=(camera_id,), daemon=True)
                thread.start()
                print(f"Started monitoring thread for camera {camera_id}")
    
    def stop_monitoring(self):
        """Stop monitoring all cameras"""
        self.running = False
        
        # Stop all active recordings
        for camera_id in list(self.active_visits.keys()):
            self.end_visit(camera_id)
        
        # Disconnect all cameras
        for camera_id in self.cameras:
            self.disconnect_camera(camera_id)
    
    def monitor_camera(self, camera_id):
        """Monitor a single camera for motion and manage recordings"""
        camera = self.cameras[camera_id]
        motion_detector = self.motion_detectors[camera_id]
        capture = camera['capture']
        
        if capture is None:
            return
        
        print(f"Starting monitoring for camera {camera_id}")
        
        while self.running and capture.isOpened():
            try:
                ret, frame = capture.read()
                if not ret:
                    print(f"Failed to read frame from camera {camera_id}")
                    break
                
                # Detect motion
                motion_detected = motion_detector.detect_motion(frame)
                
                # Check if we should start or end a visit
                if motion_detected and camera_id not in self.active_visits:
                    # Start new visit
                    self.start_visit(camera_id, frame)
                elif not motion_detected and camera_id in self.active_visits:
                    # Check if we should end the visit (after a delay)
                    visit_info = self.active_visits[camera_id]
                    if time.time() - visit_info['last_motion'] > 10:  # 10 seconds without motion
                        self.end_visit(camera_id)
                elif motion_detected and camera_id in self.active_visits:
                    # Update last motion time
                    self.active_visits[camera_id]['last_motion'] = time.time()
                
                # If recording, save frame
                if camera_id in self.active_visits:
                    writer = self.active_visits[camera_id]['writer']
                    if writer is not None:
                        writer.write(frame)
                
                # Small delay to prevent excessive CPU usage
                time.sleep(0.1)
                
            except Exception as e:
                print(f"Error in camera monitoring for {camera_id}: {str(e)}")
                break
        
        print(f"Monitoring stopped for camera {camera_id}")
    
    def start_visit(self, camera_id, first_frame, user_id=1):
        """Start recording a new visit"""
        try:
            from models import Visit
            
            now = datetime.now()
            date_str = now.strftime('%Y-%m-%d')
            time_str = now.strftime('%H-%M-%S')
            
            # Create folder for today's recordings (organized by user)
            recordings_folder = os.path.join('recordings', str(user_id), date_str)
            os.makedirs(recordings_folder, exist_ok=True)
            
            # Generate filename
            filename = f"visita_{date_str}_{time_str}_{camera_id}.mp4"
            filepath = os.path.join(recordings_folder, filename)
            
            # Setup video writer
            fourcc = cv2.VideoWriter.fourcc(*'mp4v')
            height, width = first_frame.shape[:2]
            writer = cv2.VideoWriter(filepath, fourcc, 20.0, (width, height))
            
            if not writer.isOpened():
                print(f"Failed to create video writer for {filepath}")
                return
            
            # Write first frame
            writer.write(first_frame)
            
            # Create database entry with SQLAlchemy
            visit = Visit(
                user_id=user_id,
                entry_time=now,
                video_filename=filename,
                camera_id=camera_id
            )
            self.database.session.add(visit)
            self.database.session.commit()
            visit_id = visit.id
            
            # Store visit info
            self.active_visits[camera_id] = {
                'visit_id': visit_id,
                'start_time': now,
                'filename': filename,
                'filepath': filepath,
                'writer': writer,
                'last_motion': time.time(),
                'user_id': user_id
            }
            
            print(f"Started recording visit {visit_id} for camera {camera_id}: {filename}")
            
        except Exception as e:
            print(f"Error starting visit for camera {camera_id}: {str(e)}")
    
    def end_visit(self, camera_id):
        """End the current visit recording"""
        if camera_id not in self.active_visits:
            return
        
        try:
            from models import Visit
            
            visit_info = self.active_visits[camera_id]
            
            # Close video writer
            if visit_info['writer'] is not None:
                visit_info['writer'].release()
            
            # Update database with SQLAlchemy
            end_time = datetime.now()
            visit = Visit.query.get(visit_info['visit_id'])
            if visit:
                visit.exit_time = end_time
                self.database.session.commit()
            
            print(f"Ended recording visit {visit_info['visit_id']} for camera {camera_id}")
            
            # Remove from active visits
            del self.active_visits[camera_id]
            
        except Exception as e:
            print(f"Error ending visit for camera {camera_id}: {str(e)}")
    
    def get_camera_status(self):
        """Get status of all cameras"""
        status = {}
        for camera_id, camera in self.cameras.items():
            status[camera_id] = {
                'status': camera['status'],
                'source': camera['source'],
                'recording': camera_id in self.active_visits
            }
        return status
    
    def get_user_camera_status(self, user_id):
        """Get status of cameras for specific user"""
        # For now, return all cameras - can be enhanced later
        return self.get_camera_status()

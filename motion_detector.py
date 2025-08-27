import cv2
import numpy as np

class MotionDetector:
    def __init__(self, threshold=25, min_area=500):
        self.threshold = threshold
        self.min_area = min_area
        self.background_subtractor = cv2.createBackgroundSubtractorMOG2(
            detectShadows=True,
            varThreshold=16,
            history=500
        )
        self.frame_count = 0
        self.motion_frames = 0
        self.motion_cooldown = 0
    
    def detect_motion(self, frame):
        """
        Detect motion in the frame
        Returns True if significant motion is detected
        """
        self.frame_count += 1
        
        # Reduce cooldown
        if self.motion_cooldown > 0:
            self.motion_cooldown -= 1
        
        # Resize frame for faster processing
        height, width = frame.shape[:2]
        if width > 640:
            scale = 640.0 / width
            new_width = 640
            new_height = int(height * scale)
            frame = cv2.resize(frame, (new_width, new_height))
        
        # Apply background subtraction
        fg_mask = self.background_subtractor.apply(frame)
        
        # Remove shadows (they are marked as 127 in the mask)
        fg_mask[fg_mask == 127] = 0
        
        # Apply morphological operations to clean up the mask
        kernel = np.ones((5, 5), np.uint8)
        fg_mask = cv2.morphologyEx(fg_mask, cv2.MORPH_CLOSE, kernel)
        fg_mask = cv2.morphologyEx(fg_mask, cv2.MORPH_OPEN, kernel)
        
        # Find contours
        contours, _ = cv2.findContours(fg_mask, cv2.RETR_EXTERNAL, cv2.CHAIN_APPROX_SIMPLE)
        
        # Check for significant motion
        motion_detected = False
        total_motion_area = 0
        
        for contour in contours:
            area = cv2.contourArea(contour)
            if area > self.min_area:
                total_motion_area += area
                motion_detected = True
        
        # Only consider it motion if we have significant area
        if motion_detected and total_motion_area > self.min_area:
            self.motion_frames += 1
            self.motion_cooldown = 5  # 5 frames of cooldown
            
            # Require motion in multiple consecutive frames to reduce false positives
            if self.motion_frames >= 3:
                return True
        else:
            # Decay motion frame counter
            if self.motion_frames > 0:
                self.motion_frames -= 1
        
        return False
    
    def reset(self):
        """Reset the motion detector"""
        self.background_subtractor = cv2.createBackgroundSubtractorMOG2(
            detectShadows=True,
            varThreshold=16,
            history=500
        )
        self.frame_count = 0
        self.motion_frames = 0
        self.motion_cooldown = 0

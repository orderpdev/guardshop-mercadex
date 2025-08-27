from flask import Flask, render_template, request, jsonify, send_file, redirect, url_for, flash
from flask_login import LoginManager, login_required, current_user
from datetime import datetime, timedelta
import json
import os
import threading
import time
from models import db, User, Visit
from auth import auth_bp
from camera_manager import CameraManager
from config import Config

app = Flask(__name__)
app.secret_key = os.environ.get('SECRET_KEY', 'guardshop-secret-key-change-in-production')

# Database configuration
app.config['SQLALCHEMY_DATABASE_URI'] = os.environ.get('DATABASE_URL', 'sqlite:///guardshop.db')
app.config['SQLALCHEMY_TRACK_MODIFICATIONS'] = False

# Initialize extensions
db.init_app(app)
login_manager = LoginManager()
login_manager.init_app(app)
login_manager.login_view = 'auth.login'
login_manager.login_message = 'Por favor, faça login para acessar esta página.'
login_manager.login_message_category = 'info'

@login_manager.user_loader
def load_user(user_id):
    return User.query.get(int(user_id))

# Register auth blueprint
app.register_blueprint(auth_bp, url_prefix='/auth')

# Initialize components
config = Config()
camera_manager = CameraManager(db, config)

# Global variables for monitoring
monitoring_thread = None
monitoring_active = False

def start_monitoring():
    """Start the camera monitoring in a separate thread"""
    global monitoring_thread, monitoring_active
    if not monitoring_active:
        monitoring_active = True
        monitoring_thread = threading.Thread(target=camera_manager.start_monitoring, daemon=True)
        monitoring_thread.start()
        print("Monitoring started...")

def stop_monitoring():
    """Stop the camera monitoring"""
    global monitoring_active
    monitoring_active = False
    camera_manager.stop_monitoring()
    print("Monitoring stopped...")

@app.route('/')
@login_required
def dashboard():
    """Main dashboard showing today's visits for the current user"""
    today = datetime.now().date()
    
    # Get visits for current user only
    visits = Visit.query.filter(
        Visit.user_id == current_user.id,
        db.func.date(Visit.entry_time) == today
    ).order_by(Visit.entry_time.desc()).all()
    
    # Get camera status
    camera_status = camera_manager.get_camera_status()
    
    return render_template('dashboard.html', 
                         visits=visits, 
                         today=today,
                         camera_status=camera_status,
                         monitoring_active=monitoring_active,
                         user=current_user)

@app.route('/visits')
@login_required
def get_visits():
    """API endpoint to get visits for a specific date for current user"""
    date_str = request.args.get('date')
    if date_str:
        try:
            date = datetime.strptime(date_str, '%Y-%m-%d').date()
            
            # Get visits for current user only
            visits = Visit.query.filter(
                Visit.user_id == current_user.id,
                db.func.date(Visit.entry_time) == date
            ).order_by(Visit.entry_time.desc()).all()
            
            return jsonify([{
                'id': visit.id,
                'entry_time': visit.entry_time.strftime('%H:%M:%S'),
                'exit_time': visit.exit_time.strftime('%H:%M:%S') if visit.exit_time else 'In progress',
                'video_filename': visit.video_filename,
                'status': visit.status,
                'camera_id': visit.camera_id
            } for visit in visits])
        except ValueError:
            return jsonify({'error': 'Invalid date format'}), 400
    
    return jsonify({'error': 'Date parameter required'}), 400

@app.route('/video/<filename>')
@login_required
def serve_video(filename):
    """Serve video files for current user"""
    try:
        # Verify the video belongs to current user
        visit = Visit.query.filter(
            Visit.user_id == current_user.id,
            Visit.video_filename == filename
        ).first()
        
        if not visit:
            return "Video not found or access denied", 404
        
        # Extract date from filename to find the correct folder
        date_part = filename.split('_')[1]  # Extract date from filename
        video_folder = os.path.join('recordings', str(current_user.id), date_part)
        video_path = os.path.join(video_folder, filename)
        
        if os.path.exists(video_path):
            return send_file(video_path)
        else:
            return "Video file not found", 404
    except Exception as e:
        return f"Error serving video: {str(e)}", 500

@app.route('/camera-config')
@login_required
def camera_config():
    """Camera configuration page"""
    cameras = config.get_user_cameras(current_user.id)
    return render_template('camera_config.html', cameras=cameras)

@app.route('/save-camera-config', methods=['POST'])
@login_required
def save_camera_config():
    """Save camera configuration for current user"""
    try:
        data = request.get_json()
        cameras = data.get('cameras', [])
        
        # Validate camera data
        for camera in cameras:
            if not camera.get('name') or not camera.get('source'):
                return jsonify({'error': 'Camera name and source are required'}), 400
        
        # Save to config for current user
        config.save_user_cameras(current_user.id, cameras)
        
        # Restart monitoring if active
        if monitoring_active:
            stop_monitoring()
            time.sleep(1)  # Give time for cleanup
            camera_manager.reload_cameras()
            start_monitoring()
        
        return jsonify({'success': True})
    except Exception as e:
        return jsonify({'error': str(e)}), 500

@app.route('/start-monitoring', methods=['POST'])
@login_required
def start_monitoring_route():
    """Start camera monitoring"""
    try:
        start_monitoring()
        return jsonify({'success': True, 'message': 'Monitoring started'})
    except Exception as e:
        return jsonify({'error': str(e)}), 500

@app.route('/stop-monitoring', methods=['POST'])
@login_required
def stop_monitoring_route():
    """Stop camera monitoring"""
    try:
        stop_monitoring()
        return jsonify({'success': True, 'message': 'Monitoring stopped'})
    except Exception as e:
        return jsonify({'error': str(e)}), 500

@app.route('/camera-status')
@login_required
def get_camera_status():
    """Get current status of cameras for current user"""
    try:
        status = camera_manager.get_user_camera_status(current_user.id)
        return jsonify(status)
    except Exception as e:
        return jsonify({'error': str(e)}), 500

if __name__ == '__main__':
    with app.app_context():
        # Create all database tables
        db.create_all()
        print("Database tables created")
        
        # Create necessary directories
        os.makedirs('recordings', exist_ok=True)
        os.makedirs('static', exist_ok=True)
        os.makedirs('templates', exist_ok=True)
    
    print("GuardShop server starting on http://localhost:5000")
    print("Access the system at: http://localhost:5000/auth/login")
    app.run(host='0.0.0.0', port=5000, debug=True, threaded=True)

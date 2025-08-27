# Overview

GuardShop is an intelligent security monitoring system that uses OpenCV for motion detection, automatic recording of customer visits, and provides a web dashboard for monitoring store activities. The system automatically detects when people enter and exit a store, creates individual video clips for each visit, organizes recordings by date, and maintains a database of all visits with payment integration capabilities.

# User Preferences

Preferred communication style: Simple, everyday language.

# System Architecture

## Backend Architecture
- **Flask Web Framework**: Serves the web dashboard and API endpoints for the monitoring system
- **Modular Component Design**: Separates concerns into distinct modules (CameraManager, MotionDetector, Database, Config)
- **Threading Model**: Uses separate threads for camera monitoring to prevent blocking the web interface
- **Object-Oriented Design**: Each major component is implemented as a class with clear responsibilities

## Motion Detection System
- **OpenCV Integration**: Uses OpenCV's BackgroundSubtractorMOG2 for advanced motion detection
- **Adaptive Detection**: Implements threshold-based motion detection with configurable sensitivity
- **Multi-Camera Support**: Handles both USB cameras (index-based) and IP/RTSP cameras
- **Smart Recording**: Automatically starts recording on motion detection and stops when movement ceases

## Data Storage
- **SQLite Database**: Lightweight embedded database for storing visit records, timestamps, and video file references
- **File System Organization**: Automatically organizes video files by date in structured directories
- **Context Manager Pattern**: Uses Python context managers for safe database connection handling

## Configuration Management
- **JSON-Based Configuration**: Centralized configuration system using JSON files for cameras, motion detection, recording settings, and storage policies
- **Default Configuration**: Automatic creation of default configuration files if none exist
- **Runtime Reconfiguration**: Support for reloading camera configurations without system restart

## Frontend Architecture
- **Server-Side Rendering**: Uses Jinja2 templating with Flask for dynamic HTML generation
- **Responsive Design**: Tailwind CSS framework for mobile-first responsive design
- **Interactive Dashboard**: JavaScript-based real-time updates and user interactions
- **Auto-Refresh**: Automatic dashboard updates every 30 seconds for live monitoring

## Video Processing Pipeline
- **Real-Time Processing**: Continuous frame analysis for motion detection
- **Adaptive Quality**: Configurable recording quality and frame rates
- **Codec Support**: MP4V codec for cross-platform video compatibility
- **Storage Management**: Automatic cleanup of old recordings based on configurable retention policies

# External Dependencies

## Core Libraries
- **OpenCV (cv2)**: Computer vision library for video capture, motion detection, and video processing
- **Flask**: Web framework for the dashboard interface and API endpoints
- **SQLite3**: Embedded database for storing visit records and metadata
- **Threading**: Python's built-in threading module for concurrent camera monitoring

## Frontend Dependencies
- **Tailwind CSS**: Utility-first CSS framework loaded via CDN for responsive design
- **Font Awesome**: Icon library loaded via CDN for user interface icons
- **Vanilla JavaScript**: Native JavaScript for dashboard interactivity and API communication

## Future Payment Integration
- **Payment Gateway APIs**: Designed to integrate with Stone, Cielo, and PagSeguro payment APIs
- **Database Schema**: Includes prepared payment table structure for future payment correlation

## Hardware Requirements
- **USB/IP Cameras**: Support for standard USB cameras and IP cameras with RTSP streams
- **Storage System**: Local file system for video storage with configurable retention policies
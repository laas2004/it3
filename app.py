# from flask import Flask, render_template, request, jsonify
# import sys
# import os

# # Add your existing Python module to path
# sys.path.append(os.path.dirname(__file__))

# app = Flask(__name__)

# @app.route('/')
# def index():
#     return render_template('index.html')

# @app.route('/detect', methods=['GET', 'POST'])
# def detect_sign():
#     try:
#         # This will depend on how your main.py works
#         # Call your existing sign detection logic here
#         # Example:
#         # from main import detect_sign_language
#         # result = detect_sign_language()
        
#         # For now, return mock data
#         detected_text = "Hello world"  # Replace with actual detection
#         confidence = 0.85
        
#         return jsonify({
#             'success': True,
#             'detected_text': detected_text,
#             'confidence': confidence
#         })
#     except Exception as e:
#         return jsonify({
#             'success': False,
#             'error': str(e)
#         })

# if __name__ == '__main__':
#     app.run(port=5002, debug=True)


# v1
# from flask import Flask, render_template, request, jsonify, send_file, Response
# import sys
# import os
# import nltk
# import re
# import cv2
# import time
# import threading
# from nltk.tokenize import word_tokenize
# from difflib import SequenceMatcher
# from moviepy import VideoFileClip, concatenate_videoclips

# # Add your existing Python module to path
# sys.path.append(os.path.dirname(__file__))

# app = Flask(__name__)

# # Make sure punkt is available
# try:
#     nltk.data.find("tokenizers/punkt")
# except LookupError:
#     nltk.download("punkt")

# # CONSTANTS
# BASE_DIR = os.path.dirname(os.path.abspath(__file__))
# SIGN_LANGUAGES = {
#     "asl": "signs",           # American Sign Language
#     "bsl": "signs_bsl",       # British Sign Language  
#     "isl": "signs_isl"        # Indian Sign Language
# }
# DEFAULT_LANGUAGE = "asl"
# STATIC_VIDEO_PATH = os.path.join("static", "output_video.mp4")
# SIMILARITY_RATIO = 0.9

# print(f"📁 Available sign languages: {list(SIGN_LANGUAGES.keys())}")

# # Global variables for gesture recognition
# gesture_recognizer = None
# camera = None
# is_camera_running = False
# current_gesture = "No gesture detected"
# gesture_sentence = ""
# last_gesture_time = time.time()

# # -------------------- Text to Sign Functions --------------------

# def get_signs_path(language):
#     """Get the path for the selected sign language."""
#     folder_name = SIGN_LANGUAGES.get(language, SIGN_LANGUAGES[DEFAULT_LANGUAGE])
#     return os.path.join(BASE_DIR, folder_name)

# def get_words_in_database(language):
#     """List all available signs for the selected language."""
#     signs_path = get_signs_path(language)
#     print(f"🔍 Looking for signs in: {signs_path} for language: {language}")
    
#     if not os.path.exists(signs_path):
#         print(f"❌ Signs directory does not exist: {signs_path}")
#         return []
    
#     vids = [f for f in os.listdir(signs_path) if f.endswith(".mp4")]
#     vid_names = [v[:-4].lower() for v in vids]
#     print(f"📹 Found {len(vid_names)} sign videos for {language}: {vid_names}")
#     return vid_names

# def similar(a, b):
#     """Return similarity score between two strings."""
#     return SequenceMatcher(None, a, b).ratio()

# def find_in_db(w, language):
#     """Find the closest match for a word or phrase in the signs database."""
#     # Try to find a direct match for the phrase
#     phrase_match = f"{w.replace(' ', '_')}".lower()
#     available_signs = get_words_in_database(language)
    
#     if phrase_match in available_signs:
#         return phrase_match
    
#     # If no direct match, fallback to individual word matching
#     best_score = -1.0
#     best_vid_name = None
#     for v in available_signs:
#         s = similar(w, v)
#         if s > best_score:
#             best_score = s
#             best_vid_name = v
    
#     if best_score >= SIMILARITY_RATIO:
#         return best_vid_name
#     return None

# def spell_word(word, language):
#     """Spell a word letter by letter if full sign not available."""
#     available_signs = get_words_in_database(language)
#     spelled = []
#     for ch in word:
#         if ch in available_signs:
#             spelled.append(ch)
#         else:
#             print(f"⚠️ Missing letter: {ch}, cannot fully spell '{word}'")
#             return None
#     return spelled

# def merge_signs(sign_sequence, language, output_path=STATIC_VIDEO_PATH):
#     """Concatenate video clips using MoviePy and export final video."""
#     clips = []
#     signs_path = get_signs_path(language)
    
#     for sign in sign_sequence:
#         sign_path = os.path.join(signs_path, f"{sign}.mp4")
#         if os.path.exists(sign_path):
#             try:
#                 clip = VideoFileClip(sign_path, audio=False)
#                 # Resize to consistent size
#                 clip = clip.resized(height=240)
#                 clip = clip.without_audio()
#                 clips.append(clip)
#                 print(f"✅ Loaded: {sign} for {language}")
#             except Exception as e:
#                 print(f"❌ Error loading clip {sign_path}: {e}")
#                 return False
#         else:
#             print(f"⚠️ Missing file: {sign_path}")
#             return False

#     if clips:
#         try:
#             print(f"🎞️ Merging {len(clips)} clips for {language}...")
#             final_clip = concatenate_videoclips(clips, method="compose")
#             # Ensure output directory exists
#             os.makedirs(os.path.dirname(output_path), exist_ok=True)
#             # Write the video file
#             final_clip.write_videofile(
#                 output_path, 
#                 codec="libx264", 
#                 audio=False,
#                 fps=24
#             )
#             # Close clips to free memory
#             for clip in clips:
#                 clip.close()
#             final_clip.close()
#             print(f"✅ Output saved to: {output_path}")
#             return True
#         except Exception as e:
#             print(f"❌ Error merging clips: {e}")
#             return False
#     else:
#         print("❌ No clips to merge.")
#         return False

# def text_to_sign(text, language):
#     """Main function to convert text to sign language video"""
#     print(f"🎯 Starting translation for: '{text}' in {language}")
    
#     # Sanitize the input
#     sanitized_text = re.sub(r"[^a-zA-Z\s]", "", text).lower()
#     print(f"🧹 Sanitized Input: '{sanitized_text}'")

#     # Check for direct phrase matches first
#     phrase_mappings = {
#         "what is your name": "what_is_your_name",
#         "how are you": "how_are_you", 
#         "im great": "im_great",
#         "my name is": "my_name_is",
#         "good morning": "goodmorning"
#     }
    
#     if sanitized_text in phrase_mappings:
#         phrase_sign = phrase_mappings[sanitized_text]
#         print(f"✅ Found phrase mapping: '{sanitized_text}' -> '{phrase_sign}'")
#         success = merge_signs([phrase_sign], language)
#         return success
    
#     # Word-by-word processing for other text
#     words = sanitized_text.split()
#     final_sequence = []

#     # Process each word
#     for w in words:
#         db_match = find_in_db(w, language)
#         if db_match:
#             print(f"✅ '{w}' found in database as '{db_match}'")
#             final_sequence.append(db_match)
#         else:
#             print(f"❌ '{w}' not found in database, trying to spell it...")
#             spelled = spell_word(w, language)
#             if spelled:
#                 print(f"🔤 '{w}' → spelling as: {spelled}")
#                 final_sequence.extend(spelled)
#             else:
#                 print(f"❌ Cannot represent '{w}', skipping...")

#     print(f"📋 Final sequence for {language}: {final_sequence}")
    
#     if final_sequence:
#         success = merge_signs(final_sequence, language)
#         return success
#     else:
#         print("❌ No matching or spellable words found.")
#         return False

# # -------------------- Sign to Text (Gesture Recognition) Functions --------------------

# def init_gesture_recognition():
#     """Initialize gesture recognition system"""
#     global gesture_recognizer, camera, is_camera_running
    
#     try:
#         from gesture_recognition import GestureRecognizer
#         gesture_recognizer = GestureRecognizer()
#         camera = cv2.VideoCapture(0)
#         camera.set(cv2.CAP_PROP_FRAME_WIDTH, 640)
#         camera.set(cv2.CAP_PROP_FRAME_HEIGHT, 480)
#         is_camera_running = True
#         print("✅ Gesture recognition initialized successfully")
#         return True
#     except Exception as e:
#         print(f"❌ Failed to initialize gesture recognition: {e}")
#         return False

# def update_gesture_recognition():
#     """Update gesture recognition in a separate thread"""
#     global current_gesture, gesture_sentence, last_gesture_time, is_camera_running
    
#     while is_camera_running:
#         if camera and gesture_recognizer:
#             ret, frame = camera.read()
#             if ret:
#                 frame = cv2.flip(frame, 1)
#                 processed_frame, detected_gesture = gesture_recognizer.recognize_gesture(frame)
#                 current_gesture = detected_gesture
                
#                 # Add to sentence logic
#                 current_time = time.time()
#                 if (detected_gesture != current_gesture or 
#                     current_time - last_gesture_time > 2.0):
                    
#                     if detected_gesture not in ["No hand detected", "Unknown"]:
#                         gesture_sentence += detected_gesture + " "
#                         last_gesture_time = current_time

# def generate_frames():
#     """Generate video frames for streaming"""
#     global camera, gesture_recognizer, is_camera_running
    
#     while is_camera_running and camera:
#         ret, frame = camera.read()
#         if not ret:
#             break
            
#         frame = cv2.flip(frame, 1)
        
#         # Process frame with gesture recognition
#         if gesture_recognizer:
#             processed_frame, _ = gesture_recognizer.recognize_gesture(frame)
            
#             # Add text overlay
#             height, width = processed_frame.shape[:2]
            
#             # Create overlay for text
#             overlay = processed_frame.copy()
#             cv2.rectangle(overlay, (10, 10), (width - 10, 120), (0, 0, 0), -1)
#             cv2.rectangle(overlay, (10, height - 150), (width - 10, height - 10), (0, 0, 0), -1)
            
#             # Blend overlay with frame
#             processed_frame = cv2.addWeighted(processed_frame, 0.7, overlay, 0.3, 0)
            
#             # Display current gesture
#             cv2.putText(processed_frame, f"Current Gesture: {current_gesture}", 
#                        (20, 40), cv2.FONT_HERSHEY_SIMPLEX, 0.8, (0, 255, 0), 2)
            
#             # Display sentence
#             cv2.putText(processed_frame, "Recognized Text:", 
#                        (20, 70), cv2.FONT_HERSHEY_SIMPLEX, 0.6, (255, 255, 255), 1)
            
#             # Word wrap for long sentences
#             sentence_words = gesture_sentence.split()
#             line_length = 40
#             lines = []
#             current_line = ""
            
#             for word in sentence_words:
#                 if len(current_line + word) <= line_length:
#                     current_line += word + " "
#                 else:
#                     lines.append(current_line.strip())
#                     current_line = word + " "
            
#             if current_line:
#                 lines.append(current_line.strip())
            
#             for i, line in enumerate(lines[-3:]):  # Show last 3 lines
#                 cv2.putText(processed_frame, line, 
#                            (20, 95 + i * 20), cv2.FONT_HERSHEY_SIMPLEX, 0.5, (255, 255, 255), 1)
            
#             # Display instructions
#             cv2.putText(processed_frame, "Hold gesture for 2 seconds to add to text", 
#                        (20, height - 120), cv2.FONT_HERSHEY_SIMPLEX, 0.5, (255, 255, 0), 1)
            
#             frame = processed_frame
        
#         # Encode frame as JPEG
#         ret, buffer = cv2.imencode('.jpg', frame)
#         frame = buffer.tobytes()
        
#         yield (b'--frame\r\n'
#                b'Content-Type: image/jpeg\r\n\r\n' + frame + b'\r\n')

# def stop_gesture_recognition():
#     """Stop gesture recognition and release resources"""
#     global is_camera_running, camera
    
#     is_camera_running = False
#     if camera:
#         camera.release()
#     cv2.destroyAllWindows()

# # -------------------- Flask Routes --------------------

# @app.route('/')
# def index():
#     return render_template('index.html')

# @app.route('/translate', methods=['POST'])
# def translate_text():
#     try:
#         data = request.json
#         text = data.get('text', '').strip()
#         language = data.get('language', 'asl')
        
#         if not text:
#             return jsonify({
#                 'success': False,
#                 'error': 'No text provided'
#             })
        
#         if language not in SIGN_LANGUAGES:
#             language = DEFAULT_LANGUAGE
            
#         print(f"📥 Received text to translate: '{text}' in {language}")
        
#         success = text_to_sign(text, language)
        
#         if success and os.path.exists(STATIC_VIDEO_PATH):
#             return jsonify({
#                 'success': True,
#                 'input': text,
#                 'language': language,
#                 'message': f'Sign language video created for: {text} ({language.upper()})',
#                 'video_url': f'/video?t={os.path.getmtime(STATIC_VIDEO_PATH)}'
#             })
#         else:
#             return jsonify({
#                 'success': False,
#                 'error': f'Could not generate {language.upper()} sign language video. Please try a different word.'
#             })
            
#     except Exception as e:
#         print(f"❌ Route error: {e}")
#         return jsonify({
#             'success': False,
#             'error': str(e)
#         })

# @app.route('/video')
# def serve_video():
#     """Serve the generated text-to-sign video file"""
#     try:
#         if os.path.exists(STATIC_VIDEO_PATH):
#             return send_file(STATIC_VIDEO_PATH, as_attachment=False, mimetype='video/mp4')
#         else:
#             return jsonify({
#                 'success': False,
#                 'error': 'Video not found'
#             }), 404
#     except Exception as e:
#         print(f"❌ Video serve error: {e}")
#         return jsonify({
#             'success': False,
#             'error': str(e)
#         }), 500

# # -------------------- Gesture Recognition Routes --------------------

# @app.route('/start_gesture_recognition')
# def start_gesture_recognition():
#     """Start the gesture recognition system"""
#     global gesture_sentence
    
#     try:
#         success = init_gesture_recognition()
#         if success:
#             # Start gesture recognition in background thread
#             thread = threading.Thread(target=update_gesture_recognition)
#             thread.daemon = True
#             thread.start()
            
#             gesture_sentence = ""  # Reset sentence
            
#             return jsonify({
#                 'success': True,
#                 'message': 'Gesture recognition started'
#             })
#         else:
#             return jsonify({
#                 'success': False,
#                 'error': 'Failed to initialize camera or gesture recognition'
#             })
#     except Exception as e:
#         return jsonify({
#             'success': False,
#             'error': str(e)
#         })

# @app.route('/stop_gesture_recognition')
# def stop_gesture_recognition_route():
#     """Stop the gesture recognition system"""
#     stop_gesture_recognition()
#     return jsonify({
#         'success': True,
#         'message': 'Gesture recognition stopped'
#     })

# @app.route('/video_feed')
# def video_feed():
#     """Video streaming route for gesture recognition"""
#     return Response(generate_frames(), 
#                    mimetype='multipart/x-mixed-replace; boundary=frame')

# @app.route('/get_gesture_data')
# def get_gesture_data():
#     """Get current gesture and sentence data"""
#     return jsonify({
#         'current_gesture': current_gesture,
#         'sentence': gesture_sentence.strip()
#     })

# @app.route('/clear_gesture_sentence')
# def clear_gesture_sentence():
#     """Clear the recognized sentence"""
#     global gesture_sentence
#     gesture_sentence = ""
#     return jsonify({
#         'success': True,
#         'message': 'Sentence cleared'
#     })

# @app.route('/debug')
# def debug():
#     """Debug endpoint to check paths and available signs"""
#     debug_info = {
#         'base_dir': BASE_DIR,
#         'available_languages': list(SIGN_LANGUAGES.keys()),
#         'current_working_dir': os.getcwd(),
#         'gesture_recognition_initialized': gesture_recognizer is not None,
#         'camera_running': is_camera_running
#     }
    
#     for lang in SIGN_LANGUAGES:
#         signs_path = get_signs_path(lang)
#         debug_info[f'signs_path_{lang}'] = signs_path
#         debug_info[f'signs_exists_{lang}'] = os.path.exists(signs_path)
#         debug_info[f'available_signs_{lang}'] = get_words_in_database(lang)
    
#     return jsonify(debug_info)

# @app.teardown_appcontext
# def close_camera(exception=None):
#     """Ensure camera is released when app closes"""
#     stop_gesture_recognition()

# if __name__ == '__main__':
#     # Create necessary directories
#     os.makedirs(os.path.dirname(STATIC_VIDEO_PATH), exist_ok=True)
    
#     print("🚀 Starting Flask app...")
#     print(f"📁 Available sign languages: {list(SIGN_LANGUAGES.keys())}")
    
#     for lang, folder in SIGN_LANGUAGES.items():
#         path = os.path.join(BASE_DIR, folder)
#         exists = os.path.exists(path)
#         print(f"📁 {lang.upper()} path: {path} - {'✅ Exists' if exists else '❌ Missing'}")
#         if exists:
#             signs = get_words_in_database(lang)
#             print(f"   📹 Available signs: {len(signs)}")
    
#     app.run(port=5001, debug=True)



# v2-trying to make the camera work
# from flask import Flask, render_template, request, jsonify, send_file, Response
# import sys
# import os
# import nltk
# import re
# import time
# import threading
# from nltk.tokenize import word_tokenize
# from difflib import SequenceMatcher
# from moviepy import VideoFileClip, concatenate_videoclips

# # Add your existing Python module to path
# sys.path.append(os.path.dirname(__file__))

# app = Flask(__name__)

# # Make sure punkt is available
# try:
#     nltk.data.find("tokenizers/punkt")
# except LookupError:
#     nltk.download("punkt")

# # CONSTANTS
# BASE_DIR = os.path.dirname(os.path.abspath(__file__))
# SIGN_LANGUAGES = {
#     "asl": "signs",           # American Sign Language
#     "bsl": "signs_bsl",       # British Sign Language  
#     "isl": "signs_isl"        # Indian Sign Language
# }
# DEFAULT_LANGUAGE = "asl"
# STATIC_VIDEO_PATH = os.path.join("static", "output_video.mp4")
# SIMILARITY_RATIO = 0.9

# print(f"📁 Available sign languages: {list(SIGN_LANGUAGES.keys())}")

# # Global variables for gesture recognition
# gesture_recognizer = None
# camera = None
# is_camera_running = False
# current_gesture = "No gesture detected"
# gesture_sentence = ""
# last_gesture_time = time.time()
# gesture_recognition_available = False
# gesture_thread = None

# # Try to import gesture recognition dependencies
# try:
#     import cv2
#     print("✅ OpenCV imported successfully")
    
#     # Try to import gesture_recognition module
#     try:
#         from gesture_recognition import GestureRecognizer
#         print("✅ GestureRecognizer imported successfully")
#         gesture_recognition_available = True
#     except ImportError as e:
#         print(f"❌ Failed to import GestureRecognizer: {e}")
#     except Exception as e:
#         print(f"❌ Error importing GestureRecognizer: {e}")
        
# except ImportError as e:
#     print(f"❌ OpenCV import failed: {e}")
# except Exception as e:
#     print(f"❌ Error loading dependencies: {e}")

# # -------------------- Text to Sign Functions --------------------

# def get_signs_path(language):
#     """Get the path for the selected sign language."""
#     folder_name = SIGN_LANGUAGES.get(language, SIGN_LANGUAGES[DEFAULT_LANGUAGE])
#     return os.path.join(BASE_DIR, folder_name)

# def get_words_in_database(language):
#     """List all available signs for the selected language."""
#     signs_path = get_signs_path(language)
    
#     if not os.path.exists(signs_path):
#         return []
    
#     vids = [f for f in os.listdir(signs_path) if f.endswith(".mp4")]
#     vid_names = [v[:-4].lower() for v in vids]
#     return vid_names

# def similar(a, b):
#     """Return similarity score between two strings."""
#     return SequenceMatcher(None, a, b).ratio()

# def find_in_db(w, language):
#     """Find the closest match for a word or phrase in the signs database."""
#     phrase_match = f"{w.replace(' ', '_')}".lower()
#     available_signs = get_words_in_database(language)
    
#     if phrase_match in available_signs:
#         return phrase_match
    
#     best_score = -1.0
#     best_vid_name = None
#     for v in available_signs:
#         s = similar(w, v)
#         if s > best_score:
#             best_score = s
#             best_vid_name = v
    
#     if best_score >= SIMILARITY_RATIO:
#         return best_vid_name
#     return None

# def spell_word(word, language):
#     """Spell a word letter by letter if full sign not available."""
#     available_signs = get_words_in_database(language)
#     spelled = []
#     for ch in word:
#         if ch in available_signs:
#             spelled.append(ch)
#         else:
#             return None
#     return spelled

# def merge_signs(sign_sequence, language, output_path=STATIC_VIDEO_PATH):
#     """Concatenate video clips using MoviePy and export final video."""
#     clips = []
#     signs_path = get_signs_path(language)
    
#     for sign in sign_sequence:
#         sign_path = os.path.join(signs_path, f"{sign}.mp4")
#         if os.path.exists(sign_path):
#             try:
#                 clip = VideoFileClip(sign_path, audio=False)
#                 clip = clip.resized(height=240)
#                 clip = clip.without_audio()
#                 clips.append(clip)
#             except Exception as e:
#                 return False
#         else:
#             return False

#     if clips:
#         try:
#             final_clip = concatenate_videoclips(clips, method="compose")
#             os.makedirs(os.path.dirname(output_path), exist_ok=True)
#             final_clip.write_videofile(
#                 output_path, 
#                 codec="libx264", 
#                 audio=False,
#                 fps=24
#             )
#             for clip in clips:
#                 clip.close()
#             final_clip.close()
#             return True
#         except Exception as e:
#             return False
#     else:
#         return False

# def text_to_sign(text, language):
#     """Main function to convert text to sign language video"""
#     sanitized_text = re.sub(r"[^a-zA-Z\s]", "", text).lower()

#     phrase_mappings = {
#         "what is your name": "what_is_your_name",
#         "how are you": "how_are_you", 
#         "im great": "im_great",
#         "my name is": "my_name_is",
#         "good morning": "goodmorning"
#     }
    
#     if sanitized_text in phrase_mappings:
#         phrase_sign = phrase_mappings[sanitized_text]
#         success = merge_signs([phrase_sign], language)
#         return success
    
#     words = sanitized_text.split()
#     final_sequence = []

#     for w in words:
#         db_match = find_in_db(w, language)
#         if db_match:
#             final_sequence.append(db_match)
#         else:
#             spelled = spell_word(w, language)
#             if spelled:
#                 final_sequence.extend(spelled)

#     if final_sequence:
#         success = merge_signs(final_sequence, language)
#         return success
#     else:
#         return False

# # -------------------- Sign to Text (Gesture Recognition) Functions --------------------

# def init_gesture_recognition():
#     """Initialize gesture recognition system"""
#     global gesture_recognizer, camera, is_camera_running
    
#     if not gesture_recognition_available:
#         return False
        
#     try:
#         print("🔄 Initializing GestureRecognizer...")
#         gesture_recognizer = GestureRecognizer()
#         print("✅ GestureRecognizer initialized")
        
#         print("🔄 Initializing camera...")
#         camera = cv2.VideoCapture(0)
#         if not camera.isOpened():
#             print("❌ Failed to open camera")
#             return False
            
#         camera.set(cv2.CAP_PROP_FRAME_WIDTH, 640)
#         camera.set(cv2.CAP_PROP_FRAME_HEIGHT, 480)
#         is_camera_running = True
#         print("✅ Camera initialized successfully")
#         return True
        
#     except Exception as e:
#         print(f"❌ Failed to initialize gesture recognition: {e}")
#         return False

# def update_gesture_recognition():
#     """Update gesture recognition in a separate thread"""
#     global current_gesture, gesture_sentence, last_gesture_time, is_camera_running
    
#     print("🔄 Starting gesture recognition thread...")
    
#     while is_camera_running and gesture_recognition_available:
#         try:
#             if camera and gesture_recognizer and is_camera_running:
#                 ret, frame = camera.read()
#                 if ret:
#                     frame = cv2.flip(frame, 1)
#                     processed_frame, detected_gesture = gesture_recognizer.recognize_gesture(frame)
#                     current_gesture = detected_gesture
                    
#                     current_time = time.time()
#                     if (detected_gesture != current_gesture or 
#                         current_time - last_gesture_time > 2.0):
                        
#                         if detected_gesture not in ["No hand detected", "Unknown"]:
#                             gesture_sentence += detected_gesture + " "
#                             last_gesture_time = current_time
#                             print(f"📝 Added to sentence: {detected_gesture}")
#                 else:
#                     time.sleep(0.1)
#             else:
#                 time.sleep(0.1)
#         except Exception as e:
#             print(f"❌ Error in gesture recognition thread: {e}")
#             time.sleep(0.1)

# def generate_frames():
#     """Generate video frames for streaming"""
#     global camera, gesture_recognizer, is_camera_running
    
#     print("🎥 Starting video stream...")
    
#     while is_camera_running and camera:
#         try:
#             ret, frame = camera.read()
#             if not ret:
#                 break
                
#             frame = cv2.flip(frame, 1)
            
#             # Process frame with gesture recognition
#             if gesture_recognizer:
#                 try:
#                     processed_frame, _ = gesture_recognizer.recognize_gesture(frame)
                    
#                     # Add text overlay
#                     height, width = processed_frame.shape[:2]
                    
#                     # Create overlay for text
#                     overlay = processed_frame.copy()
#                     cv2.rectangle(overlay, (10, 10), (width - 10, 120), (0, 0, 0), -1)
#                     cv2.rectangle(overlay, (10, height - 150), (width - 10, height - 10), (0, 0, 0), -1)
                    
#                     # Blend overlay with frame
#                     processed_frame = cv2.addWeighted(processed_frame, 0.7, overlay, 0.3, 0)
                    
#                     # Display current gesture
#                     cv2.putText(processed_frame, f"Current Gesture: {current_gesture}", 
#                                (20, 40), cv2.FONT_HERSHEY_SIMPLEX, 0.8, (0, 255, 0), 2)
                    
#                     # Display sentence
#                     cv2.putText(processed_frame, "Recognized Text:", 
#                                (20, 70), cv2.FONT_HERSHEY_SIMPLEX, 0.6, (255, 255, 255), 1)
                    
#                     # Word wrap for long sentences
#                     sentence_words = gesture_sentence.split()
#                     line_length = 40
#                     lines = []
#                     current_line = ""
                    
#                     for word in sentence_words:
#                         if len(current_line + word) <= line_length:
#                             current_line += word + " "
#                         else:
#                             lines.append(current_line.strip())
#                             current_line = word + " "
                    
#                     if current_line:
#                         lines.append(current_line.strip())
                    
#                     for i, line in enumerate(lines[-3:]):
#                         cv2.putText(processed_frame, line, 
#                                    (20, 95 + i * 20), cv2.FONT_HERSHEY_SIMPLEX, 0.5, (255, 255, 255), 1)
                    
#                     frame = processed_frame
#                 except Exception as e:
#                     print(f"❌ Error processing frame: {e}")
            
#             # Encode frame as JPEG
#             ret, buffer = cv2.imencode('.jpg', frame)
#             frame = buffer.tobytes()
            
#             yield (b'--frame\r\n'
#                    b'Content-Type: image/jpeg\r\n\r\n' + frame + b'\r\n')
                   
#         except Exception as e:
#             print(f"❌ Error in video stream: {e}")
#             break

# def stop_gesture_recognition():
#     """Stop gesture recognition and release resources"""
#     global is_camera_running, camera, gesture_thread
    
#     print("🛑 Stopping gesture recognition...")
#     is_camera_running = False
    
#     # Wait a bit for threads to stop
#     time.sleep(1)
    
#     if camera:
#         camera.release()
#         camera = None
#         print("✅ Camera released")
    
#     gesture_thread = None

# # -------------------- Flask Routes --------------------

# @app.route('/')
# def index():
#     return render_template('index.html', gesture_available=gesture_recognition_available)

# @app.route('/translate', methods=['POST'])
# def translate_text():
#     try:
#         data = request.json
#         text = data.get('text', '').strip()
#         language = data.get('language', 'asl')
        
#         if not text:
#             return jsonify({
#                 'success': False,
#                 'error': 'No text provided'
#             })
        
#         if language not in SIGN_LANGUAGES:
#             language = DEFAULT_LANGUAGE
            
#         success = text_to_sign(text, language)
        
#         if success and os.path.exists(STATIC_VIDEO_PATH):
#             return jsonify({
#                 'success': True,
#                 'input': text,
#                 'language': language,
#                 'message': f'Sign language video created for: {text} ({language.upper()})',
#                 'video_url': f'/video?t={os.path.getmtime(STATIC_VIDEO_PATH)}'
#             })
#         else:
#             return jsonify({
#                 'success': False,
#                 'error': f'Could not generate {language.upper()} sign language video. Please try a different word.'
#             })
            
#     except Exception as e:
#         return jsonify({
#             'success': False,
#             'error': str(e)
#         })

# @app.route('/video')
# def serve_video():
#     """Serve the generated text-to-sign video file"""
#     try:
#         if os.path.exists(STATIC_VIDEO_PATH):
#             return send_file(STATIC_VIDEO_PATH, as_attachment=False, mimetype='video/mp4')
#         else:
#             return jsonify({
#                 'success': False,
#                 'error': 'Video not found'
#             }), 404
#     except Exception as e:
#         return jsonify({
#             'success': False,
#             'error': str(e)
#         }), 500

# # -------------------- Gesture Recognition Routes --------------------

# @app.route('/start_gesture_recognition')
# def start_gesture_recognition():
#     """Start the gesture recognition system"""
#     global gesture_sentence, gesture_thread, is_camera_running
    
#     print("🎯 Starting gesture recognition...")
    
#     if not gesture_recognition_available:
#         return jsonify({
#             'success': False,
#             'error': 'Gesture recognition is unavailable.'
#         })
    
#     # Stop any existing camera session
#     if is_camera_running:
#         stop_gesture_recognition()
#         time.sleep(1)
    
#     try:
#         success = init_gesture_recognition()
#         if success:
#             # Reset sentence
#             gesture_sentence = ""
            
#             # Start gesture recognition in background thread
#             gesture_thread = threading.Thread(target=update_gesture_recognition)
#             gesture_thread.daemon = True
#             gesture_thread.start()
            
#             return jsonify({
#                 'success': True,
#                 'message': 'Gesture recognition started successfully'
#             })
#         else:
#             return jsonify({
#                 'success': False,
#                 'error': 'Failed to initialize camera. Please check if camera is available.'
#             })
#     except Exception as e:
#         print(f"❌ Error starting gesture recognition: {e}")
#         return jsonify({
#             'success': False,
#             'error': f'Error starting gesture recognition: {str(e)}'
#         })

# @app.route('/stop_gesture_recognition')
# def stop_gesture_recognition_route():
#     """Stop the gesture recognition system"""
#     stop_gesture_recognition()
#     return jsonify({
#         'success': True,
#         'message': 'Gesture recognition stopped'
#     })

# @app.route('/video_feed')
# def video_feed():
#     """Video streaming route for gesture recognition"""
#     if not is_camera_running:
#         return "Camera not running", 400
#     return Response(generate_frames(), 
#                    mimetype='multipart/x-mixed-replace; boundary=frame')

# @app.route('/get_gesture_data')
# def get_gesture_data():
#     """Get current gesture and sentence data"""
#     return jsonify({
#         'current_gesture': current_gesture,
#         'sentence': gesture_sentence.strip(),
#         'gesture_available': gesture_recognition_available,
#         'camera_running': is_camera_running
#     })

# @app.route('/clear_gesture_sentence')
# def clear_gesture_sentence():
#     """Clear the recognized sentence"""
#     global gesture_sentence
#     gesture_sentence = ""
#     return jsonify({
#         'success': True,
#         'message': 'Sentence cleared'
#     })

# @app.route('/debug')
# def debug():
#     """Debug endpoint to check paths and available signs"""
#     debug_info = {
#         'base_dir': BASE_DIR,
#         'available_languages': list(SIGN_LANGUAGES.keys()),
#         'current_working_dir': os.getcwd(),
#         'gesture_recognition_available': gesture_recognition_available,
#         'gesture_recognition_initialized': gesture_recognizer is not None,
#         'camera_running': is_camera_running,
#         'current_gesture': current_gesture,
#         'gesture_sentence': gesture_sentence
#     }
    
#     for lang in SIGN_LANGUAGES:
#         signs_path = get_signs_path(lang)
#         debug_info[f'signs_path_{lang}'] = signs_path
#         debug_info[f'signs_exists_{lang}'] = os.path.exists(signs_path)
#         debug_info[f'available_signs_{lang}'] = get_words_in_database(lang)
    
#     return jsonify(debug_info)

# if __name__ == '__main__':
#     # Create necessary directories
#     os.makedirs(os.path.dirname(STATIC_VIDEO_PATH), exist_ok=True)
    
#     print("🚀 Starting Flask app...")
#     print(f"📁 Available sign languages: {list(SIGN_LANGUAGES.keys())}")
#     print(f"🎯 Gesture recognition available: {gesture_recognition_available}")
    
#     app.run(port=5001, debug=True)

# # v3-trying old code
# from flask import Flask, render_template, request, jsonify, send_file, Response
# import sys
# import os
# import nltk
# import re
# import time
# import threading
# from nltk.tokenize import word_tokenize
# from difflib import SequenceMatcher
# from moviepy import VideoFileClip, concatenate_videoclips

# # Add your existing Python module to path
# sys.path.append(os.path.dirname(__file__))

# app = Flask(__name__)

# # Make sure punkt is available
# try:
#     nltk.data.find("tokenizers/punkt")
# except LookupError:
#     nltk.download("punkt")

# # CONSTANTS
# BASE_DIR = os.path.dirname(os.path.abspath(__file__))
# SIGN_LANGUAGES = {
#     "asl": "signs",           # American Sign Language
#     "bsl": "signs_bsl",       # British Sign Language  
#     "isl": "signs_isl"        # Indian Sign Language
# }
# DEFAULT_LANGUAGE = "asl"
# STATIC_VIDEO_PATH = os.path.join("static", "output_video.mp4")
# SIMILARITY_RATIO = 0.9

# print(f"📁 Available sign languages: {list(SIGN_LANGUAGES.keys())}")

# # Global variables for gesture recognition
# gesture_recognizer = None
# camera = None
# is_camera_running = False
# current_gesture = "No hand detected"
# gesture_sentence = ""
# last_gesture_time = time.time()
# gesture_recognition_available = False
# gesture_thread = None

# # Try to import gesture recognition dependencies
# try:
#     import cv2
#     print("✅ OpenCV imported successfully")
    
#     # Try to import gesture_recognition module
#     try:
#         from gesture_recognition import GestureRecognizer
#         print("✅ GestureRecognizer imported successfully")
#         gesture_recognition_available = True
#     except ImportError as e:
#         print(f"❌ Failed to import GestureRecognizer: {e}")
#     except Exception as e:
#         print(f"❌ Error importing GestureRecognizer: {e}")
        
# except ImportError as e:
#     print(f"❌ OpenCV import failed: {e}")
# except Exception as e:
#     print(f"❌ Error loading dependencies: {e}")

# # -------------------- Text to Sign Functions --------------------

# def get_signs_path(language):
#     """Get the path for the selected sign language."""
#     folder_name = SIGN_LANGUAGES.get(language, SIGN_LANGUAGES[DEFAULT_LANGUAGE])
#     return os.path.join(BASE_DIR, folder_name)

# def get_words_in_database(language):
#     """List all available signs for the selected language."""
#     signs_path = get_signs_path(language)
    
#     if not os.path.exists(signs_path):
#         return []
    
#     vids = [f for f in os.listdir(signs_path) if f.endswith(".mp4")]
#     vid_names = [v[:-4].lower() for v in vids]
#     return vid_names

# def similar(a, b):
#     """Return similarity score between two strings."""
#     return SequenceMatcher(None, a, b).ratio()

# def find_in_db(w, language):
#     """Find the closest match for a word or phrase in the signs database."""
#     phrase_match = f"{w.replace(' ', '_')}".lower()
#     available_signs = get_words_in_database(language)
    
#     if phrase_match in available_signs:
#         return phrase_match
    
#     best_score = -1.0
#     best_vid_name = None
#     for v in available_signs:
#         s = similar(w, v)
#         if s > best_score:
#             best_score = s
#             best_vid_name = v
    
#     if best_score >= SIMILARITY_RATIO:
#         return best_vid_name
#     return None

# def spell_word(word, language):
#     """Spell a word letter by letter if full sign not available."""
#     available_signs = get_words_in_database(language)
#     spelled = []
#     for ch in word:
#         if ch in available_signs:
#             spelled.append(ch)
#         else:
#             return None
#     return spelled

# def merge_signs(sign_sequence, language, output_path=STATIC_VIDEO_PATH):
#     """Concatenate video clips using MoviePy and export final video."""
#     clips = []
#     signs_path = get_signs_path(language)
    
#     for sign in sign_sequence:
#         sign_path = os.path.join(signs_path, f"{sign}.mp4")
#         if os.path.exists(sign_path):
#             try:
#                 clip = VideoFileClip(sign_path, audio=False)
#                 clip = clip.resized(height=240)
#                 clip = clip.without_audio()
#                 clips.append(clip)
#             except Exception as e:
#                 return False
#         else:
#             return False

#     if clips:
#         try:
#             final_clip = concatenate_videoclips(clips, method="compose")
#             os.makedirs(os.path.dirname(output_path), exist_ok=True)
#             final_clip.write_videofile(
#                 output_path, 
#                 codec="libx264", 
#                 audio=False,
#                 fps=24
#             )
#             for clip in clips:
#                 clip.close()
#             final_clip.close()
#             return True
#         except Exception as e:
#             return False
#     else:
#         return False

# def text_to_sign(text, language):
#     """Main function to convert text to sign language video"""
#     sanitized_text = re.sub(r"[^a-zA-Z\s]", "", text).lower()

#     phrase_mappings = {
#         "what is your name": "what_is_your_name",
#         "how are you": "how_are_you", 
#         "im great": "im_great",
#         "my name is": "my_name_is",
#         "good morning": "goodmorning"
#     }
    
#     if sanitized_text in phrase_mappings:
#         phrase_sign = phrase_mappings[sanitized_text]
#         success = merge_signs([phrase_sign], language)
#         return success
    
#     words = sanitized_text.split()
#     final_sequence = []

#     for w in words:
#         db_match = find_in_db(w, language)
#         if db_match:
#             final_sequence.append(db_match)
#         else:
#             spelled = spell_word(w, language)
#             if spelled:
#                 final_sequence.extend(spelled)

#     if final_sequence:
#         success = merge_signs(final_sequence, language)
#         return success
#     else:
#         return False

# # -------------------- Sign to Text (Gesture Recognition) Functions --------------------

# def init_gesture_recognition():
#     """Initialize gesture recognition system"""
#     global gesture_recognizer, camera, is_camera_running, gesture_recognition_available
    
#     if not gesture_recognition_available:
#         return False
        
#     try:
#         print("🔄 Initializing GestureRecognizer...")
#         gesture_recognizer = GestureRecognizer()
#         if not gesture_recognizer.is_model_loaded():
#             print("❌ Gesture recognizer model not loaded")
#             return False
            
#         print("🔄 Initializing camera...")
#         camera = cv2.VideoCapture(0)
#         if not camera.isOpened():
#             print("❌ Failed to open camera")
#             return False
            
#         camera.set(cv2.CAP_PROP_FRAME_WIDTH, 640)
#         camera.set(cv2.CAP_PROP_FRAME_HEIGHT, 480)
#         is_camera_running = True
#         print("✅ Camera initialized successfully")
#         return True
        
#     except Exception as e:
#         print(f"❌ Failed to initialize gesture recognition: {e}")
#         return False

# def update_gesture_recognition():
#     """Update gesture recognition in a separate thread"""
#     global current_gesture, gesture_sentence, last_gesture_time, is_camera_running
    
#     print("🔄 Starting gesture recognition thread...")
    
#     while is_camera_running and gesture_recognition_available:
#         try:
#             if camera and gesture_recognizer and is_camera_running:
#                 ret, frame = camera.read()
#                 if ret:
#                     frame = cv2.flip(frame, 1)
#                     processed_frame, detected_gesture = gesture_recognizer.recognize_gesture(frame)
#                     current_gesture = detected_gesture
                    
#                     # Add to sentence logic - only add valid gestures
#                     current_time = time.time()
#                     if (detected_gesture not in ["No hand detected", "Unknown"] and 
#                         current_time - last_gesture_time > 2.0):
                        
#                         gesture_sentence += detected_gesture + " "
#                         last_gesture_time = current_time
#                         print(f"📝 Added to sentence: {detected_gesture}")
#                 else:
#                     time.sleep(0.1)
#             else:
#                 time.sleep(0.1)
#         except Exception as e:
#             print(f"❌ Error in gesture recognition thread: {e}")
#             time.sleep(0.1)

# def generate_frames():
#     """Generate video frames for streaming"""
#     global camera, is_camera_running
    
#     print("🎥 Starting video stream...")
    
#     frame_skip = 2  # Process every 3rd frame for performance
#     frame_counter = 0
    
#     while is_camera_running and camera:
#         try:
#             ret, frame = camera.read()
#             if not ret:
#                 break
                
#             frame = cv2.flip(frame, 1)
#             frame_counter += 1
            
#             # Create a clean frame for display (without gesture recognition overlay)
#             display_frame = frame.copy()
            
#             # Only process every 3rd frame for performance
#             if frame_counter % frame_skip == 0 and gesture_recognizer:
#                 processed_frame, _ = gesture_recognizer.recognize_gesture(frame)
#                 # We get the gesture info but don't use the processed_frame for display
#                 # to avoid overlapping text
            
#             # Add our own clean overlay (no overlapping text)
#             height, width = display_frame.shape[:2]
            
#             # Create semi-transparent overlay for text
#             overlay = display_frame.copy()
#             cv2.rectangle(overlay, (10, 10), (width - 10, 120), (0, 0, 0), -1)
#             cv2.rectangle(overlay, (10, height - 150), (width - 10, height - 10), (0, 0, 0), -1)
            
#             # Blend overlay with frame
#             display_frame = cv2.addWeighted(display_frame, 0.7, overlay, 0.3, 0)
            
#             # Display current gesture (clean, no overlap)
#             cv2.putText(display_frame, f"Current Gesture: {current_gesture}", 
#                        (20, 40), cv2.FONT_HERSHEY_SIMPLEX, 0.8, (0, 255, 0), 2)
            
#             # Display sentence
#             cv2.putText(display_frame, "Recognized Text:", 
#                        (20, 70), cv2.FONT_HERSHEY_SIMPLEX, 0.6, (255, 255, 255), 1)
            
#             # Word wrap for long sentences
#             sentence_words = gesture_sentence.split()
#             line_length = 40
#             lines = []
#             current_line = ""
            
#             for word in sentence_words:
#                 if len(current_line + word) <= line_length:
#                     current_line += word + " "
#                 else:
#                     lines.append(current_line.strip())
#                     current_line = word + " "
            
#             if current_line:
#                 lines.append(current_line.strip())
            
#             for i, line in enumerate(lines[-3:]):
#                 cv2.putText(display_frame, line, 
#                            (20, 95 + i * 20), cv2.FONT_HERSHEY_SIMPLEX, 0.5, (255, 255, 255), 1)
            
#             # Display instructions
#             cv2.putText(display_frame, "Hold gesture for 2 seconds to add to text", 
#                        (20, height - 120), cv2.FONT_HERSHEY_SIMPLEX, 0.5, (255, 255, 0), 1)
            
#             # Encode frame as JPEG
#             ret, buffer = cv2.imencode('.jpg', display_frame, [cv2.IMWRITE_JPEG_QUALITY, 80])
#             frame_bytes = buffer.tobytes()
            
#             yield (b'--frame\r\n'
#                    b'Content-Type: image/jpeg\r\n\r\n' + frame_bytes + b'\r\n')
                   
#         except Exception as e:
#             print(f"❌ Error in video stream: {e}")
#             break

# def stop_gesture_recognition():
#     """Stop gesture recognition and release resources"""
#     global is_camera_running, camera, gesture_thread
    
#     print("🛑 Stopping gesture recognition...")
#     is_camera_running = False
    
#     # Wait a bit for threads to stop
#     time.sleep(1)
    
#     if camera:
#         camera.release()
#         camera = None
#         print("✅ Camera released")
    
#     gesture_thread = None

# # -------------------- Flask Routes --------------------

# @app.route('/')
# def index():
#     return render_template('index.html', gesture_available=gesture_recognition_available)

# @app.route('/translate', methods=['POST'])
# def translate_text():
#     try:
#         data = request.json
#         text = data.get('text', '').strip()
#         language = data.get('language', 'asl')
        
#         if not text:
#             return jsonify({
#                 'success': False,
#                 'error': 'No text provided'
#             })
        
#         if language not in SIGN_LANGUAGES:
#             language = DEFAULT_LANGUAGE
            
#         success = text_to_sign(text, language)
        
#         if success and os.path.exists(STATIC_VIDEO_PATH):
#             return jsonify({
#                 'success': True,
#                 'input': text,
#                 'language': language,
#                 'message': f'Sign language video created for: {text} ({language.upper()})',
#                 'video_url': f'/video?t={os.path.getmtime(STATIC_VIDEO_PATH)}'
#             })
#         else:
#             return jsonify({
#                 'success': False,
#                 'error': f'Could not generate {language.upper()} sign language video. Please try a different word.'
#             })
            
#     except Exception as e:
#         return jsonify({
#             'success': False,
#             'error': str(e)
#         })

# @app.route('/video')
# def serve_video():
#     """Serve the generated text-to-sign video file"""
#     try:
#         if os.path.exists(STATIC_VIDEO_PATH):
#             return send_file(STATIC_VIDEO_PATH, as_attachment=False, mimetype='video/mp4')
#         else:
#             return jsonify({
#                 'success': False,
#                 'error': 'Video not found'
#             }), 404
#     except Exception as e:
#         return jsonify({
#             'success': False,
#             'error': str(e)
#         }), 500

# # -------------------- Gesture Recognition Routes --------------------

# @app.route('/start_gesture_recognition')
# def start_gesture_recognition():
#     """Start the gesture recognition system"""
#     global gesture_sentence, gesture_thread, is_camera_running
    
#     print("🎯 Starting gesture recognition...")
    
#     if not gesture_recognition_available:
#         return jsonify({
#             'success': False,
#             'error': 'Gesture recognition is unavailable.'
#         })
    
#     # Stop any existing camera session
#     if is_camera_running:
#         stop_gesture_recognition()
#         time.sleep(1)
    
#     try:
#         success = init_gesture_recognition()
#         if success:
#             # Reset sentence
#             gesture_sentence = ""
            
#             # Start gesture recognition in background thread
#             gesture_thread = threading.Thread(target=update_gesture_recognition)
#             gesture_thread.daemon = True
#             gesture_thread.start()
            
#             return jsonify({
#                 'success': True,
#                 'message': 'Gesture recognition started successfully'
#             })
#         else:
#             return jsonify({
#                 'success': False,
#                 'error': 'Failed to initialize camera. Please check if camera is available.'
#             })
#     except Exception as e:
#         print(f"❌ Error starting gesture recognition: {e}")
#         return jsonify({
#             'success': False,
#             'error': f'Error starting gesture recognition: {str(e)}'
#         })

# @app.route('/stop_gesture_recognition')
# def stop_gesture_recognition_route():
#     """Stop the gesture recognition system"""
#     stop_gesture_recognition()
#     return jsonify({
#         'success': True,
#         'message': 'Gesture recognition stopped'
#     })

# @app.route('/video_feed')
# def video_feed():
#     """Video streaming route for gesture recognition"""
#     if not is_camera_running:
#         return "Camera not running", 400
#     return Response(generate_frames(), 
#                    mimetype='multipart/x-mixed-replace; boundary=frame')

# @app.route('/get_gesture_data')
# def get_gesture_data():
#     """Get current gesture and sentence data"""
#     return jsonify({
#         'current_gesture': current_gesture,
#         'sentence': gesture_sentence.strip(),
#         'gesture_available': gesture_recognition_available,
#         'camera_running': is_camera_running
#     })

# @app.route('/clear_gesture_sentence')
# def clear_gesture_sentence():
#     """Clear the recognized sentence"""
#     global gesture_sentence
#     gesture_sentence = ""
#     return jsonify({
#         'success': True,
#         'message': 'Sentence cleared'
#     })

# @app.route('/debug')
# def debug():
#     """Debug endpoint to check paths and available signs"""
#     debug_info = {
#         'base_dir': BASE_DIR,
#         'available_languages': list(SIGN_LANGUAGES.keys()),
#         'current_working_dir': os.getcwd(),
#         'gesture_recognition_available': gesture_recognition_available,
#         'gesture_recognition_initialized': gesture_recognizer is not None,
#         'camera_running': is_camera_running,
#         'current_gesture': current_gesture,
#         'gesture_sentence': gesture_sentence
#     }
    
#     for lang in SIGN_LANGUAGES:
#         signs_path = get_signs_path(lang)
#         debug_info[f'signs_path_{lang}'] = signs_path
#         debug_info[f'signs_exists_{lang}'] = os.path.exists(signs_path)
#         debug_info[f'available_signs_{lang}'] = get_words_in_database(lang)
    
#     return jsonify(debug_info)

# if __name__ == '__main__':
#     # Create necessary directories
#     os.makedirs(os.path.dirname(STATIC_VIDEO_PATH), exist_ok=True)
    
#     print("🚀 Starting Flask app...")
#     print(f"📁 Available sign languages: {list(SIGN_LANGUAGES.keys())}")
#     print(f"🎯 Gesture recognition available: {gesture_recognition_available}")
    
#     app.run(port=5001, debug=True)

# v4-trying old code(cam doesn't work but texttosign works) (is v1)
# from flask import Flask, render_template, request, jsonify, send_file, Response
# import sys
# import os
# import nltk
# import re
# import cv2
# import time
# import threading
# from nltk.tokenize import word_tokenize
# from difflib import SequenceMatcher
# from moviepy import VideoFileClip, concatenate_videoclips

# # Add your existing Python module to path
# sys.path.append(os.path.dirname(__file__))

# app = Flask(__name__)

# # Make sure punkt is available
# try:
#     nltk.data.find("tokenizers/punkt")
# except LookupError:
#     nltk.download("punkt")

# # CONSTANTS
# BASE_DIR = os.path.dirname(os.path.abspath(__file__))
# SIGN_LANGUAGES = {
#     "asl": "signs",           # American Sign Language
#     "bsl": "signs_bsl",       # British Sign Language  
#     "isl": "signs_isl"        # Indian Sign Language
# }
# DEFAULT_LANGUAGE = "asl"
# STATIC_VIDEO_PATH = os.path.join("static", "output_video.mp4")
# SIMILARITY_RATIO = 0.9

# print(f"📁 Available sign languages: {list(SIGN_LANGUAGES.keys())}")

# # Global variables for gesture recognition
# gesture_recognizer = None
# camera = None
# is_camera_running = False
# current_gesture = "No gesture detected"
# gesture_sentence = ""
# last_gesture_time = time.time()

# # -------------------- Text to Sign Functions --------------------

# def get_signs_path(language):
#     """Get the path for the selected sign language."""
#     folder_name = SIGN_LANGUAGES.get(language, SIGN_LANGUAGES[DEFAULT_LANGUAGE])
#     return os.path.join(BASE_DIR, folder_name)

# def get_words_in_database(language):
#     """List all available signs for the selected language."""
#     signs_path = get_signs_path(language)
#     print(f"🔍 Looking for signs in: {signs_path} for language: {language}")
    
#     if not os.path.exists(signs_path):
#         print(f"❌ Signs directory does not exist: {signs_path}")
#         return []
    
#     vids = [f for f in os.listdir(signs_path) if f.endswith(".mp4")]
#     vid_names = [v[:-4].lower() for v in vids]
#     print(f"📹 Found {len(vid_names)} sign videos for {language}: {vid_names}")
#     return vid_names

# def similar(a, b):
#     """Return similarity score between two strings."""
#     return SequenceMatcher(None, a, b).ratio()

# def find_in_db(w, language):
#     """Find the closest match for a word or phrase in the signs database."""
#     # Try to find a direct match for the phrase
#     phrase_match = f"{w.replace(' ', '_')}".lower()
#     available_signs = get_words_in_database(language)
    
#     if phrase_match in available_signs:
#         return phrase_match
    
#     # If no direct match, fallback to individual word matching
#     best_score = -1.0
#     best_vid_name = None
#     for v in available_signs:
#         s = similar(w, v)
#         if s > best_score:
#             best_score = s
#             best_vid_name = v
    
#     if best_score >= SIMILARITY_RATIO:
#         return best_vid_name
#     return None

# def spell_word(word, language):
#     """Spell a word letter by letter if full sign not available."""
#     available_signs = get_words_in_database(language)
#     spelled = []
#     for ch in word:
#         if ch in available_signs:
#             spelled.append(ch)
#         else:
#             print(f"⚠️ Missing letter: {ch}, cannot fully spell '{word}'")
#             return None
#     return spelled

# def merge_signs(sign_sequence, language, output_path=STATIC_VIDEO_PATH):
#     """Concatenate video clips using MoviePy and export final video."""
#     clips = []
#     signs_path = get_signs_path(language)
    
#     for sign in sign_sequence:
#         sign_path = os.path.join(signs_path, f"{sign}.mp4")
#         if os.path.exists(sign_path):
#             try:
#                 clip = VideoFileClip(sign_path, audio=False)
#                 # Resize to consistent size
#                 clip = clip.resized(height=240)
#                 clip = clip.without_audio()
#                 clips.append(clip)
#                 print(f"✅ Loaded: {sign} for {language}")
#             except Exception as e:
#                 print(f"❌ Error loading clip {sign_path}: {e}")
#                 return False
#         else:
#             print(f"⚠️ Missing file: {sign_path}")
#             return False

#     if clips:
#         try:
#             print(f"🎞️ Merging {len(clips)} clips for {language}...")
#             final_clip = concatenate_videoclips(clips, method="compose")
#             # Ensure output directory exists
#             os.makedirs(os.path.dirname(output_path), exist_ok=True)
#             # Write the video file
#             final_clip.write_videofile(
#                 output_path, 
#                 codec="libx264", 
#                 audio=False,
#                 fps=24
#             )
#             # Close clips to free memory
#             for clip in clips:
#                 clip.close()
#             final_clip.close()
#             print(f"✅ Output saved to: {output_path}")
#             return True
#         except Exception as e:
#             print(f"❌ Error merging clips: {e}")
#             return False
#     else:
#         print("❌ No clips to merge.")
#         return False

# def text_to_sign(text, language):
#     """Main function to convert text to sign language video"""
#     print(f"🎯 Starting translation for: '{text}' in {language}")
    
#     # Sanitize the input
#     sanitized_text = re.sub(r"[^a-zA-Z\s]", "", text).lower()
#     print(f"🧹 Sanitized Input: '{sanitized_text}'")

#     # Check for direct phrase matches first
#     phrase_mappings = {
#         "what is your name": "what_is_your_name",
#         "how are you": "how_are_you", 
#         "im great": "im_great",
#         "my name is": "my_name_is",
#         "good morning": "goodmorning"
#     }
    
#     if sanitized_text in phrase_mappings:
#         phrase_sign = phrase_mappings[sanitized_text]
#         print(f"✅ Found phrase mapping: '{sanitized_text}' -> '{phrase_sign}'")
#         success = merge_signs([phrase_sign], language)
#         return success
    
#     # Word-by-word processing for other text
#     words = sanitized_text.split()
#     final_sequence = []

#     # Process each word
#     for w in words:
#         db_match = find_in_db(w, language)
#         if db_match:
#             print(f"✅ '{w}' found in database as '{db_match}'")
#             final_sequence.append(db_match)
#         else:
#             print(f"❌ '{w}' not found in database, trying to spell it...")
#             spelled = spell_word(w, language)
#             if spelled:
#                 print(f"🔤 '{w}' → spelling as: {spelled}")
#                 final_sequence.extend(spelled)
#             else:
#                 print(f"❌ Cannot represent '{w}', skipping...")

#     print(f"📋 Final sequence for {language}: {final_sequence}")
    
#     if final_sequence:
#         success = merge_signs(final_sequence, language)
#         return success
#     else:
#         print("❌ No matching or spellable words found.")
#         return False

# # -------------------- Sign to Text (Gesture Recognition) Functions --------------------

# def init_gesture_recognition():
#     """Initialize gesture recognition system"""
#     global gesture_recognizer, camera, is_camera_running
    
#     try:
#         from gesture_recognition import GestureRecognizer
#         gesture_recognizer = GestureRecognizer()
#         camera = cv2.VideoCapture(0)
#         camera.set(cv2.CAP_PROP_FRAME_WIDTH, 640)
#         camera.set(cv2.CAP_PROP_FRAME_HEIGHT, 480)
#         is_camera_running = True
#         print("✅ Gesture recognition initialized successfully")
#         return True
#     except Exception as e:
#         print(f"❌ Failed to initialize gesture recognition: {e}")
#         return False

# def update_gesture_recognition():
#     """Update gesture recognition in a separate thread"""
#     global current_gesture, gesture_sentence, last_gesture_time, is_camera_running
    
#     while is_camera_running:
#         if camera and gesture_recognizer:
#             ret, frame = camera.read()
#             if ret:
#                 frame = cv2.flip(frame, 1)
#                 processed_frame, detected_gesture = gesture_recognizer.recognize_gesture(frame)
#                 current_gesture = detected_gesture
                
#                 # Add to sentence logic
#                 current_time = time.time()
#                 if (detected_gesture != current_gesture or 
#                     current_time - last_gesture_time > 2.0):
                    
#                     if detected_gesture not in ["No hand detected", "Unknown"]:
#                         gesture_sentence += detected_gesture + " "
#                         last_gesture_time = current_time

# def generate_frames():
#     """Generate video frames for streaming"""
#     global camera, gesture_recognizer, is_camera_running
    
#     while is_camera_running and camera:
#         ret, frame = camera.read()
#         if not ret:
#             break
            
#         frame = cv2.flip(frame, 1)
        
#         # Process frame with gesture recognition
#         if gesture_recognizer:
#             processed_frame, _ = gesture_recognizer.recognize_gesture(frame)
            
#             # Add text overlay
#             height, width = processed_frame.shape[:2]
            
#             # Create overlay for text
#             overlay = processed_frame.copy()
#             cv2.rectangle(overlay, (10, 10), (width - 10, 120), (0, 0, 0), -1)
#             cv2.rectangle(overlay, (10, height - 150), (width - 10, height - 10), (0, 0, 0), -1)
            
#             # Blend overlay with frame
#             processed_frame = cv2.addWeighted(processed_frame, 0.7, overlay, 0.3, 0)
            
#             # Display current gesture
#             cv2.putText(processed_frame, f"Current Gesture: {current_gesture}", 
#                        (20, 40), cv2.FONT_HERSHEY_SIMPLEX, 0.8, (0, 255, 0), 2)
            
#             # Display sentence
#             cv2.putText(processed_frame, "Recognized Text:", 
#                        (20, 70), cv2.FONT_HERSHEY_SIMPLEX, 0.6, (255, 255, 255), 1)
            
#             # Word wrap for long sentences
#             sentence_words = gesture_sentence.split()
#             line_length = 40
#             lines = []
#             current_line = ""
            
#             for word in sentence_words:
#                 if len(current_line + word) <= line_length:
#                     current_line += word + " "
#                 else:
#                     lines.append(current_line.strip())
#                     current_line = word + " "
            
#             if current_line:
#                 lines.append(current_line.strip())
            
#             for i, line in enumerate(lines[-3:]):  # Show last 3 lines
#                 cv2.putText(processed_frame, line, 
#                            (20, 95 + i * 20), cv2.FONT_HERSHEY_SIMPLEX, 0.5, (255, 255, 255), 1)
            
#             # Display instructions
#             cv2.putText(processed_frame, "Hold gesture for 2 seconds to add to text", 
#                        (20, height - 120), cv2.FONT_HERSHEY_SIMPLEX, 0.5, (255, 255, 0), 1)
            
#             frame = processed_frame
        
#         # Encode frame as JPEG
#         ret, buffer = cv2.imencode('.jpg', frame)
#         frame = buffer.tobytes()
        
#         yield (b'--frame\r\n'
#                b'Content-Type: image/jpeg\r\n\r\n' + frame + b'\r\n')

# def stop_gesture_recognition():
#     """Stop gesture recognition and release resources"""
#     global is_camera_running, camera
    
#     is_camera_running = False
#     if camera:
#         camera.release()
#     cv2.destroyAllWindows()

# # -------------------- Flask Routes --------------------

# @app.route('/')
# def index():
#     return render_template('index.html')

# @app.route('/translate', methods=['POST'])
# def translate_text():
#     try:
#         data = request.json
#         text = data.get('text', '').strip()
#         language = data.get('language', 'asl')
        
#         if not text:
#             return jsonify({
#                 'success': False,
#                 'error': 'No text provided'
#             })
        
#         if language not in SIGN_LANGUAGES:
#             language = DEFAULT_LANGUAGE
            
#         print(f"📥 Received text to translate: '{text}' in {language}")
        
#         success = text_to_sign(text, language)
        
#         if success and os.path.exists(STATIC_VIDEO_PATH):
#             return jsonify({
#                 'success': True,
#                 'input': text,
#                 'language': language,
#                 'message': f'Sign language video created for: {text} ({language.upper()})',
#                 'video_url': f'/video?t={os.path.getmtime(STATIC_VIDEO_PATH)}'
#             })
#         else:
#             return jsonify({
#                 'success': False,
#                 'error': f'Could not generate {language.upper()} sign language video. Please try a different word.'
#             })
            
#     except Exception as e:
#         print(f"❌ Route error: {e}")
#         return jsonify({
#             'success': False,
#             'error': str(e)
#         })

# @app.route('/video')
# def serve_video():
#     """Serve the generated text-to-sign video file"""
#     try:
#         if os.path.exists(STATIC_VIDEO_PATH):
#             return send_file(STATIC_VIDEO_PATH, as_attachment=False, mimetype='video/mp4')
#         else:
#             return jsonify({
#                 'success': False,
#                 'error': 'Video not found'
#             }), 404
#     except Exception as e:
#         print(f"❌ Video serve error: {e}")
#         return jsonify({
#             'success': False,
#             'error': str(e)
#         }), 500

# # -------------------- Gesture Recognition Routes --------------------

# @app.route('/start_gesture_recognition')
# def start_gesture_recognition():
#     """Start the gesture recognition system"""
#     global gesture_sentence
    
#     try:
#         success = init_gesture_recognition()
#         if success:
#             # Start gesture recognition in background thread
#             thread = threading.Thread(target=update_gesture_recognition)
#             thread.daemon = True
#             thread.start()
            
#             gesture_sentence = ""  # Reset sentence
            
#             return jsonify({
#                 'success': True,
#                 'message': 'Gesture recognition started'
#             })
#         else:
#             return jsonify({
#                 'success': False,
#                 'error': 'Failed to initialize camera or gesture recognition'
#             })
#     except Exception as e:
#         return jsonify({
#             'success': False,
#             'error': str(e)
#         })

# @app.route('/stop_gesture_recognition')
# def stop_gesture_recognition_route():
#     """Stop the gesture recognition system"""
#     stop_gesture_recognition()
#     return jsonify({
#         'success': True,
#         'message': 'Gesture recognition stopped'
#     })

# @app.route('/video_feed')
# def video_feed():
#     """Video streaming route for gesture recognition"""
#     return Response(generate_frames(), 
#                    mimetype='multipart/x-mixed-replace; boundary=frame')

# @app.route('/get_gesture_data')
# def get_gesture_data():
#     """Get current gesture and sentence data"""
#     return jsonify({
#         'current_gesture': current_gesture,
#         'sentence': gesture_sentence.strip()
#     })

# @app.route('/clear_gesture_sentence')
# def clear_gesture_sentence():
#     """Clear the recognized sentence"""
#     global gesture_sentence
#     gesture_sentence = ""
#     return jsonify({
#         'success': True,
#         'message': 'Sentence cleared'
#     })

# @app.route('/debug')
# def debug():
#     """Debug endpoint to check paths and available signs"""
#     debug_info = {
#         'base_dir': BASE_DIR,
#         'available_languages': list(SIGN_LANGUAGES.keys()),
#         'current_working_dir': os.getcwd(),
#         'gesture_recognition_initialized': gesture_recognizer is not None,
#         'camera_running': is_camera_running
#     }
    
#     for lang in SIGN_LANGUAGES:
#         signs_path = get_signs_path(lang)
#         debug_info[f'signs_path_{lang}'] = signs_path
#         debug_info[f'signs_exists_{lang}'] = os.path.exists(signs_path)
#         debug_info[f'available_signs_{lang}'] = get_words_in_database(lang)
    
#     return jsonify(debug_info)

# @app.teardown_appcontext
# def close_camera(exception=None):
#     """Ensure camera is released when app closes"""
#     stop_gesture_recognition()

# if __name__ == '__main__':
#     # Create necessary directories
#     os.makedirs(os.path.dirname(STATIC_VIDEO_PATH), exist_ok=True)
    
#     print("🚀 Starting Flask app...")
#     print(f"📁 Available sign languages: {list(SIGN_LANGUAGES.keys())}")
    
#     for lang, folder in SIGN_LANGUAGES.items():
#         path = os.path.join(BASE_DIR, folder)
#         exists = os.path.exists(path)
#         print(f"📁 {lang.upper()} path: {path} - {'✅ Exists' if exists else '❌ Missing'}")
#         if exists:
#             signs = get_words_in_database(lang)
#             print(f"   📹 Available signs: {len(signs)}")
    
#     app.run(port=5001, debug=True)


# v5-trying to make signtotext work(camera opened but shut immediately i showed my hand)
# from flask import Flask, render_template, request, jsonify, send_file, Response
# import sys
# import os
# import nltk
# import re
# import cv2
# import time
# import threading
# from nltk.tokenize import word_tokenize
# from difflib import SequenceMatcher
# from moviepy import VideoFileClip, concatenate_videoclips

# # Add your existing Python module to path
# sys.path.append(os.path.dirname(__file__))

# app = Flask(__name__)

# # Make sure punkt is available
# try:
#     nltk.data.find("tokenizers/punkt")
# except LookupError:
#     nltk.download("punkt")

# # CONSTANTS
# BASE_DIR = os.path.dirname(os.path.abspath(__file__))
# SIGN_LANGUAGES = {
#     "asl": "signs",
#     "bsl": "signs_bsl",
#     "isl": "signs_isl"
# }
# DEFAULT_LANGUAGE = "asl"
# STATIC_VIDEO_PATH = os.path.join("static", "output_video.mp4")
# SIMILARITY_RATIO = 0.9

# print(f"📁 Available sign languages: {list(SIGN_LANGUAGES.keys())}")

# # Global variables for gesture recognition
# gesture_recognizer = None
# camera = None
# is_camera_running = False
# current_gesture = "No gesture detected"
# gesture_sentence = ""
# last_gesture_time = time.time()
# last_added_gesture = ""

# # -------------------- Text to Sign Functions (UNCHANGED) --------------------

# def get_signs_path(language):
#     """Get the path for the selected sign language."""
#     folder_name = SIGN_LANGUAGES.get(language, SIGN_LANGUAGES[DEFAULT_LANGUAGE])
#     return os.path.join(BASE_DIR, folder_name)

# def get_words_in_database(language):
#     """List all available signs for the selected language."""
#     signs_path = get_signs_path(language)
    
#     if not os.path.exists(signs_path):
#         return []
    
#     vids = [f for f in os.listdir(signs_path) if f.endswith(".mp4")]
#     vid_names = [v[:-4].lower() for v in vids]
#     return vid_names

# def similar(a, b):
#     """Return similarity score between two strings."""
#     return SequenceMatcher(None, a, b).ratio()

# def find_in_db(w, language):
#     """Find the closest match for a word or phrase in the signs database."""
#     phrase_match = f"{w.replace(' ', '_')}".lower()
#     available_signs = get_words_in_database(language)
    
#     if phrase_match in available_signs:
#         return phrase_match
    
#     best_score = -1.0
#     best_vid_name = None
#     for v in available_signs:
#         s = similar(w, v)
#         if s > best_score:
#             best_score = s
#             best_vid_name = v
    
#     if best_score >= SIMILARITY_RATIO:
#         return best_vid_name
#     return None

# def spell_word(word, language):
#     """Spell a word letter by letter if full sign not available."""
#     available_signs = get_words_in_database(language)
#     spelled = []
#     for ch in word:
#         if ch in available_signs:
#             spelled.append(ch)
#         else:
#             return None
#     return spelled

# def merge_signs(sign_sequence, language, output_path=STATIC_VIDEO_PATH):
#     """Concatenate video clips using MoviePy and export final video."""
#     clips = []
#     signs_path = get_signs_path(language)
    
#     for sign in sign_sequence:
#         sign_path = os.path.join(signs_path, f"{sign}.mp4")
#         if os.path.exists(sign_path):
#             try:
#                 clip = VideoFileClip(sign_path, audio=False)
#                 clip = clip.resized(height=240)
#                 clip = clip.without_audio()
#                 clips.append(clip)
#             except Exception as e:
#                 print(f"❌ Error loading clip {sign_path}: {e}")
#                 return False
#         else:
#             return False

#     if clips:
#         try:
#             final_clip = concatenate_videoclips(clips, method="compose")
#             os.makedirs(os.path.dirname(output_path), exist_ok=True)
#             final_clip.write_videofile(output_path, codec="libx264", audio=False, fps=24)
#             for clip in clips:
#                 clip.close()
#             final_clip.close()
#             return True
#         except Exception as e:
#             print(f"❌ Error merging clips: {e}")
#             return False
#     return False

# def text_to_sign(text, language):
#     """Main function to convert text to sign language video"""
#     sanitized_text = re.sub(r"[^a-zA-Z\s]", "", text).lower()
    
#     phrase_mappings = {
#         "what is your name": "what_is_your_name",
#         "how are you": "how_are_you",
#         "im great": "im_great",
#         "my name is": "my_name_is",
#         "good morning": "goodmorning"
#     }
    
#     if sanitized_text in phrase_mappings:
#         return merge_signs([phrase_mappings[sanitized_text]], language)
    
#     words = sanitized_text.split()
#     final_sequence = []

#     for w in words:
#         db_match = find_in_db(w, language)
#         if db_match:
#             final_sequence.append(db_match)
#         else:
#             spelled = spell_word(w, language)
#             if spelled:
#                 final_sequence.extend(spelled)
    
#     if final_sequence:
#         return merge_signs(final_sequence, language)
#     return False

# # -------------------- Sign to Text (FIXED Camera Access) --------------------

# def init_gesture_recognition():
#     """Initialize gesture recognition system"""
#     global gesture_recognizer, camera, is_camera_running
    
#     print("🔧 Initializing gesture recognition system...")
    
#     try:
#         # Stop any existing camera
#         if camera is not None:
#             print("🔄 Releasing existing camera...")
#             try:
#                 camera.release()
#             except:
#                 pass
#             time.sleep(1.0)  # Give camera more time to release
#             camera = None
        
#         # Import and create gesture recognizer
#         from gesture_recognition import GestureRecognizer
#         gesture_recognizer = GestureRecognizer()
        
#         # Initialize camera
#         print("📷 Opening camera...")
#         camera = cv2.VideoCapture(0, cv2.CAP_DSHOW)  # Use DirectShow on Windows
        
#         if not camera.isOpened():
#             print("❌ Failed to open camera with DirectShow, trying default...")
#             camera = cv2.VideoCapture(0)
            
#         if not camera.isOpened():
#             print("❌ Failed to open camera")
#             return False
            
#         camera.set(cv2.CAP_PROP_FRAME_WIDTH, 640)
#         camera.set(cv2.CAP_PROP_FRAME_HEIGHT, 480)
#         camera.set(cv2.CAP_PROP_BUFFERSIZE, 1)  # Minimize buffer
        
#         # Test camera multiple times
#         for i in range(5):
#             ret, frame = camera.read()
#             if ret:
#                 print(f"✅ Camera test {i+1}/5 successful")
#                 break
#             print(f"⚠️ Camera test {i+1}/5 failed, retrying...")
#             time.sleep(0.2)
        
#         if not ret:
#             print("❌ Failed to read from camera after 5 attempts")
#             camera.release()
#             camera = None
#             return False
        
#         is_camera_running = True
#         print("✅ Gesture recognition initialized successfully")
#         return True
        
#     except Exception as e:
#         print(f"❌ Failed to initialize gesture recognition: {e}")
#         import traceback
#         traceback.print_exc()
#         if camera:
#             camera.release()
#         camera = None
#         is_camera_running = False
#         return False

# def generate_frames():
#     """Generate video frames for streaming - SINGLE THREAD HANDLES EVERYTHING"""
#     global camera, gesture_recognizer, is_camera_running, current_gesture
#     global gesture_sentence, last_gesture_time, last_added_gesture
    
#     print("🎥 Starting frame generation...")
    
#     frame_count = 0
    
#     while is_camera_running:
#         try:
#             if not camera or not camera.isOpened():
#                 print("⚠️ Camera not available")
#                 time.sleep(0.5)
#                 continue
            
#             ret, frame = camera.read()
            
#             if not ret:
#                 print(f"⚠️ Failed to read frame {frame_count}")
#                 time.sleep(0.1)
#                 continue
            
#             frame_count += 1
#             frame = cv2.flip(frame, 1)
            
#             # Process frame with gesture recognition
#             if gesture_recognizer:
#                 try:
#                     processed_frame, detected_gesture = gesture_recognizer.recognize_gesture(frame)
                    
#                     # Update current gesture
#                     old_gesture = current_gesture
#                     current_gesture = detected_gesture
                    
#                     # Add to sentence logic (every 2 seconds)
#                     current_time = time.time()
#                     time_since_last = current_time - last_gesture_time
                    
#                     if (detected_gesture != last_added_gesture and 
#                         time_since_last > 2.0 and
#                         detected_gesture not in ["No hand detected", "Unknown", "Hand detected", "Error"]):
                        
#                         gesture_sentence += detected_gesture + " "
#                         last_added_gesture = detected_gesture
#                         last_gesture_time = current_time
#                         print(f"📝 Added gesture: {detected_gesture} (sentence: {gesture_sentence.strip()})")
                    
#                     # Add overlays
#                     height, width = processed_frame.shape[:2]
                    
#                     # Semi-transparent overlays
#                     overlay = processed_frame.copy()
#                     cv2.rectangle(overlay, (10, 10), (width - 10, 120), (0, 0, 0), -1)
#                     cv2.rectangle(overlay, (10, height - 80), (width - 10, height - 10), (0, 0, 0), -1)
#                     processed_frame = cv2.addWeighted(processed_frame, 0.7, overlay, 0.3, 0)
                    
#                     # Current gesture text
#                     cv2.putText(processed_frame, f"Gesture: {current_gesture}", 
#                                (20, 40), cv2.FONT_HERSHEY_SIMPLEX, 0.7, (0, 255, 0), 2)
                    
#                     # Recognized text
#                     cv2.putText(processed_frame, "Recognized:", 
#                                (20, 70), cv2.FONT_HERSHEY_SIMPLEX, 0.5, (255, 255, 255), 1)
                    
#                     # Display sentence (word-wrapped)
#                     words = gesture_sentence.split()
#                     line_length = 35
#                     lines = []
#                     current_line = ""
                    
#                     for word in words:
#                         if len(current_line + word) <= line_length:
#                             current_line += word + " "
#                         else:
#                             lines.append(current_line.strip())
#                             current_line = word + " "
#                     if current_line:
#                         lines.append(current_line.strip())
                    
#                     for i, line in enumerate(lines[-2:]):
#                         cv2.putText(processed_frame, line, 
#                                    (20, 95 + i * 20), cv2.FONT_HERSHEY_SIMPLEX, 0.4, (255, 255, 255), 1)
                    
#                     # Instructions
#                     cv2.putText(processed_frame, "Hold gesture for 2 seconds", 
#                                (20, height - 50), cv2.FONT_HERSHEY_SIMPLEX, 0.4, (255, 255, 0), 1)
                    
#                     frame = processed_frame
                    
#                 except Exception as e:
#                     print(f"❌ Error processing frame: {e}")
            
#             # Encode and yield frame
#             ret, buffer = cv2.imencode('.jpg', frame, [cv2.IMWRITE_JPEG_QUALITY, 85])
#             if not ret:
#                 continue
            
#             frame_bytes = buffer.tobytes()
#             yield (b'--frame\r\n'
#                    b'Content-Type: image/jpeg\r\n\r\n' + frame_bytes + b'\r\n')
            
#         except Exception as e:
#             print(f"❌ Error in frame generation: {e}")
#             time.sleep(0.1)
    
#     print("🛑 Frame generation stopped")

# def stop_gesture_recognition():
#     """Stop gesture recognition and release resources"""
#     global is_camera_running, camera
    
#     print("🔄 Stopping gesture recognition...")
#     is_camera_running = False
#     time.sleep(0.5)  # Give threads time to exit
    
#     if camera:
#         try:
#             camera.release()
#         except:
#             pass
#         camera = None
    
#     cv2.destroyAllWindows()
#     print("✅ Gesture recognition stopped")

# # -------------------- Flask Routes --------------------

# @app.route('/')
# def index():
#     return render_template('index.html')

# @app.route('/translate', methods=['POST'])
# def translate_text():
#     try:
#         data = request.json
#         text = data.get('text', '').strip()
#         language = data.get('language', 'asl')
        
#         if not text:
#             return jsonify({'success': False, 'error': 'No text provided'})
        
#         if language not in SIGN_LANGUAGES:
#             language = DEFAULT_LANGUAGE
        
#         success = text_to_sign(text, language)
        
#         if success and os.path.exists(STATIC_VIDEO_PATH):
#             return jsonify({
#                 'success': True,
#                 'input': text,
#                 'language': language,
#                 'message': f'Sign language video created for: {text}',
#                 'video_url': f'/video?t={os.path.getmtime(STATIC_VIDEO_PATH)}'
#             })
#         else:
#             return jsonify({
#                 'success': False,
#                 'error': f'Could not generate video'
#             })
#     except Exception as e:
#         return jsonify({'success': False, 'error': str(e)})

# @app.route('/video')
# def serve_video():
#     """Serve the generated video"""
#     try:
#         if os.path.exists(STATIC_VIDEO_PATH):
#             return send_file(STATIC_VIDEO_PATH, as_attachment=False, mimetype='video/mp4')
#         return jsonify({'success': False, 'error': 'Video not found'}), 404
#     except Exception as e:
#         return jsonify({'success': False, 'error': str(e)}), 500

# @app.route('/start_gesture_recognition')
# def start_gesture_recognition():
#     """Start gesture recognition"""
#     global gesture_sentence, last_added_gesture
    
#     try:
#         success = init_gesture_recognition()
#         if success:
#             gesture_sentence = ""
#             last_added_gesture = ""
#             return jsonify({'success': True, 'message': 'Camera started'})
#         else:
#             return jsonify({'success': False, 'error': 'Failed to initialize camera'})
#     except Exception as e:
#         print(f"❌ Error: {e}")
#         import traceback
#         traceback.print_exc()
#         return jsonify({'success': False, 'error': str(e)})

# @app.route('/stop_gesture_recognition')
# def stop_gesture_recognition_route():
#     """Stop gesture recognition"""
#     stop_gesture_recognition()
#     return jsonify({'success': True, 'message': 'Camera stopped'})

# @app.route('/video_feed')
# def video_feed():
#     """Video streaming route"""
#     return Response(generate_frames(), 
#                    mimetype='multipart/x-mixed-replace; boundary=frame')

# @app.route('/get_gesture_data')
# def get_gesture_data():
#     """Get current gesture and sentence"""
#     return jsonify({
#         'current_gesture': current_gesture,
#         'sentence': gesture_sentence.strip(),
#         'camera_running': is_camera_running
#     })

# @app.route('/clear_gesture_sentence')
# def clear_gesture_sentence():
#     """Clear sentence"""
#     global gesture_sentence, last_added_gesture
#     gesture_sentence = ""
#     last_added_gesture = ""
#     return jsonify({'success': True, 'message': 'Cleared'})

# @app.route('/debug')
# def debug():
#     """Debug info"""
#     return jsonify({
#         'gesture_recognizer_loaded': gesture_recognizer is not None,
#         'camera_running': is_camera_running,
#         'camera_exists': camera is not None,
#         'current_gesture': current_gesture
#     })

# if __name__ == '__main__':
#     os.makedirs(os.path.dirname(STATIC_VIDEO_PATH), exist_ok=True)
    
#     print("🚀 Starting Flask app...")
    
#     for lang, folder in SIGN_LANGUAGES.items():
#         path = os.path.join(BASE_DIR, folder)
#         if os.path.exists(path):
#             signs = get_words_in_database(lang)
#             print(f"📁 {lang.upper()}: {len(signs)} signs available")
    
#     app.run(port=5001, debug=True, threaded=True)


# v6(trying to make signtotext work)(opens camera and places landmarks and can recognize)
# from flask import Flask, render_template, request, jsonify, send_file, Response
# import sys
# import os
# import nltk
# import re
# import cv2
# import time
# import threading
# from nltk.tokenize import word_tokenize
# from difflib import SequenceMatcher
# from moviepy import VideoFileClip, concatenate_videoclips

# sys.path.append(os.path.dirname(__file__))

# app = Flask(__name__)

# try:
#     nltk.data.find("tokenizers/punkt")
# except LookupError:
#     nltk.download("punkt")

# # CONSTANTS
# BASE_DIR = os.path.dirname(os.path.abspath(__file__))
# SIGN_LANGUAGES = {
#     "asl": "signs",
#     "bsl": "signs_bsl",
#     "isl": "signs_isl"
# }
# DEFAULT_LANGUAGE = "asl"
# STATIC_VIDEO_PATH = os.path.join("static", "output_video.mp4")
# SIMILARITY_RATIO = 0.9

# # Global variables for gesture recognition
# gesture_recognizer = None
# camera = None
# is_camera_running = False
# current_gesture = "No gesture detected"
# gesture_sentence = ""
# last_gesture_time = time.time()
# last_added_gesture = ""
# output_frame = None
# frame_lock = threading.Lock()
# is_streaming = False  # NEW: Prevent multiple streams

# # -------------------- Text to Sign Functions (UNCHANGED) --------------------

# def get_signs_path(language):
#     folder_name = SIGN_LANGUAGES.get(language, SIGN_LANGUAGES[DEFAULT_LANGUAGE])
#     return os.path.join(BASE_DIR, folder_name)

# def get_words_in_database(language):
#     signs_path = get_signs_path(language)
#     if not os.path.exists(signs_path):
#         return []
#     vids = [f for f in os.listdir(signs_path) if f.endswith(".mp4")]
#     vid_names = [v[:-4].lower() for v in vids]
#     return vid_names

# def similar(a, b):
#     return SequenceMatcher(None, a, b).ratio()

# def find_in_db(w, language):
#     phrase_match = f"{w.replace(' ', '_')}".lower()
#     available_signs = get_words_in_database(language)
#     if phrase_match in available_signs:
#         return phrase_match
#     best_score = -1.0
#     best_vid_name = None
#     for v in available_signs:
#         s = similar(w, v)
#         if s > best_score:
#             best_score = s
#             best_vid_name = v
#     if best_score >= SIMILARITY_RATIO:
#         return best_vid_name
#     return None

# def spell_word(word, language):
#     available_signs = get_words_in_database(language)
#     spelled = []
#     for ch in word:
#         if ch in available_signs:
#             spelled.append(ch)
#         else:
#             return None
#     return spelled

# def merge_signs(sign_sequence, language, output_path=STATIC_VIDEO_PATH):
#     clips = []
#     signs_path = get_signs_path(language)
#     for sign in sign_sequence:
#         sign_path = os.path.join(signs_path, f"{sign}.mp4")
#         if os.path.exists(sign_path):
#             try:
#                 clip = VideoFileClip(sign_path, audio=False)
#                 clip = clip.resized(height=240)
#                 clip = clip.without_audio()
#                 clips.append(clip)
#             except Exception as e:
#                 return False
#         else:
#             return False
#     if clips:
#         try:
#             final_clip = concatenate_videoclips(clips, method="compose")
#             os.makedirs(os.path.dirname(output_path), exist_ok=True)
#             final_clip.write_videofile(output_path, codec="libx264", audio=False, fps=24)
#             for clip in clips:
#                 clip.close()
#             final_clip.close()
#             return True
#         except Exception as e:
#             return False
#     return False

# def text_to_sign(text, language):
#     sanitized_text = re.sub(r"[^a-zA-Z\s]", "", text).lower()
#     phrase_mappings = {
#         "what is your name": "what_is_your_name",
#         "how are you": "how_are_you",
#         "im great": "im_great",
#         "my name is": "my_name_is",
#         "good morning": "goodmorning"
#     }
#     if sanitized_text in phrase_mappings:
#         return merge_signs([phrase_mappings[sanitized_text]], language)
#     words = sanitized_text.split()
#     final_sequence = []
#     for w in words:
#         db_match = find_in_db(w, language)
#         if db_match:
#             final_sequence.append(db_match)
#         else:
#             spelled = spell_word(w, language)
#             if spelled:
#                 final_sequence.extend(spelled)
#     if final_sequence:
#         return merge_signs(final_sequence, language)
#     return False

# # -------------------- Sign to Text (FIXED - Single Stream Only) --------------------

# def init_gesture_recognition():
#     """Initialize gesture recognition system"""
#     global gesture_recognizer, camera, is_camera_running
    
#     print("🔧 Initializing gesture recognition system...")
    
#     try:
#         if camera is not None:
#             print("🔄 Releasing existing camera...")
#             try:
#                 camera.release()
#             except:
#                 pass
#             time.sleep(0.5)
#             camera = None
        
#         from gesture_recognition import GestureRecognizer
#         gesture_recognizer = GestureRecognizer()
        
#         print("📷 Opening camera...")
#         camera = cv2.VideoCapture(0, cv2.CAP_DSHOW)
        
#         if not camera.isOpened():
#             print("❌ Failed with DirectShow, trying default...")
#             camera = cv2.VideoCapture(0)
            
#         if not camera.isOpened():
#             print("❌ Failed to open camera")
#             return False
            
#         camera.set(cv2.CAP_PROP_FRAME_WIDTH, 640)
#         camera.set(cv2.CAP_PROP_FRAME_HEIGHT, 480)
#         camera.set(cv2.CAP_PROP_BUFFERSIZE, 1)
        
#         # Test camera
#         ret, frame = camera.read()
#         if not ret:
#             print("❌ Failed to read from camera")
#             camera.release()
#             camera = None
#             return False
        
#         is_camera_running = True
#         print("✅ Gesture recognition initialized")
        
#         # Start processing thread
#         thread = threading.Thread(target=process_camera_frames, daemon=True)
#         thread.start()
        
#         return True
        
#     except Exception as e:
#         print(f"❌ Failed to initialize: {e}")
#         if camera:
#             camera.release()
#         camera = None
#         is_camera_running = False
#         return False

# def process_camera_frames():
#     """Process frames in background thread"""
#     global output_frame, current_gesture, gesture_sentence
#     global last_gesture_time, last_added_gesture
    
#     print("🎥 Starting frame processing...")
    
#     while is_camera_running:
#         try:
#             if not camera or not camera.isOpened():
#                 time.sleep(0.1)
#                 continue
            
#             ret, frame = camera.read()
#             if not ret:
#                 time.sleep(0.1)
#                 continue
            
#             frame = cv2.flip(frame, 1)
            
#             # Process with gesture recognition
#             if gesture_recognizer:
#                 try:
#                     processed_frame, detected_gesture = gesture_recognizer.recognize_gesture(frame)
                    
#                     # Update gesture
#                     old_gesture = current_gesture
#                     current_gesture = detected_gesture
                    
#                     # # Add to sentence (every 2 seconds)
#                     # current_time = time.time()
#                     # if (detected_gesture != last_added_gesture and 
#                     #     current_time - last_gesture_time > 2.0 and
#                     #     detected_gesture not in ["No hand detected", "Unknown", "Hand detected", "Error"]):
                        
#                     #     gesture_sentence += detected_gesture + " "
#                     #     last_added_gesture = detected_gesture
#                     #     last_gesture_time = current_time
#                     #     print(f"📝 Added: {detected_gesture}")
#                     # Add to sentence (every 2 seconds)
#                     current_time = time.time()
#                     if (current_time - last_gesture_time > 2.0 and
#                         detected_gesture not in ["No hand detected", "Unknown", "Hand detected", "Error"]):
#                         gesture_sentence += detected_gesture + " "
#                         last_added_gesture = detected_gesture
#                         last_gesture_time = current_time
#                         print(f"📝 Added: {detected_gesture}")
                    
#                     # Add overlays
#                     height, width = processed_frame.shape[:2]
#                     overlay = processed_frame.copy()
#                     cv2.rectangle(overlay, (10, 10), (width - 10, 100), (0, 0, 0), -1)
#                     cv2.rectangle(overlay, (10, height - 60), (width - 10, height - 10), (0, 0, 0), -1)
#                     processed_frame = cv2.addWeighted(processed_frame, 0.7, overlay, 0.3, 0)
                    
#                     # Text overlays
#                     cv2.putText(processed_frame, f"Gesture: {current_gesture}", 
#                                (20, 35), cv2.FONT_HERSHEY_SIMPLEX, 0.6, (0, 255, 0), 2)
#                     cv2.putText(processed_frame, f"Text: {gesture_sentence.strip()}", 
#                                (20, 65), cv2.FONT_HERSHEY_SIMPLEX, 0.5, (255, 255, 255), 1)
#                     cv2.putText(processed_frame, "Hold gesture for 2 seconds", 
#                                (20, height - 30), cv2.FONT_HERSHEY_SIMPLEX, 0.4, (255, 255, 0), 1)
                    
#                     # Update output frame
#                     with frame_lock:
#                         output_frame = processed_frame.copy()
                        
#                 except Exception as e:
#                     print(f"❌ Processing error: {e}")
#                     with frame_lock:
#                         output_frame = frame.copy()
#             else:
#                 with frame_lock:
#                     output_frame = frame.copy()
            
#         except Exception as e:
#             print(f"❌ Frame error: {e}")
#             time.sleep(0.1)
    
#     print("🛑 Frame processing stopped")

# def generate_frames():
#     """Generate frames for streaming - just yields processed frames"""
#     global is_streaming
    
#     if is_streaming:
#         print("⚠️ Already streaming, rejecting new connection")
#         return
    
#     is_streaming = True
#     print("📡 Starting video stream...")
    
#     try:
#         while is_camera_running:
#             with frame_lock:
#                 if output_frame is None:
#                     time.sleep(0.1)
#                     continue
#                 frame = output_frame.copy()
            
#             # Encode
#             ret, buffer = cv2.imencode('.jpg', frame, [cv2.IMWRITE_JPEG_QUALITY, 85])
#             if not ret:
#                 continue
            
#             yield (b'--frame\r\n'
#                    b'Content-Type: image/jpeg\r\n\r\n' + buffer.tobytes() + b'\r\n')
            
#             time.sleep(0.033)  # ~30 FPS
#     finally:
#         is_streaming = False
#         print("📡 Stream ended")

# def stop_gesture_recognition():
#     """Stop gesture recognition"""
#     global is_camera_running, camera, output_frame
    
#     print("🔄 Stopping...")
#     is_camera_running = False
#     time.sleep(0.5)
    
#     if camera:
#         try:
#             camera.release()
#         except:
#             pass
#         camera = None
    
#     output_frame = None
#     cv2.destroyAllWindows()
#     print("✅ Stopped")

# # -------------------- Flask Routes --------------------

# @app.route('/')
# def index():
#     return render_template('index.html')

# @app.route('/translate', methods=['POST'])
# def translate_text():
#     try:
#         data = request.json
#         text = data.get('text', '').strip()
#         language = data.get('language', 'asl')
        
#         if not text:
#             return jsonify({'success': False, 'error': 'No text provided'})
        
#         if language not in SIGN_LANGUAGES:
#             language = DEFAULT_LANGUAGE
        
#         success = text_to_sign(text, language)
        
#         if success and os.path.exists(STATIC_VIDEO_PATH):
#             return jsonify({
#                 'success': True,
#                 'message': f'Video created for: {text}',
#                 'video_url': f'/video?t={os.path.getmtime(STATIC_VIDEO_PATH)}'
#             })
#         else:
#             return jsonify({'success': False, 'error': 'Could not generate video'})
#     except Exception as e:
#         return jsonify({'success': False, 'error': str(e)})

# @app.route('/video')
# def serve_video():
#     if os.path.exists(STATIC_VIDEO_PATH):
#         return send_file(STATIC_VIDEO_PATH, as_attachment=False, mimetype='video/mp4')
#     return jsonify({'error': 'Video not found'}), 404

# @app.route('/start_gesture_recognition')
# def start_gesture_recognition():
#     global gesture_sentence, last_added_gesture
#     try:
#         success = init_gesture_recognition()
#         if success:
#             gesture_sentence = ""
#             last_added_gesture = ""
#             return jsonify({'success': True, 'message': 'Camera started'})
#         return jsonify({'success': False, 'error': 'Failed to start camera'})
#     except Exception as e:
#         return jsonify({'success': False, 'error': str(e)})

# @app.route('/stop_gesture_recognition')
# def stop_gesture_recognition_route():
#     stop_gesture_recognition()
#     return jsonify({'success': True})

# @app.route('/video_feed')
# def video_feed():
#     return Response(generate_frames(), 
#                    mimetype='multipart/x-mixed-replace; boundary=frame')

# @app.route('/get_gesture_data')
# def get_gesture_data():
#     return jsonify({
#         'current_gesture': current_gesture,
#         'sentence': gesture_sentence.strip(),
#         'camera_running': is_camera_running
#     })

# @app.route('/clear_gesture_sentence')
# def clear_gesture_sentence():
#     global gesture_sentence, last_added_gesture
#     gesture_sentence = ""
#     last_added_gesture = ""
#     return jsonify({'success': True})

# if __name__ == '__main__':
#     os.makedirs(os.path.dirname(STATIC_VIDEO_PATH), exist_ok=True)
    
#     print("🚀 Starting Flask app...")
#     for lang in SIGN_LANGUAGES:
#         signs = get_words_in_database(lang)
#         print(f"📁 {lang.upper()}: {len(signs)} signs")
    
#     app.run(port=5001, debug=True, threaded=True)


# v7-trying to add options for signtotext
# from flask import Flask, render_template, request, jsonify, send_file, Response
# import sys
# import os
# import nltk
# import re
# import cv2
# import time
# import threading
# from nltk.tokenize import word_tokenize
# from difflib import SequenceMatcher
# from moviepy import VideoFileClip, concatenate_videoclips

# sys.path.append(os.path.dirname(__file__))

# app = Flask(__name__)

# try:
#     nltk.data.find("tokenizers/punkt")
# except LookupError:
#     nltk.download("punkt")

# # CONSTANTS
# BASE_DIR = os.path.dirname(os.path.abspath(__file__))
# SIGN_LANGUAGES = {
#     "asl": "signs",
#     "bsl": "signs_bsl", 
#     "isl": "signs_isl"
# }
# DEFAULT_LANGUAGE = "asl"
# STATIC_VIDEO_PATH = os.path.join("static", "output_video.mp4")
# SIMILARITY_RATIO = 0.9

# # Global variables for gesture recognition
# gesture_recognizer = None
# camera = None
# is_camera_running = False
# current_gesture = "No gesture detected"
# gesture_sentence = ""
# last_gesture_time = time.time()
# last_added_gesture = ""
# output_frame = None
# frame_lock = threading.Lock()
# is_streaming = False
# current_gesture_language = "asl"  # Track current gesture language

# # -------------------- Text to Sign Functions (UNCHANGED) --------------------

# def get_signs_path(language):
#     folder_name = SIGN_LANGUAGES.get(language, SIGN_LANGUAGES[DEFAULT_LANGUAGE])
#     return os.path.join(BASE_DIR, folder_name)

# def get_words_in_database(language):
#     signs_path = get_signs_path(language)
#     if not os.path.exists(signs_path):
#         return []
#     vids = [f for f in os.listdir(signs_path) if f.endswith(".mp4")]
#     vid_names = [v[:-4].lower() for v in vids]
#     return vid_names

# def similar(a, b):
#     return SequenceMatcher(None, a, b).ratio()

# def find_in_db(w, language):
#     phrase_match = f"{w.replace(' ', '_')}".lower()
#     available_signs = get_words_in_database(language)
#     if phrase_match in available_signs:
#         return phrase_match
#     best_score = -1.0
#     best_vid_name = None
#     for v in available_signs:
#         s = similar(w, v)
#         if s > best_score:
#             best_score = s
#             best_vid_name = v
#     if best_score >= SIMILARITY_RATIO:
#         return best_vid_name
#     return None

# def spell_word(word, language):
#     available_signs = get_words_in_database(language)
#     spelled = []
#     for ch in word:
#         if ch in available_signs:
#             spelled.append(ch)
#         else:
#             return None
#     return spelled

# def merge_signs(sign_sequence, language, output_path=STATIC_VIDEO_PATH):
#     clips = []
#     signs_path = get_signs_path(language)
#     for sign in sign_sequence:
#         sign_path = os.path.join(signs_path, f"{sign}.mp4")
#         if os.path.exists(sign_path):
#             try:
#                 clip = VideoFileClip(sign_path, audio=False)
#                 clip = clip.resized(height=240)
#                 clip = clip.without_audio()
#                 clips.append(clip)
#             except Exception as e:
#                 return False
#         else:
#             return False
#     if clips:
#         try:
#             final_clip = concatenate_videoclips(clips, method="compose")
#             os.makedirs(os.path.dirname(output_path), exist_ok=True)
#             final_clip.write_videofile(output_path, codec="libx264", audio=False, fps=24)
#             for clip in clips:
#                 clip.close()
#             final_clip.close()
#             return True
#         except Exception as e:
#             return False
#     return False

# def text_to_sign(text, language):
#     sanitized_text = re.sub(r"[^a-zA-Z\s]", "", text).lower()
#     phrase_mappings = {
#         "what is your name": "what_is_your_name",
#         "how are you": "how_are_you",
#         "im great": "im_great",
#         "my name is": "my_name_is",
#         "good morning": "goodmorning"
#     }
#     if sanitized_text in phrase_mappings:
#         return merge_signs([phrase_mappings[sanitized_text]], language)
#     words = sanitized_text.split()
#     final_sequence = []
#     for w in words:
#         db_match = find_in_db(w, language)
#         if db_match:
#             final_sequence.append(db_match)
#         else:
#             spelled = spell_word(w, language)
#             if spelled:
#                 final_sequence.extend(spelled)
#     if final_sequence:
#         return merge_signs(final_sequence, language)
#     return False

# # -------------------- Sign to Text (FIXED - Proper language switching) --------------------

# def init_gesture_recognition(language="asl"):
#     """Initialize gesture recognition system with specified language"""
#     global gesture_recognizer, camera, is_camera_running, current_gesture_language
    
#     print(f"🔧 Initializing {language.upper()} gesture recognition system...")
#     current_gesture_language = language
    
#     try:
#         # Stop any existing camera first
#         if camera is not None:
#             print("🔄 Releasing existing camera...")
#             try:
#                 camera.release()
#             except:
#                 pass
#             time.sleep(1)  # Give time for camera to release
#             camera = None
        
#         # Clean up existing gesture recognizer
#         if gesture_recognizer is not None:
#             try:
#                 del gesture_recognizer
#             except:
#                 pass
#             gesture_recognizer = None
        
#         # Import and initialize the gesture recognizer
#         from gesture_recognition import GestureRecognizer
#         gesture_recognizer = GestureRecognizer(language=language)
        
#         print("📷 Opening camera...")
#         camera = cv2.VideoCapture(0)
        
#         if not camera.isOpened():
#             print("❌ Failed to open camera with default backend, trying DirectShow...")
#             camera = cv2.VideoCapture(0, cv2.CAP_DSHOW)
            
#         if not camera.isOpened():
#             print("❌ Failed to open camera with any backend")
#             return False
            
#         # Set camera properties
#         camera.set(cv2.CAP_PROP_FRAME_WIDTH, 640)
#         camera.set(cv2.CAP_PROP_FRAME_HEIGHT, 480)
#         camera.set(cv2.CAP_PROP_FPS, 30)
#         camera.set(cv2.CAP_PROP_BUFFERSIZE, 1)
        
#         # Test camera with multiple attempts
#         max_attempts = 5
#         for attempt in range(max_attempts):
#             ret, frame = camera.read()
#             if ret:
#                 print(f"✅ Camera test successful (attempt {attempt + 1})")
#                 break
#             else:
#                 print(f"⚠️ Camera test failed (attempt {attempt + 1}), retrying...")
#                 time.sleep(0.5)
#         else:
#             print("❌ Failed to read from camera after multiple attempts")
#             camera.release()
#             camera = None
#             return False
        
#         is_camera_running = True
#         print(f"✅ {language.upper()} gesture recognition initialized successfully")
        
#         # Reset gesture tracking
#         global gesture_sentence, last_added_gesture
#         gesture_sentence = ""
#         last_added_gesture = ""
        
#         # Start processing thread
#         thread = threading.Thread(target=process_camera_frames, daemon=True)
#         thread.start()
        
#         return True
        
#     except Exception as e:
#         print(f"❌ Failed to initialize {language.upper()}: {e}")
#         import traceback
#         traceback.print_exc()
        
#         if camera:
#             try:
#                 camera.release()
#             except:
#                 pass
#             camera = None
#         is_camera_running = False
#         return False

# def process_camera_frames():
#     """Process frames in background thread"""
#     global output_frame, current_gesture, gesture_sentence, current_gesture_language
#     global last_gesture_time, last_added_gesture
    
#     print(f"🎥 Starting frame processing for {current_gesture_language.upper()}...")
    
#     while is_camera_running:
#         try:
#             if not camera or not camera.isOpened():
#                 print("⚠️ Camera not available, stopping processing...")
#                 break
            
#             ret, frame = camera.read()
#             if not ret:
#                 print("⚠️ Failed to read frame from camera")
#                 time.sleep(0.1)
#                 continue
            
#             frame = cv2.flip(frame, 1)
            
#             # Process with gesture recognition
#             if gesture_recognizer:
#                 try:
#                     processed_frame, detected_gesture = gesture_recognizer.recognize_gesture(frame)
                    
#                     # Update gesture
#                     current_gesture = detected_gesture
                    
#                     # Add to sentence (every 2 seconds)
#                     current_time = time.time()
#                     if (current_time - last_gesture_time > 2.0 and
#                         detected_gesture not in ["No hand detected", "Unknown", "Hand detected", "Error", "Analyzing...", "No gesture detected"] and
#                         detected_gesture != last_added_gesture):
                        
#                         gesture_sentence += detected_gesture + " "
#                         last_added_gesture = detected_gesture
#                         last_gesture_time = current_time
#                         print(f"📝 Added {current_gesture_language.upper()} gesture: {detected_gesture}")
                    
#                     # Add overlays
#                     height, width = processed_frame.shape[:2]
#                     overlay = processed_frame.copy()
#                     cv2.rectangle(overlay, (10, 10), (width - 10, 120), (0, 0, 0), -1)
#                     cv2.rectangle(overlay, (10, height - 60), (width - 10, height - 10), (0, 0, 0), -1)
#                     processed_frame = cv2.addWeighted(processed_frame, 0.7, overlay, 0.3, 0)
                    
#                     # Text overlays with language info
#                     cv2.putText(processed_frame, f"Language: {current_gesture_language.upper()}", 
#                                (20, 30), cv2.FONT_HERSHEY_SIMPLEX, 0.6, (255, 255, 0), 2)
#                     cv2.putText(processed_frame, f"Gesture: {current_gesture}", 
#                                (20, 60), cv2.FONT_HERSHEY_SIMPLEX, 0.6, (0, 255, 0), 2)
#                     cv2.putText(processed_frame, f"Text: {gesture_sentence.strip()}", 
#                                (20, 90), cv2.FONT_HERSHEY_SIMPLEX, 0.5, (255, 255, 255), 1)
#                     cv2.putText(processed_frame, "Hold gesture for 2 seconds", 
#                                (20, height - 30), cv2.FONT_HERSHEY_SIMPLEX, 0.4, (255, 255, 0), 1)
                    
#                     # Update output frame
#                     with frame_lock:
#                         output_frame = processed_frame.copy()
                        
#                 except Exception as e:
#                     print(f"❌ Processing error: {e}")
#                     with frame_lock:
#                         output_frame = frame.copy()
#             else:
#                 with frame_lock:
#                     output_frame = frame.copy()
            
#         except Exception as e:
#             print(f"❌ Frame error: {e}")
#             time.sleep(0.1)
    
#     print("🛑 Frame processing stopped")

# def generate_frames():
#     """Generate frames for streaming - just yields processed frames"""
#     global is_streaming
    
#     if is_streaming:
#         print("⚠️ Already streaming, rejecting new connection")
#         return
    
#     is_streaming = True
#     print("📡 Starting video stream...")
    
#     try:
#         while is_camera_running:
#             with frame_lock:
#                 if output_frame is None:
#                     time.sleep(0.1)
#                     continue
#                 frame = output_frame.copy()
            
#             # Encode
#             ret, buffer = cv2.imencode('.jpg', frame, [cv2.IMWRITE_JPEG_QUALITY, 85])
#             if not ret:
#                 continue
            
#             yield (b'--frame\r\n'
#                    b'Content-Type: image/jpeg\r\n\r\n' + buffer.tobytes() + b'\r\n')
            
#             time.sleep(0.033)  # ~30 FPS
#     except Exception as e:
#         print(f"❌ Stream error: {e}")
#     finally:
#         is_streaming = False
#         print("📡 Stream ended")

# def stop_gesture_recognition():
#     """Stop gesture recognition"""
#     global is_camera_running, camera, output_frame, gesture_recognizer
    
#     print("🔄 Stopping gesture recognition...")
#     is_camera_running = False
#     time.sleep(1)  # Give time for threads to stop
    
#     if camera:
#         try:
#             camera.release()
#             print("✅ Camera released")
#         except Exception as e:
#             print(f"❌ Error releasing camera: {e}")
#         camera = None
    
#     if gesture_recognizer:
#         try:
#             del gesture_recognizer
#             print("✅ Gesture recognizer cleaned up")
#         except Exception as e:
#             print(f"❌ Error cleaning up gesture recognizer: {e}")
#         gesture_recognizer = None
    
#     output_frame = None
#     cv2.destroyAllWindows()
#     print("✅ Gesture recognition stopped")

# # -------------------- Flask Routes --------------------

# @app.route('/')
# def index():
#     return render_template('index.html')

# @app.route('/translate', methods=['POST'])
# def translate_text():
#     try:
#         data = request.json
#         text = data.get('text', '').strip()
#         language = data.get('language', 'asl')
        
#         if not text:
#             return jsonify({'success': False, 'error': 'No text provided'})
        
#         if language not in SIGN_LANGUAGES:
#             language = DEFAULT_LANGUAGE
        
#         success = text_to_sign(text, language)
        
#         if success and os.path.exists(STATIC_VIDEO_PATH):
#             return jsonify({
#                 'success': True,
#                 'message': f'Video created for: {text}',
#                 'video_url': f'/video?t={os.path.getmtime(STATIC_VIDEO_PATH)}'
#             })
#         else:
#             return jsonify({'success': False, 'error': 'Could not generate video'})
#     except Exception as e:
#         return jsonify({'success': False, 'error': str(e)})

# @app.route('/video')
# def serve_video():
#     if os.path.exists(STATIC_VIDEO_PATH):
#         return send_file(STATIC_VIDEO_PATH, as_attachment=False, mimetype='video/mp4')
#     return jsonify({'error': 'Video not found'}), 404

# @app.route('/start_gesture_recognition')
# def start_gesture_recognition():
#     global gesture_sentence, last_added_gesture
#     try:
#         language = request.args.get('language', 'asl')
#         if language not in ['asl', 'bsl', 'isl']:
#             language = 'asl'
            
#         print(f"🔄 Switching to {language.upper()} gesture recognition...")
        
#         # Stop any existing recognition first
#         stop_gesture_recognition()
#         time.sleep(2)  # Give more time for cleanup
        
#         success = init_gesture_recognition(language)
#         if success:
#             gesture_sentence = ""
#             last_added_gesture = ""
#             return jsonify({
#                 'success': True, 
#                 'message': f'{language.upper()} camera started', 
#                 'language': language.upper()
#             })
#         else:
#             return jsonify({'success': False, 'error': f'Failed to start {language.upper()} camera'})
#     except Exception as e:
#         return jsonify({'success': False, 'error': str(e)})

# @app.route('/stop_gesture_recognition')
# def stop_gesture_recognition_route():
#     stop_gesture_recognition()
#     return jsonify({'success': True, 'message': 'Camera stopped'})

# @app.route('/video_feed')
# def video_feed():
#     if not is_camera_running:
#         return jsonify({'error': 'Camera not running'}), 400
#     return Response(generate_frames(), 
#                    mimetype='multipart/x-mixed-replace; boundary=frame')

# @app.route('/get_gesture_data')
# def get_gesture_data():
#     return jsonify({
#         'current_gesture': current_gesture,
#         'sentence': gesture_sentence.strip(),
#         'camera_running': is_camera_running,
#         'current_language': current_gesture_language.upper()
#     })

# @app.route('/clear_gesture_sentence')
# def clear_gesture_sentence():
#     global gesture_sentence, last_added_gesture
#     gesture_sentence = ""
#     last_added_gesture = ""
#     return jsonify({'success': True, 'message': 'Text cleared'})

# @app.route('/debug')
# def debug_info():
#     return jsonify({
#         'text_to_sign_languages': list(SIGN_LANGUAGES.keys()),
#         'current_gesture_language': current_gesture_language,
#         'camera_status': 'running' if is_camera_running else 'stopped',
#         'gesture_sentence': gesture_sentence,
#         'is_streaming': is_streaming,
#         'gesture_recognizer_loaded': gesture_recognizer is not None,
#         'camera_loaded': camera is not None
#     })

# if __name__ == '__main__':
#     os.makedirs(os.path.dirname(STATIC_VIDEO_PATH), exist_ok=True)
    
#     print("🚀 Starting Flask app...")
#     for lang in SIGN_LANGUAGES:
#         signs = get_words_in_database(lang)
#         print(f"📁 {lang.upper()}: {len(signs)} signs")
    
#     print("\n🌐 Server starting on http://localhost:5001")
#     print("   Make sure to:")
#     print("   1. Allow camera access when prompted")
#     print("   2. Use 'Start Camera' button to begin gesture recognition")
#     print("   3. Switch languages using the dropdown")
    
#     app.run(host='0.0.0.0', port=5001, debug=True, threaded=True)



# v8-trying to have options and print the same character twice in a row (works well!)
# from flask import Flask, render_template, request, jsonify, send_file, Response
# import sys
# import os
# import nltk
# import re
# import cv2
# import time
# import threading
# from nltk.tokenize import word_tokenize
# from difflib import SequenceMatcher
# from moviepy import VideoFileClip, concatenate_videoclips

# sys.path.append(os.path.dirname(__file__))

# app = Flask(__name__)

# try:
#     nltk.data.find("tokenizers/punkt")
# except LookupError:
#     nltk.download("punkt")

# # CONSTANTS
# BASE_DIR = os.path.dirname(os.path.abspath(__file__))
# SIGN_LANGUAGES = {
#     "asl": "signs",
#     "bsl": "signs_bsl", 
#     "isl": "signs_isl"
# }
# DEFAULT_LANGUAGE = "asl"
# STATIC_VIDEO_PATH = os.path.join("static", "output_video.mp4")
# SIMILARITY_RATIO = 0.9

# # Global variables for gesture recognition
# gesture_recognizer = None
# camera = None
# is_camera_running = False
# current_gesture = "No gesture detected"
# gesture_sentence = ""
# last_gesture_time = time.time()
# last_added_gesture = ""
# output_frame = None
# frame_lock = threading.Lock()
# is_streaming = False
# current_gesture_language = "asl"  # Track current gesture language

# # -------------------- Text to Sign Functions (UNCHANGED) --------------------

# def get_signs_path(language):
#     folder_name = SIGN_LANGUAGES.get(language, SIGN_LANGUAGES[DEFAULT_LANGUAGE])
#     return os.path.join(BASE_DIR, folder_name)

# def get_words_in_database(language):
#     signs_path = get_signs_path(language)
#     if not os.path.exists(signs_path):
#         return []
#     vids = [f for f in os.listdir(signs_path) if f.endswith(".mp4")]
#     vid_names = [v[:-4].lower() for v in vids]
#     return vid_names

# def similar(a, b):
#     return SequenceMatcher(None, a, b).ratio()

# def find_in_db(w, language):
#     phrase_match = f"{w.replace(' ', '_')}".lower()
#     available_signs = get_words_in_database(language)
#     if phrase_match in available_signs:
#         return phrase_match
#     best_score = -1.0
#     best_vid_name = None
#     for v in available_signs:
#         s = similar(w, v)
#         if s > best_score:
#             best_score = s
#             best_vid_name = v
#     if best_score >= SIMILARITY_RATIO:
#         return best_vid_name
#     return None

# def spell_word(word, language):
#     available_signs = get_words_in_database(language)
#     spelled = []
#     for ch in word:
#         if ch in available_signs:
#             spelled.append(ch)
#         else:
#             return None
#     return spelled

# def merge_signs(sign_sequence, language, output_path=STATIC_VIDEO_PATH):
#     clips = []
#     signs_path = get_signs_path(language)
#     for sign in sign_sequence:
#         sign_path = os.path.join(signs_path, f"{sign}.mp4")
#         if os.path.exists(sign_path):
#             try:
#                 clip = VideoFileClip(sign_path, audio=False)
#                 clip = clip.resized(height=240)
#                 clip = clip.without_audio()
#                 clips.append(clip)
#             except Exception as e:
#                 return False
#         else:
#             return False
#     if clips:
#         try:
#             final_clip = concatenate_videoclips(clips, method="compose")
#             os.makedirs(os.path.dirname(output_path), exist_ok=True)
#             final_clip.write_videofile(output_path, codec="libx264", audio=False, fps=24)
#             for clip in clips:
#                 clip.close()
#             final_clip.close()
#             return True
#         except Exception as e:
#             return False
#     return False

# def text_to_sign(text, language):
#     sanitized_text = re.sub(r"[^a-zA-Z\s]", "", text).lower()
#     phrase_mappings = {
#         "what is your name": "what_is_your_name",
#         "how are you": "how_are_you",
#         "im great": "im_great",
#         "my name is": "my_name_is",
#         "good morning": "goodmorning"
#     }
#     if sanitized_text in phrase_mappings:
#         return merge_signs([phrase_mappings[sanitized_text]], language)
#     words = sanitized_text.split()
#     final_sequence = []
#     for w in words:
#         db_match = find_in_db(w, language)
#         if db_match:
#             final_sequence.append(db_match)
#         else:
#             spelled = spell_word(w, language)
#             if spelled:
#                 final_sequence.extend(spelled)
#     if final_sequence:
#         return merge_signs(final_sequence, language)
#     return False

# # -------------------- Sign to Text (Combined - Language options + gesture repetition) --------------------

# def init_gesture_recognition(language="asl"):
#     """Initialize gesture recognition system with specified language"""
#     global gesture_recognizer, camera, is_camera_running, current_gesture_language
    
#     print(f"🔧 Initializing {language.upper()} gesture recognition system...")
#     current_gesture_language = language
    
#     try:
#         # Stop any existing camera first
#         if camera is not None:
#             print("🔄 Releasing existing camera...")
#             try:
#                 camera.release()
#             except:
#                 pass
#             time.sleep(1)  # Give time for camera to release
#             camera = None
        
#         # Clean up existing gesture recognizer
#         if gesture_recognizer is not None:
#             try:
#                 del gesture_recognizer
#             except:
#                 pass
#             gesture_recognizer = None
        
#         # Import and initialize the gesture recognizer
#         from gesture_recognition import GestureRecognizer
#         gesture_recognizer = GestureRecognizer(language=language)
        
#         print("📷 Opening camera...")
#         camera = cv2.VideoCapture(0, cv2.CAP_DSHOW)
        
#         if not camera.isOpened():
#             print("❌ Failed with DirectShow, trying default...")
#             camera = cv2.VideoCapture(0)
            
#         if not camera.isOpened():
#             print("❌ Failed to open camera")
#             return False
            
#         camera.set(cv2.CAP_PROP_FRAME_WIDTH, 640)
#         camera.set(cv2.CAP_PROP_FRAME_HEIGHT, 480)
#         camera.set(cv2.CAP_PROP_BUFFERSIZE, 1)
        
#         # Test camera
#         ret, frame = camera.read()
#         if not ret:
#             print("❌ Failed to read from camera")
#             camera.release()
#             camera = None
#             return False
        
#         is_camera_running = True
#         print(f"✅ {language.upper()} gesture recognition initialized")
        
#         # Reset gesture tracking
#         global gesture_sentence, last_added_gesture
#         gesture_sentence = ""
#         last_added_gesture = ""
        
#         # Start processing thread
#         thread = threading.Thread(target=process_camera_frames, daemon=True)
#         thread.start()
        
#         return True
        
#     except Exception as e:
#         print(f"❌ Failed to initialize {language.upper()}: {e}")
#         if camera:
#             camera.release()
#         camera = None
#         is_camera_running = False
#         return False

# def process_camera_frames():
#     """Process frames in background thread - with gesture repetition"""
#     global output_frame, current_gesture, gesture_sentence, current_gesture_language
#     global last_gesture_time, last_added_gesture
    
#     print(f"🎥 Starting frame processing for {current_gesture_language.upper()}...")
    
#     while is_camera_running:
#         try:
#             if not camera or not camera.isOpened():
#                 time.sleep(0.1)
#                 continue
            
#             ret, frame = camera.read()
#             if not ret:
#                 time.sleep(0.1)
#                 continue
            
#             frame = cv2.flip(frame, 1)
            
#             # Process with gesture recognition
#             if gesture_recognizer:
#                 try:
#                     processed_frame, detected_gesture = gesture_recognizer.recognize_gesture(frame)
                    
#                     # Update gesture
#                     current_gesture = detected_gesture
                    
#                     # Add to sentence (every 2 seconds) - ALLOWS SAME GESTURE REPETITION
#                     current_time = time.time()
#                     if (current_time - last_gesture_time > 2.0 and
#                         detected_gesture not in ["No hand detected", "Unknown", "Hand detected", "Error", "Analyzing...", "No gesture detected"]):
#                         # Allow the same gesture to be added multiple times in a row
#                         gesture_sentence += detected_gesture + " "
#                         last_added_gesture = detected_gesture
#                         last_gesture_time = current_time
#                         print(f"📝 Added {current_gesture_language.upper()} gesture: {detected_gesture}")
                    
#                     # Add overlays
#                     height, width = processed_frame.shape[:2]
#                     overlay = processed_frame.copy()
#                     cv2.rectangle(overlay, (10, 10), (width - 10, 120), (0, 0, 0), -1)
#                     cv2.rectangle(overlay, (10, height - 60), (width - 10, height - 10), (0, 0, 0), -1)
#                     processed_frame = cv2.addWeighted(processed_frame, 0.7, overlay, 0.3, 0)
                    
#                     # Text overlays with language info
#                     cv2.putText(processed_frame, f"Language: {current_gesture_language.upper()}", 
#                                (20, 30), cv2.FONT_HERSHEY_SIMPLEX, 0.6, (255, 255, 0), 2)
#                     cv2.putText(processed_frame, f"Gesture: {current_gesture}", 
#                                (20, 60), cv2.FONT_HERSHEY_SIMPLEX, 0.6, (0, 255, 0), 2)
#                     cv2.putText(processed_frame, f"Text: {gesture_sentence.strip()}", 
#                                (20, 90), cv2.FONT_HERSHEY_SIMPLEX, 0.5, (255, 255, 255), 1)
#                     cv2.putText(processed_frame, "Hold gesture for 2 seconds", 
#                                (20, height - 30), cv2.FONT_HERSHEY_SIMPLEX, 0.4, (255, 255, 0), 1)
                    
#                     # Update output frame
#                     with frame_lock:
#                         output_frame = processed_frame.copy()
                        
#                 except Exception as e:
#                     print(f"❌ Processing error: {e}")
#                     with frame_lock:
#                         output_frame = frame.copy()
#             else:
#                 with frame_lock:
#                     output_frame = frame.copy()
            
#         except Exception as e:
#             print(f"❌ Frame error: {e}")
#             time.sleep(0.1)
    
#     print("🛑 Frame processing stopped")

# def generate_frames():
#     """Generate frames for streaming - just yields processed frames"""
#     global is_streaming
    
#     if is_streaming:
#         print("⚠️ Already streaming, rejecting new connection")
#         return
    
#     is_streaming = True
#     print("📡 Starting video stream...")
    
#     try:
#         while is_camera_running:
#             with frame_lock:
#                 if output_frame is None:
#                     time.sleep(0.1)
#                     continue
#                 frame = output_frame.copy()
            
#             # Encode
#             ret, buffer = cv2.imencode('.jpg', frame, [cv2.IMWRITE_JPEG_QUALITY, 85])
#             if not ret:
#                 continue
            
#             yield (b'--frame\r\n'
#                    b'Content-Type: image/jpeg\r\n\r\n' + buffer.tobytes() + b'\r\n')
            
#             time.sleep(0.033)  # ~30 FPS
#     except Exception as e:
#         print(f"❌ Stream error: {e}")
#     finally:
#         is_streaming = False
#         print("📡 Stream ended")

# def stop_gesture_recognition():
#     """Stop gesture recognition"""
#     global is_camera_running, camera, output_frame, gesture_recognizer
    
#     print("🔄 Stopping gesture recognition...")
#     is_camera_running = False
#     time.sleep(1)  # Give time for threads to stop
    
#     if camera:
#         try:
#             camera.release()
#             print("✅ Camera released")
#         except Exception as e:
#             print(f"❌ Error releasing camera: {e}")
#         camera = None
    
#     if gesture_recognizer:
#         try:
#             del gesture_recognizer
#             print("✅ Gesture recognizer cleaned up")
#         except Exception as e:
#             print(f"❌ Error cleaning up gesture recognizer: {e}")
#         gesture_recognizer = None
    
#     output_frame = None
#     cv2.destroyAllWindows()
#     print("✅ Gesture recognition stopped")

# # -------------------- Flask Routes --------------------

# @app.route('/')
# def index():
#     return render_template('index.html')

# @app.route('/translate', methods=['POST'])
# def translate_text():
#     try:
#         data = request.json
#         text = data.get('text', '').strip()
#         language = data.get('language', 'asl')
        
#         if not text:
#             return jsonify({'success': False, 'error': 'No text provided'})
        
#         if language not in SIGN_LANGUAGES:
#             language = DEFAULT_LANGUAGE
        
#         success = text_to_sign(text, language)
        
#         if success and os.path.exists(STATIC_VIDEO_PATH):
#             return jsonify({
#                 'success': True,
#                 'message': f'Video created for: {text}',
#                 'video_url': f'/video?t={os.path.getmtime(STATIC_VIDEO_PATH)}'
#             })
#         else:
#             return jsonify({'success': False, 'error': 'Could not generate video'})
#     except Exception as e:
#         return jsonify({'success': False, 'error': str(e)})

# @app.route('/video')
# def serve_video():
#     if os.path.exists(STATIC_VIDEO_PATH):
#         return send_file(STATIC_VIDEO_PATH, as_attachment=False, mimetype='video/mp4')
#     return jsonify({'error': 'Video not found'}), 404

# @app.route('/start_gesture_recognition')
# def start_gesture_recognition():
#     global gesture_sentence, last_added_gesture
#     try:
#         language = request.args.get('language', 'asl')
#         if language not in ['asl', 'bsl', 'isl']:
#             language = 'asl'
            
#         print(f"🔄 Switching to {language.upper()} gesture recognition...")
        
#         # Stop any existing recognition first
#         stop_gesture_recognition()
#         time.sleep(2)  # Give more time for cleanup
        
#         success = init_gesture_recognition(language)
#         if success:
#             gesture_sentence = ""
#             last_added_gesture = ""
#             return jsonify({
#                 'success': True, 
#                 'message': f'{language.upper()} camera started', 
#                 'language': language.upper()
#             })
#         else:
#             return jsonify({'success': False, 'error': f'Failed to start {language.upper()} camera'})
#     except Exception as e:
#         return jsonify({'success': False, 'error': str(e)})

# @app.route('/stop_gesture_recognition')
# def stop_gesture_recognition_route():
#     stop_gesture_recognition()
#     return jsonify({'success': True, 'message': 'Camera stopped'})

# @app.route('/video_feed')
# def video_feed():
#     if not is_camera_running:
#         return jsonify({'error': 'Camera not running'}), 400
#     return Response(generate_frames(), 
#                    mimetype='multipart/x-mixed-replace; boundary=frame')

# @app.route('/get_gesture_data')
# def get_gesture_data():
#     return jsonify({
#         'current_gesture': current_gesture,
#         'sentence': gesture_sentence.strip(),
#         'camera_running': is_camera_running,
#         'current_language': current_gesture_language.upper()
#     })

# @app.route('/clear_gesture_sentence')
# def clear_gesture_sentence():
#     global gesture_sentence, last_added_gesture
#     gesture_sentence = ""
#     last_added_gesture = ""
#     return jsonify({'success': True, 'message': 'Text cleared'})

# @app.route('/debug')
# def debug_info():
#     return jsonify({
#         'text_to_sign_languages': list(SIGN_LANGUAGES.keys()),
#         'current_gesture_language': current_gesture_language,
#         'camera_status': 'running' if is_camera_running else 'stopped',
#         'gesture_sentence': gesture_sentence,
#         'is_streaming': is_streaming,
#         'gesture_recognizer_loaded': gesture_recognizer is not None,
#         'camera_loaded': camera is not None
#     })

# if __name__ == '__main__':
#     os.makedirs(os.path.dirname(STATIC_VIDEO_PATH), exist_ok=True)
    
#     print("🚀 Starting Flask app...")
#     for lang in SIGN_LANGUAGES:
#         signs = get_words_in_database(lang)
#         print(f"📁 {lang.upper()}: {len(signs)} signs")
    
#     print("\n🌐 Server starting on http://localhost:5001")
#     print("   Features:")
#     print("   - Language options: ASL, BSL, ISL")
#     print("   - Same gesture can be converted to text multiple times in a row")
#     print("   - Real-time gesture recognition")
#     print("   - Text-to-sign video generation")
    
#     app.run(host='0.0.0.0', port=5001, debug=True, threaded=True)



# v9-trying to make this bidirectional(works but has a few issues)(text to sign doesn't work)
# from flask import Flask, render_template, request, jsonify, send_file, Response
# import sys
# import os
# import nltk
# import re
# import cv2
# import time
# import threading
# from nltk.tokenize import word_tokenize
# from difflib import SequenceMatcher
# from moviepy import VideoFileClip, concatenate_videoclips

# sys.path.append(os.path.dirname(__file__))

# app = Flask(__name__)

# try:
#     nltk.data.find("tokenizers/punkt")
# except LookupError:
#     nltk.download("punkt")

# # CONSTANTS
# BASE_DIR = os.path.dirname(os.path.abspath(__file__))
# SIGN_LANGUAGES = {
#     "asl": "signs",
#     "bsl": "signs_bsl", 
#     "isl": "signs_isl"
# }
# DEFAULT_LANGUAGE = "asl"
# STATIC_VIDEO_PATH = os.path.join("static", "output_video.mp4")
# TRANSLATED_VIDEO_PATH = os.path.join("static", "translated_video.mp4")
# SIMILARITY_RATIO = 0.9

# # Global variables for gesture recognition
# gesture_recognizer = None
# camera = None
# is_camera_running = False
# current_gesture = "No gesture detected"
# gesture_sentence = ""
# last_gesture_time = time.time()
# last_added_gesture = ""
# output_frame = None
# frame_lock = threading.Lock()
# is_streaming = False
# current_gesture_language = "asl"  # Track current gesture language
# target_translation_language = "bsl"  # Default target language for translation

# # -------------------- Text to Sign Functions (MODIFIED for bidirectional) --------------------

# def get_signs_path(language):
#     folder_name = SIGN_LANGUAGES.get(language, SIGN_LANGUAGES[DEFAULT_LANGUAGE])
#     return os.path.join(BASE_DIR, folder_name)

# def get_words_in_database(language):
#     signs_path = get_signs_path(language)
#     if not os.path.exists(signs_path):
#         return []
#     vids = [f for f in os.listdir(signs_path) if f.endswith(".mp4")]
#     vid_names = [v[:-4].lower() for v in vids]
#     return vid_names

# def similar(a, b):
#     return SequenceMatcher(None, a, b).ratio()

# def find_in_db(w, language):
#     phrase_match = f"{w.replace(' ', '_')}".lower()
#     available_signs = get_words_in_database(language)
#     if phrase_match in available_signs:
#         return phrase_match
#     best_score = -1.0
#     best_vid_name = None
#     for v in available_signs:
#         s = similar(w, v)
#         if s > best_score:
#             best_score = s
#             best_vid_name = v
#     if best_score >= SIMILARITY_RATIO:
#         return best_vid_name
#     return None

# def spell_word(word, language):
#     available_signs = get_words_in_database(language)
#     spelled = []
#     for ch in word:
#         if ch in available_signs:
#             spelled.append(ch)
#         else:
#             return None
#     return spelled

# def merge_signs(sign_sequence, language, output_path=STATIC_VIDEO_PATH):
#     clips = []
#     signs_path = get_signs_path(language)
#     for sign in sign_sequence:
#         sign_path = os.path.join(signs_path, f"{sign}.mp4")
#         if os.path.exists(sign_path):
#             try:
#                 clip = VideoFileClip(sign_path, audio=False)
#                 clip = clip.resized(height=240)
#                 clip = clip.without_audio()
#                 clips.append(clip)
#             except Exception as e:
#                 print(f"❌ Error loading sign {sign}: {e}")
#                 return False
#         else:
#             print(f"❌ Sign not found: {sign_path}")
#             return False
#     if clips:
#         try:
#             final_clip = concatenate_videoclips(clips, method="compose")
#             os.makedirs(os.path.dirname(output_path), exist_ok=True)
#             final_clip.write_videofile(output_path, codec="libx264", audio=False, fps=24)
#             for clip in clips:
#                 clip.close()
#             final_clip.close()
#             return True
#         except Exception as e:
#             print(f"❌ Error merging signs: {e}")
#             return False
#     return False

# def text_to_sign(text, language):
#     sanitized_text = re.sub(r"[^a-zA-Z\s]", "", text).lower()
#     phrase_mappings = {
#         "what is your name": "what_is_your_name",
#         "how are you": "how_are_you",
#         "im great": "im_great",
#         "my name is": "my_name_is",
#         "good morning": "goodmorning"
#     }
#     if sanitized_text in phrase_mappings:
#         return merge_signs([phrase_mappings[sanitized_text]], language)
#     words = sanitized_text.split()
#     final_sequence = []
#     for w in words:
#         db_match = find_in_db(w, language)
#         if db_match:
#             final_sequence.append(db_match)
#         else:
#             spelled = spell_word(w, language)
#             if spelled:
#                 final_sequence.extend(spelled)
#     if final_sequence:
#         return merge_signs(final_sequence, language)
#     return False

# def translate_gesture_to_language(gesture_text, source_lang, target_lang):
#     """Translate a recognized gesture to another sign language"""
#     if not gesture_text or gesture_text in ["No hand detected", "Unknown", "Hand detected", "Error", "Analyzing..."]:
#         return None
    
#     print(f"🔄 Translating '{gesture_text}' from {source_lang.upper()} to {target_lang.upper()}")
    
#     # Simple direct mapping - you can expand this with a proper translation dictionary
#     gesture_mapping = {
#         "asl": {
#             "A": "A", "B": "B", "C": "C", "D": "D", "E": "E",
#             "F": "F", "G": "G", "H": "H", "I": "I", "J": "J",
#             "K": "K", "L": "L", "M": "M", "N": "N", "O": "O",
#             "P": "P", "Q": "Q", "R": "R", "S": "S", "T": "T",
#             "U": "U", "V": "V", "W": "W", "X": "X", "Y": "Y", "Z": "Z",
#             "HELLO": "HELLO", "THANK YOU": "THANK YOU", "PLEASE": "PLEASE",
#             "YES": "YES", "NO": "NO", "SORRY": "SORRY", "HELP": "HELP"
#         },
#         "bsl": {
#             "A": "A", "B": "B", "C": "C", "D": "D", "E": "E",
#             "F": "F", "G": "G", "H": "H", "I": "I", "J": "J",
#             "K": "K", "L": "L", "M": "M", "N": "N", "O": "O",
#             "P": "P", "Q": "Q", "R": "R", "S": "S", "T": "T",
#             "U": "U", "V": "V", "W": "W", "X": "X", "Y": "Y", "Z": "Z",
#             "HELLO": "HELLO", "THANK YOU": "THANK YOU", "PLEASE": "PLEASE",
#             "YES": "YES", "NO": "NO", "SORRY": "SORRY", "HELP": "HELP"
#         },
#         "isl": {
#             "A": "A", "B": "B", "C": "C", "D": "D", "E": "E",
#             "F": "F", "G": "G", "H": "H", "I": "I", "J": "J",
#             "K": "K", "L": "L", "M": "M", "N": "N", "O": "O",
#             "P": "P", "Q": "Q", "R": "R", "S": "S", "T": "T",
#             "U": "U", "V": "V", "W": "W", "X": "X", "Y": "Y", "Z": "Z",
#             "HELLO": "NAMASTE", "THANK YOU": "DHANYAVAD", "PLEASE": "KRIPAYA",
#             "YES": "HAAN", "NO": "NAHI", "SORRY": "KSAMA", "HELP": "MADAD"
#         }
#     }
    
#     # Get the translated gesture
#     if (source_lang in gesture_mapping and 
#         target_lang in gesture_mapping and
#         gesture_text.upper() in gesture_mapping[source_lang]):
        
#         source_gesture = gesture_text.upper()
#         translated_gesture = gesture_mapping[target_lang].get(
#             gesture_mapping[source_lang][source_gesture], 
#             gesture_text.upper()
#         )
        
#         print(f"✅ Translated '{gesture_text}' to '{translated_gesture}' in {target_lang.upper()}")
#         return translated_gesture
    
#     return gesture_text.upper()

# # -------------------- Sign to Text (MODIFIED for bidirectional) --------------------

# def init_gesture_recognition(language="asl"):
#     """Initialize gesture recognition system with specified language"""
#     global gesture_recognizer, camera, is_camera_running, current_gesture_language
    
#     print(f"🔧 Initializing {language.upper()} gesture recognition system...")
#     current_gesture_language = language
    
#     try:
#         # Stop any existing camera first
#         if camera is not None:
#             print("🔄 Releasing existing camera...")
#             try:
#                 camera.release()
#             except:
#                 pass
#             time.sleep(1)
#             camera = None
        
#         # Clean up existing gesture recognizer
#         if gesture_recognizer is not None:
#             try:
#                 del gesture_recognizer
#             except:
#                 pass
#             gesture_recognizer = None
        
#         # Import and initialize the gesture recognizer
#         from gesture_recognition import GestureRecognizer
#         gesture_recognizer = GestureRecognizer(language=language)
        
#         print("📷 Opening camera...")
#         camera = cv2.VideoCapture(0, cv2.CAP_DSHOW)
        
#         if not camera.isOpened():
#             print("❌ Failed with DirectShow, trying default...")
#             camera = cv2.VideoCapture(0)
            
#         if not camera.isOpened():
#             print("❌ Failed to open camera")
#             return False
            
#         camera.set(cv2.CAP_PROP_FRAME_WIDTH, 640)
#         camera.set(cv2.CAP_PROP_FRAME_HEIGHT, 480)
#         camera.set(cv2.CAP_PROP_BUFFERSIZE, 1)
        
#         # Test camera
#         ret, frame = camera.read()
#         if not ret:
#             print("❌ Failed to read from camera")
#             camera.release()
#             camera = None
#             return False
        
#         is_camera_running = True
#         print(f"✅ {language.upper()} gesture recognition initialized")
        
#         # Reset gesture tracking
#         global gesture_sentence, last_added_gesture
#         gesture_sentence = ""
#         last_added_gesture = ""
        
#         # Start processing thread
#         thread = threading.Thread(target=process_camera_frames, daemon=True)
#         thread.start()
        
#         return True
        
#     except Exception as e:
#         print(f"❌ Failed to initialize {language.upper()}: {e}")
#         if camera:
#             camera.release()
#         camera = None
#         is_camera_running = False
#         return False

# def process_camera_frames():
#     """Process frames in background thread - with bidirectional translation"""
#     global output_frame, current_gesture, gesture_sentence, current_gesture_language
#     global last_gesture_time, last_added_gesture, target_translation_language
    
#     print(f"🎥 Starting frame processing for {current_gesture_language.upper()}...")
    
#     while is_camera_running:
#         try:
#             if not camera or not camera.isOpened():
#                 time.sleep(0.1)
#                 continue
            
#             ret, frame = camera.read()
#             if not ret:
#                 time.sleep(0.1)
#                 continue
            
#             frame = cv2.flip(frame, 1)
            
#             # Process with gesture recognition
#             if gesture_recognizer:
#                 try:
#                     processed_frame, detected_gesture = gesture_recognizer.recognize_gesture(frame)
                    
#                     # Update gesture
#                     current_gesture = detected_gesture
                    
#                     # Add to sentence (every 2 seconds) - with bidirectional translation
#                     current_time = time.time()
#                     if (current_time - last_gesture_time > 2.0 and
#                         detected_gesture not in ["No hand detected", "Unknown", "Hand detected", "Error", "Analyzing...", "No gesture detected"]):
                        
#                         # Add the original gesture to sentence
#                         gesture_sentence += detected_gesture + " "
#                         last_added_gesture = detected_gesture
#                         last_gesture_time = current_time
                        
#                         # Generate translated video
#                         translated_gesture = translate_gesture_to_language(
#                             detected_gesture, 
#                             current_gesture_language, 
#                             target_translation_language
#                         )
                        
#                         if translated_gesture:
#                             # Create translated sign video
#                             success = merge_signs([translated_gesture], target_translation_language, TRANSLATED_VIDEO_PATH)
#                             if success:
#                                 print(f"🎬 Created {target_translation_language.upper()} video for: {translated_gesture}")
#                             else:
#                                 print(f"❌ Failed to create {target_translation_language.upper()} video for: {translated_gesture}")
                        
#                         print(f"📝 Added {current_gesture_language.upper()} gesture: {detected_gesture} -> {target_translation_language.upper()}")
                    
#                     # Add overlays with translation info
#                     height, width = processed_frame.shape[:2]
#                     overlay = processed_frame.copy()
#                     cv2.rectangle(overlay, (10, 10), (width - 10, 140), (0, 0, 0), -1)
#                     cv2.rectangle(overlay, (10, height - 60), (width - 10, height - 10), (0, 0, 0), -1)
#                     processed_frame = cv2.addWeighted(processed_frame, 0.7, overlay, 0.3, 0)
                    
#                     # Text overlays with language and translation info
#                     cv2.putText(processed_frame, f"Input: {current_gesture_language.upper()}", 
#                                (20, 30), cv2.FONT_HERSHEY_SIMPLEX, 0.6, (255, 255, 0), 2)
#                     cv2.putText(processed_frame, f"Output: {target_translation_language.upper()}", 
#                                (20, 60), cv2.FONT_HERSHEY_SIMPLEX, 0.6, (0, 255, 255), 2)
#                     cv2.putText(processed_frame, f"Gesture: {current_gesture}", 
#                                (20, 90), cv2.FONT_HERSHEY_SIMPLEX, 0.6, (0, 255, 0), 2)
#                     cv2.putText(processed_frame, f"Text: {gesture_sentence.strip()}", 
#                                (20, 120), cv2.FONT_HERSHEY_SIMPLEX, 0.5, (255, 255, 255), 1)
#                     cv2.putText(processed_frame, "Hold gesture for 2 seconds", 
#                                (20, height - 30), cv2.FONT_HERSHEY_SIMPLEX, 0.4, (255, 255, 0), 1)
                    
#                     # Update output frame
#                     with frame_lock:
#                         output_frame = processed_frame.copy()
                        
#                 except Exception as e:
#                     print(f"❌ Processing error: {e}")
#                     with frame_lock:
#                         output_frame = frame.copy()
#             else:
#                 with frame_lock:
#                     output_frame = frame.copy()
            
#         except Exception as e:
#             print(f"❌ Frame error: {e}")
#             time.sleep(0.1)
    
#     print("🛑 Frame processing stopped")

# def generate_frames():
#     """Generate frames for streaming"""
#     global is_streaming
    
#     if is_streaming:
#         print("⚠️ Already streaming, rejecting new connection")
#         return
    
#     is_streaming = True
#     print("📡 Starting video stream...")
    
#     try:
#         while is_camera_running:
#             with frame_lock:
#                 if output_frame is None:
#                     time.sleep(0.1)
#                     continue
#                 frame = output_frame.copy()
            
#             # Encode
#             ret, buffer = cv2.imencode('.jpg', frame, [cv2.IMWRITE_JPEG_QUALITY, 85])
#             if not ret:
#                 continue
            
#             yield (b'--frame\r\n'
#                    b'Content-Type: image/jpeg\r\n\r\n' + buffer.tobytes() + b'\r\n')
            
#             time.sleep(0.033)
#     except Exception as e:
#         print(f"❌ Stream error: {e}")
#     finally:
#         is_streaming = False
#         print("📡 Stream ended")

# def stop_gesture_recognition():
#     """Stop gesture recognition"""
#     global is_camera_running, camera, output_frame, gesture_recognizer
    
#     print("🔄 Stopping gesture recognition...")
#     is_camera_running = False
#     time.sleep(1)
    
#     if camera:
#         try:
#             camera.release()
#             print("✅ Camera released")
#         except Exception as e:
#             print(f"❌ Error releasing camera: {e}")
#         camera = None
    
#     if gesture_recognizer:
#         try:
#             del gesture_recognizer
#             print("✅ Gesture recognizer cleaned up")
#         except Exception as e:
#             print(f"❌ Error cleaning up gesture recognizer: {e}")
#         gesture_recognizer = None
    
#     output_frame = None
#     cv2.destroyAllWindows()
#     print("✅ Gesture recognition stopped")

# # -------------------- Flask Routes (MODIFIED for bidirectional) --------------------

# @app.route('/')
# def index():
#     return render_template('index.html')

# @app.route('/translate', methods=['POST'])
# def translate_text():
#     try:
#         data = request.json
#         text = data.get('text', '').strip()
#         language = data.get('language', 'asl')
        
#         if not text:
#             return jsonify({'success': False, 'error': 'No text provided'})
        
#         if language not in SIGN_LANGUAGES:
#             language = DEFAULT_LANGUAGE
        
#         success = text_to_sign(text, language)
        
#         if success and os.path.exists(STATIC_VIDEO_PATH):
#             return jsonify({
#                 'success': True,
#                 'message': f'Video created for: {text}',
#                 'video_url': f'/video?t={os.path.getmtime(STATIC_VIDEO_PATH)}'
#             })
#         else:
#             return jsonify({'success': False, 'error': 'Could not generate video'})
#     except Exception as e:
#         return jsonify({'success': False, 'error': str(e)})

# @app.route('/video')
# def serve_video():
#     if os.path.exists(STATIC_VIDEO_PATH):
#         return send_file(STATIC_VIDEO_PATH, as_attachment=False, mimetype='video/mp4')
#     return jsonify({'error': 'Video not found'}), 404

# @app.route('/translated_video')
# def serve_translated_video():
#     if os.path.exists(TRANSLATED_VIDEO_PATH):
#         return send_file(TRANSLATED_VIDEO_PATH, as_attachment=False, mimetype='video/mp4')
#     return jsonify({'error': 'Translated video not found'}), 404

# @app.route('/start_gesture_recognition')
# def start_gesture_recognition():
#     global gesture_sentence, last_added_gesture
#     try:
#         language = request.args.get('language', 'asl')
#         if language not in ['asl', 'bsl', 'isl']:
#             language = 'asl'
            
#         print(f"🔄 Switching to {language.upper()} gesture recognition...")
        
#         # Stop any existing recognition first
#         stop_gesture_recognition()
#         time.sleep(2)
        
#         success = init_gesture_recognition(language)
#         if success:
#             gesture_sentence = ""
#             last_added_gesture = ""
#             return jsonify({
#                 'success': True, 
#                 'message': f'{language.upper()} camera started', 
#                 'language': language.upper()
#             })
#         else:
#             return jsonify({'success': False, 'error': f'Failed to start {language.upper()} camera'})
#     except Exception as e:
#         return jsonify({'success': False, 'error': str(e)})

# @app.route('/set_translation_language')
# def set_translation_language():
#     global target_translation_language
#     try:
#         language = request.args.get('language', 'bsl')
#         if language not in ['asl', 'bsl', 'isl']:
#             language = 'bsl'
            
#         target_translation_language = language
#         print(f"🎯 Translation target set to: {language.upper()}")
        
#         return jsonify({
#             'success': True, 
#             'message': f'Translation target set to {language.upper()}',
#             'language': language.upper()
#         })
#     except Exception as e:
#         return jsonify({'success': False, 'error': str(e)})

# @app.route('/stop_gesture_recognition')
# def stop_gesture_recognition_route():
#     stop_gesture_recognition()
#     return jsonify({'success': True, 'message': 'Camera stopped'})

# @app.route('/video_feed')
# def video_feed():
#     if not is_camera_running:
#         return jsonify({'error': 'Camera not running'}), 400
#     return Response(generate_frames(), 
#                    mimetype='multipart/x-mixed-replace; boundary=frame')

# @app.route('/get_gesture_data')
# def get_gesture_data():
#     return jsonify({
#         'current_gesture': current_gesture,
#         'sentence': gesture_sentence.strip(),
#         'camera_running': is_camera_running,
#         'current_language': current_gesture_language.upper(),
#         'target_language': target_translation_language.upper()
#     })

# @app.route('/clear_gesture_sentence')
# def clear_gesture_sentence():
#     global gesture_sentence, last_added_gesture
#     gesture_sentence = ""
#     last_added_gesture = ""
#     return jsonify({'success': True, 'message': 'Text cleared'})

# @app.route('/debug')
# def debug_info():
#     return jsonify({
#         'text_to_sign_languages': list(SIGN_LANGUAGES.keys()),
#         'current_gesture_language': current_gesture_language,
#         'target_translation_language': target_translation_language,
#         'camera_status': 'running' if is_camera_running else 'stopped',
#         'gesture_sentence': gesture_sentence,
#         'is_streaming': is_streaming,
#         'gesture_recognizer_loaded': gesture_recognizer is not None,
#         'camera_loaded': camera is not None
#     })

# if __name__ == '__main__':
#     os.makedirs(os.path.dirname(STATIC_VIDEO_PATH), exist_ok=True)
#     os.makedirs(os.path.dirname(TRANSLATED_VIDEO_PATH), exist_ok=True)
    
#     print("🚀 Starting Flask app...")
#     for lang in SIGN_LANGUAGES:
#         signs = get_words_in_database(lang)
#         print(f"📁 {lang.upper()}: {len(signs)} signs")
    
#     print("\n🌐 Server starting on http://localhost:5001")
#     print("   NEW: Bidirectional Translation Feature")
#     print("   - Gesture in one language, get translation in another")
#     print("   - Real-time cross-language sign generation")
#     print("   - Multiple language pair support")
    
#     app.run(host='0.0.0.0', port=5001, debug=True, threaded=True)


# v10 -to have both bidirectional and have individual sign to text, works well!
# from flask import Flask, render_template, request, jsonify, send_file, Response
# import sys
# import os
# import nltk
# import re
# import cv2
# import time
# import threading
# from nltk.tokenize import word_tokenize
# from difflib import SequenceMatcher
# from moviepy import VideoFileClip, concatenate_videoclips

# sys.path.append(os.path.dirname(__file__))

# app = Flask(__name__)

# try:
#     nltk.data.find("tokenizers/punkt")
# except LookupError:
#     nltk.download("punkt")

# # CONSTANTS
# BASE_DIR = os.path.dirname(os.path.abspath(__file__))
# SIGN_LANGUAGES = {
#     "asl": "signs",
#     "bsl": "signs_bsl", 
#     "isl": "signs_isl"
# }
# DEFAULT_LANGUAGE = "asl"
# STATIC_VIDEO_PATH = os.path.join("static", "output_video.mp4")
# SIMILARITY_RATIO = 0.9

# # Global variables for INDIVIDUAL sign to text
# individual_recognizer = None
# individual_camera = None
# is_individual_running = False
# individual_gesture = "No gesture detected"
# individual_sentence = ""
# last_individual_time = time.time()
# last_individual_gesture = ""
# individual_frame = None
# individual_frame_lock = threading.Lock()
# is_individual_streaming = False
# individual_language = "asl"

# # Global variables for BIDIRECTIONAL translation
# bidirectional_recognizer = None
# bidirectional_camera = None
# is_bidirectional_running = False
# bidirectional_gesture = "No gesture detected"
# bidirectional_text = ""
# last_bidirectional_time = time.time()
# bidirectional_frame = None
# bidirectional_frame_lock = threading.Lock()
# is_bidirectional_streaming = False
# source_language = "asl"
# target_language = "bsl"
# translated_video_queue = []  # Queue to store generated videos
# current_translated_video = None
# video_queue_lock = threading.Lock()

# # ==================== TEXT TO SIGN ====================

# def get_signs_path(language):
#     folder_name = SIGN_LANGUAGES.get(language, SIGN_LANGUAGES[DEFAULT_LANGUAGE])
#     return os.path.join(BASE_DIR, folder_name)

# def get_words_in_database(language):
#     signs_path = get_signs_path(language)
#     if not os.path.exists(signs_path):
#         return []
#     vids = [f for f in os.listdir(signs_path) if f.endswith(".mp4")]
#     vid_names = [v[:-4].lower() for v in vids]
#     return vid_names

# def similar(a, b):
#     return SequenceMatcher(None, a, b).ratio()

# def find_in_db(w, language):
#     phrase_match = f"{w.replace(' ', '_')}".lower()
#     available_signs = get_words_in_database(language)
#     if phrase_match in available_signs:
#         return phrase_match
#     best_score = -1.0
#     best_vid_name = None
#     for v in available_signs:
#         s = similar(w, v)
#         if s > best_score:
#             best_score = s
#             best_vid_name = v
#     if best_score >= SIMILARITY_RATIO:
#         return best_vid_name
#     return None

# def spell_word(word, language):
#     available_signs = get_words_in_database(language)
#     spelled = []
#     for ch in word:
#         if ch in available_signs:
#             spelled.append(ch)
#         else:
#             return None
#     return spelled

# def merge_signs(sign_sequence, language, output_path):
#     clips = []
#     signs_path = get_signs_path(language)
#     for sign in sign_sequence:
#         sign_path = os.path.join(signs_path, f"{sign}.mp4")
#         if os.path.exists(sign_path):
#             try:
#                 clip = VideoFileClip(sign_path, audio=False)
#                 clip = clip.resized(height=240)
#                 clip = clip.without_audio()
#                 clips.append(clip)
#             except Exception as e:
#                 print(f"❌ Error loading sign {sign}: {e}")
#                 return False
#         else:
#             print(f"❌ Sign not found: {sign_path}")
#             return False
#     if clips:
#         try:
#             final_clip = concatenate_videoclips(clips, method="compose")
#             os.makedirs(os.path.dirname(output_path), exist_ok=True)
#             final_clip.write_videofile(output_path, codec="libx264", audio=False, fps=24)
#             for clip in clips:
#                 clip.close()
#             final_clip.close()
#             return True
#         except Exception as e:
#             print(f"❌ Error merging signs: {e}")
#             return False
#     return False

# def text_to_sign(text, language, output_path):
#     sanitized_text = re.sub(r"[^a-zA-Z\s]", "", text).lower()
#     phrase_mappings = {
#         "what is your name": "what_is_your_name",
#         "how are you": "how_are_you",
#         "im great": "im_great",
#         "my name is": "my_name_is",
#         "good morning": "goodmorning"
#     }
#     if sanitized_text in phrase_mappings:
#         return merge_signs([phrase_mappings[sanitized_text]], language, output_path)
#     words = sanitized_text.split()
#     final_sequence = []
#     for w in words:
#         db_match = find_in_db(w, language)
#         if db_match:
#             final_sequence.append(db_match)
#         else:
#             spelled = spell_word(w, language)
#             if spelled:
#                 final_sequence.extend(spelled)
#     if final_sequence:
#         return merge_signs(final_sequence, language, output_path)
#     return False

# # ==================== INDIVIDUAL SIGN TO TEXT ====================

# def init_individual_recognition(language="asl"):
#     """Initialize INDIVIDUAL sign to text recognition"""
#     global individual_recognizer, individual_camera, is_individual_running, individual_language
    
#     print(f"🔧 [INDIVIDUAL] Initializing {language.upper()} sign recognition...")
#     individual_language = language
    
#     try:
#         if individual_camera is not None:
#             print("🔄 [INDIVIDUAL] Releasing existing camera...")
#             try:
#                 individual_camera.release()
#             except:
#                 pass
#             time.sleep(1)
#             individual_camera = None
        
#         if individual_recognizer is not None:
#             try:
#                 del individual_recognizer
#             except:
#                 pass
#             individual_recognizer = None
        
#         from gesture_recognition import GestureRecognizer
#         individual_recognizer = GestureRecognizer(language=language)
        
#         print("📷 [INDIVIDUAL] Opening camera...")
#         individual_camera = cv2.VideoCapture(0, cv2.CAP_DSHOW)
        
#         if not individual_camera.isOpened():
#             print("❌ [INDIVIDUAL] Failed with DirectShow, trying default...")
#             individual_camera = cv2.VideoCapture(0)
            
#         if not individual_camera.isOpened():
#             print("❌ [INDIVIDUAL] Failed to open camera")
#             return False
            
#         individual_camera.set(cv2.CAP_PROP_FRAME_WIDTH, 640)
#         individual_camera.set(cv2.CAP_PROP_FRAME_HEIGHT, 480)
#         individual_camera.set(cv2.CAP_PROP_BUFFERSIZE, 1)
        
#         ret, frame = individual_camera.read()
#         if not ret:
#             print("❌ [INDIVIDUAL] Failed to read from camera")
#             individual_camera.release()
#             individual_camera = None
#             return False
        
#         is_individual_running = True
#         print(f"✅ [INDIVIDUAL] {language.upper()} recognition initialized")
        
#         global individual_sentence, last_individual_gesture
#         individual_sentence = ""
#         last_individual_gesture = ""
        
#         thread = threading.Thread(target=process_individual_frames, daemon=True)
#         thread.start()
        
#         return True
        
#     except Exception as e:
#         print(f"❌ [INDIVIDUAL] Failed to initialize: {e}")
#         if individual_camera:
#             individual_camera.release()
#         individual_camera = None
#         is_individual_running = False
#         return False

# def process_individual_frames():
#     """Process frames for INDIVIDUAL sign to text"""
#     global individual_frame, individual_gesture, individual_sentence, individual_language
#     global last_individual_time, last_individual_gesture
    
#     print(f"🎥 [INDIVIDUAL] Starting frame processing...")
    
#     while is_individual_running:
#         try:
#             if not individual_camera or not individual_camera.isOpened():
#                 time.sleep(0.1)
#                 continue
            
#             ret, frame = individual_camera.read()
#             if not ret:
#                 time.sleep(0.1)
#                 continue
            
#             frame = cv2.flip(frame, 1)
            
#             if individual_recognizer:
#                 try:
#                     processed_frame, detected_gesture = individual_recognizer.recognize_gesture(frame)
#                     individual_gesture = detected_gesture
                    
#                     current_time = time.time()
#                     if (current_time - last_individual_time > 2.0 and
#                         detected_gesture not in ["No hand detected", "Unknown", "Hand detected", "Error", "Analyzing...", "No gesture detected"]):
#                         individual_sentence += detected_gesture + " "
#                         last_individual_gesture = detected_gesture
#                         last_individual_time = current_time
#                         print(f"📝 [INDIVIDUAL] Added: {detected_gesture}")
                    
#                     height, width = processed_frame.shape[:2]
#                     overlay = processed_frame.copy()
#                     cv2.rectangle(overlay, (10, 10), (width - 10, 120), (0, 0, 0), -1)
#                     cv2.rectangle(overlay, (10, height - 60), (width - 10, height - 10), (0, 0, 0), -1)
#                     processed_frame = cv2.addWeighted(processed_frame, 0.7, overlay, 0.3, 0)
                    
#                     cv2.putText(processed_frame, f"Mode: Individual Sign to Text", 
#                                (20, 30), cv2.FONT_HERSHEY_SIMPLEX, 0.6, (255, 255, 0), 2)
#                     cv2.putText(processed_frame, f"Language: {individual_language.upper()}", 
#                                (20, 60), cv2.FONT_HERSHEY_SIMPLEX, 0.6, (0, 255, 255), 2)
#                     cv2.putText(processed_frame, f"Gesture: {individual_gesture}", 
#                                (20, 90), cv2.FONT_HERSHEY_SIMPLEX, 0.6, (0, 255, 0), 2)
#                     cv2.putText(processed_frame, f"Text: {individual_sentence.strip()}", 
#                                (20, height - 30), cv2.FONT_HERSHEY_SIMPLEX, 0.5, (255, 255, 255), 1)
                    
#                     with individual_frame_lock:
#                         individual_frame = processed_frame.copy()
                        
#                 except Exception as e:
#                     print(f"❌ [INDIVIDUAL] Processing error: {e}")
#                     with individual_frame_lock:
#                         individual_frame = frame.copy()
#             else:
#                 with individual_frame_lock:
#                     individual_frame = frame.copy()
            
#         except Exception as e:
#             print(f"❌ [INDIVIDUAL] Frame error: {e}")
#             time.sleep(0.1)
    
#     print("🛑 [INDIVIDUAL] Frame processing stopped")

# def generate_individual_frames():
#     """Generate frames for INDIVIDUAL streaming"""
#     global is_individual_streaming
    
#     if is_individual_streaming:
#         print("⚠️ [INDIVIDUAL] Already streaming")
#         return
    
#     is_individual_streaming = True
#     print("📡 [INDIVIDUAL] Starting stream...")
    
#     try:
#         while is_individual_running:
#             with individual_frame_lock:
#                 if individual_frame is None:
#                     time.sleep(0.1)
#                     continue
#                 frame = individual_frame.copy()
            
#             ret, buffer = cv2.imencode('.jpg', frame, [cv2.IMWRITE_JPEG_QUALITY, 85])
#             if not ret:
#                 continue
            
#             yield (b'--frame\r\n'
#                    b'Content-Type: image/jpeg\r\n\r\n' + buffer.tobytes() + b'\r\n')
            
#             time.sleep(0.033)
#     except Exception as e:
#         print(f"❌ [INDIVIDUAL] Stream error: {e}")
#     finally:
#         is_individual_streaming = False
#         print("📡 [INDIVIDUAL] Stream ended")

# def stop_individual_recognition():
#     """Stop INDIVIDUAL recognition"""
#     global is_individual_running, individual_camera, individual_frame, individual_recognizer
    
#     print("🔄 [INDIVIDUAL] Stopping recognition...")
#     is_individual_running = False
#     time.sleep(1)
    
#     if individual_camera:
#         try:
#             individual_camera.release()
#             print("✅ [INDIVIDUAL] Camera released")
#         except Exception as e:
#             print(f"❌ [INDIVIDUAL] Error releasing camera: {e}")
#         individual_camera = None
    
#     if individual_recognizer:
#         try:
#             del individual_recognizer
#             print("✅ [INDIVIDUAL] Recognizer cleaned up")
#         except Exception as e:
#             print(f"❌ [INDIVIDUAL] Error cleaning up: {e}")
#         individual_recognizer = None
    
#     individual_frame = None
#     cv2.destroyAllWindows()
#     print("✅ [INDIVIDUAL] Stopped")

# # ==================== BIDIRECTIONAL TRANSLATION ====================

# def translate_gesture_to_language(gesture_text, source_lang, target_lang):
#     """Translate gesture between sign languages"""
#     if not gesture_text or gesture_text in ["No hand detected", "Unknown", "Hand detected", "Error", "Analyzing...", "No gesture detected"]:
#         return None
    
#     gesture_text_upper = gesture_text.upper()
    
#     # For alphabets and common signs
#     if len(gesture_text_upper) == 1 and gesture_text_upper.isalpha():
#         return gesture_text_upper.lower()
    
#     # ISL specific mappings
#     if target_lang == "isl":
#         isl_mappings = {
#             "hello": "namaste",
#             "thank you": "dhanyavad",
#             "please": "kripaya",
#             "yes": "haan",
#             "no": "nahi",
#             "sorry": "ksama",
#             "help": "madad"
#         }
#         if gesture_text.lower() in isl_mappings:
#             return isl_mappings[gesture_text.lower()]
    
#     return gesture_text.lower()

# def init_bidirectional_recognition(source_lang="asl", target_lang="bsl"):
#     """Initialize BIDIRECTIONAL translation"""
#     global bidirectional_recognizer, bidirectional_camera, is_bidirectional_running
#     global source_language, target_language
    
#     print(f"🔧 [BIDIRECTIONAL] Initializing: {source_lang.upper()} → {target_lang.upper()}...")
#     source_language = source_lang
#     target_language = target_lang
    
#     try:
#         if bidirectional_camera is not None:
#             print("🔄 [BIDIRECTIONAL] Releasing existing camera...")
#             try:
#                 bidirectional_camera.release()
#             except:
#                 pass
#             time.sleep(1)
#             bidirectional_camera = None
        
#         if bidirectional_recognizer is not None:
#             try:
#                 del bidirectional_recognizer
#             except:
#                 pass
#             bidirectional_recognizer = None
        
#         from gesture_recognition import GestureRecognizer
#         bidirectional_recognizer = GestureRecognizer(language=source_lang)
        
#         print("📷 [BIDIRECTIONAL] Opening camera...")
#         bidirectional_camera = cv2.VideoCapture(0, cv2.CAP_DSHOW)
        
#         if not bidirectional_camera.isOpened():
#             print("❌ [BIDIRECTIONAL] Failed with DirectShow, trying default...")
#             bidirectional_camera = cv2.VideoCapture(0)
            
#         if not bidirectional_camera.isOpened():
#             print("❌ [BIDIRECTIONAL] Failed to open camera")
#             return False
            
#         bidirectional_camera.set(cv2.CAP_PROP_FRAME_WIDTH, 640)
#         bidirectional_camera.set(cv2.CAP_PROP_FRAME_HEIGHT, 480)
#         bidirectional_camera.set(cv2.CAP_PROP_BUFFERSIZE, 1)
        
#         ret, frame = bidirectional_camera.read()
#         if not ret:
#             print("❌ [BIDIRECTIONAL] Failed to read from camera")
#             bidirectional_camera.release()
#             bidirectional_camera = None
#             return False
        
#         is_bidirectional_running = True
#         print(f"✅ [BIDIRECTIONAL] Translation initialized")
        
#         global bidirectional_text, translated_video_queue, current_translated_video
#         bidirectional_text = ""
#         translated_video_queue = []
#         current_translated_video = None
        
#         thread = threading.Thread(target=process_bidirectional_frames, daemon=True)
#         thread.start()
        
#         return True
        
#     except Exception as e:
#         print(f"❌ [BIDIRECTIONAL] Failed to initialize: {e}")
#         if bidirectional_camera:
#             bidirectional_camera.release()
#         bidirectional_camera = None
#         is_bidirectional_running = False
#         return False

# def process_bidirectional_frames():
#     """Process frames for BIDIRECTIONAL translation"""
#     global bidirectional_frame, bidirectional_gesture, bidirectional_text
#     global last_bidirectional_time, translated_video_queue, current_translated_video
    
#     print(f"🎥 [BIDIRECTIONAL] Starting processing: {source_language.upper()} → {target_language.upper()}...")
    
#     while is_bidirectional_running:
#         try:
#             if not bidirectional_camera or not bidirectional_camera.isOpened():
#                 time.sleep(0.1)
#                 continue
            
#             ret, frame = bidirectional_camera.read()
#             if not ret:
#                 time.sleep(0.1)
#                 continue
            
#             frame = cv2.flip(frame, 1)
            
#             if bidirectional_recognizer:
#                 try:
#                     processed_frame, detected_gesture = bidirectional_recognizer.recognize_gesture(frame)
#                     bidirectional_gesture = detected_gesture
                    
#                     current_time = time.time()
#                     if (current_time - last_bidirectional_time > 2.0 and
#                         detected_gesture not in ["No hand detected", "Unknown", "Hand detected", "Error", "Analyzing...", "No gesture detected"]):
                        
#                         bidirectional_text += detected_gesture + " "
#                         last_bidirectional_time = current_time
                        
#                         # Generate translated video with unique filename
#                         translated_gesture = translate_gesture_to_language(
#                             detected_gesture, 
#                             source_language, 
#                             target_language
#                         )
                        
#                         if translated_gesture:
#                             timestamp = int(time.time() * 1000)
#                             video_filename = f"translated_{timestamp}.mp4"
#                             video_path = os.path.join("static", video_filename)
                            
#                             success = merge_signs([translated_gesture], target_language, video_path)
#                             if success:
#                                 with video_queue_lock:
#                                     translated_video_queue.append({
#                                         'gesture': detected_gesture,
#                                         'translated': translated_gesture,
#                                         'filename': video_filename,
#                                         'path': video_path,
#                                         'timestamp': timestamp
#                                     })
#                                     # Keep only last 10 videos
#                                     if len(translated_video_queue) > 10:
#                                         old_video = translated_video_queue.pop(0)
#                                         try:
#                                             if os.path.exists(old_video['path']):
#                                                 os.remove(old_video['path'])
#                                         except:
#                                             pass
#                                     current_translated_video = translated_video_queue[-1]
                                
#                                 print(f"🎬 [BIDIRECTIONAL] Created video: {detected_gesture} → {translated_gesture} ({target_language.upper()})")
#                             else:
#                                 print(f"❌ [BIDIRECTIONAL] Failed to create video for: {translated_gesture}")
                    
#                     height, width = processed_frame.shape[:2]
#                     overlay = processed_frame.copy()
#                     cv2.rectangle(overlay, (10, 10), (width - 10, 140), (0, 0, 0), -1)
#                     cv2.rectangle(overlay, (10, height - 60), (width - 10, height - 10), (0, 0, 0), -1)
#                     processed_frame = cv2.addWeighted(processed_frame, 0.7, overlay, 0.3, 0)
                    
#                     cv2.putText(processed_frame, f"Mode: Bidirectional Translation", 
#                                (20, 30), cv2.FONT_HERSHEY_SIMPLEX, 0.6, (255, 255, 0), 2)
#                     cv2.putText(processed_frame, f"Input: {source_language.upper()}", 
#                                (20, 60), cv2.FONT_HERSHEY_SIMPLEX, 0.6, (0, 255, 255), 2)
#                     cv2.putText(processed_frame, f"Output: {target_language.upper()}", 
#                                (20, 90), cv2.FONT_HERSHEY_SIMPLEX, 0.6, (255, 0, 255), 2)
#                     cv2.putText(processed_frame, f"Gesture: {bidirectional_gesture}", 
#                                (20, 120), cv2.FONT_HERSHEY_SIMPLEX, 0.6, (0, 255, 0), 2)
#                     cv2.putText(processed_frame, "Hold gesture for 2 seconds", 
#                                (20, height - 30), cv2.FONT_HERSHEY_SIMPLEX, 0.4, (255, 255, 0), 1)
                    
#                     with bidirectional_frame_lock:
#                         bidirectional_frame = processed_frame.copy()
                        
#                 except Exception as e:
#                     print(f"❌ [BIDIRECTIONAL] Processing error: {e}")
#                     with bidirectional_frame_lock:
#                         bidirectional_frame = frame.copy()
#             else:
#                 with bidirectional_frame_lock:
#                     bidirectional_frame = frame.copy()
            
#         except Exception as e:
#             print(f"❌ [BIDIRECTIONAL] Frame error: {e}")
#             time.sleep(0.1)
    
#     print("🛑 [BIDIRECTIONAL] Processing stopped")

# def generate_bidirectional_frames():
#     """Generate frames for BIDIRECTIONAL streaming"""
#     global is_bidirectional_streaming
    
#     if is_bidirectional_streaming:
#         print("⚠️ [BIDIRECTIONAL] Already streaming")
#         return
    
#     is_bidirectional_streaming = True
#     print("📡 [BIDIRECTIONAL] Starting stream...")
    
#     try:
#         while is_bidirectional_running:
#             with bidirectional_frame_lock:
#                 if bidirectional_frame is None:
#                     time.sleep(0.1)
#                     continue
#                 frame = bidirectional_frame.copy()
            
#             ret, buffer = cv2.imencode('.jpg', frame, [cv2.IMWRITE_JPEG_QUALITY, 85])
#             if not ret:
#                 continue
            
#             yield (b'--frame\r\n'
#                    b'Content-Type: image/jpeg\r\n\r\n' + buffer.tobytes() + b'\r\n')
            
#             time.sleep(0.033)
#     except Exception as e:
#         print(f"❌ [BIDIRECTIONAL] Stream error: {e}")
#     finally:
#         is_bidirectional_streaming = False
#         print("📡 [BIDIRECTIONAL] Stream ended")

# def stop_bidirectional_recognition():
#     """Stop BIDIRECTIONAL translation"""
#     global is_bidirectional_running, bidirectional_camera, bidirectional_frame, bidirectional_recognizer
    
#     print("🔄 [BIDIRECTIONAL] Stopping...")
#     is_bidirectional_running = False
#     time.sleep(1)
    
#     if bidirectional_camera:
#         try:
#             bidirectional_camera.release()
#             print("✅ [BIDIRECTIONAL] Camera released")
#         except Exception as e:
#             print(f"❌ [BIDIRECTIONAL] Error releasing camera: {e}")
#         bidirectional_camera = None
    
#     if bidirectional_recognizer:
#         try:
#             del bidirectional_recognizer
#             print("✅ [BIDIRECTIONAL] Recognizer cleaned up")
#         except Exception as e:
#             print(f"❌ [BIDIRECTIONAL] Error cleaning up: {e}")
#         bidirectional_recognizer = None
    
#     bidirectional_frame = None
#     cv2.destroyAllWindows()
#     print("✅ [BIDIRECTIONAL] Stopped")

# # ==================== FLASK ROUTES ====================

# @app.route('/')
# def index():
#     return render_template('index.html')

# # ===== TEXT TO SIGN ROUTES =====
# @app.route('/translate', methods=['POST'])
# def translate_text():
#     try:
#         data = request.json
#         text = data.get('text', '').strip()
#         language = data.get('language', 'asl')
        
#         if not text:
#             return jsonify({'success': False, 'error': 'No text provided'})
        
#         if language not in SIGN_LANGUAGES:
#             language = DEFAULT_LANGUAGE
        
#         success = text_to_sign(text, language, STATIC_VIDEO_PATH)
        
#         if success and os.path.exists(STATIC_VIDEO_PATH):
#             return jsonify({
#                 'success': True,
#                 'message': f'Video created for: {text}',
#                 'video_url': f'/video?t={os.path.getmtime(STATIC_VIDEO_PATH)}'
#             })
#         else:
#             return jsonify({'success': False, 'error': 'Could not generate video'})
#     except Exception as e:
#         return jsonify({'success': False, 'error': str(e)})

# @app.route('/video')
# def serve_video():
#     if os.path.exists(STATIC_VIDEO_PATH):
#         return send_file(STATIC_VIDEO_PATH, as_attachment=False, mimetype='video/mp4')
#     return jsonify({'error': 'Video not found'}), 404

# # ===== INDIVIDUAL SIGN TO TEXT ROUTES =====
# @app.route('/start_individual')
# def start_individual():
#     global individual_sentence, last_individual_gesture
#     try:
#         language = request.args.get('language', 'asl')
#         if language not in ['asl', 'bsl', 'isl']:
#             language = 'asl'
            
#         print(f"🔄 [INDIVIDUAL] Starting {language.upper()}...")
        
#         stop_individual_recognition()
#         time.sleep(2)
        
#         success = init_individual_recognition(language)
#         if success:
#             individual_sentence = ""
#             last_individual_gesture = ""
#             return jsonify({
#                 'success': True, 
#                 'message': f'{language.upper()} Individual recognition started', 
#                 'language': language.upper()
#             })
#         else:
#             return jsonify({'success': False, 'error': f'Failed to start {language.upper()}'})
#     except Exception as e:
#         return jsonify({'success': False, 'error': str(e)})

# @app.route('/stop_individual')
# def stop_individual():
#     stop_individual_recognition()
#     return jsonify({'success': True, 'message': 'Individual recognition stopped'})

# @app.route('/individual_feed')
# def individual_feed():
#     if not is_individual_running:
#         return jsonify({'error': 'Individual recognition not running'}), 400
#     return Response(generate_individual_frames(), 
#                    mimetype='multipart/x-mixed-replace; boundary=frame')

# @app.route('/get_individual_data')
# def get_individual_data():
#     return jsonify({
#         'current_gesture': individual_gesture,
#         'sentence': individual_sentence.strip(),
#         'running': is_individual_running,
#         'language': individual_language.upper()
#     })

# @app.route('/clear_individual')
# def clear_individual():
#     global individual_sentence, last_individual_gesture
#     individual_sentence = ""
#     last_individual_gesture = ""
#     return jsonify({'success': True, 'message': 'Text cleared'})

# # ===== BIDIRECTIONAL TRANSLATION ROUTES =====
# @app.route('/start_bidirectional')
# def start_bidirectional():
#     global bidirectional_text, translated_video_queue, current_translated_video
#     try:
#         source = request.args.get('source', 'asl')
#         target = request.args.get('target', 'bsl')
        
#         if source not in ['asl', 'bsl', 'isl']:
#             source = 'asl'
#         if target not in ['asl', 'bsl', 'isl']:
#             target = 'bsl'
            
#         print(f"🔄 [BIDIRECTIONAL] Starting: {source.upper()} → {target.upper()}...")
        
#         stop_bidirectional_recognition()
#         time.sleep(2)
        
#         success = init_bidirectional_recognition(source, target)
#         if success:
#             bidirectional_text = ""
#             translated_video_queue = []
#             current_translated_video = None
#             return jsonify({
#                 'success': True, 
#                 'message': f'Translation started: {source.upper()} → {target.upper()}',
#                 'source': source.upper(),
#                 'target': target.upper()
#             })
#         else:
#             return jsonify({'success': False, 'error': 'Failed to start translation'})
#     except Exception as e:
#         return jsonify({'success': False, 'error': str(e)})

# @app.route('/stop_bidirectional')
# def stop_bidirectional():
#     stop_bidirectional_recognition()
#     return jsonify({'success': True, 'message': 'Translation stopped'})

# @app.route('/bidirectional_feed')
# def bidirectional_feed():
#     if not is_bidirectional_running:
#         return jsonify({'error': 'Translation not running'}), 400
#     return Response(generate_bidirectional_frames(), 
#                    mimetype='multipart/x-mixed-replace; boundary=frame')

# @app.route('/get_bidirectional_data')
# def get_bidirectional_data():
#     with video_queue_lock:
#         latest_video = current_translated_video.copy() if current_translated_video else None
    
#     return jsonify({
#         'current_gesture': bidirectional_gesture,
#         'text': bidirectional_text.strip(),
#         'running': is_bidirectional_running,
#         'source_language': source_language.upper(),
#         'target_language': target_language.upper(),
#         'latest_video': latest_video,
#         'video_count': len(translated_video_queue)
#     })

# @app.route('/clear_bidirectional')
# def clear_bidirectional():
#     global bidirectional_text
#     bidirectional_text = ""
#     return jsonify({'success': True, 'message': 'Translation text cleared'})

# @app.route('/get_translated_videos')
# def get_translated_videos():
#     """Get list of all translated videos"""
#     with video_queue_lock:
#         videos = translated_video_queue.copy()
#     return jsonify({
#         'success': True,
#         'videos': videos
#     })

# @app.route('/translated_video/<filename>')
# def serve_translated_video(filename):
#     """Serve a specific translated video"""
#     video_path = os.path.join("static", filename)
#     if os.path.exists(video_path):
#         return send_file(video_path, as_attachment=False, mimetype='video/mp4')
#     return jsonify({'error': 'Video not found'}), 404

# # ===== DEBUG ROUTE =====
# @app.route('/debug')
# def debug_info():
#     return jsonify({
#         'text_to_sign': {
#             'languages': list(SIGN_LANGUAGES.keys()),
#             'output_path': STATIC_VIDEO_PATH
#         },
#         'individual': {
#             'language': individual_language,
#             'status': 'running' if is_individual_running else 'stopped',
#             'sentence': individual_sentence,
#             'streaming': is_individual_streaming
#         },
#         'bidirectional': {
#             'source': source_language,
#             'target': target_language,
#             'status': 'running' if is_bidirectional_running else 'stopped',
#             'text': bidirectional_text,
#             'streaming': is_bidirectional_streaming,
#             'video_count': len(translated_video_queue)
#         }
#     })

# if __name__ == '__main__':
#     os.makedirs("static", exist_ok=True)
    
#     print("🚀 Starting Complete Sign Language Translation App...")
#     print("\n📁 Available Sign Languages:")
#     for lang in SIGN_LANGUAGES:
#         signs = get_words_in_database(lang)
#         print(f"   - {lang.upper()}: {len(signs)} signs")
    
#     print("\n🌐 Server starting on http://localhost:5001")
#     print("\n✨ Features:")
#     print("   1️⃣  Text to Sign - Convert text to sign language videos")
#     print("   2️⃣  Individual Sign to Text - Simple sign recognition → text")
#     print("   3️⃣  Bidirectional Translation - Sign in one language → video in another")
#     print("\n   Supported Languages: ASL, BSL, ISL")
#     print("\n" + "="*60)
    
#     app.run(host='0.0.0.0', port=5001, debug=True, threaded=True)



#v11


# v12-to create video
# from flask import Flask, render_template, request, jsonify, send_file, Response
# import sys
# import os
# import nltk
# import re
# import cv2
# import time
# import threading
# import json
# from nltk.tokenize import word_tokenize
# from difflib import SequenceMatcher
# from moviepy import VideoFileClip, concatenate_videoclips

# sys.path.append(os.path.dirname(__file__))

# app = Flask(__name__)

# try:
#     nltk.data.find("tokenizers/punkt")
# except LookupError:
#     nltk.download("punkt")

# # CONSTANTS
# BASE_DIR = os.path.dirname(os.path.abspath(__file__))
# SIGN_LANGUAGES = {
#     "asl": "signs",
#     "bsl": "signs_bsl", 
#     "isl": "signs_isl"
# }
# DEFAULT_LANGUAGE = "asl"
# SIMILARITY_RATIO = 0.9

# # Global variables for INDIVIDUAL sign to text
# individual_recognizer = None
# individual_camera = None
# is_individual_running = False
# individual_gesture = "No gesture detected"
# individual_sentence = ""
# last_individual_time = time.time()
# last_individual_gesture = ""
# individual_frame = None
# individual_frame_lock = threading.Lock()
# is_individual_streaming = False
# individual_language = "asl"

# # Global variables for BIDIRECTIONAL translation
# bidirectional_recognizer = None
# bidirectional_camera = None
# is_bidirectional_running = False
# bidirectional_gesture = "No gesture detected"
# bidirectional_text = ""
# last_bidirectional_time = time.time()
# bidirectional_frame = None
# bidirectional_frame_lock = threading.Lock()
# is_bidirectional_streaming = False
# source_language = "asl"
# target_language = "bsl"
# translated_video_queue = []  # Queue to store generated videos
# current_translated_video = None
# video_queue_lock = threading.Lock()
# gesture_buffer = []  # Buffer to store gestures for combined video
# COMBINE_AFTER_GESTURES = 7  # Combine videos after 7 gestures

# # Global variables for VIDEO CALL TRANSLATION
# video_call_sessions = {}
# video_call_lock = threading.Lock()

# # ==================== TEXT TO SIGN ====================

# def get_signs_path(language):
#     folder_name = SIGN_LANGUAGES.get(language, SIGN_LANGUAGES[DEFAULT_LANGUAGE])
#     return os.path.join(BASE_DIR, folder_name)

# def get_words_in_database(language):
#     signs_path = get_signs_path(language)
#     if not os.path.exists(signs_path):
#         return []
#     vids = [f for f in os.listdir(signs_path) if f.endswith(".mp4")]
#     vid_names = [v[:-4].lower() for v in vids]
#     return vid_names

# def similar(a, b):
#     return SequenceMatcher(None, a, b).ratio()

# def find_in_db(w, language):
#     phrase_match = f"{w.replace(' ', '_')}".lower()
#     available_signs = get_words_in_database(language)
#     if phrase_match in available_signs:
#         return phrase_match
#     best_score = -1.0
#     best_vid_name = None
#     for v in available_signs:
#         s = similar(w, v)
#         if s > best_score:
#             best_score = s
#             best_vid_name = v
#     if best_score >= SIMILARITY_RATIO:
#         return best_vid_name
#     return None

# def spell_word(word, language):
#     available_signs = get_words_in_database(language)
#     spelled = []
#     for ch in word:
#         if ch in available_signs:
#             spelled.append(ch)
#         else:
#             return None
#     return spelled

# def merge_signs(sign_sequence, language, output_path):
#     """Merge multiple signs into one video with larger frame"""
#     clips = []
#     signs_path = get_signs_path(language)
#     for sign in sign_sequence:
#         sign_path = os.path.join(signs_path, f"{sign}.mp4")
#         if os.path.exists(sign_path):
#             try:
#                 clip = VideoFileClip(sign_path, audio=False)
#                 # Increase frame size significantly - much larger and wider
#                 clip = clip.resized(height=500)  # Increased to 500px for better visibility
#                 clip = clip.without_audio()
#                 clips.append(clip)
#             except Exception as e:
#                 print(f"❌ Error loading sign {sign}: {e}")
#                 return False
#         else:
#             print(f"❌ Sign not found: {sign_path}")
#             return False
#     if clips:
#         try:
#             final_clip = concatenate_videoclips(clips, method="compose")
#             os.makedirs(os.path.dirname(output_path), exist_ok=True)
            
#             # Use higher quality settings for better output
#             final_clip.write_videofile(
#                 output_path, 
#                 codec="libx264", 
#                 audio=False, 
#                 fps=24,
#                 bitrate="3000k"  # Higher bitrate for better quality
#             )
#             for clip in clips:
#                 clip.close()
#             final_clip.close()
#             return True
#         except Exception as e:
#             print(f"❌ Error merging signs: {e}")
#             return False
#     return False

# def text_to_sign(text, language, output_path):
#     sanitized_text = re.sub(r"[^a-zA-Z\s]", "", text).lower()
#     phrase_mappings = {
#         "what is your name": "what_is_your_name",
#         "how are you": "how_are_you",
#         "im great": "im_great",
#         "my name is": "my_name_is",
#         "good morning": "goodmorning"
#     }
#     if sanitized_text in phrase_mappings:
#         return merge_signs([phrase_mappings[sanitized_text]], language, output_path)
#     words = sanitized_text.split()
#     final_sequence = []
#     for w in words:
#         db_match = find_in_db(w, language)
#         if db_match:
#             final_sequence.append(db_match)
#         else:
#             spelled = spell_word(w, language)
#             if spelled:
#                 final_sequence.extend(spelled)
#     if final_sequence:
#         return merge_signs(final_sequence, language, output_path)
#     return False

# # ==================== VIDEO CALL TRANSLATION FUNCTIONS ====================

# def create_video_call_session(session_id, mode, config):
#     """Create a new video call session with translation settings"""
#     with video_call_lock:
#         video_call_sessions[session_id] = {
#             'mode': mode,
#             'config': config,
#             'created_at': time.time(),
#             'last_activity': time.time(),
#             'recognized_text': '',
#             'gesture_buffer': [],
#             'current_gesture': 'No gesture detected',
#             'is_active': True
#         }
#     print(f"🎯 Created video call session {session_id}: {mode} mode")
#     return video_call_sessions[session_id]

# def get_video_call_session(session_id):
#     """Get video call session data"""
#     with video_call_lock:
#         session = video_call_sessions.get(session_id)
#         if session:
#             session['last_activity'] = time.time()
#         return session

# def update_video_call_session(session_id, updates):
#     """Update video call session data"""
#     with video_call_lock:
#         if session_id in video_call_sessions:
#             video_call_sessions[session_id].update(updates)
#             video_call_sessions[session_id]['last_activity'] = time.time()
#             return True
#     return False

# def cleanup_old_sessions():
#     """Clean up old video call sessions"""
#     current_time = time.time()
#     with video_call_lock:
#         expired_sessions = []
#         for session_id, session in video_call_sessions.items():
#             if current_time - session['last_activity'] > 3600:  # 1 hour
#                 expired_sessions.append(session_id)
        
#         for session_id in expired_sessions:
#             del video_call_sessions[session_id]
#             print(f"🧹 Cleaned up expired session: {session_id}")

# # ==================== INDIVIDUAL SIGN TO TEXT ====================

# def init_individual_recognition(language="asl"):
#     """Initialize INDIVIDUAL sign to text recognition"""
#     global individual_recognizer, individual_camera, is_individual_running, individual_language
    
#     print(f"🔧 [INDIVIDUAL] Initializing {language.upper()} sign recognition...")
#     individual_language = language
    
#     try:
#         if individual_camera is not None:
#             print("🔄 [INDIVIDUAL] Releasing existing camera...")
#             try:
#                 individual_camera.release()
#             except:
#                 pass
#             time.sleep(1)
#             individual_camera = None
        
#         if individual_recognizer is not None:
#             try:
#                 del individual_recognizer
#             except:
#                 pass
#             individual_recognizer = None
        
#         from gesture_recognition import GestureRecognizer
#         individual_recognizer = GestureRecognizer(language=language)
        
#         print("📷 [INDIVIDUAL] Opening camera...")
#         individual_camera = cv2.VideoCapture(0, cv2.CAP_DSHOW)
        
#         if not individual_camera.isOpened():
#             print("❌ [INDIVIDUAL] Failed with DirectShow, trying default...")
#             individual_camera = cv2.VideoCapture(0)
            
#         if not individual_camera.isOpened():
#             print("❌ [INDIVIDUAL] Failed to open camera")
#             return False
            
#         individual_camera.set(cv2.CAP_PROP_FRAME_WIDTH, 640)
#         individual_camera.set(cv2.CAP_PROP_FRAME_HEIGHT, 480)
#         individual_camera.set(cv2.CAP_PROP_BUFFERSIZE, 1)
        
#         ret, frame = individual_camera.read()
#         if not ret:
#             print("❌ [INDIVIDUAL] Failed to read from camera")
#             individual_camera.release()
#             individual_camera = None
#             return False
        
#         is_individual_running = True
#         print(f"✅ [INDIVIDUAL] {language.upper()} recognition initialized")
        
#         global individual_sentence, last_individual_gesture
#         individual_sentence = ""
#         last_individual_gesture = ""
        
#         thread = threading.Thread(target=process_individual_frames, daemon=True)
#         thread.start()
        
#         return True
        
#     except Exception as e:
#         print(f"❌ [INDIVIDUAL] Failed to initialize: {e}")
#         if individual_camera:
#             individual_camera.release()
#         individual_camera = None
#         is_individual_running = False
#         return False

# def process_individual_frames():
#     """Process frames for INDIVIDUAL sign to text"""
#     global individual_frame, individual_gesture, individual_sentence, individual_language
#     global last_individual_time, last_individual_gesture
    
#     print(f"🎥 [INDIVIDUAL] Starting frame processing...")
    
#     while is_individual_running:
#         try:
#             if not individual_camera or not individual_camera.isOpened():
#                 time.sleep(0.1)
#                 continue
            
#             ret, frame = individual_camera.read()
#             if not ret:
#                 time.sleep(0.1)
#                 continue
            
#             frame = cv2.flip(frame, 1)
            
#             if individual_recognizer:
#                 try:
#                     processed_frame, detected_gesture = individual_recognizer.recognize_gesture(frame)
#                     individual_gesture = detected_gesture
                    
#                     current_time = time.time()
#                     if (current_time - last_individual_time > 2.0 and
#                         detected_gesture not in ["No hand detected", "Unknown", "Hand detected", "Error", "Analyzing...", "No gesture detected"]):
#                         individual_sentence += detected_gesture + " "
#                         last_individual_gesture = detected_gesture
#                         last_individual_time = current_time
#                         print(f"📝 [INDIVIDUAL] Added: {detected_gesture}")
                    
#                     height, width = processed_frame.shape[:2]
#                     overlay = processed_frame.copy()
#                     cv2.rectangle(overlay, (10, 10), (width - 10, 120), (0, 0, 0), -1)
#                     cv2.rectangle(overlay, (10, height - 60), (width - 10, height - 10), (0, 0, 0), -1)
#                     processed_frame = cv2.addWeighted(processed_frame, 0.7, overlay, 0.3, 0)
                    
#                     cv2.putText(processed_frame, f"Mode: Individual Sign to Text", 
#                                (20, 30), cv2.FONT_HERSHEY_SIMPLEX, 0.6, (255, 255, 0), 2)
#                     cv2.putText(processed_frame, f"Language: {individual_language.upper()}", 
#                                (20, 60), cv2.FONT_HERSHEY_SIMPLEX, 0.6, (0, 255, 255), 2)
#                     cv2.putText(processed_frame, f"Gesture: {individual_gesture}", 
#                                (20, 90), cv2.FONT_HERSHEY_SIMPLEX, 0.6, (0, 255, 0), 2)
#                     cv2.putText(processed_frame, f"Text: {individual_sentence.strip()}", 
#                                (20, height - 30), cv2.FONT_HERSHEY_SIMPLEX, 0.5, (255, 255, 255), 1)
                    
#                     with individual_frame_lock:
#                         individual_frame = processed_frame.copy()
                        
#                 except Exception as e:
#                     print(f"❌ [INDIVIDUAL] Processing error: {e}")
#                     with individual_frame_lock:
#                         individual_frame = frame.copy()
#             else:
#                 with individual_frame_lock:
#                     individual_frame = frame.copy()
            
#         except Exception as e:
#             print(f"❌ [INDIVIDUAL] Frame error: {e}")
#             time.sleep(0.1)
    
#     print("🛑 [INDIVIDUAL] Frame processing stopped")

# def generate_individual_frames():
#     """Generate frames for INDIVIDUAL streaming"""
#     global is_individual_streaming
    
#     if is_individual_streaming:
#         print("⚠️ [INDIVIDUAL] Already streaming")
#         return
    
#     is_individual_streaming = True
#     print("📡 [INDIVIDUAL] Starting stream...")
    
#     try:
#         while is_individual_running:
#             with individual_frame_lock:
#                 if individual_frame is None:
#                     time.sleep(0.1)
#                     continue
#                 frame = individual_frame.copy()
            
#             ret, buffer = cv2.imencode('.jpg', frame, [cv2.IMWRITE_JPEG_QUALITY, 85])
#             if not ret:
#                 continue
            
#             yield (b'--frame\r\n'
#                    b'Content-Type: image/jpeg\r\n\r\n' + buffer.tobytes() + b'\r\n')
            
#             time.sleep(0.033)
#     except Exception as e:
#         print(f"❌ [INDIVIDUAL] Stream error: {e}")
#     finally:
#         is_individual_streaming = False
#         print("📡 [INDIVIDUAL] Stream ended")

# def stop_individual_recognition():
#     """Stop INDIVIDUAL recognition"""
#     global is_individual_running, individual_camera, individual_frame, individual_recognizer
    
#     print("🔄 [INDIVIDUAL] Stopping recognition...")
#     is_individual_running = False
#     time.sleep(1)
    
#     if individual_camera:
#         try:
#             individual_camera.release()
#             print("✅ [INDIVIDUAL] Camera released")
#         except Exception as e:
#             print(f"❌ [INDIVIDUAL] Error releasing camera: {e}")
#         individual_camera = None
    
#     if individual_recognizer:
#         try:
#             del individual_recognizer
#             print("✅ [INDIVIDUAL] Recognizer cleaned up")
#         except Exception as e:
#             print(f"❌ [INDIVIDUAL] Error cleaning up: {e}")
#         individual_recognizer = None
    
#     individual_frame = None
#     cv2.destroyAllWindows()
#     print("✅ [INDIVIDUAL] Stopped")

# # ==================== BIDIRECTIONAL TRANSLATION ====================

# def translate_gesture_to_language(gesture_text, source_lang, target_lang):
#     """Translate gesture between sign languages"""
#     if not gesture_text or gesture_text in ["No hand detected", "Unknown", "Hand detected", "Error", "Analyzing...", "No gesture detected"]:
#         return None
    
#     gesture_text_upper = gesture_text.upper()
    
#     # For alphabets and common signs
#     if len(gesture_text_upper) == 1 and gesture_text_upper.isalpha():
#         return gesture_text_upper.lower()
    
#     # ISL specific mappings
#     if target_lang == "isl":
#         isl_mappings = {
#             "hello": "namaste",
#             "thank you": "dhanyavad",
#             "please": "kripaya",
#             "yes": "haan",
#             "no": "nahi",
#             "sorry": "ksama",
#             "help": "madad"
#         }
#         if gesture_text.lower() in isl_mappings:
#             return isl_mappings[gesture_text.lower()]
    
#     return gesture_text.lower()

# def create_combined_video(gesture_sequence, target_language):
#     """Create a combined video from multiple gestures - REPLACE previous"""
#     if not gesture_sequence:
#         return None
    
#     # Use fixed filename to REPLACE previous video
#     video_filename = "latest_combined.mp4"
#     video_path = os.path.join("static", video_filename)
    
#     # Remove previous video if exists (this ensures replacement)
#     if os.path.exists(video_path):
#         try:
#             os.remove(video_path)
#             print(f"🗑️ Removed previous combined video to make space for new one")
#         except Exception as e:
#             print(f"⚠️ Could not remove previous video: {e}")
    
#     success = merge_signs(gesture_sequence, target_language, video_path)
    
#     if success:
#         return {
#             'filename': video_filename,
#             'path': video_path,
#             'timestamp': int(time.time() * 1000),
#             'gestures': gesture_sequence,
#             'count': len(gesture_sequence),
#             'source_lang': source_language,
#             'target_lang': target_language
#         }
#     return None

# def init_bidirectional_recognition(source_lang="asl", target_lang="bsl"):
#     """Initialize BIDIRECTIONAL translation"""
#     global bidirectional_recognizer, bidirectional_camera, is_bidirectional_running
#     global source_language, target_language, gesture_buffer
    
#     print(f"🔧 [BIDIRECTIONAL] Initializing: {source_lang.upper()} → {target_lang.upper()}...")
#     source_language = source_lang
#     target_language = target_lang
    
#     try:
#         if bidirectional_camera is not None:
#             print("🔄 [BIDIRECTIONAL] Releasing existing camera...")
#             try:
#                 bidirectional_camera.release()
#             except:
#                 pass
#             time.sleep(1)
#             bidirectional_camera = None
        
#         if bidirectional_recognizer is not None:
#             try:
#                 del bidirectional_recognizer
#             except:
#                 pass
#             bidirectional_recognizer = None
        
#         from gesture_recognition import GestureRecognizer
#         bidirectional_recognizer = GestureRecognizer(language=source_lang)
        
#         print("📷 [BIDIRECTIONAL] Opening camera...")
#         bidirectional_camera = cv2.VideoCapture(0, cv2.CAP_DSHOW)
        
#         if not bidirectional_camera.isOpened():
#             print("❌ [BIDIRECTIONAL] Failed with DirectShow, trying default...")
#             bidirectional_camera = cv2.VideoCapture(0)
            
#         if not bidirectional_camera.isOpened():
#             print("❌ [BIDIRECTIONAL] Failed to open camera")
#             return False
            
#         bidirectional_camera.set(cv2.CAP_PROP_FRAME_WIDTH, 640)
#         bidirectional_camera.set(cv2.CAP_PROP_FRAME_HEIGHT, 480)
#         bidirectional_camera.set(cv2.CAP_PROP_BUFFERSIZE, 1)
        
#         ret, frame = bidirectional_camera.read()
#         if not ret:
#             print("❌ [BIDIRECTIONAL] Failed to read from camera")
#             bidirectional_camera.release()
#             bidirectional_camera = None
#             return False
        
#         is_bidirectional_running = True
#         print(f"✅ [BIDIRECTIONAL] Translation initialized")
        
#         global bidirectional_text, translated_video_queue, current_translated_video, gesture_buffer
#         bidirectional_text = ""
#         translated_video_queue = []
#         current_translated_video = None
#         gesture_buffer = []  # Reset gesture buffer
        
#         thread = threading.Thread(target=process_bidirectional_frames, daemon=True)
#         thread.start()
        
#         return True
        
#     except Exception as e:
#         print(f"❌ [BIDIRECTIONAL] Failed to initialize: {e}")
#         if bidirectional_camera:
#             bidirectional_camera.release()
#         bidirectional_camera = None
#         is_bidirectional_running = False
#         return False

# def process_bidirectional_frames():
#     """Process frames for BIDIRECTIONAL translation"""
#     global bidirectional_frame, bidirectional_gesture, bidirectional_text
#     global last_bidirectional_time, translated_video_queue, current_translated_video, gesture_buffer
    
#     print(f"🎥 [BIDIRECTIONAL] Starting processing: {source_language.upper()} → {target_language.upper()}...")
    
#     while is_bidirectional_running:
#         try:
#             if not bidirectional_camera or not bidirectional_camera.isOpened():
#                 time.sleep(0.1)
#                 continue
            
#             ret, frame = bidirectional_camera.read()
#             if not ret:
#                 time.sleep(0.1)
#                 continue
            
#             frame = cv2.flip(frame, 1)
            
#             if bidirectional_recognizer:
#                 try:
#                     processed_frame, detected_gesture = bidirectional_recognizer.recognize_gesture(frame)
#                     bidirectional_gesture = detected_gesture
                    
#                     current_time = time.time()
#                     if (current_time - last_bidirectional_time > 2.0 and
#                         detected_gesture not in ["No hand detected", "Unknown", "Hand detected", "Error", "Analyzing...", "No gesture detected"]):
                        
#                         bidirectional_text += detected_gesture + " "
#                         last_bidirectional_time = current_time
                        
#                         # Translate the gesture
#                         translated_gesture = translate_gesture_to_language(
#                             detected_gesture, 
#                             source_language, 
#                             target_language
#                         )
                        
#                         if translated_gesture:
#                             # Add to gesture buffer
#                             gesture_buffer.append(translated_gesture)
#                             print(f"📝 [BIDIRECTIONAL] Added to buffer: {detected_gesture} → {translated_gesture} (Buffer: {len(gesture_buffer)}/{COMBINE_AFTER_GESTURES})")
                            
#                             # Check if we have enough gestures to combine
#                             if len(gesture_buffer) >= COMBINE_AFTER_GESTURES:
#                                 print(f"🎬 [BIDIRECTIONAL] Creating LARGE combined video with {len(gesture_buffer)} gestures...")
                                
#                                 # Create combined video (will REPLACE previous)
#                                 combined_video = create_combined_video(gesture_buffer, target_language)
                                
#                                 if combined_video:
#                                     with video_queue_lock:
#                                         # REPLACE the queue with only the latest video
#                                         translated_video_queue = [combined_video]
#                                         current_translated_video = combined_video
                                    
#                                     print(f"✅ [BIDIRECTIONAL] Created LARGE combined video: {combined_video['filename']}")
#                                     print(f"   ↳ REPLACED previous video with new one")
#                                     print(f"   ↳ Gestures: {', '.join(gesture_buffer)}")
                                    
#                                     # Clear buffer after creating combined video
#                                     gesture_buffer = []
#                                 else:
#                                     print(f"❌ [BIDIRECTIONAL] Failed to create combined video")
                    
#                     # Display buffer status on frame
#                     height, width = processed_frame.shape[:2]
#                     overlay = processed_frame.copy()
#                     cv2.rectangle(overlay, (10, 10), (width - 10, 160), (0, 0, 0), -1)
#                     cv2.rectangle(overlay, (10, height - 60), (width - 10, height - 10), (0, 0, 0), -1)
#                     processed_frame = cv2.addWeighted(processed_frame, 0.7, overlay, 0.3, 0)
                    
#                     cv2.putText(processed_frame, f"Mode: Bidirectional Translation", 
#                                (20, 30), cv2.FONT_HERSHEY_SIMPLEX, 0.6, (255, 255, 0), 2)
#                     cv2.putText(processed_frame, f"Input: {source_language.upper()}", 
#                                (20, 60), cv2.FONT_HERSHEY_SIMPLEX, 0.6, (0, 255, 255), 2)
#                     cv2.putText(processed_frame, f"Output: {target_language.upper()}", 
#                                (20, 90), cv2.FONT_HERSHEY_SIMPLEX, 0.6, (255, 0, 255), 2)
#                     cv2.putText(processed_frame, f"Gesture: {bidirectional_gesture}", 
#                                (20, 120), cv2.FONT_HERSHEY_SIMPLEX, 0.6, (0, 255, 0), 2)
#                     cv2.putText(processed_frame, f"Buffer: {len(gesture_buffer)}/{COMBINE_AFTER_GESTURES}", 
#                                (20, 150), cv2.FONT_HERSHEY_SIMPLEX, 0.6, (255, 255, 255), 2)
#                     cv2.putText(processed_frame, "Hold gesture for 2 seconds", 
#                                (20, height - 30), cv2.FONT_HERSHEY_SIMPLEX, 0.4, (255, 255, 0), 1)
                    
#                     with bidirectional_frame_lock:
#                         bidirectional_frame = processed_frame.copy()
                        
#                 except Exception as e:
#                     print(f"❌ [BIDIRECTIONAL] Processing error: {e}")
#                     with bidirectional_frame_lock:
#                         bidirectional_frame = frame.copy()
#             else:
#                 with bidirectional_frame_lock:
#                     bidirectional_frame = frame.copy()
            
#         except Exception as e:
#             print(f"❌ [BIDIRECTIONAL] Frame error: {e}")
#             time.sleep(0.1)
    
#     print("🛑 [BIDIRECTIONAL] Processing stopped")

# def generate_bidirectional_frames():
#     """Generate frames for BIDIRECTIONAL streaming"""
#     global is_bidirectional_streaming
    
#     if is_bidirectional_streaming:
#         print("⚠️ [BIDIRECTIONAL] Already streaming")
#         return
    
#     is_bidirectional_streaming = True
#     print("📡 [BIDIRECTIONAL] Starting stream...")
    
#     try:
#         while is_bidirectional_running:
#             with bidirectional_frame_lock:
#                 if bidirectional_frame is None:
#                     time.sleep(0.1)
#                     continue
#                 frame = bidirectional_frame.copy()
            
#             ret, buffer = cv2.imencode('.jpg', frame, [cv2.IMWRITE_JPEG_QUALITY, 85])
#             if not ret:
#                 continue
            
#             yield (b'--frame\r\n'
#                    b'Content-Type: image/jpeg\r\n\r\n' + buffer.tobytes() + b'\r\n')
            
#             time.sleep(0.033)
#     except Exception as e:
#         print(f"❌ [BIDIRECTIONAL] Stream error: {e}")
#     finally:
#         is_bidirectional_streaming = False
#         print("📡 [BIDIRECTIONAL] Stream ended")

# def stop_bidirectional_recognition():
#     """Stop BIDIRECTIONAL translation"""
#     global is_bidirectional_running, bidirectional_camera, bidirectional_frame, bidirectional_recognizer
#     global gesture_buffer
    
#     print("🔄 [BIDIRECTIONAL] Stopping...")
#     is_bidirectional_running = False
#     time.sleep(1)
    
#     if bidirectional_camera:
#         try:
#             bidirectional_camera.release()
#             print("✅ [BIDIRECTIONAL] Camera released")
#         except Exception as e:
#             print(f"❌ [BIDIRECTIONAL] Error releasing camera: {e}")
#         bidirectional_camera = None
    
#     if bidirectional_recognizer:
#         try:
#             del bidirectional_recognizer
#             print("✅ [BIDIRECTIONAL] Recognizer cleaned up")
#         except Exception as e:
#             print(f"❌ [BIDIRECTIONAL] Error cleaning up: {e}")
#         bidirectional_recognizer = None
    
#     bidirectional_frame = None
#     gesture_buffer = []  # Clear buffer
#     cv2.destroyAllWindows()
#     print("✅ [BIDIRECTIONAL] Stopped")

# # ==================== VIDEO CALL ROUTES ====================

# @app.route('/video-call')
# def video_call():
#     """Serve the video call page with translation modes"""
#     return """
# <!DOCTYPE html>
# <html lang="en">
# <head>
#     <meta charset="UTF-8">
#     <meta name="viewport" content="width=device-width, initial-scale=1.0">
#     <title>Video Call - Sign Language Project</title>
#     <!-- Include all the CSS and JavaScript from the main index.html -->
#     <!-- This would be the same as the main page but focused on video call -->
# </head>
# <body>
#     <!-- The video call interface with mode selection -->
#     <!-- This would be embedded in the main page now -->
# </body>
# </html>
#     """

# @app.route('/create_video_call_session', methods=['POST'])
# def create_video_call_session_route():
#     """Create a new video call session with translation mode"""
#     try:
#         data = request.json
#         mode = data.get('mode')
#         config = data.get('config', {})
        
#         if not mode:
#             return jsonify({'success': False, 'error': 'No mode specified'})
        
#         session_id = f"vc_{int(time.time() * 1000)}_{hash(str(data)) % 10000}"
#         session = create_video_call_session(session_id, mode, config)
        
#         return jsonify({
#             'success': True,
#             'session_id': session_id,
#             'mode': mode,
#             'config': config
#         })
        
#     except Exception as e:
#         return jsonify({'success': False, 'error': str(e)})

# @app.route('/get_video_call_session/<session_id>')
# def get_video_call_session_route(session_id):
#     """Get video call session data"""
#     try:
#         session = get_video_call_session(session_id)
#         if not session:
#             return jsonify({'success': False, 'error': 'Session not found'})
        
#         return jsonify({
#             'success': True,
#             'session': session
#         })
        
#     except Exception as e:
#         return jsonify({'success': False, 'error': str(e)})

# @app.route('/update_video_call_session/<session_id>', methods=['POST'])
# def update_video_call_session_route(session_id):
#     """Update video call session with new data"""
#     try:
#         data = request.json
#         success = update_video_call_session(session_id, data)
        
#         if success:
#             return jsonify({'success': True})
#         else:
#             return jsonify({'success': False, 'error': 'Session not found'})
            
#     except Exception as e:
#         return jsonify({'success': False, 'error': str(e)})

# @app.route('/video_call_translate_text', methods=['POST'])
# def video_call_translate_text():
#     """Translate text for video call (Text to Sign mode)"""
#     try:
#         data = request.json
#         text = data.get('text', '').strip()
#         target_language = data.get('target_language', 'asl')
#         session_id = data.get('session_id')
        
#         if not text:
#             return jsonify({'success': False, 'error': 'No text provided'})
        
#         if target_language not in SIGN_LANGUAGES:
#             target_language = DEFAULT_LANGUAGE
        
#         # Create video for the text
#         video_filename = f"video_call_{session_id}_{int(time.time())}.mp4"
#         output_path = os.path.join("static", video_filename)
        
#         success = text_to_sign(text, target_language, output_path)
        
#         if success and os.path.exists(output_path):
#             # Update session if provided
#             if session_id:
#                 update_video_call_session(session_id, {
#                     'last_translation': text,
#                     'translation_time': time.time()
#                 })
            
#             return jsonify({
#                 'success': True,
#                 'video_url': f'/video/video_call?filename={video_filename}',
#                 'text': text,
#                 'target_language': target_language
#             })
#         else:
#             return jsonify({'success': False, 'error': 'Could not generate video'})
            
#     except Exception as e:
#         return jsonify({'success': False, 'error': str(e)})

# @app.route('/video_call_process_gesture', methods=['POST'])
# def video_call_process_gesture():
#     """Process gesture for video call (Sign to Text mode)"""
#     try:
#         data = request.json
#         gesture = data.get('gesture', '').strip()
#         source_language = data.get('source_language', 'asl')
#         session_id = data.get('session_id')
        
#         if not gesture or gesture in ["No hand detected", "Unknown", "Hand detected", "Error", "Analyzing...", "No gesture detected"]:
#             return jsonify({'success': False, 'error': 'No valid gesture'})
        
#         # Update session with recognized text
#         if session_id:
#             session = get_video_call_session(session_id)
#             if session:
#                 current_text = session.get('recognized_text', '')
#                 if gesture not in current_text:
#                     new_text = current_text + " " + gesture if current_text else gesture
#                     update_video_call_session(session_id, {
#                         'recognized_text': new_text.strip(),
#                         'current_gesture': gesture,
#                         'last_gesture_time': time.time()
#                     })
        
#         return jsonify({
#             'success': True,
#             'gesture': gesture,
#             'source_language': source_language,
#             'timestamp': time.time()
#         })
        
#     except Exception as e:
#         return jsonify({'success': False, 'error': str(e)})

# @app.route('/video/video_call')
# def serve_video_call_video():
#     """Serve video call generated videos"""
#     filename = request.args.get('filename')
#     if not filename:
#         return jsonify({'error': 'No filename provided'}), 400
    
#     video_path = os.path.join("static", filename)
#     if os.path.exists(video_path):
#         return send_file(video_path, as_attachment=False, mimetype='video/mp4')
#     else:
#         return jsonify({'error': 'Video not found'}), 404

# # ==================== FLASK ROUTES ====================

# @app.route('/')
# def index():
#     return render_template('index.html')

# # ===== TEXT TO SIGN ROUTES =====
# @app.route('/translate', methods=['POST'])
# def translate_text():
#     try:
#         data = request.json
#         text = data.get('text', '').strip()
#         language = data.get('language', 'asl')
        
#         if not text:
#             return jsonify({'success': False, 'error': 'No text provided'})
        
#         if language not in SIGN_LANGUAGES:
#             language = DEFAULT_LANGUAGE
        
#         # Use fixed filename for text-to-sign - REPLACES previous
#         output_path = os.path.join("static", "latest_text_to_sign.mp4")
        
#         # Remove previous video if exists (ensures replacement)
#         if os.path.exists(output_path):
#             try:
#                 os.remove(output_path)
#                 print(f"🗑️ Removed previous text-to-sign video to make space for new one")
#             except Exception as e:
#                 print(f"⚠️ Could not remove previous video: {e}")
        
#         success = text_to_sign(text, language, output_path)
        
#         if success and os.path.exists(output_path):
#             return jsonify({
#                 'success': True,
#                 'message': f'LARGE video created for: {text} (REPLACED previous)',
#                 'video_url': f'/video/text_to_sign?t={int(time.time() * 1000)}'  # Cache busting
#             })
#         else:
#             return jsonify({'success': False, 'error': 'Could not generate video'})
#     except Exception as e:
#         return jsonify({'success': False, 'error': str(e)})

# # New route for text-to-sign video
# @app.route('/video/text_to_sign')
# def serve_text_to_sign_video():
#     video_path = os.path.join("static", "latest_text_to_sign.mp4")
#     if os.path.exists(video_path):
#         print(f"🎬 Serving text-to-sign video: {video_path}")
#         return send_file(video_path, as_attachment=False, mimetype='video/mp4')
#     else:
#         print(f"❌ Text-to-sign video not found: {video_path}")
#         return jsonify({'error': 'Video not found'}), 404

# # Updated route for bidirectional video
# @app.route('/video/bidirectional')
# def serve_bidirectional_video():
#     video_path = os.path.join("static", "latest_combined.mp4")
#     if os.path.exists(video_path):
#         print(f"🎬 Serving bidirectional video: {video_path}")
#         return send_file(video_path, as_attachment=False, mimetype='video/mp4')
#     else:
#         print(f"❌ Bidirectional video not found: {video_path}")
#         return jsonify({'error': 'Video not found'}), 404

# # ===== INDIVIDUAL SIGN TO TEXT ROUTES =====
# @app.route('/start_individual')
# def start_individual():
#     global individual_sentence, last_individual_gesture
#     try:
#         language = request.args.get('language', 'asl')
#         if language not in ['asl', 'bsl', 'isl']:
#             language = 'asl'
            
#         print(f"🔄 [INDIVIDUAL] Starting {language.upper()}...")
        
#         stop_individual_recognition()
#         time.sleep(2)
        
#         success = init_individual_recognition(language)
#         if success:
#             individual_sentence = ""
#             last_individual_gesture = ""
#             return jsonify({
#                 'success': True, 
#                 'message': f'{language.upper()} Individual recognition started', 
#                 'language': language.upper()
#             })
#         else:
#             return jsonify({'success': False, 'error': f'Failed to start {language.upper()}'})
#     except Exception as e:
#         return jsonify({'success': False, 'error': str(e)})

# @app.route('/stop_individual')
# def stop_individual():
#     stop_individual_recognition()
#     return jsonify({'success': True, 'message': 'Individual recognition stopped'})

# @app.route('/individual_feed')
# def individual_feed():
#     if not is_individual_running:
#         return jsonify({'error': 'Individual recognition not running'}), 400
#     return Response(generate_individual_frames(), 
#                    mimetype='multipart/x-mixed-replace; boundary=frame')

# @app.route('/get_individual_data')
# def get_individual_data():
#     return jsonify({
#         'current_gesture': individual_gesture,
#         'sentence': individual_sentence.strip(),
#         'running': is_individual_running,
#         'language': individual_language.upper()
#     })

# @app.route('/clear_individual')
# def clear_individual():
#     global individual_sentence, last_individual_gesture
#     individual_sentence = ""
#     last_individual_gesture = ""
#     return jsonify({'success': True, 'message': 'Text cleared'})

# # ===== BIDIRECTIONAL TRANSLATION ROUTES =====
# @app.route('/start_bidirectional')
# def start_bidirectional():
#     global bidirectional_text, translated_video_queue, current_translated_video, gesture_buffer
#     try:
#         source = request.args.get('source', 'asl')
#         target = request.args.get('target', 'bsl')
        
#         if source not in ['asl', 'bsl', 'isl']:
#             source = 'asl'
#         if target not in ['asl', 'bsl', 'isl']:
#             target = 'bsl'
            
#         print(f"🔄 [BIDIRECTIONAL] Starting: {source.upper()} → {target.upper()}...")
        
#         stop_bidirectional_recognition()
#         time.sleep(2)
        
#         success = init_bidirectional_recognition(source, target)
#         if success:
#             bidirectional_text = ""
#             translated_video_queue = []
#             current_translated_video = None
#             gesture_buffer = []
#             return jsonify({
#                 'success': True, 
#                 'message': f'Translation started: {source.upper()} → {target.upper()}',
#                 'source': source.upper(),
#                 'target': target.upper()
#             })
#         else:
#             return jsonify({'success': False, 'error': 'Failed to start translation'})
#     except Exception as e:
#         return jsonify({'success': False, 'error': str(e)})

# @app.route('/stop_bidirectional')
# def stop_bidirectional():
#     stop_bidirectional_recognition()
#     return jsonify({'success': True, 'message': 'Translation stopped'})

# @app.route('/bidirectional_feed')
# def bidirectional_feed():
#     if not is_bidirectional_running:
#         return jsonify({'error': 'Translation not running'}), 400
#     return Response(generate_bidirectional_frames(), 
#                    mimetype='multipart/x-mixed-replace; boundary=frame')

# @app.route('/get_bidirectional_data')
# def get_bidirectional_data():
#     with video_queue_lock:
#         latest_video = current_translated_video.copy() if current_translated_video else None
    
#     # Check if latest combined video exists
#     latest_video_path = os.path.join("static", "latest_combined.mp4")
#     has_latest_video = os.path.exists(latest_video_path)
    
#     return jsonify({
#         'current_gesture': bidirectional_gesture,
#         'text': bidirectional_text.strip(),
#         'running': is_bidirectional_running,
#         'source_language': source_language.upper(),
#         'target_language': target_language.upper(),
#         'latest_video': latest_video,
#         'has_combined_video': has_latest_video,
#         'video_count': len(translated_video_queue),
#         'buffer_count': len(gesture_buffer),
#         'buffer_max': COMBINE_AFTER_GESTURES
#     })

# @app.route('/clear_bidirectional')
# def clear_bidirectional():
#     global bidirectional_text, gesture_buffer
#     bidirectional_text = ""
#     gesture_buffer = []  # Clear buffer when clearing text
#     return jsonify({'success': True, 'message': 'Translation text and buffer cleared'})

# @app.route('/get_translated_videos')
# def get_translated_videos():
#     """Get list of all translated videos"""
#     with video_queue_lock:
#         videos = translated_video_queue.copy()
    
#     # Check if latest combined video exists
#     latest_video_path = os.path.join("static", "latest_combined.mp4")
#     has_latest_video = os.path.exists(latest_video_path)
    
#     return jsonify({
#         'success': True,
#         'videos': videos,
#         'has_latest_video': has_latest_video,
#         'buffer_count': len(gesture_buffer),
#         'buffer_max': COMBINE_AFTER_GESTURES
#     })

# # ===== DEBUG ROUTE =====
# @app.route('/debug')
# def debug_info():
#     # Check if latest videos exist
#     text_to_sign_exists = os.path.exists(os.path.join("static", "latest_text_to_sign.mp4"))
#     bidirectional_exists = os.path.exists(os.path.join("static", "latest_combined.mp4"))
    
#     # Get video call session info
#     with video_call_lock:
#         active_sessions = len(video_call_sessions)
#         session_info = list(video_call_sessions.keys())
    
#     return jsonify({
#         'text_to_sign': {
#             'languages': list(SIGN_LANGUAGES.keys()),
#             'has_latest_video': text_to_sign_exists,
#             'video_path': 'latest_text_to_sign.mp4'
#         },
#         'individual': {
#             'language': individual_language,
#             'status': 'running' if is_individual_running else 'stopped',
#             'sentence': individual_sentence,
#             'streaming': is_individual_streaming
#         },
#         'bidirectional': {
#             'source': source_language,
#             'target': target_language,
#             'status': 'running' if is_bidirectional_running else 'stopped',
#             'text': bidirectional_text,
#             'streaming': is_bidirectional_streaming,
#             'video_count': len(translated_video_queue),
#             'has_latest_video': bidirectional_exists,
#             'video_path': 'latest_combined.mp4',
#             'buffer_count': len(gesture_buffer),
#             'buffer_max': COMBINE_AFTER_GESTURES
#         },
#         'video_call': {
#             'active_sessions': active_sessions,
#             'sessions': session_info,
#             'total_modes': ['sign-to-text', 'text-to-sign', 'bidirectional']
#         }
#     })

# if __name__ == '__main__':
#     os.makedirs("static", exist_ok=True)
    
#     print("🚀 Starting Complete Sign Language Translation App...")
#     print("\n📁 Available Sign Languages:")
#     for lang in SIGN_LANGUAGES:
#         signs = get_words_in_database(lang)
#         print(f"   - {lang.upper()}: {len(signs)} signs")
    
#     print(f"\n🔄 Bidirectional Translation: Combines videos every {COMBINE_AFTER_GESTURES} gestures")
#     print("🎬 Video Features:")
#     print("   - EXTRA LARGE output frames (500px height)")
#     print("   - Latest videos REPLACE previous ones")
#     print("   - High quality encoding (3000k bitrate)")
#     print("\n📞 Video Call Translation Modes:")
#     print("   1. Sign to Text 👉📝 - Caller signs, receiver sees text")
#     print("   2. Text to Sign 📝👉👐 - Caller types, receiver sees signs") 
#     print("   3. Bidirectional 👐↔️👐 - Real-time cross-language translation")
#     print("\n🌐 Server starting on http://localhost:5001")
#     print("\n✨ Features:")
#     print("   1️⃣  Text to Sign - Convert text to LARGE sign language videos")
#     print("   2️⃣  Individual Sign to Text - Simple sign recognition → text")
#     print("   3️⃣  Bidirectional Translation - Sign in one language → COMBINED video in another")
#     print("   4️⃣  Video Call - Real-time video calls with 3 translation modes")
#     print("\n   Supported Languages: ASL, BSL, ISL (with 2-hand detection for BSL & ISL)")
#     print("\n" + "="*60)
    
#     # Start session cleanup thread
#     def session_cleanup_worker():
#         while True:
#             cleanup_old_sessions()
#             time.sleep(300)  # Clean up every 5 minutes
    
#     cleanup_thread = threading.Thread(target=session_cleanup_worker, daemon=True)
#     cleanup_thread.start()
    
#     app.run(host='0.0.0.0', port=5001, debug=True, threaded=True)



#v13-video call works but translations don't
# from flask import Flask, render_template, request, jsonify, send_file, Response
# import sys
# import os
# import nltk
# import re
# import cv2
# import time
# import threading
# from nltk.tokenize import word_tokenize
# from difflib import SequenceMatcher
# from moviepy import VideoFileClip, concatenate_videoclips

# sys.path.append(os.path.dirname(__file__))

# app = Flask(__name__)

# try:
#     nltk.data.find("tokenizers/punkt")
# except LookupError:
#     nltk.download("punkt")

# # CONSTANTS
# BASE_DIR = os.path.dirname(os.path.abspath(__file__))
# SIGN_LANGUAGES = {
#     "asl": "signs",
#     "bsl": "signs_bsl", 
#     "isl": "signs_isl"
# }
# DEFAULT_LANGUAGE = "asl"
# SIMILARITY_RATIO = 0.9

# # Global variables for INDIVIDUAL sign to text
# individual_recognizer = None
# individual_camera = None
# is_individual_running = False
# individual_gesture = "No gesture detected"
# individual_sentence = ""
# last_individual_time = time.time()
# last_individual_gesture = ""
# individual_frame = None
# individual_frame_lock = threading.Lock()
# is_individual_streaming = False
# individual_language = "asl"

# # Global variables for BIDIRECTIONAL translation
# bidirectional_recognizer = None
# bidirectional_camera = None
# is_bidirectional_running = False
# bidirectional_gesture = "No gesture detected"
# bidirectional_text = ""
# last_bidirectional_time = time.time()
# bidirectional_frame = None
# bidirectional_frame_lock = threading.Lock()
# is_bidirectional_streaming = False
# source_language = "asl"
# target_language = "bsl"
# translated_video_queue = []
# current_translated_video = None
# video_queue_lock = threading.Lock()
# gesture_buffer = []
# COMBINE_AFTER_GESTURES = 7

# # Global variables for VIDEO CALL recognition
# call_recognizer = None
# call_camera = None
# is_call_running = False
# call_gesture = "No gesture detected"
# call_sentence = ""
# last_call_time = time.time()
# call_frame = None
# call_frame_lock = threading.Lock()
# call_language = "asl"
# call_session_gestures = []

# # ==================== TEXT TO SIGN ====================

# def get_signs_path(language):
#     folder_name = SIGN_LANGUAGES.get(language, SIGN_LANGUAGES[DEFAULT_LANGUAGE])
#     return os.path.join(BASE_DIR, folder_name)

# def get_words_in_database(language):
#     signs_path = get_signs_path(language)
#     if not os.path.exists(signs_path):
#         return []
#     vids = [f for f in os.listdir(signs_path) if f.endswith(".mp4")]
#     vid_names = [v[:-4].lower() for v in vids]
#     return vid_names

# def similar(a, b):
#     return SequenceMatcher(None, a, b).ratio()

# def find_in_db(w, language):
#     phrase_match = f"{w.replace(' ', '_')}".lower()
#     available_signs = get_words_in_database(language)
#     if phrase_match in available_signs:
#         return phrase_match
#     best_score = -1.0
#     best_vid_name = None
#     for v in available_signs:
#         s = similar(w, v)
#         if s > best_score:
#             best_score = s
#             best_vid_name = v
#     if best_score >= SIMILARITY_RATIO:
#         return best_vid_name
#     return None

# def spell_word(word, language):
#     available_signs = get_words_in_database(language)
#     spelled = []
#     for ch in word:
#         if ch in available_signs:
#             spelled.append(ch)
#         else:
#             return None
#     return spelled

# def merge_signs(sign_sequence, language, output_path):
#     """Merge multiple signs into one video with larger frame"""
#     clips = []
#     signs_path = get_signs_path(language)
#     for sign in sign_sequence:
#         sign_path = os.path.join(signs_path, f"{sign}.mp4")
#         if os.path.exists(sign_path):
#             try:
#                 clip = VideoFileClip(sign_path, audio=False)
#                 clip = clip.resized(height=500)
#                 clip = clip.without_audio()
#                 clips.append(clip)
#             except Exception as e:
#                 print(f"❌ Error loading sign {sign}: {e}")
#                 return False
#         else:
#             print(f"❌ Sign not found: {sign_path}")
#             return False
#     if clips:
#         try:
#             final_clip = concatenate_videoclips(clips, method="compose")
#             os.makedirs(os.path.dirname(output_path), exist_ok=True)
            
#             final_clip.write_videofile(
#                 output_path, 
#                 codec="libx264", 
#                 audio=False, 
#                 fps=24,
#                 bitrate="3000k"
#             )
#             for clip in clips:
#                 clip.close()
#             final_clip.close()
#             return True
#         except Exception as e:
#             print(f"❌ Error merging signs: {e}")
#             return False
#     return False

# def text_to_sign(text, language, output_path):
#     sanitized_text = re.sub(r"[^a-zA-Z\s]", "", text).lower()
#     phrase_mappings = {
#         "what is your name": "what_is_your_name",
#         "how are you": "how_are_you",
#         "im great": "im_great",
#         "my name is": "my_name_is",
#         "good morning": "goodmorning"
#     }
#     if sanitized_text in phrase_mappings:
#         return merge_signs([phrase_mappings[sanitized_text]], language, output_path)
#     words = sanitized_text.split()
#     final_sequence = []
#     for w in words:
#         db_match = find_in_db(w, language)
#         if db_match:
#             final_sequence.append(db_match)
#         else:
#             spelled = spell_word(w, language)
#             if spelled:
#                 final_sequence.extend(spelled)
#     if final_sequence:
#         return merge_signs(final_sequence, language, output_path)
#     return False

# # ==================== INDIVIDUAL SIGN TO TEXT ====================

# def init_individual_recognition(language="asl"):
#     """Initialize INDIVIDUAL sign to text recognition"""
#     global individual_recognizer, individual_camera, is_individual_running, individual_language
    
#     print(f"🔧 [INDIVIDUAL] Initializing {language.upper()} sign recognition...")
#     individual_language = language
    
#     try:
#         if individual_camera is not None:
#             print("🔄 [INDIVIDUAL] Releasing existing camera...")
#             try:
#                 individual_camera.release()
#             except:
#                 pass
#             time.sleep(1)
#             individual_camera = None
        
#         if individual_recognizer is not None:
#             try:
#                 del individual_recognizer
#             except:
#                 pass
#             individual_recognizer = None
        
#         from gesture_recognition import GestureRecognizer
#         individual_recognizer = GestureRecognizer(language=language)
        
#         print("📷 [INDIVIDUAL] Opening camera...")
#         individual_camera = cv2.VideoCapture(0, cv2.CAP_DSHOW)
        
#         if not individual_camera.isOpened():
#             print("❌ [INDIVIDUAL] Failed with DirectShow, trying default...")
#             individual_camera = cv2.VideoCapture(0)
            
#         if not individual_camera.isOpened():
#             print("❌ [INDIVIDUAL] Failed to open camera")
#             return False
            
#         individual_camera.set(cv2.CAP_PROP_FRAME_WIDTH, 640)
#         individual_camera.set(cv2.CAP_PROP_FRAME_HEIGHT, 480)
#         individual_camera.set(cv2.CAP_PROP_BUFFERSIZE, 1)
        
#         ret, frame = individual_camera.read()
#         if not ret:
#             print("❌ [INDIVIDUAL] Failed to read from camera")
#             individual_camera.release()
#             individual_camera = None
#             return False
        
#         is_individual_running = True
#         print(f"✅ [INDIVIDUAL] {language.upper()} recognition initialized")
        
#         global individual_sentence, last_individual_gesture
#         individual_sentence = ""
#         last_individual_gesture = ""
        
#         thread = threading.Thread(target=process_individual_frames, daemon=True)
#         thread.start()
        
#         return True
        
#     except Exception as e:
#         print(f"❌ [INDIVIDUAL] Failed to initialize: {e}")
#         if individual_camera:
#             individual_camera.release()
#         individual_camera = None
#         is_individual_running = False
#         return False

# def process_individual_frames():
#     """Process frames for INDIVIDUAL sign to text"""
#     global individual_frame, individual_gesture, individual_sentence, individual_language
#     global last_individual_time, last_individual_gesture
    
#     print(f"🎥 [INDIVIDUAL] Starting frame processing...")
    
#     while is_individual_running:
#         try:
#             if not individual_camera or not individual_camera.isOpened():
#                 time.sleep(0.1)
#                 continue
            
#             ret, frame = individual_camera.read()
#             if not ret:
#                 time.sleep(0.1)
#                 continue
            
#             frame = cv2.flip(frame, 1)
            
#             if individual_recognizer:
#                 try:
#                     processed_frame, detected_gesture = individual_recognizer.recognize_gesture(frame)
#                     individual_gesture = detected_gesture
                    
#                     current_time = time.time()
#                     if (current_time - last_individual_time > 2.0 and
#                         detected_gesture not in ["No hand detected", "Unknown", "Hand detected", "Error", "Analyzing...", "No gesture detected"]):
#                         individual_sentence += detected_gesture + " "
#                         last_individual_gesture = detected_gesture
#                         last_individual_time = current_time
#                         print(f"📝 [INDIVIDUAL] Added: {detected_gesture}")
                    
#                     height, width = processed_frame.shape[:2]
#                     overlay = processed_frame.copy()
#                     cv2.rectangle(overlay, (10, 10), (width - 10, 120), (0, 0, 0), -1)
#                     cv2.rectangle(overlay, (10, height - 60), (width - 10, height - 10), (0, 0, 0), -1)
#                     processed_frame = cv2.addWeighted(processed_frame, 0.7, overlay, 0.3, 0)
                    
#                     cv2.putText(processed_frame, f"Mode: Individual Sign to Text", 
#                                (20, 30), cv2.FONT_HERSHEY_SIMPLEX, 0.6, (255, 255, 0), 2)
#                     cv2.putText(processed_frame, f"Language: {individual_language.upper()}", 
#                                (20, 60), cv2.FONT_HERSHEY_SIMPLEX, 0.6, (0, 255, 255), 2)
#                     cv2.putText(processed_frame, f"Gesture: {individual_gesture}", 
#                                (20, 90), cv2.FONT_HERSHEY_SIMPLEX, 0.6, (0, 255, 0), 2)
#                     cv2.putText(processed_frame, f"Text: {individual_sentence.strip()}", 
#                                (20, height - 30), cv2.FONT_HERSHEY_SIMPLEX, 0.5, (255, 255, 255), 1)
                    
#                     with individual_frame_lock:
#                         individual_frame = processed_frame.copy()
                        
#                 except Exception as e:
#                     print(f"❌ [INDIVIDUAL] Processing error: {e}")
#                     with individual_frame_lock:
#                         individual_frame = frame.copy()
#             else:
#                 with individual_frame_lock:
#                     individual_frame = frame.copy()
            
#         except Exception as e:
#             print(f"❌ [INDIVIDUAL] Frame error: {e}")
#             time.sleep(0.1)
    
#     print("🛑 [INDIVIDUAL] Frame processing stopped")

# def generate_individual_frames():
#     """Generate frames for INDIVIDUAL streaming"""
#     global is_individual_streaming
    
#     if is_individual_streaming:
#         print("⚠️ [INDIVIDUAL] Already streaming")
#         return
    
#     is_individual_streaming = True
#     print("📡 [INDIVIDUAL] Starting stream...")
    
#     try:
#         while is_individual_running:
#             with individual_frame_lock:
#                 if individual_frame is None:
#                     time.sleep(0.1)
#                     continue
#                 frame = individual_frame.copy()
            
#             ret, buffer = cv2.imencode('.jpg', frame, [cv2.IMWRITE_JPEG_QUALITY, 85])
#             if not ret:
#                 continue
            
#             yield (b'--frame\r\n'
#                    b'Content-Type: image/jpeg\r\n\r\n' + buffer.tobytes() + b'\r\n')
            
#             time.sleep(0.033)
#     except Exception as e:
#         print(f"❌ [INDIVIDUAL] Stream error: {e}")
#     finally:
#         is_individual_streaming = False
#         print("📡 [INDIVIDUAL] Stream ended")

# def stop_individual_recognition():
#     """Stop INDIVIDUAL recognition"""
#     global is_individual_running, individual_camera, individual_frame, individual_recognizer
    
#     print("🔄 [INDIVIDUAL] Stopping recognition...")
#     is_individual_running = False
#     time.sleep(1)
    
#     if individual_camera:
#         try:
#             individual_camera.release()
#             print("✅ [INDIVIDUAL] Camera released")
#         except Exception as e:
#             print(f"❌ [INDIVIDUAL] Error releasing camera: {e}")
#         individual_camera = None
    
#     if individual_recognizer:
#         try:
#             del individual_recognizer
#             print("✅ [INDIVIDUAL] Recognizer cleaned up")
#         except Exception as e:
#             print(f"❌ [INDIVIDUAL] Error cleaning up: {e}")
#         individual_recognizer = None
    
#     individual_frame = None
#     cv2.destroyAllWindows()
#     print("✅ [INDIVIDUAL] Stopped")

# # ==================== BIDIRECTIONAL TRANSLATION ====================

# def translate_gesture_to_language(gesture_text, source_lang, target_lang):
#     """Translate gesture between sign languages"""
#     if not gesture_text or gesture_text in ["No hand detected", "Unknown", "Hand detected", "Error", "Analyzing...", "No gesture detected"]:
#         return None
    
#     gesture_text_upper = gesture_text.upper()
    
#     if len(gesture_text_upper) == 1 and gesture_text_upper.isalpha():
#         return gesture_text_upper.lower()
    
#     if target_lang == "isl":
#         isl_mappings = {
#             "hello": "namaste",
#             "thank you": "dhanyavad",
#             "please": "kripaya",
#             "yes": "haan",
#             "no": "nahi",
#             "sorry": "ksama",
#             "help": "madad"
#         }
#         if gesture_text.lower() in isl_mappings:
#             return isl_mappings[gesture_text.lower()]
    
#     return gesture_text.lower()

# def create_combined_video(gesture_sequence, target_language):
#     """Create a combined video from multiple gestures"""
#     if not gesture_sequence:
#         return None
    
#     video_filename = "latest_combined.mp4"
#     video_path = os.path.join("static", video_filename)
    
#     if os.path.exists(video_path):
#         try:
#             os.remove(video_path)
#             print(f"🗑️ Removed previous combined video")
#         except Exception as e:
#             print(f"⚠️ Could not remove previous video: {e}")
    
#     success = merge_signs(gesture_sequence, target_language, video_path)
    
#     if success:
#         return {
#             'filename': video_filename,
#             'path': video_path,
#             'timestamp': int(time.time() * 1000),
#             'gestures': gesture_sequence,
#             'count': len(gesture_sequence),
#             'source_lang': source_language,
#             'target_lang': target_language
#         }
#     return None

# def init_bidirectional_recognition(source_lang="asl", target_lang="bsl"):
#     """Initialize BIDIRECTIONAL translation"""
#     global bidirectional_recognizer, bidirectional_camera, is_bidirectional_running
#     global source_language, target_language, gesture_buffer
    
#     print(f"🔧 [BIDIRECTIONAL] Initializing: {source_lang.upper()} → {target_lang.upper()}...")
#     source_language = source_lang
#     target_language = target_lang
    
#     try:
#         if bidirectional_camera is not None:
#             print("🔄 [BIDIRECTIONAL] Releasing existing camera...")
#             try:
#                 bidirectional_camera.release()
#             except:
#                 pass
#             time.sleep(1)
#             bidirectional_camera = None
        
#         if bidirectional_recognizer is not None:
#             try:
#                 del bidirectional_recognizer
#             except:
#                 pass
#             bidirectional_recognizer = None
        
#         from gesture_recognition import GestureRecognizer
#         bidirectional_recognizer = GestureRecognizer(language=source_lang)
        
#         print("📷 [BIDIRECTIONAL] Opening camera...")
#         bidirectional_camera = cv2.VideoCapture(0, cv2.CAP_DSHOW)
        
#         if not bidirectional_camera.isOpened():
#             print("❌ [BIDIRECTIONAL] Failed with DirectShow, trying default...")
#             bidirectional_camera = cv2.VideoCapture(0)
            
#         if not bidirectional_camera.isOpened():
#             print("❌ [BIDIRECTIONAL] Failed to open camera")
#             return False
            
#         bidirectional_camera.set(cv2.CAP_PROP_FRAME_WIDTH, 640)
#         bidirectional_camera.set(cv2.CAP_PROP_FRAME_HEIGHT, 480)
#         bidirectional_camera.set(cv2.CAP_PROP_BUFFERSIZE, 1)
        
#         ret, frame = bidirectional_camera.read()
#         if not ret:
#             print("❌ [BIDIRECTIONAL] Failed to read from camera")
#             bidirectional_camera.release()
#             bidirectional_camera = None
#             return False
        
#         is_bidirectional_running = True
#         print(f"✅ [BIDIRECTIONAL] Translation initialized")
        
#         global bidirectional_text, translated_video_queue, current_translated_video, gesture_buffer
#         bidirectional_text = ""
#         translated_video_queue = []
#         current_translated_video = None
#         gesture_buffer = []
        
#         thread = threading.Thread(target=process_bidirectional_frames, daemon=True)
#         thread.start()
        
#         return True
        
#     except Exception as e:
#         print(f"❌ [BIDIRECTIONAL] Failed to initialize: {e}")
#         if bidirectional_camera:
#             bidirectional_camera.release()
#         bidirectional_camera = None
#         is_bidirectional_running = False
#         return False

# def process_bidirectional_frames():
#     """Process frames for BIDIRECTIONAL translation"""
#     global bidirectional_frame, bidirectional_gesture, bidirectional_text
#     global last_bidirectional_time, translated_video_queue, current_translated_video, gesture_buffer
    
#     print(f"🎥 [BIDIRECTIONAL] Starting processing: {source_language.upper()} → {target_language.upper()}...")
    
#     while is_bidirectional_running:
#         try:
#             if not bidirectional_camera or not bidirectional_camera.isOpened():
#                 time.sleep(0.1)
#                 continue
            
#             ret, frame = bidirectional_camera.read()
#             if not ret:
#                 time.sleep(0.1)
#                 continue
            
#             frame = cv2.flip(frame, 1)
            
#             if bidirectional_recognizer:
#                 try:
#                     processed_frame, detected_gesture = bidirectional_recognizer.recognize_gesture(frame)
#                     bidirectional_gesture = detected_gesture
                    
#                     current_time = time.time()
#                     if (current_time - last_bidirectional_time > 2.0 and
#                         detected_gesture not in ["No hand detected", "Unknown", "Hand detected", "Error", "Analyzing...", "No gesture detected"]):
                        
#                         bidirectional_text += detected_gesture + " "
#                         last_bidirectional_time = current_time
                        
#                         translated_gesture = translate_gesture_to_language(
#                             detected_gesture, 
#                             source_language, 
#                             target_language
#                         )
                        
#                         if translated_gesture:
#                             gesture_buffer.append(translated_gesture)
#                             print(f"📝 [BIDIRECTIONAL] Added to buffer: {detected_gesture} → {translated_gesture} (Buffer: {len(gesture_buffer)}/{COMBINE_AFTER_GESTURES})")
                            
#                             if len(gesture_buffer) >= COMBINE_AFTER_GESTURES:
#                                 print(f"🎬 [BIDIRECTIONAL] Creating combined video with {len(gesture_buffer)} gestures...")
                                
#                                 combined_video = create_combined_video(gesture_buffer, target_language)
                                
#                                 if combined_video:
#                                     with video_queue_lock:
#                                         translated_video_queue = [combined_video]
#                                         current_translated_video = combined_video
                                    
#                                     print(f"✅ [BIDIRECTIONAL] Created combined video: {combined_video['filename']}")
#                                     print(f"   ↳ Gestures: {', '.join(gesture_buffer)}")
                                    
#                                     gesture_buffer = []
#                                 else:
#                                     print(f"❌ [BIDIRECTIONAL] Failed to create combined video")
                    
#                     height, width = processed_frame.shape[:2]
#                     overlay = processed_frame.copy()
#                     cv2.rectangle(overlay, (10, 10), (width - 10, 160), (0, 0, 0), -1)
#                     cv2.rectangle(overlay, (10, height - 60), (width - 10, height - 10), (0, 0, 0), -1)
#                     processed_frame = cv2.addWeighted(processed_frame, 0.7, overlay, 0.3, 0)
                    
#                     cv2.putText(processed_frame, f"Mode: Bidirectional Translation", 
#                                (20, 30), cv2.FONT_HERSHEY_SIMPLEX, 0.6, (255, 255, 0), 2)
#                     cv2.putText(processed_frame, f"Input: {source_language.upper()}", 
#                                (20, 60), cv2.FONT_HERSHEY_SIMPLEX, 0.6, (0, 255, 255), 2)
#                     cv2.putText(processed_frame, f"Output: {target_language.upper()}", 
#                                (20, 90), cv2.FONT_HERSHEY_SIMPLEX, 0.6, (255, 0, 255), 2)
#                     cv2.putText(processed_frame, f"Gesture: {bidirectional_gesture}", 
#                                (20, 120), cv2.FONT_HERSHEY_SIMPLEX, 0.6, (0, 255, 0), 2)
#                     cv2.putText(processed_frame, f"Buffer: {len(gesture_buffer)}/{COMBINE_AFTER_GESTURES}", 
#                                (20, 150), cv2.FONT_HERSHEY_SIMPLEX, 0.6, (255, 255, 255), 2)
#                     cv2.putText(processed_frame, "Hold gesture for 2 seconds", 
#                                (20, height - 30), cv2.FONT_HERSHEY_SIMPLEX, 0.4, (255, 255, 0), 1)
                    
#                     with bidirectional_frame_lock:
#                         bidirectional_frame = processed_frame.copy()
                        
#                 except Exception as e:
#                     print(f"❌ [BIDIRECTIONAL] Processing error: {e}")
#                     with bidirectional_frame_lock:
#                         bidirectional_frame = frame.copy()
#             else:
#                 with bidirectional_frame_lock:
#                     bidirectional_frame = frame.copy()
            
#         except Exception as e:
#             print(f"❌ [BIDIRECTIONAL] Frame error: {e}")
#             time.sleep(0.1)
    
#     print("🛑 [BIDIRECTIONAL] Processing stopped")

# def generate_bidirectional_frames():
#     """Generate frames for BIDIRECTIONAL streaming"""
#     global is_bidirectional_streaming
    
#     if is_bidirectional_streaming:
#         print("⚠️ [BIDIRECTIONAL] Already streaming")
#         return
    
#     is_bidirectional_streaming = True
#     print("📡 [BIDIRECTIONAL] Starting stream...")
    
#     try:
#         while is_bidirectional_running:
#             with bidirectional_frame_lock:
#                 if bidirectional_frame is None:
#                     time.sleep(0.1)
#                     continue
#                 frame = bidirectional_frame.copy()
            
#             ret, buffer = cv2.imencode('.jpg', frame, [cv2.IMWRITE_JPEG_QUALITY, 85])
#             if not ret:
#                 continue
            
#             yield (b'--frame\r\n'
#                    b'Content-Type: image/jpeg\r\n\r\n' + buffer.tobytes() + b'\r\n')
            
#             time.sleep(0.033)
#     except Exception as e:
#         print(f"❌ [BIDIRECTIONAL] Stream error: {e}")
#     finally:
#         is_bidirectional_streaming = False
#         print("📡 [BIDIRECTIONAL] Stream ended")

# def stop_bidirectional_recognition():
#     """Stop BIDIRECTIONAL translation"""
#     global is_bidirectional_running, bidirectional_camera, bidirectional_frame, bidirectional_recognizer
#     global gesture_buffer
    
#     print("🔄 [BIDIRECTIONAL] Stopping...")
#     is_bidirectional_running = False
#     time.sleep(1)
    
#     if bidirectional_camera:
#         try:
#             bidirectional_camera.release()
#             print("✅ [BIDIRECTIONAL] Camera released")
#         except Exception as e:
#             print(f"❌ [BIDIRECTIONAL] Error releasing camera: {e}")
#         bidirectional_camera = None
    
#     if bidirectional_recognizer:
#         try:
#             del bidirectional_recognizer
#             print("✅ [BIDIRECTIONAL] Recognizer cleaned up")
#         except Exception as e:
#             print(f"❌ [BIDIRECTIONAL] Error cleaning up: {e}")
#         bidirectional_recognizer = None
    
#     bidirectional_frame = None
#     gesture_buffer = []
#     cv2.destroyAllWindows()
#     print("✅ [BIDIRECTIONAL] Stopped")

# # ==================== VIDEO CALL RECOGNITION ====================

# def init_call_recognition(language="asl", session_id="default"):
#     """Initialize VIDEO CALL sign recognition"""
#     global call_recognizer, call_camera, is_call_running, call_language, call_session_gestures
    
#     print(f"🔧 [CALL] Initializing {language.upper()} recognition for session {session_id}...")
#     call_language = language
    
#     try:
#         if call_camera is not None:
#             print("🔄 [CALL] Releasing existing camera...")
#             try:
#                 call_camera.release()
#             except:
#                 pass
#             time.sleep(1)
#             call_camera = None
        
#         if call_recognizer is not None:
#             try:
#                 del call_recognizer
#             except:
#                 pass
#             call_recognizer = None
        
#         from gesture_recognition import GestureRecognizer
#         call_recognizer = GestureRecognizer(language=language)
        
#         print("📷 [CALL] Opening camera...")
#         call_camera = cv2.VideoCapture(0, cv2.CAP_DSHOW)
        
#         if not call_camera.isOpened():
#             print("❌ [CALL] Failed with DirectShow, trying default...")
#             call_camera = cv2.VideoCapture(0)
            
#         if not call_camera.isOpened():
#             print("❌ [CALL] Failed to open camera")
#             return False
            
#         call_camera.set(cv2.CAP_PROP_FRAME_WIDTH, 640)
#         call_camera.set(cv2.CAP_PROP_FRAME_HEIGHT, 480)
#         call_camera.set(cv2.CAP_PROP_BUFFERSIZE, 1)
        
#         ret, frame = call_camera.read()
#         if not ret:
#             print("❌ [CALL] Failed to read from camera")
#             call_camera.release()
#             call_camera = None
#             return False
        
#         is_call_running = True
#         print(f"✅ [CALL] {language.upper()} recognition initialized")
        
#         global call_sentence
#         call_sentence = ""
#         call_session_gestures = []
        
#         thread = threading.Thread(target=process_call_frames, daemon=True)
#         thread.start()
        
#         return True
        
#     except Exception as e:
#         print(f"❌ [CALL] Failed to initialize: {e}")
#         if call_camera:
#             call_camera.release()
#         call_camera = None
#         is_call_running = False
#         return False

# def process_call_frames():
#     """Process frames for VIDEO CALL recognition"""
#     global call_frame, call_gesture, call_sentence, call_language
#     global last_call_time, call_session_gestures
    
#     print(f"🎥 [CALL] Starting frame processing...")
    
#     while is_call_running:
#         try:
#             if not call_camera or not call_camera.isOpened():
#                 time.sleep(0.1)
#                 continue
            
#             ret, frame = call_camera.read()
#             if not ret:
#                 time.sleep(0.1)
#                 continue
            
#             frame = cv2.flip(frame, 1)
            
#             if call_recognizer:
#                 try:
#                     processed_frame, detected_gesture = call_recognizer.recognize_gesture(frame)
#                     call_gesture = detected_gesture
                    
#                     current_time = time.time()
#                     if (current_time - last_call_time > 2.0 and
#                         detected_gesture not in ["No hand detected", "Unknown", "Hand detected", "Error", "Analyzing...", "No gesture detected"]):
#                         call_sentence += detected_gesture + " "
#                         call_session_gestures.append(detected_gesture)
#                         last_call_time = current_time
#                         print(f"📝 [CALL] Added: {detected_gesture}")
                    
#                     with call_frame_lock:
#                         call_frame = processed_frame.copy()
                        
#                 except Exception as e:
#                     print(f"❌ [CALL] Processing error: {e}")
#                     with call_frame_lock:
#                         call_frame = frame.copy()
#             else:
#                 with call_frame_lock:
#                     call_frame = frame.copy()
            
#         except Exception as e:
#             print(f"❌ [CALL] Frame error: {e}")
#             time.sleep(0.1)
    
#     print("🛑 [CALL] Frame processing stopped")

# def stop_call_recognition():
#     """Stop VIDEO CALL recognition"""
#     global is_call_running, call_camera, call_frame, call_recognizer, call_session_gestures
    
#     print("🔄 [CALL] Stopping recognition...")
#     is_call_running = False
#     time.sleep(1)
    
#     if call_camera:
#         try:
#             call_camera.release()
#             print("✅ [CALL] Camera released")
#         except Exception as e:
#             print(f"❌ [CALL] Error releasing camera: {e}")
#         call_camera = None
    
#     if call_recognizer:
#         try:
#             del call_recognizer
#             print("✅ [CALL] Recognizer cleaned up")
#         except Exception as e:
#             print(f"❌ [CALL] Error cleaning up: {e}")
#         call_recognizer = None
    
#     call_frame = None
#     call_session_gestures = []
#     cv2.destroyAllWindows()
#     print("✅ [CALL] Stopped")

# # ==================== FLASK ROUTES ====================

# @app.route('/')
# def index():
#     return render_template('index.html')

# # ===== TEXT TO SIGN ROUTES =====
# @app.route('/translate', methods=['POST'])
# def translate_text():
#     try:
#         data = request.json
#         text = data.get('text', '').strip()
#         language = data.get('language', 'asl')
        
#         if not text:
#             return jsonify({'success': False, 'error': 'No text provided'})
        
#         if language not in SIGN_LANGUAGES:
#             language = DEFAULT_LANGUAGE
        
#         output_path = os.path.join("static", "latest_text_to_sign.mp4")
        
#         if os.path.exists(output_path):
#             try:
#                 os.remove(output_path)
#                 print(f"🗑️ Removed previous text-to-sign video")
#             except Exception as e:
#                 print(f"⚠️ Could not remove previous video: {e}")
        
#         success = text_to_sign(text, language, output_path)
        
#         if success and os.path.exists(output_path):
#             return jsonify({
#                 'success': True,
#                 'message': f'Video created for: {text}',
#                 'video_url': f'/video/text_to_sign?t={int(time.time() * 1000)}'
#             })
#         else:
#             return jsonify({'success': False, 'error': 'Could not generate video'})
#     except Exception as e:
#         return jsonify({'success': False, 'error': str(e)})

# @app.route('/video/text_to_sign')
# def serve_text_to_sign_video():
#     video_path = os.path.join("static", "latest_text_to_sign.mp4")
#     if os.path.exists(video_path):
#         return send_file(video_path, as_attachment=False, mimetype='video/mp4')
#     else:
#         return jsonify({'error': 'Video not found'}), 404

# @app.route('/video/bidirectional')
# def serve_bidirectional_video():
#     video_path = os.path.join("static", "latest_combined.mp4")
#     if os.path.exists(video_path):
#         return send_file(video_path, as_attachment=False, mimetype='video/mp4')
#     else:
#         return jsonify({'error': 'Video not found'}), 404

# # ===== VIDEO CALL ROUTES =====

# @app.route('/api/call/start_recognition', methods=['POST'])
# def start_call_recognition():
#     """Start sign recognition for video call"""
#     try:
#         data = request.json
#         language = data.get('language', 'asl')
#         session_id = data.get('session_id', 'default')
        
#         if language not in ['asl', 'bsl', 'isl']:
#             language = 'asl'
        
#         success = init_call_recognition(language, session_id)
        
#         if success:
#             return jsonify({
#                 'success': True,
#                 'message': f'Call recognition started for {language.upper()}',
#                 'language': language.upper(),
#                 'session_id': session_id
#             })
#         else:
#             return jsonify({'success': False, 'error': 'Failed to start recognition'})
            
#     except Exception as e:
#         return jsonify({'success': False, 'error': str(e)})

# @app.route('/api/call/stop_recognition', methods=['POST'])
# def stop_call_recognition_route():
#     """Stop sign recognition for video call"""
#     try:
#         stop_call_recognition()
#         return jsonify({'success': True, 'message': 'Call recognition stopped'})
#     except Exception as e:
#         return jsonify({'success': False, 'error': str(e)})

# @app.route('/api/call/get_recognized_text', methods=['GET'])
# def get_call_recognized_text():
#     """Get currently recognized text from video call"""
#     try:
#         return jsonify({
#             'success': True,
#             'text': call_sentence.strip(),
#             'current_gesture': call_gesture,
#             'gesture_count': len(call_session_gestures),
#             'running': is_call_running
#         })
#     except Exception as e:
#         return jsonify({'success': False, 'error': str(e)})

# @app.route('/api/call/translate_text', methods=['POST'])
# def call_translate_text():
#     """Translate text to sign language video for video call"""
#     try:
#         data = request.json
#         text = data.get('text', '').strip()
#         language = data.get('language', 'asl')
#         session_id = data.get('session_id', 'default')
        
#         if not text:
#             return jsonify({'success': False, 'error': 'No text provided'})
        
#         if language not in SIGN_LANGUAGES:
#             language = DEFAULT_LANGUAGE
        
#         # Create unique filename for this call session
#         output_filename = f"call_{session_id}.mp4"
#         output_path = os.path.join("static", output_filename)
        
#         # Remove previous video if exists
#         if os.path.exists(output_path):
#             try:
#                 os.remove(output_path)
#             except Exception as e:
#                 print(f"⚠️ Could not remove previous video: {e}")
        
#         success = text_to_sign(text, language, output_path)
        
#         if success and os.path.exists(output_path):
#             return jsonify({
#                 'success': True,
#                 'video_url': f'/video/call/{output_filename}?t={int(time.time() * 1000)}',
#                 'message': f'Video created for: {text}',
#                 'filename': output_filename
#             })
#         else:
#             return jsonify({'success': False, 'error': 'Could not generate video'})
            
#     except Exception as e:
#         return jsonify({'success': False, 'error': str(e)})

# @app.route('/api/call/start_bidirectional', methods=['POST'])
# def call_start_bidirectional():
#     """Start bidirectional translation for video call"""
#     try:
#         data = request.json
#         source_lang = data.get('source', 'asl')
#         target_lang = data.get('target', 'bsl')
#         session_id = data.get('session_id', 'default')
        
#         if source_lang not in ['asl', 'bsl', 'isl']:
#             source_lang = 'asl'
#         if target_lang not in ['asl', 'bsl', 'isl']:
#             target_lang = 'bsl'
        
#         # For video calls, we'll use a simpler approach
#         # Start recognition in source language
#         success = init_call_recognition(source_lang, session_id)
        
#         if success:
#             return jsonify({
#                 'success': True,
#                 'message': f'Bidirectional translation started: {source_lang.upper()} → {target_lang.upper()}',
#                 'source': source_lang.upper(),
#                 'target': target_lang.upper(),
#                 'session_id': session_id
#             })
#         else:
#             return jsonify({'success': False, 'error': 'Failed to start translation'})
            
#     except Exception as e:
#         return jsonify({'success': False, 'error': str(e)})

# @app.route('/api/call/get_bidirectional_video', methods=['POST'])
# def get_call_bidirectional_video():
#     """Generate bidirectional translation video for video call"""
#     try:
#         data = request.json
#         source_lang = data.get('source', 'asl')
#         target_lang = data.get('target', 'bsl')
#         session_id = data.get('session_id', 'default')
        
#         # Get the recognized gestures
#         if not call_session_gestures:
#             return jsonify({'success': False, 'error': 'No gestures recognized yet'})
        
#         # Translate gestures to target language
#         translated_gestures = []
#         for gesture in call_session_gestures:
#             translated = translate_gesture_to_language(gesture, source_lang, target_lang)
#             if translated:
#                 translated_gestures.append(translated)
        
#         if not translated_gestures:
#             return jsonify({'success': False, 'error': 'No valid gestures to translate'})
        
#         # Create video
#         output_filename = f"call_bidirectional_{session_id}.mp4"
#         output_path = os.path.join("static", output_filename)
        
#         if os.path.exists(output_path):
#             try:
#                 os.remove(output_path)
#             except Exception as e:
#                 print(f"⚠️ Could not remove previous video: {e}")
        
#         success = merge_signs(translated_gestures, target_lang, output_path)
        
#         if success and os.path.exists(output_path):
#             return jsonify({
#                 'success': True,
#                 'video_url': f'/video/call/{output_filename}?t={int(time.time() * 1000)}',
#                 'message': f'Translated {len(translated_gestures)} gestures',
#                 'filename': output_filename,
#                 'gestures': translated_gestures
#             })
#         else:
#             return jsonify({'success': False, 'error': 'Could not generate translation video'})
            
#     except Exception as e:
#         return jsonify({'success': False, 'error': str(e)})

# @app.route('/video/call/<filename>')
# def serve_call_video(filename):
#     """Serve video files for video calls"""
#     video_path = os.path.join("static", filename)
#     if os.path.exists(video_path):
#         return send_file(video_path, as_attachment=False, mimetype='video/mp4')
#     else:
#         return jsonify({'error': 'Video not found'}), 404

# # ===== INDIVIDUAL SIGN TO TEXT ROUTES =====
# @app.route('/start_individual')
# def start_individual():
#     global individual_sentence, last_individual_gesture
#     try:
#         language = request.args.get('language', 'asl')
#         if language not in ['asl', 'bsl', 'isl']:
#             language = 'asl'
            
#         print(f"🔄 [INDIVIDUAL] Starting {language.upper()}...")
        
#         stop_individual_recognition()
#         time.sleep(2)
        
#         success = init_individual_recognition(language)
#         if success:
#             individual_sentence = ""
#             last_individual_gesture = ""
#             return jsonify({
#                 'success': True, 
#                 'message': f'{language.upper()} Individual recognition started', 
#                 'language': language.upper()
#             })
#         else:
#             return jsonify({'success': False, 'error': f'Failed to start {language.upper()}'})
#     except Exception as e:
#         return jsonify({'success': False, 'error': str(e)})

# @app.route('/stop_individual')
# def stop_individual():
#     stop_individual_recognition()
#     return jsonify({'success': True, 'message': 'Individual recognition stopped'})

# @app.route('/individual_feed')
# def individual_feed():
#     if not is_individual_running:
#         return jsonify({'error': 'Individual recognition not running'}), 400
#     return Response(generate_individual_frames(), 
#                    mimetype='multipart/x-mixed-replace; boundary=frame')

# @app.route('/get_individual_data')
# def get_individual_data():
#     return jsonify({
#         'current_gesture': individual_gesture,
#         'sentence': individual_sentence.strip(),
#         'running': is_individual_running,
#         'language': individual_language.upper()
#     })

# @app.route('/clear_individual')
# def clear_individual():
#     global individual_sentence, last_individual_gesture
#     individual_sentence = ""
#     last_individual_gesture = ""
#     return jsonify({'success': True, 'message': 'Text cleared'})

# # ===== BIDIRECTIONAL TRANSLATION ROUTES =====
# @app.route('/start_bidirectional')
# def start_bidirectional():
#     global bidirectional_text, translated_video_queue, current_translated_video, gesture_buffer
#     try:
#         source = request.args.get('source', 'asl')
#         target = request.args.get('target', 'bsl')
        
#         if source not in ['asl', 'bsl', 'isl']:
#             source = 'asl'
#         if target not in ['asl', 'bsl', 'isl']:
#             target = 'bsl'
            
#         print(f"🔄 [BIDIRECTIONAL] Starting: {source.upper()} → {target.upper()}...")
        
#         stop_bidirectional_recognition()
#         time.sleep(2)
        
#         success = init_bidirectional_recognition(source, target)
#         if success:
#             bidirectional_text = ""
#             translated_video_queue = []
#             current_translated_video = None
#             gesture_buffer = []
#             return jsonify({
#                 'success': True, 
#                 'message': f'Translation started: {source.upper()} → {target.upper()}',
#                 'source': source.upper(),
#                 'target': target.upper()
#             })
#         else:
#             return jsonify({'success': False, 'error': 'Failed to start translation'})
#     except Exception as e:
#         return jsonify({'success': False, 'error': str(e)})

# @app.route('/stop_bidirectional')
# def stop_bidirectional():
#     stop_bidirectional_recognition()
#     return jsonify({'success': True, 'message': 'Translation stopped'})

# @app.route('/bidirectional_feed')
# def bidirectional_feed():
#     if not is_bidirectional_running:
#         return jsonify({'error': 'Translation not running'}), 400
#     return Response(generate_bidirectional_frames(), 
#                    mimetype='multipart/x-mixed-replace; boundary=frame')

# @app.route('/get_bidirectional_data')
# def get_bidirectional_data():
#     with video_queue_lock:
#         latest_video = current_translated_video.copy() if current_translated_video else None
    
#     latest_video_path = os.path.join("static", "latest_combined.mp4")
#     has_latest_video = os.path.exists(latest_video_path)
    
#     return jsonify({
#         'current_gesture': bidirectional_gesture,
#         'text': bidirectional_text.strip(),
#         'running': is_bidirectional_running,
#         'source_language': source_language.upper(),
#         'target_language': target_language.upper(),
#         'latest_video': latest_video,
#         'has_combined_video': has_latest_video,
#         'video_count': len(translated_video_queue),
#         'buffer_count': len(gesture_buffer),
#         'buffer_max': COMBINE_AFTER_GESTURES
#     })

# @app.route('/clear_bidirectional')
# def clear_bidirectional():
#     global bidirectional_text, gesture_buffer
#     bidirectional_text = ""
#     gesture_buffer = []
#     return jsonify({'success': True, 'message': 'Translation text and buffer cleared'})

# @app.route('/get_translated_videos')
# def get_translated_videos():
#     """Get list of all translated videos"""
#     with video_queue_lock:
#         videos = translated_video_queue.copy()
    
#     latest_video_path = os.path.join("static", "latest_combined.mp4")
#     has_latest_video = os.path.exists(latest_video_path)
    
#     return jsonify({
#         'success': True,
#         'videos': videos,
#         'has_latest_video': has_latest_video,
#         'buffer_count': len(gesture_buffer),
#         'buffer_max': COMBINE_AFTER_GESTURES
#     })

# # ===== DEBUG ROUTE =====
# @app.route('/debug')
# def debug_info():
#     text_to_sign_exists = os.path.exists(os.path.join("static", "latest_text_to_sign.mp4"))
#     bidirectional_exists = os.path.exists(os.path.join("static", "latest_combined.mp4"))
    
#     return jsonify({
#         'text_to_sign': {
#             'languages': list(SIGN_LANGUAGES.keys()),
#             'has_latest_video': text_to_sign_exists,
#             'video_path': 'latest_text_to_sign.mp4'
#         },
#         'individual': {
#             'language': individual_language,
#             'status': 'running' if is_individual_running else 'stopped',
#             'sentence': individual_sentence,
#             'streaming': is_individual_streaming
#         },
#         'bidirectional': {
#             'source': source_language,
#             'target': target_language,
#             'status': 'running' if is_bidirectional_running else 'stopped',
#             'text': bidirectional_text,
#             'streaming': is_bidirectional_streaming,
#             'video_count': len(translated_video_queue),
#             'has_latest_video': bidirectional_exists,
#             'video_path': 'latest_combined.mp4',
#             'buffer_count': len(gesture_buffer),
#             'buffer_max': COMBINE_AFTER_GESTURES
#         },
#         'video_call': {
#             'status': 'running' if is_call_running else 'stopped',
#             'language': call_language,
#             'sentence': call_sentence,
#             'gesture_count': len(call_session_gestures)
#         }
#     })

# if __name__ == '__main__':
#     os.makedirs("static", exist_ok=True)
    
#     print("🚀 Starting Complete Sign Language Translation App...")
#     print("\n📁 Available Sign Languages:")
#     for lang in SIGN_LANGUAGES:
#         signs = get_words_in_database(lang)
#         print(f"   - {lang.upper()}: {len(signs)} signs")
    
#     print(f"\n🔄 Bidirectional Translation: Combines videos every {COMBINE_AFTER_GESTURES} gestures")
#     print("🎬 Video Features:")
#     print("   - EXTRA LARGE output frames (500px height)")
#     print("   - Latest videos REPLACE previous ones")
#     print("   - High quality encoding (3000k bitrate)")
#     print("\n🌐 Server starting on http://localhost:5001")
#     print("\n✨ Features:")
#     print("   1️⃣  Text to Sign - Convert text to sign language videos")
#     print("   2️⃣  Individual Sign to Text - Sign recognition → text")
#     print("   3️⃣  Bidirectional Translation - Sign in one language → video in another")
#     print("   4️⃣  Video Call - Real-time video calls with translation")
#     print("\n   Supported Languages: ASL, BSL, ISL (with 2-hand detection)")
#     print("\n" + "="*60)
    
#     app.run(host='0.0.0.0', port=5001, debug=True, threaded=True)




#v14-text to sign works with video call but sign translations don't work yet
# from flask import Flask, render_template, request, jsonify, send_file, Response
# import sys
# import os
# import nltk
# import re
# import cv2
# import time
# import threading
# from nltk.tokenize import word_tokenize
# from difflib import SequenceMatcher
# from moviepy.editor import VideoFileClip, concatenate_videoclips

# sys.path.append(os.path.dirname(__file__))

# app = Flask(__name__)

# try:
#     nltk.data.find("tokenizers/punkt")
# except LookupError:
#     nltk.download("punkt")

# # CONSTANTS
# BASE_DIR = os.path.dirname(os.path.abspath(__file__))
# SIGN_LANGUAGES = {
#     "asl": "signs",
#     "bsl": "signs_bsl", 
#     "isl": "signs_isl"
# }
# DEFAULT_LANGUAGE = "asl"
# SIMILARITY_RATIO = 0.9

# # Global variables for INDIVIDUAL sign to text
# individual_recognizer = None
# individual_camera = None
# is_individual_running = False
# individual_gesture = "No gesture detected"
# individual_sentence = ""
# last_individual_time = time.time()
# last_individual_gesture = ""
# individual_frame = None
# individual_frame_lock = threading.Lock()
# is_individual_streaming = False
# individual_language = "asl"

# # Global variables for BIDIRECTIONAL translation
# bidirectional_recognizer = None
# bidirectional_camera = None
# is_bidirectional_running = False
# bidirectional_gesture = "No gesture detected"
# bidirectional_text = ""
# last_bidirectional_time = time.time()
# bidirectional_frame = None
# bidirectional_frame_lock = threading.Lock()
# is_bidirectional_streaming = False
# source_language = "asl"
# target_language = "bsl"
# translated_video_queue = []  # Queue to store generated videos
# current_translated_video = None
# video_queue_lock = threading.Lock()
# gesture_buffer = []  # Buffer to store gestures for combined video
# COMBINE_AFTER_GESTURES = 7  # Combine videos after 7 gestures

# # Global variables for VIDEO CALL recognition
# call_recognizer = None
# call_camera = None
# is_call_running = False
# call_gesture = "No gesture detected"
# call_sentence = ""
# last_call_time = time.time()
# call_frame = None
# call_frame_lock = threading.Lock()
# call_language = "asl"
# call_session_gestures = []

# # ==================== TEXT TO SIGN ====================

# def get_signs_path(language):
#     folder_name = SIGN_LANGUAGES.get(language, SIGN_LANGUAGES[DEFAULT_LANGUAGE])
#     return os.path.join(BASE_DIR, folder_name)

# def get_words_in_database(language):
#     signs_path = get_signs_path(language)
#     if not os.path.exists(signs_path):
#         return []
#     vids = [f for f in os.listdir(signs_path) if f.endswith(".mp4")]
#     vid_names = [v[:-4].lower() for v in vids]
#     return vid_names

# def similar(a, b):
#     return SequenceMatcher(None, a, b).ratio()

# def find_in_db(w, language):
#     phrase_match = f"{w.replace(' ', '_')}".lower()
#     available_signs = get_words_in_database(language)
#     if phrase_match in available_signs:
#         return phrase_match
#     best_score = -1.0
#     best_vid_name = None
#     for v in available_signs:
#         s = similar(w, v)
#         if s > best_score:
#             best_score = s
#             best_vid_name = v
#     if best_score >= SIMILARITY_RATIO:
#         return best_vid_name
#     return None

# def spell_word(word, language):
#     available_signs = get_words_in_database(language)
#     spelled = []
#     for ch in word:
#         if ch in available_signs:
#             spelled.append(ch)
#         else:
#             return None
#     return spelled

# def merge_signs(sign_sequence, language, output_path):
#     """Merge multiple signs into one video with larger frame"""
#     clips = []
#     signs_path = get_signs_path(language)
#     for sign in sign_sequence:
#         sign_path = os.path.join(signs_path, f"{sign}.mp4")
#         if os.path.exists(sign_path):
#             try:
#                 clip = VideoFileClip(sign_path, audio=False)
#                 # Increase frame size significantly - much larger and wider
#                 clip = clip.resize(height=500)  # Increased to 500px for better visibility
#                 clip = clip.without_audio()
#                 clips.append(clip)
#             except Exception as e:
#                 print(f"❌ Error loading sign {sign}: {e}")
#                 return False
#         else:
#             print(f"❌ Sign not found: {sign_path}")
#             return False
#     if clips:
#         try:
#             final_clip = concatenate_videoclips(clips, method="compose")
#             os.makedirs(os.path.dirname(output_path), exist_ok=True)
            
#             # Use higher quality settings for better output
#             final_clip.write_videofile(
#                 output_path, 
#                 codec="libx264", 
#                 audio=False, 
#                 fps=24,
#                 bitrate="3000k"  # Higher bitrate for better quality
#             )
#             for clip in clips:
#                 clip.close()
#             final_clip.close()
#             return True
#         except Exception as e:
#             print(f"❌ Error merging signs: {e}")
#             return False
#     return False

# def text_to_sign(text, language, output_path):
#     sanitized_text = re.sub(r"[^a-zA-Z\s]", "", text).lower()
#     phrase_mappings = {
#         "what is your name": "what_is_your_name",
#         "how are you": "how_are_you",
#         "im great": "im_great",
#         "my name is": "my_name_is",
#         "good morning": "goodmorning"
#     }
#     if sanitized_text in phrase_mappings:
#         return merge_signs([phrase_mappings[sanitized_text]], language, output_path)
#     words = sanitized_text.split()
#     final_sequence = []
#     for w in words:
#         db_match = find_in_db(w, language)
#         if db_match:
#             final_sequence.append(db_match)
#         else:
#             spelled = spell_word(w, language)
#             if spelled:
#                 final_sequence.extend(spelled)
#     if final_sequence:
#         return merge_signs(final_sequence, language, output_path)
#     return False

# # ==================== INDIVIDUAL SIGN TO TEXT ====================

# def init_individual_recognition(language="asl"):
#     """Initialize INDIVIDUAL sign to text recognition"""
#     global individual_recognizer, individual_camera, is_individual_running, individual_language
    
#     print(f"🔧 [INDIVIDUAL] Initializing {language.upper()} sign recognition...")
#     individual_language = language
    
#     try:
#         if individual_camera is not None:
#             print("🔄 [INDIVIDUAL] Releasing existing camera...")
#             try:
#                 individual_camera.release()
#             except:
#                 pass
#             time.sleep(1)
#             individual_camera = None
        
#         if individual_recognizer is not None:
#             try:
#                 del individual_recognizer
#             except:
#                 pass
#             individual_recognizer = None
        
#         from gesture_recognition import GestureRecognizer
#         individual_recognizer = GestureRecognizer(language=language)
        
#         print("📷 [INDIVIDUAL] Opening camera...")
#         individual_camera = cv2.VideoCapture(0, cv2.CAP_DSHOW)
        
#         if not individual_camera.isOpened():
#             print("❌ [INDIVIDUAL] Failed with DirectShow, trying default...")
#             individual_camera = cv2.VideoCapture(0)
            
#         if not individual_camera.isOpened():
#             print("❌ [INDIVIDUAL] Failed to open camera")
#             return False
            
#         individual_camera.set(cv2.CAP_PROP_FRAME_WIDTH, 640)
#         individual_camera.set(cv2.CAP_PROP_FRAME_HEIGHT, 480)
#         individual_camera.set(cv2.CAP_PROP_BUFFERSIZE, 1)
        
#         ret, frame = individual_camera.read()
#         if not ret:
#             print("❌ [INDIVIDUAL] Failed to read from camera")
#             individual_camera.release()
#             individual_camera = None
#             return False
        
#         is_individual_running = True
#         print(f"✅ [INDIVIDUAL] {language.upper()} recognition initialized")
        
#         global individual_sentence, last_individual_gesture
#         individual_sentence = ""
#         last_individual_gesture = ""
        
#         thread = threading.Thread(target=process_individual_frames, daemon=True)
#         thread.start()
        
#         return True
        
#     except Exception as e:
#         print(f"❌ [INDIVIDUAL] Failed to initialize: {e}")
#         if individual_camera:
#             individual_camera.release()
#         individual_camera = None
#         is_individual_running = False
#         return False

# def process_individual_frames():
#     """Process frames for INDIVIDUAL sign to text"""
#     global individual_frame, individual_gesture, individual_sentence, individual_language
#     global last_individual_time, last_individual_gesture
    
#     print(f"🎥 [INDIVIDUAL] Starting frame processing...")
    
#     while is_individual_running:
#         try:
#             if not individual_camera or not individual_camera.isOpened():
#                 time.sleep(0.1)
#                 continue
            
#             ret, frame = individual_camera.read()
#             if not ret:
#                 time.sleep(0.1)
#                 continue
            
#             frame = cv2.flip(frame, 1)
            
#             if individual_recognizer:
#                 try:
#                     processed_frame, detected_gesture = individual_recognizer.recognize_gesture(frame)
#                     individual_gesture = detected_gesture
                    
#                     current_time = time.time()
#                     if (current_time - last_individual_time > 2.0 and
#                         detected_gesture not in ["No hand detected", "Unknown", "Hand detected", "Error", "Analyzing...", "No gesture detected"]):
#                         individual_sentence += detected_gesture + " "
#                         last_individual_gesture = detected_gesture
#                         last_individual_time = current_time
#                         print(f"📝 [INDIVIDUAL] Added: {detected_gesture}")
                    
#                     height, width = processed_frame.shape[:2]
#                     overlay = processed_frame.copy()
#                     cv2.rectangle(overlay, (10, 10), (width - 10, 120), (0, 0, 0), -1)
#                     cv2.rectangle(overlay, (10, height - 60), (width - 10, height - 10), (0, 0, 0), -1)
#                     processed_frame = cv2.addWeighted(processed_frame, 0.7, overlay, 0.3, 0)
                    
#                     cv2.putText(processed_frame, f"Mode: Individual Sign to Text", 
#                                (20, 30), cv2.FONT_HERSHEY_SIMPLEX, 0.6, (255, 255, 0), 2)
#                     cv2.putText(processed_frame, f"Language: {individual_language.upper()}", 
#                                (20, 60), cv2.FONT_HERSHEY_SIMPLEX, 0.6, (0, 255, 255), 2)
#                     cv2.putText(processed_frame, f"Gesture: {individual_gesture}", 
#                                (20, 90), cv2.FONT_HERSHEY_SIMPLEX, 0.6, (0, 255, 0), 2)
#                     cv2.putText(processed_frame, f"Text: {individual_sentence.strip()}", 
#                                (20, height - 30), cv2.FONT_HERSHEY_SIMPLEX, 0.5, (255, 255, 255), 1)
                    
#                     with individual_frame_lock:
#                         individual_frame = processed_frame.copy()
                        
#                 except Exception as e:
#                     print(f"❌ [INDIVIDUAL] Processing error: {e}")
#                     with individual_frame_lock:
#                         individual_frame = frame.copy()
#             else:
#                 with individual_frame_lock:
#                     individual_frame = frame.copy()
            
#         except Exception as e:
#             print(f"❌ [INDIVIDUAL] Frame error: {e}")
#             time.sleep(0.1)
    
#     print("🛑 [INDIVIDUAL] Frame processing stopped")

# def generate_individual_frames():
#     """Generate frames for INDIVIDUAL streaming"""
#     global is_individual_streaming
    
#     if is_individual_streaming:
#         print("⚠️ [INDIVIDUAL] Already streaming")
#         return
    
#     is_individual_streaming = True
#     print("📡 [INDIVIDUAL] Starting stream...")
    
#     try:
#         while is_individual_running:
#             with individual_frame_lock:
#                 if individual_frame is None:
#                     time.sleep(0.1)
#                     continue
#                 frame = individual_frame.copy()
            
#             ret, buffer = cv2.imencode('.jpg', frame, [cv2.IMWRITE_JPEG_QUALITY, 85])
#             if not ret:
#                 continue
            
#             yield (b'--frame\r\n'
#                    b'Content-Type: image/jpeg\r\n\r\n' + buffer.tobytes() + b'\r\n')
            
#             time.sleep(0.033)
#     except Exception as e:
#         print(f"❌ [INDIVIDUAL] Stream error: {e}")
#     finally:
#         is_individual_streaming = False
#         print("📡 [INDIVIDUAL] Stream ended")

# def stop_individual_recognition():
#     """Stop INDIVIDUAL recognition"""
#     global is_individual_running, individual_camera, individual_frame, individual_recognizer
    
#     print("🔄 [INDIVIDUAL] Stopping recognition...")
#     is_individual_running = False
#     time.sleep(1)
    
#     if individual_camera:
#         try:
#             individual_camera.release()
#             print("✅ [INDIVIDUAL] Camera released")
#         except Exception as e:
#             print(f"❌ [INDIVIDUAL] Error releasing camera: {e}")
#         individual_camera = None
    
#     if individual_recognizer:
#         try:
#             del individual_recognizer
#             print("✅ [INDIVIDUAL] Recognizer cleaned up")
#         except Exception as e:
#             print(f"❌ [INDIVIDUAL] Error cleaning up: {e}")
#         individual_recognizer = None
    
#     individual_frame = None
#     cv2.destroyAllWindows()
#     print("✅ [INDIVIDUAL] Stopped")

# # ==================== BIDIRECTIONAL TRANSLATION ====================

# def translate_gesture_to_language(gesture_text, source_lang, target_lang):
#     """Translate gesture between sign languages"""
#     if not gesture_text or gesture_text in ["No hand detected", "Unknown", "Hand detected", "Error", "Analyzing...", "No gesture detected"]:
#         return None
    
#     gesture_text_upper = gesture_text.upper()
    
#     # For alphabets and common signs
#     if len(gesture_text_upper) == 1 and gesture_text_upper.isalpha():
#         return gesture_text_upper.lower()
    
#     # ISL specific mappings
#     if target_lang == "isl":
#         isl_mappings = {
#             "hello": "namaste",
#             "thank you": "dhanyavad",
#             "please": "kripaya",
#             "yes": "haan",
#             "no": "nahi",
#             "sorry": "ksama",
#             "help": "madad"
#         }
#         if gesture_text.lower() in isl_mappings:
#             return isl_mappings[gesture_text.lower()]
    
#     return gesture_text.lower()

# def create_combined_video(gesture_sequence, target_language):
#     """Create a combined video from multiple gestures - REPLACE previous"""
#     if not gesture_sequence:
#         return None
    
#     # Use fixed filename to REPLACE previous video
#     video_filename = "latest_combined.mp4"
#     video_path = os.path.join("static", video_filename)
    
#     # Remove previous video if exists (this ensures replacement)
#     if os.path.exists(video_path):
#         try:
#             os.remove(video_path)
#             print(f"🗑️ Removed previous combined video to make space for new one")
#         except Exception as e:
#             print(f"⚠️ Could not remove previous video: {e}")
    
#     success = merge_signs(gesture_sequence, target_language, video_path)
    
#     if success:
#         return {
#             'filename': video_filename,
#             'path': video_path,
#             'timestamp': int(time.time() * 1000),
#             'gestures': gesture_sequence,
#             'count': len(gesture_sequence),
#             'source_lang': source_language,
#             'target_lang': target_language
#         }
#     return None

# def init_bidirectional_recognition(source_lang="asl", target_lang="bsl"):
#     """Initialize BIDIRECTIONAL translation"""
#     global bidirectional_recognizer, bidirectional_camera, is_bidirectional_running
#     global source_language, target_language, gesture_buffer
    
#     print(f"🔧 [BIDIRECTIONAL] Initializing: {source_lang.upper()} → {target_lang.upper()}...")
#     source_language = source_lang
#     target_language = target_lang
    
#     try:
#         if bidirectional_camera is not None:
#             print("🔄 [BIDIRECTIONAL] Releasing existing camera...")
#             try:
#                 bidirectional_camera.release()
#             except:
#                 pass
#             time.sleep(1)
#             bidirectional_camera = None
        
#         if bidirectional_recognizer is not None:
#             try:
#                 del bidirectional_recognizer
#             except:
#                 pass
#             bidirectional_recognizer = None
        
#         from gesture_recognition import GestureRecognizer
#         bidirectional_recognizer = GestureRecognizer(language=source_lang)
        
#         print("📷 [BIDIRECTIONAL] Opening camera...")
#         bidirectional_camera = cv2.VideoCapture(0, cv2.CAP_DSHOW)
        
#         if not bidirectional_camera.isOpened():
#             print("❌ [BIDIRECTIONAL] Failed with DirectShow, trying default...")
#             bidirectional_camera = cv2.VideoCapture(0)
            
#         if not bidirectional_camera.isOpened():
#             print("❌ [BIDIRECTIONAL] Failed to open camera")
#             return False
            
#         bidirectional_camera.set(cv2.CAP_PROP_FRAME_WIDTH, 640)
#         bidirectional_camera.set(cv2.CAP_PROP_FRAME_HEIGHT, 480)
#         bidirectional_camera.set(cv2.CAP_PROP_BUFFERSIZE, 1)
        
#         ret, frame = bidirectional_camera.read()
#         if not ret:
#             print("❌ [BIDIRECTIONAL] Failed to read from camera")
#             bidirectional_camera.release()
#             bidirectional_camera = None
#             return False
        
#         is_bidirectional_running = True
#         print(f"✅ [BIDIRECTIONAL] Translation initialized")
        
#         global bidirectional_text, translated_video_queue, current_translated_video, gesture_buffer
#         bidirectional_text = ""
#         translated_video_queue = []
#         current_translated_video = None
#         gesture_buffer = []  # Reset gesture buffer
        
#         thread = threading.Thread(target=process_bidirectional_frames, daemon=True)
#         thread.start()
        
#         return True
        
#     except Exception as e:
#         print(f"❌ [BIDIRECTIONAL] Failed to initialize: {e}")
#         if bidirectional_camera:
#             bidirectional_camera.release()
#         bidirectional_camera = None
#         is_bidirectional_running = False
#         return False

# def process_bidirectional_frames():
#     """Process frames for BIDIRECTIONAL translation"""
#     global bidirectional_frame, bidirectional_gesture, bidirectional_text
#     global last_bidirectional_time, translated_video_queue, current_translated_video, gesture_buffer
    
#     print(f"🎥 [BIDIRECTIONAL] Starting processing: {source_language.upper()} → {target_language.upper()}...")
    
#     while is_bidirectional_running:
#         try:
#             if not bidirectional_camera or not bidirectional_camera.isOpened():
#                 time.sleep(0.1)
#                 continue
            
#             ret, frame = bidirectional_camera.read()
#             if not ret:
#                 time.sleep(0.1)
#                 continue
            
#             frame = cv2.flip(frame, 1)
            
#             if bidirectional_recognizer:
#                 try:
#                     processed_frame, detected_gesture = bidirectional_recognizer.recognize_gesture(frame)
#                     bidirectional_gesture = detected_gesture
                    
#                     current_time = time.time()
#                     if (current_time - last_bidirectional_time > 2.0 and
#                         detected_gesture not in ["No hand detected", "Unknown", "Hand detected", "Error", "Analyzing...", "No gesture detected"]):
                        
#                         bidirectional_text += detected_gesture + " "
#                         last_bidirectional_time = current_time
                        
#                         # Translate the gesture
#                         translated_gesture = translate_gesture_to_language(
#                             detected_gesture, 
#                             source_language, 
#                             target_language
#                         )
                        
#                         if translated_gesture:
#                             # Add to gesture buffer
#                             gesture_buffer.append(translated_gesture)
#                             print(f"📝 [BIDIRECTIONAL] Added to buffer: {detected_gesture} → {translated_gesture} (Buffer: {len(gesture_buffer)}/{COMBINE_AFTER_GESTURES})")
                            
#                             # Check if we have enough gestures to combine
#                             if len(gesture_buffer) >= COMBINE_AFTER_GESTURES:
#                                 print(f"🎬 [BIDIRECTIONAL] Creating LARGE combined video with {len(gesture_buffer)} gestures...")
                                
#                                 # Create combined video (will REPLACE previous)
#                                 combined_video = create_combined_video(gesture_buffer, target_language)
                                
#                                 if combined_video:
#                                     with video_queue_lock:
#                                         # REPLACE the queue with only the latest video
#                                         translated_video_queue = [combined_video]
#                                         current_translated_video = combined_video
                                    
#                                     print(f"✅ [BIDIRECTIONAL] Created LARGE combined video: {combined_video['filename']}")
#                                     print(f"   ↳ REPLACED previous video with new one")
#                                     print(f"   ↳ Gestures: {', '.join(gesture_buffer)}")
                                    
#                                     # Clear buffer after creating combined video
#                                     gesture_buffer = []
#                                 else:
#                                     print(f"❌ [BIDIRECTIONAL] Failed to create combined video")
                    
#                     # Display buffer status on frame
#                     height, width = processed_frame.shape[:2]
#                     overlay = processed_frame.copy()
#                     cv2.rectangle(overlay, (10, 10), (width - 10, 160), (0, 0, 0), -1)
#                     cv2.rectangle(overlay, (10, height - 60), (width - 10, height - 10), (0, 0, 0), -1)
#                     processed_frame = cv2.addWeighted(processed_frame, 0.7, overlay, 0.3, 0)
                    
#                     cv2.putText(processed_frame, f"Mode: Bidirectional Translation", 
#                                (20, 30), cv2.FONT_HERSHEY_SIMPLEX, 0.6, (255, 255, 0), 2)
#                     cv2.putText(processed_frame, f"Input: {source_language.upper()}", 
#                                (20, 60), cv2.FONT_HERSHEY_SIMPLEX, 0.6, (0, 255, 255), 2)
#                     cv2.putText(processed_frame, f"Output: {target_language.upper()}", 
#                                (20, 90), cv2.FONT_HERSHEY_SIMPLEX, 0.6, (255, 0, 255), 2)
#                     cv2.putText(processed_frame, f"Gesture: {bidirectional_gesture}", 
#                                (20, 120), cv2.FONT_HERSHEY_SIMPLEX, 0.6, (0, 255, 0), 2)
#                     cv2.putText(processed_frame, f"Buffer: {len(gesture_buffer)}/{COMBINE_AFTER_GESTURES}", 
#                                (20, 150), cv2.FONT_HERSHEY_SIMPLEX, 0.6, (255, 255, 255), 2)
#                     cv2.putText(processed_frame, "Hold gesture for 2 seconds", 
#                                (20, height - 30), cv2.FONT_HERSHEY_SIMPLEX, 0.4, (255, 255, 0), 1)
                    
#                     with bidirectional_frame_lock:
#                         bidirectional_frame = processed_frame.copy()
                        
#                 except Exception as e:
#                     print(f"❌ [BIDIRECTIONAL] Processing error: {e}")
#                     with bidirectional_frame_lock:
#                         bidirectional_frame = frame.copy()
#             else:
#                 with bidirectional_frame_lock:
#                     bidirectional_frame = frame.copy()
            
#         except Exception as e:
#             print(f"❌ [BIDIRECTIONAL] Frame error: {e}")
#             time.sleep(0.1)
    
#     print("🛑 [BIDIRECTIONAL] Processing stopped")

# def generate_bidirectional_frames():
#     """Generate frames for BIDIRECTIONAL streaming"""
#     global is_bidirectional_streaming
    
#     if is_bidirectional_streaming:
#         print("⚠️ [BIDIRECTIONAL] Already streaming")
#         return
    
#     is_bidirectional_streaming = True
#     print("📡 [BIDIRECTIONAL] Starting stream...")
    
#     try:
#         while is_bidirectional_running:
#             with bidirectional_frame_lock:
#                 if bidirectional_frame is None:
#                     time.sleep(0.1)
#                     continue
#                 frame = bidirectional_frame.copy()
            
#             ret, buffer = cv2.imencode('.jpg', frame, [cv2.IMWRITE_JPEG_QUALITY, 85])
#             if not ret:
#                 continue
            
#             yield (b'--frame\r\n'
#                    b'Content-Type: image/jpeg\r\n\r\n' + buffer.tobytes() + b'\r\n')
            
#             time.sleep(0.033)
#     except Exception as e:
#         print(f"❌ [BIDIRECTIONAL] Stream error: {e}")
#     finally:
#         is_bidirectional_streaming = False
#         print("📡 [BIDIRECTIONAL] Stream ended")

# def stop_bidirectional_recognition():
#     """Stop BIDIRECTIONAL translation"""
#     global is_bidirectional_running, bidirectional_camera, bidirectional_frame, bidirectional_recognizer
#     global gesture_buffer
    
#     print("🔄 [BIDIRECTIONAL] Stopping...")
#     is_bidirectional_running = False
#     time.sleep(1)
    
#     if bidirectional_camera:
#         try:
#             bidirectional_camera.release()
#             print("✅ [BIDIRECTIONAL] Camera released")
#         except Exception as e:
#             print(f"❌ [BIDIRECTIONAL] Error releasing camera: {e}")
#         bidirectional_camera = None
    
#     if bidirectional_recognizer:
#         try:
#             del bidirectional_recognizer
#             print("✅ [BIDIRECTIONAL] Recognizer cleaned up")
#         except Exception as e:
#             print(f"❌ [BIDIRECTIONAL] Error cleaning up: {e}")
#         bidirectional_recognizer = None
    
#     bidirectional_frame = None
#     gesture_buffer = []  # Clear buffer
#     cv2.destroyAllWindows()
#     print("✅ [BIDIRECTIONAL] Stopped")

# # ==================== VIDEO CALL RECOGNITION ====================

# def init_call_recognition(language="asl", session_id="default"):
#     """Initialize VIDEO CALL sign recognition"""
#     global call_recognizer, call_camera, is_call_running, call_language, call_session_gestures
    
#     print(f"🔧 [CALL] Initializing {language.upper()} recognition for session {session_id}...")
#     call_language = language
    
#     try:
#         if call_camera is not None:
#             print("🔄 [CALL] Releasing existing camera...")
#             try:
#                 call_camera.release()
#             except:
#                 pass
#             time.sleep(1)
#             call_camera = None
        
#         if call_recognizer is not None:
#             try:
#                 del call_recognizer
#             except:
#                 pass
#             call_recognizer = None
        
#         from gesture_recognition import GestureRecognizer
#         call_recognizer = GestureRecognizer(language=language)
        
#         print("📷 [CALL] Opening camera...")
#         call_camera = cv2.VideoCapture(0, cv2.CAP_DSHOW)
        
#         if not call_camera.isOpened():
#             print("❌ [CALL] Failed with DirectShow, trying default...")
#             call_camera = cv2.VideoCapture(0)
            
#         if not call_camera.isOpened():
#             print("❌ [CALL] Failed to open camera")
#             return False
            
#         call_camera.set(cv2.CAP_PROP_FRAME_WIDTH, 640)
#         call_camera.set(cv2.CAP_PROP_FRAME_HEIGHT, 480)
#         call_camera.set(cv2.CAP_PROP_BUFFERSIZE, 1)
        
#         ret, frame = call_camera.read()
#         if not ret:
#             print("❌ [CALL] Failed to read from camera")
#             call_camera.release()
#             call_camera = None
#             return False
        
#         is_call_running = True
#         print(f"✅ [CALL] {language.upper()} recognition initialized")
        
#         global call_sentence
#         call_sentence = ""
#         call_session_gestures = []
        
#         thread = threading.Thread(target=process_call_frames, daemon=True)
#         thread.start()
        
#         return True
        
#     except Exception as e:
#         print(f"❌ [CALL] Failed to initialize: {e}")
#         if call_camera:
#             call_camera.release()
#         call_camera = None
#         is_call_running = False
#         return False

# def process_call_frames():
#     """Process frames for VIDEO CALL recognition"""
#     global call_frame, call_gesture, call_sentence, call_language
#     global last_call_time, call_session_gestures
    
#     print(f"🎥 [CALL] Starting frame processing...")
    
#     while is_call_running:
#         try:
#             if not call_camera or not call_camera.isOpened():
#                 time.sleep(0.1)
#                 continue
            
#             ret, frame = call_camera.read()
#             if not ret:
#                 time.sleep(0.1)
#                 continue
            
#             frame = cv2.flip(frame, 1)
            
#             if call_recognizer:
#                 try:
#                     processed_frame, detected_gesture = call_recognizer.recognize_gesture(frame)
#                     call_gesture = detected_gesture
                    
#                     current_time = time.time()
#                     if (current_time - last_call_time > 2.0 and
#                         detected_gesture not in ["No hand detected", "Unknown", "Hand detected", "Error", "Analyzing...", "No gesture detected"]):
#                         call_sentence += detected_gesture + " "
#                         call_session_gestures.append(detected_gesture)
#                         last_call_time = current_time
#                         print(f"📝 [CALL] Added: {detected_gesture}")
                    
#                     with call_frame_lock:
#                         call_frame = processed_frame.copy()
                        
#                 except Exception as e:
#                     print(f"❌ [CALL] Processing error: {e}")
#                     with call_frame_lock:
#                         call_frame = frame.copy()
#             else:
#                 with call_frame_lock:
#                     call_frame = frame.copy()
            
#         except Exception as e:
#             print(f"❌ [CALL] Frame error: {e}")
#             time.sleep(0.1)
    
#     print("🛑 [CALL] Frame processing stopped")

# def stop_call_recognition():
#     """Stop VIDEO CALL recognition"""
#     global is_call_running, call_camera, call_frame, call_recognizer, call_session_gestures
    
#     print("🔄 [CALL] Stopping recognition...")
#     is_call_running = False
#     time.sleep(1)
    
#     if call_camera:
#         try:
#             call_camera.release()
#             print("✅ [CALL] Camera released")
#         except Exception as e:
#             print(f"❌ [CALL] Error releasing camera: {e}")
#         call_camera = None
    
#     if call_recognizer:
#         try:
#             del call_recognizer
#             print("✅ [CALL] Recognizer cleaned up")
#         except Exception as e:
#             print(f"❌ [CALL] Error cleaning up: {e}")
#         call_recognizer = None
    
#     call_frame = None
#     call_session_gestures = []
#     cv2.destroyAllWindows()
#     print("✅ [CALL] Stopped")

# # ==================== FLASK ROUTES ====================

# @app.route('/')
# def index():
#     return render_template('index.html')

# # ===== TEXT TO SIGN ROUTES =====
# @app.route('/translate', methods=['POST'])
# def translate_text():
#     try:
#         data = request.json
#         text = data.get('text', '').strip()
#         language = data.get('language', 'asl')
        
#         if not text:
#             return jsonify({'success': False, 'error': 'No text provided'})
        
#         if language not in SIGN_LANGUAGES:
#             language = DEFAULT_LANGUAGE
        
#         # Use fixed filename for text-to-sign - REPLACES previous
#         output_path = os.path.join("static", "latest_text_to_sign.mp4")
        
#         # Remove previous video if exists (ensures replacement)
#         if os.path.exists(output_path):
#             try:
#                 os.remove(output_path)
#                 print(f"🗑️ Removed previous text-to-sign video to make space for new one")
#             except Exception as e:
#                 print(f"⚠️ Could not remove previous video: {e}")
        
#         success = text_to_sign(text, language, output_path)
        
#         if success and os.path.exists(output_path):
#             return jsonify({
#                 'success': True,
#                 'message': f'LARGE video created for: {text} (REPLACED previous)',
#                 'video_url': f'/video/text_to_sign?t={int(time.time() * 1000)}'  # Cache busting
#             })
#         else:
#             return jsonify({'success': False, 'error': 'Could not generate video'})
#     except Exception as e:
#         return jsonify({'success': False, 'error': str(e)})

# # New route for text-to-sign video
# @app.route('/video/text_to_sign')
# def serve_text_to_sign_video():
#     video_path = os.path.join("static", "latest_text_to_sign.mp4")
#     if os.path.exists(video_path):
#         print(f"🎬 Serving text-to-sign video: {video_path}")
#         return send_file(video_path, as_attachment=False, mimetype='video/mp4')
#     else:
#         print(f"❌ Text-to-sign video not found: {video_path}")
#         return jsonify({'error': 'Video not found'}), 404

# # Updated route for bidirectional video
# @app.route('/video/bidirectional')
# def serve_bidirectional_video():
#     video_path = os.path.join("static", "latest_combined.mp4")
#     if os.path.exists(video_path):
#         print(f"🎬 Serving bidirectional video: {video_path}")
#         return send_file(video_path, as_attachment=False, mimetype='video/mp4')
#     else:
#         print(f"❌ Bidirectional video not found: {video_path}")
#         return jsonify({'error': 'Video not found'}), 404

# # ===== VIDEO CALL ROUTES =====

# @app.route('/api/call/start_recognition', methods=['POST'])
# def start_call_recognition():
#     """Start sign recognition for video call"""
#     try:
#         data = request.json
#         language = data.get('language', 'asl')
#         session_id = data.get('session_id', 'default')
        
#         if language not in ['asl', 'bsl', 'isl']:
#             language = 'asl'
        
#         success = init_call_recognition(language, session_id)
        
#         if success:
#             return jsonify({
#                 'success': True,
#                 'message': f'Call recognition started for {language.upper()}',
#                 'language': language.upper(),
#                 'session_id': session_id
#             })
#         else:
#             return jsonify({'success': False, 'error': 'Failed to start recognition'})
            
#     except Exception as e:
#         return jsonify({'success': False, 'error': str(e)})

# @app.route('/api/call/stop_recognition', methods=['POST'])
# def stop_call_recognition_route():
#     """Stop sign recognition for video call"""
#     try:
#         stop_call_recognition()
#         return jsonify({'success': True, 'message': 'Call recognition stopped'})
#     except Exception as e:
#         return jsonify({'success': False, 'error': str(e)})

# @app.route('/api/call/get_recognized_text', methods=['GET'])
# def get_call_recognized_text():
#     """Get currently recognized text from video call"""
#     try:
#         return jsonify({
#             'success': True,
#             'text': call_sentence.strip(),
#             'current_gesture': call_gesture,
#             'gesture_count': len(call_session_gestures),
#             'running': is_call_running
#         })
#     except Exception as e:
#         return jsonify({'success': False, 'error': str(e)})

# @app.route('/api/call/translate_text', methods=['POST'])
# def call_translate_text():
#     """Translate text to sign language video for video call"""
#     try:
#         data = request.json
#         text = data.get('text', '').strip()
#         language = data.get('language', 'asl')
#         session_id = data.get('session_id', 'default')
        
#         if not text:
#             return jsonify({'success': False, 'error': 'No text provided'})
        
#         if language not in SIGN_LANGUAGES:
#             language = DEFAULT_LANGUAGE
        
#         # Create unique filename for this call session
#         output_filename = f"call_{session_id}.mp4"
#         output_path = os.path.join("static", output_filename)
        
#         # Remove previous video if exists
#         if os.path.exists(output_path):
#             try:
#                 os.remove(output_path)
#             except Exception as e:
#                 print(f"⚠️ Could not remove previous video: {e}")
        
#         success = text_to_sign(text, language, output_path)
        
#         if success and os.path.exists(output_path):
#             return jsonify({
#                 'success': True,
#                 'video_url': f'/video/call/{output_filename}?t={int(time.time() * 1000)}',
#                 'message': f'Video created for: {text}',
#                 'filename': output_filename
#             })
#         else:
#             return jsonify({'success': False, 'error': 'Could not generate video'})
            
#     except Exception as e:
#         return jsonify({'success': False, 'error': str(e)})

# @app.route('/api/call/start_bidirectional', methods=['POST'])
# def call_start_bidirectional():
#     """Start bidirectional translation for video call"""
#     try:
#         data = request.json
#         source_lang = data.get('source', 'asl')
#         target_lang = data.get('target', 'bsl')
#         session_id = data.get('session_id', 'default')
        
#         if source_lang not in ['asl', 'bsl', 'isl']:
#             source_lang = 'asl'
#         if target_lang not in ['asl', 'bsl', 'isl']:
#             target_lang = 'bsl'
        
#         # For video calls, we'll use a simpler approach
#         # Start recognition in source language
#         success = init_call_recognition(source_lang, session_id)
        
#         if success:
#             return jsonify({
#                 'success': True,
#                 'message': f'Bidirectional translation started: {source_lang.upper()} → {target_lang.upper()}',
#                 'source': source_lang.upper(),
#                 'target': target_lang.upper(),
#                 'session_id': session_id
#             })
#         else:
#             return jsonify({'success': False, 'error': 'Failed to start translation'})
            
#     except Exception as e:
#         return jsonify({'success': False, 'error': str(e)})

# @app.route('/api/call/get_bidirectional_video', methods=['POST'])
# def get_call_bidirectional_video():
#     """Generate bidirectional translation video for video call"""
#     try:
#         data = request.json
#         source_lang = data.get('source', 'asl')
#         target_lang = data.get('target', 'bsl')
#         session_id = data.get('session_id', 'default')
        
#         # Get the recognized gestures
#         if not call_session_gestures:
#             return jsonify({'success': False, 'error': 'No gestures recognized yet'})
        
#         # Translate gestures to target language
#         translated_gestures = []
#         for gesture in call_session_gestures:
#             translated = translate_gesture_to_language(gesture, source_lang, target_lang)
#             if translated:
#                 translated_gestures.append(translated)
        
#         if not translated_gestures:
#             return jsonify({'success': False, 'error': 'No valid gestures to translate'})
        
#         # Create video
#         output_filename = f"call_bidirectional_{session_id}.mp4"
#         output_path = os.path.join("static", output_filename)
        
#         if os.path.exists(output_path):
#             try:
#                 os.remove(output_path)
#             except Exception as e:
#                 print(f"⚠️ Could not remove previous video: {e}")
        
#         success = merge_signs(translated_gestures, target_lang, output_path)
        
#         if success and os.path.exists(output_path):
#             return jsonify({
#                 'success': True,
#                 'video_url': f'/video/call/{output_filename}?t={int(time.time() * 1000)}',
#                 'message': f'Translated {len(translated_gestures)} gestures',
#                 'filename': output_filename,
#                 'gestures': translated_gestures
#             })
#         else:
#             return jsonify({'success': False, 'error': 'Could not generate translation video'})
            
#     except Exception as e:
#         return jsonify({'success': False, 'error': str(e)})

# @app.route('/video/call/<filename>')
# def serve_call_video(filename):
#     """Serve video files for video calls"""
#     video_path = os.path.join("static", filename)
#     if os.path.exists(video_path):
#         return send_file(video_path, as_attachment=False, mimetype='video/mp4')
#     else:
#         return jsonify({'error': 'Video not found'}), 404

# # ===== INDIVIDUAL SIGN TO TEXT ROUTES =====
# @app.route('/start_individual')
# def start_individual():
#     global individual_sentence, last_individual_gesture
#     try:
#         language = request.args.get('language', 'asl')
#         if language not in ['asl', 'bsl', 'isl']:
#             language = 'asl'
            
#         print(f"🔄 [INDIVIDUAL] Starting {language.upper()}...")
        
#         stop_individual_recognition()
#         time.sleep(2)
        
#         success = init_individual_recognition(language)
#         if success:
#             individual_sentence = ""
#             last_individual_gesture = ""
#             return jsonify({
#                 'success': True, 
#                 'message': f'{language.upper()} Individual recognition started', 
#                 'language': language.upper()
#             })
#         else:
#             return jsonify({'success': False, 'error': f'Failed to start {language.upper()}'})
#     except Exception as e:
#         return jsonify({'success': False, 'error': str(e)})

# @app.route('/stop_individual')
# def stop_individual():
#     stop_individual_recognition()
#     return jsonify({'success': True, 'message': 'Individual recognition stopped'})

# @app.route('/individual_feed')
# def individual_feed():
#     if not is_individual_running:
#         return jsonify({'error': 'Individual recognition not running'}), 400
#     return Response(generate_individual_frames(), 
#                    mimetype='multipart/x-mixed-replace; boundary=frame')

# @app.route('/get_individual_data')
# def get_individual_data():
#     return jsonify({
#         'current_gesture': individual_gesture,
#         'sentence': individual_sentence.strip(),
#         'running': is_individual_running,
#         'language': individual_language.upper()
#     })

# @app.route('/clear_individual')
# def clear_individual():
#     global individual_sentence, last_individual_gesture
#     individual_sentence = ""
#     last_individual_gesture = ""
#     return jsonify({'success': True, 'message': 'Text cleared'})

# # ===== BIDIRECTIONAL TRANSLATION ROUTES =====
# @app.route('/start_bidirectional')
# def start_bidirectional():
#     global bidirectional_text, translated_video_queue, current_translated_video, gesture_buffer
#     try:
#         source = request.args.get('source', 'asl')
#         target = request.args.get('target', 'bsl')
        
#         if source not in ['asl', 'bsl', 'isl']:
#             source = 'asl'
#         if target not in ['asl', 'bsl', 'isl']:
#             target = 'bsl'
            
#         print(f"🔄 [BIDIRECTIONAL] Starting: {source.upper()} → {target.upper()}...")
        
#         stop_bidirectional_recognition()
#         time.sleep(2)
        
#         success = init_bidirectional_recognition(source, target)
#         if success:
#             bidirectional_text = ""
#             translated_video_queue = []
#             current_translated_video = None
#             gesture_buffer = []
#             return jsonify({
#                 'success': True, 
#                 'message': f'Translation started: {source.upper()} → {target.upper()}',
#                 'source': source.upper(),
#                 'target': target.upper()
#             })
#         else:
#             return jsonify({'success': False, 'error': 'Failed to start translation'})
#     except Exception as e:
#         return jsonify({'success': False, 'error': str(e)})

# @app.route('/stop_bidirectional')
# def stop_bidirectional():
#     stop_bidirectional_recognition()
#     return jsonify({'success': True, 'message': 'Translation stopped'})

# @app.route('/bidirectional_feed')
# def bidirectional_feed():
#     if not is_bidirectional_running:
#         return jsonify({'error': 'Translation not running'}), 400
#     return Response(generate_bidirectional_frames(), 
#                    mimetype='multipart/x-mixed-replace; boundary=frame')

# @app.route('/get_bidirectional_data')
# def get_bidirectional_data():
#     with video_queue_lock:
#         latest_video = current_translated_video.copy() if current_translated_video else None
    
#     # Check if latest combined video exists
#     latest_video_path = os.path.join("static", "latest_combined.mp4")
#     has_latest_video = os.path.exists(latest_video_path)
    
#     return jsonify({
#         'current_gesture': bidirectional_gesture,
#         'text': bidirectional_text.strip(),
#         'running': is_bidirectional_running,
#         'source_language': source_language.upper(),
#         'target_language': target_language.upper(),
#         'latest_video': latest_video,
#         'has_combined_video': has_latest_video,
#         'video_count': len(translated_video_queue),
#         'buffer_count': len(gesture_buffer),
#         'buffer_max': COMBINE_AFTER_GESTURES
#     })

# @app.route('/clear_bidirectional')
# def clear_bidirectional():
#     global bidirectional_text, gesture_buffer
#     bidirectional_text = ""
#     gesture_buffer = []  # Clear buffer when clearing text
#     return jsonify({'success': True, 'message': 'Translation text and buffer cleared'})

# @app.route('/get_translated_videos')
# def get_translated_videos():
#     """Get list of all translated videos"""
#     with video_queue_lock:
#         videos = translated_video_queue.copy()
    
#     # Check if latest combined video exists
#     latest_video_path = os.path.join("static", "latest_combined.mp4")
#     has_latest_video = os.path.exists(latest_video_path)
    
#     return jsonify({
#         'success': True,
#         'videos': videos,
#         'has_latest_video': has_latest_video,
#         'buffer_count': len(gesture_buffer),
#         'buffer_max': COMBINE_AFTER_GESTURES
#     })

# # ===== DEBUG ROUTE =====
# @app.route('/debug')
# def debug_info():
#     # Check if latest videos exist
#     text_to_sign_exists = os.path.exists(os.path.join("static", "latest_text_to_sign.mp4"))
#     bidirectional_exists = os.path.exists(os.path.join("static", "latest_combined.mp4"))
    
#     return jsonify({
#         'text_to_sign': {
#             'languages': list(SIGN_LANGUAGES.keys()),
#             'has_latest_video': text_to_sign_exists,
#             'video_path': 'latest_text_to_sign.mp4'
#         },
#         'individual': {
#             'language': individual_language,
#             'status': 'running' if is_individual_running else 'stopped',
#             'sentence': individual_sentence,
#             'streaming': is_individual_streaming
#         },
#         'bidirectional': {
#             'source': source_language,
#             'target': target_language,
#             'status': 'running' if is_bidirectional_running else 'stopped',
#             'text': bidirectional_text,
#             'streaming': is_bidirectional_streaming,
#             'video_count': len(translated_video_queue),
#             'has_latest_video': bidirectional_exists,
#             'video_path': 'latest_combined.mp4',
#             'buffer_count': len(gesture_buffer),
#             'buffer_max': COMBINE_AFTER_GESTURES
#         },
#         'video_call': {
#             'status': 'running' if is_call_running else 'stopped',
#             'language': call_language,
#             'sentence': call_sentence,
#             'gesture_count': len(call_session_gestures)
#         }
#     })

# if __name__ == '__main__':
#     os.makedirs("static", exist_ok=True)
    
#     print("🚀 Starting Complete Sign Language Translation App...")
#     print("\n📁 Available Sign Languages:")
#     for lang in SIGN_LANGUAGES:
#         signs = get_words_in_database(lang)
#         print(f"   - {lang.upper()}: {len(signs)} signs")
    
#     print(f"\n🔄 Bidirectional Translation: Combines videos every {COMBINE_AFTER_GESTURES} gestures")
#     print("🎬 Video Features:")
#     print("   - EXTRA LARGE output frames (500px height)")
#     print("   - Latest videos REPLACE previous ones")
#     print("   - High quality encoding (3000k bitrate)")
#     print("\n🌐 Server starting on http://localhost:5001")
#     print("\n✨ Features:")
#     print("   1️⃣  Text to Sign - Convert text to LARGE sign language videos")
#     print("   2️⃣  Individual Sign to Text - Simple sign recognition → text")
#     print("   3️⃣  Bidirectional Translation - Sign in one language → COMBINED video in another")
#     print("   4️⃣  Video Call - Real-time video calls with translation")
#     print("\n   Supported Languages: ASL, BSL, ISL (with 2-hand detection for BSL & ISL)")
#     print("\n" + "="*60)
    
#     app.run(host='0.0.0.0', port=5001, debug=True, threaded=True)



#v15
# from flask import Flask, render_template, request, jsonify, send_file, Response
# import sys
# import os
# import nltk
# import re
# import cv2
# import time
# import threading
# from nltk.tokenize import word_tokenize
# from difflib import SequenceMatcher
# from moviepy import VideoFileClip, concatenate_videoclips

# sys.path.append(os.path.dirname(__file__))

# app = Flask(__name__)

# try:
#     nltk.data.find("tokenizers/punkt")
# except LookupError:
#     nltk.download("punkt")

# # CONSTANTS
# BASE_DIR = os.path.dirname(os.path.abspath(__file__))
# SIGN_LANGUAGES = {
#     "asl": "signs",
#     "bsl": "signs_bsl", 
#     "isl": "signs_isl"
# }
# DEFAULT_LANGUAGE = "asl"
# SIMILARITY_RATIO = 0.9

# # Global variables for INDIVIDUAL sign to text
# individual_recognizer = None
# individual_camera = None
# is_individual_running = False
# individual_gesture = "No gesture detected"
# individual_sentence = ""
# last_individual_time = time.time()
# last_individual_gesture = ""
# individual_frame = None
# individual_frame_lock = threading.Lock()
# is_individual_streaming = False
# individual_language = "asl"

# # Global variables for BIDIRECTIONAL translation
# bidirectional_recognizer = None
# bidirectional_camera = None
# is_bidirectional_running = False
# bidirectional_gesture = "No gesture detected"
# bidirectional_text = ""
# last_bidirectional_time = time.time()
# bidirectional_frame = None
# bidirectional_frame_lock = threading.Lock()
# is_bidirectional_streaming = False
# source_language = "asl"
# target_language = "bsl"
# translated_video_queue = []  # Queue to store generated videos
# current_translated_video = None
# video_queue_lock = threading.Lock()
# gesture_buffer = []  # Buffer to store gestures for combined video
# COMBINE_AFTER_GESTURES = 7  # Combine videos after 7 gestures

# # Global variables for VIDEO CALL recognition
# call_recognizer = None
# call_camera = None
# is_call_running = False
# call_gesture = "No gesture detected"
# call_sentence = ""
# last_call_time = time.time()
# call_frame = None
# call_frame_lock = threading.Lock()
# call_language = "asl"
# call_session_gestures = []

# # New global variables for video call sign recognition
# call_sign_recognizer = None
# call_sign_camera = None
# is_call_sign_running = False
# call_sign_gesture = "No gesture detected"
# call_sign_sentence = ""
# last_call_sign_time = time.time()
# call_sign_frame = None
# call_sign_frame_lock = threading.Lock()
# call_sign_language = "asl"
# call_sign_session_gestures = []

# # ==================== TEXT TO SIGN ====================

# def get_signs_path(language):
#     folder_name = SIGN_LANGUAGES.get(language, SIGN_LANGUAGES[DEFAULT_LANGUAGE])
#     return os.path.join(BASE_DIR, folder_name)

# def get_words_in_database(language):
#     signs_path = get_signs_path(language)
#     if not os.path.exists(signs_path):
#         return []
#     vids = [f for f in os.listdir(signs_path) if f.endswith(".mp4")]
#     vid_names = [v[:-4].lower() for v in vids]
#     return vid_names

# def similar(a, b):
#     return SequenceMatcher(None, a, b).ratio()

# def find_in_db(w, language):
#     phrase_match = f"{w.replace(' ', '_')}".lower()
#     available_signs = get_words_in_database(language)
#     if phrase_match in available_signs:
#         return phrase_match
#     best_score = -1.0
#     best_vid_name = None
#     for v in available_signs:
#         s = similar(w, v)
#         if s > best_score:
#             best_score = s
#             best_vid_name = v
#     if best_score >= SIMILARITY_RATIO:
#         return best_vid_name
#     return None

# def spell_word(word, language):
#     available_signs = get_words_in_database(language)
#     spelled = []
#     for ch in word:
#         if ch in available_signs:
#             spelled.append(ch)
#         else:
#             return None
#     return spelled

# def merge_signs(sign_sequence, language, output_path):
#     """Merge multiple signs into one video with larger frame"""
#     clips = []
#     signs_path = get_signs_path(language)
#     for sign in sign_sequence:
#         sign_path = os.path.join(signs_path, f"{sign}.mp4")
#         if os.path.exists(sign_path):
#             try:
#                 clip = VideoFileClip(sign_path, audio=False)
#                 # Increase frame size significantly - much larger and wider
#                 clip = clip.resized(height=500)  # Increased to 500px for better visibility
#                 clip = clip.without_audio()
#                 clips.append(clip)
#             except Exception as e:
#                 print(f"❌ Error loading sign {sign}: {e}")
#                 return False
#         else:
#             print(f"❌ Sign not found: {sign_path}")
#             return False
#     if clips:
#         try:
#             final_clip = concatenate_videoclips(clips, method="compose")
#             os.makedirs(os.path.dirname(output_path), exist_ok=True)
            
#             # Use higher quality settings for better output
#             final_clip.write_videofile(
#                 output_path, 
#                 codec="libx264", 
#                 audio=False, 
#                 fps=24,
#                 bitrate="3000k"  # Higher bitrate for better quality
#             )
#             for clip in clips:
#                 clip.close()
#             final_clip.close()
#             return True
#         except Exception as e:
#             print(f"❌ Error merging signs: {e}")
#             return False
#     return False

# def text_to_sign(text, language, output_path):
#     sanitized_text = re.sub(r"[^a-zA-Z\s]", "", text).lower()
#     phrase_mappings = {
#         "what is your name": "what_is_your_name",
#         "how are you": "how_are_you",
#         "im great": "im_great",
#         "my name is": "my_name_is",
#         "good morning": "goodmorning"
#     }
#     if sanitized_text in phrase_mappings:
#         return merge_signs([phrase_mappings[sanitized_text]], language, output_path)
#     words = sanitized_text.split()
#     final_sequence = []
#     for w in words:
#         db_match = find_in_db(w, language)
#         if db_match:
#             final_sequence.append(db_match)
#         else:
#             spelled = spell_word(w, language)
#             if spelled:
#                 final_sequence.extend(spelled)
#     if final_sequence:
#         return merge_signs(final_sequence, language, output_path)
#     return False

# # ==================== VIDEO CALL SIGN RECOGNITION ====================

# def init_call_sign_recognition(language="asl"):
#     """Initialize sign recognition specifically for video calls"""
#     global call_sign_recognizer, call_sign_camera, is_call_sign_running, call_sign_language
    
#     print(f"🔧 [CALL-SIGN] Initializing {language.upper()} sign recognition for video call...")
#     call_sign_language = language
    
#     try:
#         if call_sign_camera is not None:
#             print("🔄 [CALL-SIGN] Releasing existing camera...")
#             try:
#                 call_sign_camera.release()
#             except:
#                 pass
#             time.sleep(1)
#             call_sign_camera = None
        
#         if call_sign_recognizer is not None:
#             try:
#                 del call_sign_recognizer
#             except:
#                 pass
#             call_sign_recognizer = None
        
#         from gesture_recognition import GestureRecognizer
#         call_sign_recognizer = GestureRecognizer(language=language)
        
#         print("📷 [CALL-SIGN] Opening camera for sign recognition...")
#         call_sign_camera = cv2.VideoCapture(0, cv2.CAP_DSHOW)
        
#         if not call_sign_camera.isOpened():
#             print("❌ [CALL-SIGN] Failed with DirectShow, trying default...")
#             call_sign_camera = cv2.VideoCapture(0)
            
#         if not call_sign_camera.isOpened():
#             print("❌ [CALL-SIGN] Failed to open camera for sign recognition")
#             return False
            
#         call_sign_camera.set(cv2.CAP_PROP_FRAME_WIDTH, 640)
#         call_sign_camera.set(cv2.CAP_PROP_FRAME_HEIGHT, 480)
#         call_sign_camera.set(cv2.CAP_PROP_BUFFERSIZE, 1)
        
#         ret, frame = call_sign_camera.read()
#         if not ret:
#             print("❌ [CALL-SIGN] Failed to read from camera")
#             call_sign_camera.release()
#             call_sign_camera = None
#             return False
        
#         is_call_sign_running = True
#         print(f"✅ [CALL-SIGN] {language.upper()} recognition initialized for video call")
        
#         global call_sign_sentence
#         call_sign_sentence = ""
#         call_sign_session_gestures = []
        
#         thread = threading.Thread(target=process_call_sign_frames, daemon=True)
#         thread.start()
        
#         return True
        
#     except Exception as e:
#         print(f"❌ [CALL-SIGN] Failed to initialize: {e}")
#         if call_sign_camera:
#             call_sign_camera.release()
#         call_sign_camera = None
#         is_call_sign_running = False
#         return False

# def process_call_sign_frames():
#     """Process frames for video call sign recognition"""
#     global call_sign_frame, call_sign_gesture, call_sign_sentence, call_sign_language
#     global last_call_sign_time, call_sign_session_gestures
    
#     print(f"🎥 [CALL-SIGN] Starting frame processing for video call...")
    
#     while is_call_sign_running:
#         try:
#             if not call_sign_camera or not call_sign_camera.isOpened():
#                 time.sleep(0.1)
#                 continue
            
#             ret, frame = call_sign_camera.read()
#             if not ret:
#                 time.sleep(0.1)
#                 continue
            
#             frame = cv2.flip(frame, 1)
            
#             if call_sign_recognizer:
#                 try:
#                     processed_frame, detected_gesture = call_sign_recognizer.recognize_gesture(frame)
#                     call_sign_gesture = detected_gesture
                    
#                     current_time = time.time()
#                     if (current_time - last_call_sign_time > 2.0 and
#                         detected_gesture not in ["No hand detected", "Unknown", "Hand detected", "Error", "Analyzing...", "No gesture detected"]):
#                         call_sign_sentence += detected_gesture + " "
#                         call_sign_session_gestures.append(detected_gesture)
#                         last_call_sign_time = current_time
#                         print(f"📝 [CALL-SIGN] Added: {detected_gesture}")
                    
#                     # Add overlay for call sign recognition
#                     height, width = processed_frame.shape[:2]
#                     overlay = processed_frame.copy()
#                     cv2.rectangle(overlay, (10, 10), (width - 10, 120), (0, 0, 0), -1)
#                     cv2.rectangle(overlay, (10, height - 80), (width - 10, height - 10), (0, 0, 0), -1)
#                     processed_frame = cv2.addWeighted(processed_frame, 0.7, overlay, 0.3, 0)
                    
#                     cv2.putText(processed_frame, f"Video Call Sign Recognition", 
#                                (20, 30), cv2.FONT_HERSHEY_SIMPLEX, 0.6, (255, 255, 0), 2)
#                     cv2.putText(processed_frame, f"Language: {call_sign_language.upper()}", 
#                                (20, 60), cv2.FONT_HERSHEY_SIMPLEX, 0.6, (0, 255, 255), 2)
#                     cv2.putText(processed_frame, f"Gesture: {call_sign_gesture}", 
#                                (20, 90), cv2.FONT_HERSHEY_SIMPLEX, 0.6, (0, 255, 0), 2)
#                     cv2.putText(processed_frame, f"Text: {call_sign_sentence.strip()}", 
#                                (20, height - 50), cv2.FONT_HERSHEY_SIMPLEX, 0.5, (255, 255, 255), 1)
#                     cv2.putText(processed_frame, "Hold gesture for 2 seconds", 
#                                (20, height - 20), cv2.FONT_HERSHEY_SIMPLEX, 0.4, (255, 255, 0), 1)
                    
#                     with call_sign_frame_lock:
#                         call_sign_frame = processed_frame.copy()
                        
#                 except Exception as e:
#                     print(f"❌ [CALL-SIGN] Processing error: {e}")
#                     with call_sign_frame_lock:
#                         call_sign_frame = frame.copy()
#             else:
#                 with call_sign_frame_lock:
#                     call_sign_frame = frame.copy()
            
#         except Exception as e:
#             print(f"❌ [CALL-SIGN] Frame error: {e}")
#             time.sleep(0.1)
    
#     print("🛑 [CALL-SIGN] Frame processing stopped")

# def stop_call_sign_recognition():
#     """Stop video call sign recognition"""
#     global is_call_sign_running, call_sign_camera, call_sign_frame, call_sign_recognizer
#     global call_sign_session_gestures
    
#     print("🔄 [CALL-SIGN] Stopping video call sign recognition...")
#     is_call_sign_running = False
#     time.sleep(1)
    
#     if call_sign_camera:
#         try:
#             call_sign_camera.release()
#             print("✅ [CALL-SIGN] Camera released")
#         except Exception as e:
#             print(f"❌ [CALL-SIGN] Error releasing camera: {e}")
#         call_sign_camera = None
    
#     if call_sign_recognizer:
#         try:
#             del call_sign_recognizer
#             print("✅ [CALL-SIGN] Recognizer cleaned up")
#         except Exception as e:
#             print(f"❌ [CALL-SIGN] Error cleaning up: {e}")
#         call_sign_recognizer = None
    
#     call_sign_frame = None
#     call_sign_session_gestures = []
#     cv2.destroyAllWindows()
#     print("✅ [CALL-SIGN] Video call sign recognition stopped")

# # ==================== VIDEO CALL BIDIRECTIONAL TRANSLATION ====================

# def init_call_bidirectional_recognition(source_lang="asl", target_lang="bsl"):
#     """Initialize bidirectional translation specifically for video calls"""
#     global call_sign_recognizer, call_sign_camera, is_call_sign_running
#     global call_sign_language, source_language, target_language, gesture_buffer
    
#     print(f"🔧 [CALL-BIDIRECTIONAL] Initializing: {source_lang.upper()} → {target_lang.upper()} for video call...")
#     call_sign_language = source_lang
#     source_language = source_lang
#     target_language = target_lang
    
#     try:
#         if call_sign_camera is not None:
#             print("🔄 [CALL-BIDIRECTIONAL] Releasing existing camera...")
#             try:
#                 call_sign_camera.release()
#             except:
#                 pass
#             time.sleep(1)
#             call_sign_camera = None
        
#         if call_sign_recognizer is not None:
#             try:
#                 del call_sign_recognizer
#             except:
#                 pass
#             call_sign_recognizer = None
        
#         from gesture_recognition import GestureRecognizer
#         call_sign_recognizer = GestureRecognizer(language=source_lang)
        
#         print("📷 [CALL-BIDIRECTIONAL] Opening camera for bidirectional translation...")
#         call_sign_camera = cv2.VideoCapture(0, cv2.CAP_DSHOW)
        
#         if not call_sign_camera.isOpened():
#             print("❌ [CALL-BIDIRECTIONAL] Failed with DirectShow, trying default...")
#             call_sign_camera = cv2.VideoCapture(0)
            
#         if not call_sign_camera.isOpened():
#             print("❌ [CALL-BIDIRECTIONAL] Failed to open camera")
#             return False
            
#         call_sign_camera.set(cv2.CAP_PROP_FRAME_WIDTH, 640)
#         call_sign_camera.set(cv2.CAP_PROP_FRAME_HEIGHT, 480)
#         call_sign_camera.set(cv2.CAP_PROP_BUFFERSIZE, 1)
        
#         ret, frame = call_sign_camera.read()
#         if not ret:
#             print("❌ [CALL-BIDIRECTIONAL] Failed to read from camera")
#             call_sign_camera.release()
#             call_sign_camera = None
#             return False
        
#         is_call_sign_running = True
#         print(f"✅ [CALL-BIDIRECTIONAL] Translation initialized for video call")
        
#         global call_sign_sentence, translated_video_queue, current_translated_video, gesture_buffer
#         call_sign_sentence = ""
#         translated_video_queue = []
#         current_translated_video = None
#         gesture_buffer = []  # Reset gesture buffer
        
#         thread = threading.Thread(target=process_call_bidirectional_frames, daemon=True)
#         thread.start()
        
#         return True
        
#     except Exception as e:
#         print(f"❌ [CALL-BIDIRECTIONAL] Failed to initialize: {e}")
#         if call_sign_camera:
#             call_sign_camera.release()
#         call_sign_camera = None
#         is_call_sign_running = False
#         return False

# def process_call_bidirectional_frames():
#     """Process frames for video call bidirectional translation"""
#     global call_sign_frame, call_sign_gesture, call_sign_sentence
#     global last_call_sign_time, translated_video_queue, current_translated_video, gesture_buffer
    
#     print(f"🎥 [CALL-BIDIRECTIONAL] Starting processing: {source_language.upper()} → {target_language.upper()}...")
    
#     while is_call_sign_running:
#         try:
#             if not call_sign_camera or not call_sign_camera.isOpened():
#                 time.sleep(0.1)
#                 continue
            
#             ret, frame = call_sign_camera.read()
#             if not ret:
#                 time.sleep(0.1)
#                 continue
            
#             frame = cv2.flip(frame, 1)
            
#             if call_sign_recognizer:
#                 try:
#                     processed_frame, detected_gesture = call_sign_recognizer.recognize_gesture(frame)
#                     call_sign_gesture = detected_gesture
                    
#                     current_time = time.time()
#                     if (current_time - last_call_sign_time > 2.0 and
#                         detected_gesture not in ["No hand detected", "Unknown", "Hand detected", "Error", "Analyzing...", "No gesture detected"]):
                        
#                         call_sign_sentence += detected_gesture + " "
#                         last_call_sign_time = current_time
                        
#                         # Translate the gesture
#                         translated_gesture = translate_gesture_to_language(
#                             detected_gesture, 
#                             source_language, 
#                             target_language
#                         )
                        
#                         if translated_gesture:
#                             # Add to gesture buffer
#                             gesture_buffer.append(translated_gesture)
#                             print(f"📝 [CALL-BIDIRECTIONAL] Added to buffer: {detected_gesture} → {translated_gesture} (Buffer: {len(gesture_buffer)}/{COMBINE_AFTER_GESTURES})")
                            
#                             # Check if we have enough gestures to combine
#                             if len(gesture_buffer) >= COMBINE_AFTER_GESTURES:
#                                 print(f"🎬 [CALL-BIDIRECTIONAL] Creating combined video with {len(gesture_buffer)} gestures...")
                                
#                                 # Create combined video
#                                 combined_video = create_combined_video(gesture_buffer, target_language)
                                
#                                 if combined_video:
#                                     with video_queue_lock:
#                                         # REPLACE the queue with only the latest video
#                                         translated_video_queue = [combined_video]
#                                         current_translated_video = combined_video
                                    
#                                     print(f"✅ [CALL-BIDIRECTIONAL] Created combined video: {combined_video['filename']}")
#                                     print(f"   ↳ Gestures: {', '.join(gesture_buffer)}")
                                    
#                                     # Clear buffer after creating combined video
#                                     gesture_buffer = []
#                                 else:
#                                     print(f"❌ [CALL-BIDIRECTIONAL] Failed to create combined video")
                    
#                     # Display buffer status on frame
#                     height, width = processed_frame.shape[:2]
#                     overlay = processed_frame.copy()
#                     cv2.rectangle(overlay, (10, 10), (width - 10, 160), (0, 0, 0), -1)
#                     cv2.rectangle(overlay, (10, height - 80), (width - 10, height - 10), (0, 0, 0), -1)
#                     processed_frame = cv2.addWeighted(processed_frame, 0.7, overlay, 0.3, 0)
                    
#                     cv2.putText(processed_frame, f"Video Call Bidirectional Translation", 
#                                (20, 30), cv2.FONT_HERSHEY_SIMPLEX, 0.6, (255, 255, 0), 2)
#                     cv2.putText(processed_frame, f"Input: {source_language.upper()}", 
#                                (20, 60), cv2.FONT_HERSHEY_SIMPLEX, 0.6, (0, 255, 255), 2)
#                     cv2.putText(processed_frame, f"Output: {target_language.upper()}", 
#                                (20, 90), cv2.FONT_HERSHEY_SIMPLEX, 0.6, (255, 0, 255), 2)
#                     cv2.putText(processed_frame, f"Gesture: {call_sign_gesture}", 
#                                (20, 120), cv2.FONT_HERSHEY_SIMPLEX, 0.6, (0, 255, 0), 2)
#                     cv2.putText(processed_frame, f"Buffer: {len(gesture_buffer)}/{COMBINE_AFTER_GESTURES}", 
#                                (20, 150), cv2.FONT_HERSHEY_SIMPLEX, 0.6, (255, 255, 255), 2)
#                     cv2.putText(processed_frame, f"Text: {call_sign_sentence.strip()}", 
#                                (20, height - 50), cv2.FONT_HERSHEY_SIMPLEX, 0.5, (255, 255, 255), 1)
#                     cv2.putText(processed_frame, "Hold gesture for 2 seconds", 
#                                (20, height - 20), cv2.FONT_HERSHEY_SIMPLEX, 0.4, (255, 255, 0), 1)
                    
#                     with call_sign_frame_lock:
#                         call_sign_frame = processed_frame.copy()
                        
#                 except Exception as e:
#                     print(f"❌ [CALL-BIDIRECTIONAL] Processing error: {e}")
#                     with call_sign_frame_lock:
#                         call_sign_frame = frame.copy()
#             else:
#                 with call_sign_frame_lock:
#                     call_sign_frame = frame.copy()
            
#         except Exception as e:
#             print(f"❌ [CALL-BIDIRECTIONAL] Frame error: {e}")
#             time.sleep(0.1)
    
#     print("🛑 [CALL-BIDIRECTIONAL] Processing stopped")

# # ==================== INDIVIDUAL SIGN TO TEXT ====================

# def init_individual_recognition(language="asl"):
#     """Initialize INDIVIDUAL sign to text recognition"""
#     global individual_recognizer, individual_camera, is_individual_running, individual_language
    
#     print(f"🔧 [INDIVIDUAL] Initializing {language.upper()} sign recognition...")
#     individual_language = language
    
#     try:
#         if individual_camera is not None:
#             print("🔄 [INDIVIDUAL] Releasing existing camera...")
#             try:
#                 individual_camera.release()
#             except:
#                 pass
#             time.sleep(1)
#             individual_camera = None
        
#         if individual_recognizer is not None:
#             try:
#                 del individual_recognizer
#             except:
#                 pass
#             individual_recognizer = None
        
#         from gesture_recognition import GestureRecognizer
#         individual_recognizer = GestureRecognizer(language=language)
        
#         print("📷 [INDIVIDUAL] Opening camera...")
#         individual_camera = cv2.VideoCapture(0, cv2.CAP_DSHOW)
        
#         if not individual_camera.isOpened():
#             print("❌ [INDIVIDUAL] Failed with DirectShow, trying default...")
#             individual_camera = cv2.VideoCapture(0)
            
#         if not individual_camera.isOpened():
#             print("❌ [INDIVIDUAL] Failed to open camera")
#             return False
            
#         individual_camera.set(cv2.CAP_PROP_FRAME_WIDTH, 640)
#         individual_camera.set(cv2.CAP_PROP_FRAME_HEIGHT, 480)
#         individual_camera.set(cv2.CAP_PROP_BUFFERSIZE, 1)
        
#         ret, frame = individual_camera.read()
#         if not ret:
#             print("❌ [INDIVIDUAL] Failed to read from camera")
#             individual_camera.release()
#             individual_camera = None
#             return False
        
#         is_individual_running = True
#         print(f"✅ [INDIVIDUAL] {language.upper()} recognition initialized")
        
#         global individual_sentence, last_individual_gesture
#         individual_sentence = ""
#         last_individual_gesture = ""
        
#         thread = threading.Thread(target=process_individual_frames, daemon=True)
#         thread.start()
        
#         return True
        
#     except Exception as e:
#         print(f"❌ [INDIVIDUAL] Failed to initialize: {e}")
#         if individual_camera:
#             individual_camera.release()
#         individual_camera = None
#         is_individual_running = False
#         return False

# def process_individual_frames():
#     """Process frames for INDIVIDUAL sign to text"""
#     global individual_frame, individual_gesture, individual_sentence, individual_language
#     global last_individual_time, last_individual_gesture
    
#     print(f"🎥 [INDIVIDUAL] Starting frame processing...")
    
#     while is_individual_running:
#         try:
#             if not individual_camera or not individual_camera.isOpened():
#                 time.sleep(0.1)
#                 continue
            
#             ret, frame = individual_camera.read()
#             if not ret:
#                 time.sleep(0.1)
#                 continue
            
#             frame = cv2.flip(frame, 1)
            
#             if individual_recognizer:
#                 try:
#                     processed_frame, detected_gesture = individual_recognizer.recognize_gesture(frame)
#                     individual_gesture = detected_gesture
                    
#                     current_time = time.time()
#                     if (current_time - last_individual_time > 2.0 and
#                         detected_gesture not in ["No hand detected", "Unknown", "Hand detected", "Error", "Analyzing...", "No gesture detected"]):
#                         individual_sentence += detected_gesture + " "
#                         last_individual_gesture = detected_gesture
#                         last_individual_time = current_time
#                         print(f"📝 [INDIVIDUAL] Added: {detected_gesture}")
                    
#                     height, width = processed_frame.shape[:2]
#                     overlay = processed_frame.copy()
#                     cv2.rectangle(overlay, (10, 10), (width - 10, 120), (0, 0, 0), -1)
#                     cv2.rectangle(overlay, (10, height - 60), (width - 10, height - 10), (0, 0, 0), -1)
#                     processed_frame = cv2.addWeighted(processed_frame, 0.7, overlay, 0.3, 0)
                    
#                     cv2.putText(processed_frame, f"Mode: Individual Sign to Text", 
#                                (20, 30), cv2.FONT_HERSHEY_SIMPLEX, 0.6, (255, 255, 0), 2)
#                     cv2.putText(processed_frame, f"Language: {individual_language.upper()}", 
#                                (20, 60), cv2.FONT_HERSHEY_SIMPLEX, 0.6, (0, 255, 255), 2)
#                     cv2.putText(processed_frame, f"Gesture: {individual_gesture}", 
#                                (20, 90), cv2.FONT_HERSHEY_SIMPLEX, 0.6, (0, 255, 0), 2)
#                     cv2.putText(processed_frame, f"Text: {individual_sentence.strip()}", 
#                                (20, height - 30), cv2.FONT_HERSHEY_SIMPLEX, 0.5, (255, 255, 255), 1)
                    
#                     with individual_frame_lock:
#                         individual_frame = processed_frame.copy()
                        
#                 except Exception as e:
#                     print(f"❌ [INDIVIDUAL] Processing error: {e}")
#                     with individual_frame_lock:
#                         individual_frame = frame.copy()
#             else:
#                 with individual_frame_lock:
#                     individual_frame = frame.copy()
            
#         except Exception as e:
#             print(f"❌ [INDIVIDUAL] Frame error: {e}")
#             time.sleep(0.1)
    
#     print("🛑 [INDIVIDUAL] Frame processing stopped")

# def generate_individual_frames():
#     """Generate frames for INDIVIDUAL streaming"""
#     global is_individual_streaming
    
#     if is_individual_streaming:
#         print("⚠️ [INDIVIDUAL] Already streaming")
#         return
    
#     is_individual_streaming = True
#     print("📡 [INDIVIDUAL] Starting stream...")
    
#     try:
#         while is_individual_running:
#             with individual_frame_lock:
#                 if individual_frame is None:
#                     time.sleep(0.1)
#                     continue
#                 frame = individual_frame.copy()
            
#             ret, buffer = cv2.imencode('.jpg', frame, [cv2.IMWRITE_JPEG_QUALITY, 85])
#             if not ret:
#                 continue
            
#             yield (b'--frame\r\n'
#                    b'Content-Type: image/jpeg\r\n\r\n' + buffer.tobytes() + b'\r\n')
            
#             time.sleep(0.033)
#     except Exception as e:
#         print(f"❌ [INDIVIDUAL] Stream error: {e}")
#     finally:
#         is_individual_streaming = False
#         print("📡 [INDIVIDUAL] Stream ended")

# def stop_individual_recognition():
#     """Stop INDIVIDUAL recognition"""
#     global is_individual_running, individual_camera, individual_frame, individual_recognizer
    
#     print("🔄 [INDIVIDUAL] Stopping recognition...")
#     is_individual_running = False
#     time.sleep(1)
    
#     if individual_camera:
#         try:
#             individual_camera.release()
#             print("✅ [INDIVIDUAL] Camera released")
#         except Exception as e:
#             print(f"❌ [INDIVIDUAL] Error releasing camera: {e}")
#         individual_camera = None
    
#     if individual_recognizer:
#         try:
#             del individual_recognizer
#             print("✅ [INDIVIDUAL] Recognizer cleaned up")
#         except Exception as e:
#             print(f"❌ [INDIVIDUAL] Error cleaning up: {e}")
#         individual_recognizer = None
    
#     individual_frame = None
#     cv2.destroyAllWindows()
#     print("✅ [INDIVIDUAL] Stopped")

# # ==================== BIDIRECTIONAL TRANSLATION ====================

# def translate_gesture_to_language(gesture_text, source_lang, target_lang):
#     """Translate gesture between sign languages"""
#     if not gesture_text or gesture_text in ["No hand detected", "Unknown", "Hand detected", "Error", "Analyzing...", "No gesture detected"]:
#         return None
    
#     gesture_text_upper = gesture_text.upper()
    
#     # For alphabets and common signs
#     if len(gesture_text_upper) == 1 and gesture_text_upper.isalpha():
#         return gesture_text_upper.lower()
    
#     # ISL specific mappings
#     if target_lang == "isl":
#         isl_mappings = {
#             "hello": "namaste",
#             "thank you": "dhanyavad",
#             "please": "kripaya",
#             "yes": "haan",
#             "no": "nahi",
#             "sorry": "ksama",
#             "help": "madad"
#         }
#         if gesture_text.lower() in isl_mappings:
#             return isl_mappings[gesture_text.lower()]
    
#     return gesture_text.lower()

# def create_combined_video(gesture_sequence, target_language):
#     """Create a combined video from multiple gestures - REPLACE previous"""
#     if not gesture_sequence:
#         return None
    
#     # Use fixed filename to REPLACE previous video
#     video_filename = "latest_combined.mp4"
#     video_path = os.path.join("static", video_filename)
    
#     # Remove previous video if exists (this ensures replacement)
#     if os.path.exists(video_path):
#         try:
#             os.remove(video_path)
#             print(f"🗑️ Removed previous combined video to make space for new one")
#         except Exception as e:
#             print(f"⚠️ Could not remove previous video: {e}")
    
#     success = merge_signs(gesture_sequence, target_language, video_path)
    
#     if success:
#         return {
#             'filename': video_filename,
#             'path': video_path,
#             'timestamp': int(time.time() * 1000),
#             'gestures': gesture_sequence,
#             'count': len(gesture_sequence),
#             'source_lang': source_language,
#             'target_lang': target_language
#         }
#     return None

# def init_bidirectional_recognition(source_lang="asl", target_lang="bsl"):
#     """Initialize BIDIRECTIONAL translation"""
#     global bidirectional_recognizer, bidirectional_camera, is_bidirectional_running
#     global source_language, target_language, gesture_buffer
    
#     print(f"🔧 [BIDIRECTIONAL] Initializing: {source_lang.upper()} → {target_lang.upper()}...")
#     source_language = source_lang
#     target_language = target_lang
    
#     try:
#         if bidirectional_camera is not None:
#             print("🔄 [BIDIRECTIONAL] Releasing existing camera...")
#             try:
#                 bidirectional_camera.release()
#             except:
#                 pass
#             time.sleep(1)
#             bidirectional_camera = None
        
#         if bidirectional_recognizer is not None:
#             try:
#                 del bidirectional_recognizer
#             except:
#                 pass
#             bidirectional_recognizer = None
        
#         from gesture_recognition import GestureRecognizer
#         bidirectional_recognizer = GestureRecognizer(language=source_lang)
        
#         print("📷 [BIDIRECTIONAL] Opening camera...")
#         bidirectional_camera = cv2.VideoCapture(0, cv2.CAP_DSHOW)
        
#         if not bidirectional_camera.isOpened():
#             print("❌ [BIDIRECTIONAL] Failed with DirectShow, trying default...")
#             bidirectional_camera = cv2.VideoCapture(0)
            
#         if not bidirectional_camera.isOpened():
#             print("❌ [BIDIRECTIONAL] Failed to open camera")
#             return False
            
#         bidirectional_camera.set(cv2.CAP_PROP_FRAME_WIDTH, 640)
#         bidirectional_camera.set(cv2.CAP_PROP_FRAME_HEIGHT, 480)
#         bidirectional_camera.set(cv2.CAP_PROP_BUFFERSIZE, 1)
        
#         ret, frame = bidirectional_camera.read()
#         if not ret:
#             print("❌ [BIDIRECTIONAL] Failed to read from camera")
#             bidirectional_camera.release()
#             bidirectional_camera = None
#             return False
        
#         is_bidirectional_running = True
#         print(f"✅ [BIDIRECTIONAL] Translation initialized")
        
#         global bidirectional_text, translated_video_queue, current_translated_video, gesture_buffer
#         bidirectional_text = ""
#         translated_video_queue = []
#         current_translated_video = None
#         gesture_buffer = []  # Reset gesture buffer
        
#         thread = threading.Thread(target=process_bidirectional_frames, daemon=True)
#         thread.start()
        
#         return True
        
#     except Exception as e:
#         print(f"❌ [BIDIRECTIONAL] Failed to initialize: {e}")
#         if bidirectional_camera:
#             bidirectional_camera.release()
#         bidirectional_camera = None
#         is_bidirectional_running = False
#         return False

# def process_bidirectional_frames():
#     """Process frames for BIDIRECTIONAL translation"""
#     global bidirectional_frame, bidirectional_gesture, bidirectional_text
#     global last_bidirectional_time, translated_video_queue, current_translated_video, gesture_buffer
    
#     print(f"🎥 [BIDIRECTIONAL] Starting processing: {source_language.upper()} → {target_language.upper()}...")
    
#     while is_bidirectional_running:
#         try:
#             if not bidirectional_camera or not bidirectional_camera.isOpened():
#                 time.sleep(0.1)
#                 continue
            
#             ret, frame = bidirectional_camera.read()
#             if not ret:
#                 time.sleep(0.1)
#                 continue
            
#             frame = cv2.flip(frame, 1)
            
#             if bidirectional_recognizer:
#                 try:
#                     processed_frame, detected_gesture = bidirectional_recognizer.recognize_gesture(frame)
#                     bidirectional_gesture = detected_gesture
                    
#                     current_time = time.time()
#                     if (current_time - last_bidirectional_time > 2.0 and
#                         detected_gesture not in ["No hand detected", "Unknown", "Hand detected", "Error", "Analyzing...", "No gesture detected"]):
                        
#                         bidirectional_text += detected_gesture + " "
#                         last_bidirectional_time = current_time
                        
#                         # Translate the gesture
#                         translated_gesture = translate_gesture_to_language(
#                             detected_gesture, 
#                             source_language, 
#                             target_language
#                         )
                        
#                         if translated_gesture:
#                             # Add to gesture buffer
#                             gesture_buffer.append(translated_gesture)
#                             print(f"📝 [BIDIRECTIONAL] Added to buffer: {detected_gesture} → {translated_gesture} (Buffer: {len(gesture_buffer)}/{COMBINE_AFTER_GESTURES})")
                            
#                             # Check if we have enough gestures to combine
#                             if len(gesture_buffer) >= COMBINE_AFTER_GESTURES:
#                                 print(f"🎬 [BIDIRECTIONAL] Creating LARGE combined video with {len(gesture_buffer)} gestures...")
                                
#                                 # Create combined video (will REPLACE previous)
#                                 combined_video = create_combined_video(gesture_buffer, target_language)
                                
#                                 if combined_video:
#                                     with video_queue_lock:
#                                         # REPLACE the queue with only the latest video
#                                         translated_video_queue = [combined_video]
#                                         current_translated_video = combined_video
                                    
#                                     print(f"✅ [BIDIRECTIONAL] Created LARGE combined video: {combined_video['filename']}")
#                                     print(f"   ↳ REPLACED previous video with new one")
#                                     print(f"   ↳ Gestures: {', '.join(gesture_buffer)}")
                                    
#                                     # Clear buffer after creating combined video
#                                     gesture_buffer = []
#                                 else:
#                                     print(f"❌ [BIDIRECTIONAL] Failed to create combined video")
                    
#                     # Display buffer status on frame
#                     height, width = processed_frame.shape[:2]
#                     overlay = processed_frame.copy()
#                     cv2.rectangle(overlay, (10, 10), (width - 10, 160), (0, 0, 0), -1)
#                     cv2.rectangle(overlay, (10, height - 60), (width - 10, height - 10), (0, 0, 0), -1)
#                     processed_frame = cv2.addWeighted(processed_frame, 0.7, overlay, 0.3, 0)
                    
#                     cv2.putText(processed_frame, f"Mode: Bidirectional Translation", 
#                                (20, 30), cv2.FONT_HERSHEY_SIMPLEX, 0.6, (255, 255, 0), 2)
#                     cv2.putText(processed_frame, f"Input: {source_language.upper()}", 
#                                (20, 60), cv2.FONT_HERSHEY_SIMPLEX, 0.6, (0, 255, 255), 2)
#                     cv2.putText(processed_frame, f"Output: {target_language.upper()}", 
#                                (20, 90), cv2.FONT_HERSHEY_SIMPLEX, 0.6, (255, 0, 255), 2)
#                     cv2.putText(processed_frame, f"Gesture: {bidirectional_gesture}", 
#                                (20, 120), cv2.FONT_HERSHEY_SIMPLEX, 0.6, (0, 255, 0), 2)
#                     cv2.putText(processed_frame, f"Buffer: {len(gesture_buffer)}/{COMBINE_AFTER_GESTURES}", 
#                                (20, 150), cv2.FONT_HERSHEY_SIMPLEX, 0.6, (255, 255, 255), 2)
#                     cv2.putText(processed_frame, "Hold gesture for 2 seconds", 
#                                (20, height - 30), cv2.FONT_HERSHEY_SIMPLEX, 0.4, (255, 255, 0), 1)
                    
#                     with bidirectional_frame_lock:
#                         bidirectional_frame = processed_frame.copy()
                        
#                 except Exception as e:
#                     print(f"❌ [BIDIRECTIONAL] Processing error: {e}")
#                     with bidirectional_frame_lock:
#                         bidirectional_frame = frame.copy()
#             else:
#                 with bidirectional_frame_lock:
#                     bidirectional_frame = frame.copy()
            
#         except Exception as e:
#             print(f"❌ [BIDIRECTIONAL] Frame error: {e}")
#             time.sleep(0.1)
    
#     print("🛑 [BIDIRECTIONAL] Processing stopped")

# def generate_bidirectional_frames():
#     """Generate frames for BIDIRECTIONAL streaming"""
#     global is_bidirectional_streaming
    
#     if is_bidirectional_streaming:
#         print("⚠️ [BIDIRECTIONAL] Already streaming")
#         return
    
#     is_bidirectional_streaming = True
#     print("📡 [BIDIRECTIONAL] Starting stream...")
    
#     try:
#         while is_bidirectional_running:
#             with bidirectional_frame_lock:
#                 if bidirectional_frame is None:
#                     time.sleep(0.1)
#                     continue
#                 frame = bidirectional_frame.copy()
            
#             ret, buffer = cv2.imencode('.jpg', frame, [cv2.IMWRITE_JPEG_QUALITY, 85])
#             if not ret:
#                 continue
            
#             yield (b'--frame\r\n'
#                    b'Content-Type: image/jpeg\r\n\r\n' + buffer.tobytes() + b'\r\n')
            
#             time.sleep(0.033)
#     except Exception as e:
#         print(f"❌ [BIDIRECTIONAL] Stream error: {e}")
#     finally:
#         is_bidirectional_streaming = False
#         print("📡 [BIDIRECTIONAL] Stream ended")

# def stop_bidirectional_recognition():
#     """Stop BIDIRECTIONAL translation"""
#     global is_bidirectional_running, bidirectional_camera, bidirectional_frame, bidirectional_recognizer
#     global gesture_buffer
    
#     print("🔄 [BIDIRECTIONAL] Stopping...")
#     is_bidirectional_running = False
#     time.sleep(1)
    
#     if bidirectional_camera:
#         try:
#             bidirectional_camera.release()
#             print("✅ [BIDIRECTIONAL] Camera released")
#         except Exception as e:
#             print(f"❌ [BIDIRECTIONAL] Error releasing camera: {e}")
#         bidirectional_camera = None
    
#     if bidirectional_recognizer:
#         try:
#             del bidirectional_recognizer
#             print("✅ [BIDIRECTIONAL] Recognizer cleaned up")
#         except Exception as e:
#             print(f"❌ [BIDIRECTIONAL] Error cleaning up: {e}")
#         bidirectional_recognizer = None
    
#     bidirectional_frame = None
#     gesture_buffer = []  # Clear buffer
#     cv2.destroyAllWindows()
#     print("✅ [BIDIRECTIONAL] Stopped")

# # ==================== VIDEO CALL RECOGNITION ====================

# def init_call_recognition(language="asl", session_id="default"):
#     """Initialize VIDEO CALL sign recognition"""
#     global call_recognizer, call_camera, is_call_running, call_language, call_session_gestures
    
#     print(f"🔧 [CALL] Initializing {language.upper()} recognition for session {session_id}...")
#     call_language = language
    
#     try:
#         if call_camera is not None:
#             print("🔄 [CALL] Releasing existing camera...")
#             try:
#                 call_camera.release()
#             except:
#                 pass
#             time.sleep(1)
#             call_camera = None
        
#         if call_recognizer is not None:
#             try:
#                 del call_recognizer
#             except:
#                 pass
#             call_recognizer = None
        
#         from gesture_recognition import GestureRecognizer
#         call_recognizer = GestureRecognizer(language=language)
        
#         print("📷 [CALL] Opening camera...")
#         call_camera = cv2.VideoCapture(0, cv2.CAP_DSHOW)
        
#         if not call_camera.isOpened():
#             print("❌ [CALL] Failed with DirectShow, trying default...")
#             call_camera = cv2.VideoCapture(0)
            
#         if not call_camera.isOpened():
#             print("❌ [CALL] Failed to open camera")
#             return False
            
#         call_camera.set(cv2.CAP_PROP_FRAME_WIDTH, 640)
#         call_camera.set(cv2.CAP_PROP_FRAME_HEIGHT, 480)
#         call_camera.set(cv2.CAP_PROP_BUFFERSIZE, 1)
        
#         ret, frame = call_camera.read()
#         if not ret:
#             print("❌ [CALL] Failed to read from camera")
#             call_camera.release()
#             call_camera = None
#             return False
        
#         is_call_running = True
#         print(f"✅ [CALL] {language.upper()} recognition initialized")
        
#         global call_sentence
#         call_sentence = ""
#         call_session_gestures = []
        
#         thread = threading.Thread(target=process_call_frames, daemon=True)
#         thread.start()
        
#         return True
        
#     except Exception as e:
#         print(f"❌ [CALL] Failed to initialize: {e}")
#         if call_camera:
#             call_camera.release()
#         call_camera = None
#         is_call_running = False
#         return False

# def process_call_frames():
#     """Process frames for VIDEO CALL recognition"""
#     global call_frame, call_gesture, call_sentence, call_language
#     global last_call_time, call_session_gestures
    
#     print(f"🎥 [CALL] Starting frame processing...")
    
#     while is_call_running:
#         try:
#             if not call_camera or not call_camera.isOpened():
#                 time.sleep(0.1)
#                 continue
            
#             ret, frame = call_camera.read()
#             if not ret:
#                 time.sleep(0.1)
#                 continue
            
#             frame = cv2.flip(frame, 1)
            
#             if call_recognizer:
#                 try:
#                     processed_frame, detected_gesture = call_recognizer.recognize_gesture(frame)
#                     call_gesture = detected_gesture
                    
#                     current_time = time.time()
#                     if (current_time - last_call_time > 2.0 and
#                         detected_gesture not in ["No hand detected", "Unknown", "Hand detected", "Error", "Analyzing...", "No gesture detected"]):
#                         call_sentence += detected_gesture + " "
#                         call_session_gestures.append(detected_gesture)
#                         last_call_time = current_time
#                         print(f"📝 [CALL] Added: {detected_gesture}")
                    
#                     with call_frame_lock:
#                         call_frame = processed_frame.copy()
                        
#                 except Exception as e:
#                     print(f"❌ [CALL] Processing error: {e}")
#                     with call_frame_lock:
#                         call_frame = frame.copy()
#             else:
#                 with call_frame_lock:
#                     call_frame = frame.copy()
            
#         except Exception as e:
#             print(f"❌ [CALL] Frame error: {e}")
#             time.sleep(0.1)
    
#     print("🛑 [CALL] Frame processing stopped")

# def stop_call_recognition():
#     """Stop VIDEO CALL recognition"""
#     global is_call_running, call_camera, call_frame, call_recognizer, call_session_gestures
    
#     print("🔄 [CALL] Stopping recognition...")
#     is_call_running = False
#     time.sleep(1)
    
#     if call_camera:
#         try:
#             call_camera.release()
#             print("✅ [CALL] Camera released")
#         except Exception as e:
#             print(f"❌ [CALL] Error releasing camera: {e}")
#         call_camera = None
    
#     if call_recognizer:
#         try:
#             del call_recognizer
#             print("✅ [CALL] Recognizer cleaned up")
#         except Exception as e:
#             print(f"❌ [CALL] Error cleaning up: {e}")
#         call_recognizer = None
    
#     call_frame = None
#     call_session_gestures = []
#     cv2.destroyAllWindows()
#     print("✅ [CALL] Stopped")

# # ==================== FLASK ROUTES ====================

# @app.route('/')
# def index():
#     return render_template('index.html')

# # ===== TEXT TO SIGN ROUTES =====
# @app.route('/translate', methods=['POST'])
# def translate_text():
#     try:
#         data = request.json
#         text = data.get('text', '').strip()
#         language = data.get('language', 'asl')
        
#         if not text:
#             return jsonify({'success': False, 'error': 'No text provided'})
        
#         if language not in SIGN_LANGUAGES:
#             language = DEFAULT_LANGUAGE
        
#         # Use fixed filename for text-to-sign - REPLACES previous
#         output_path = os.path.join("static", "latest_text_to_sign.mp4")
        
#         # Remove previous video if exists (ensures replacement)
#         if os.path.exists(output_path):
#             try:
#                 os.remove(output_path)
#                 print(f"🗑️ Removed previous text-to-sign video to make space for new one")
#             except Exception as e:
#                 print(f"⚠️ Could not remove previous video: {e}")
        
#         success = text_to_sign(text, language, output_path)
        
#         if success and os.path.exists(output_path):
#             return jsonify({
#                 'success': True,
#                 'message': f'LARGE video created for: {text} (REPLACED previous)',
#                 'video_url': f'/video/text_to_sign?t={int(time.time() * 1000)}'  # Cache busting
#             })
#         else:
#             return jsonify({'success': False, 'error': 'Could not generate video'})
#     except Exception as e:
#         return jsonify({'success': False, 'error': str(e)})

# # New route for text-to-sign video
# @app.route('/video/text_to_sign')
# def serve_text_to_sign_video():
#     video_path = os.path.join("static", "latest_text_to_sign.mp4")
#     if os.path.exists(video_path):
#         print(f"🎬 Serving text-to-sign video: {video_path}")
#         return send_file(video_path, as_attachment=False, mimetype='video/mp4')
#     else:
#         print(f"❌ Text-to-sign video not found: {video_path}")
#         return jsonify({'error': 'Video not found'}), 404

# # Updated route for bidirectional video
# @app.route('/video/bidirectional')
# def serve_bidirectional_video():
#     video_path = os.path.join("static", "latest_combined.mp4")
#     if os.path.exists(video_path):
#         print(f"🎬 Serving bidirectional video: {video_path}")
#         return send_file(video_path, as_attachment=False, mimetype='video/mp4')
#     else:
#         print(f"❌ Bidirectional video not found: {video_path}")
#         return jsonify({'error': 'Video not found'}), 404

# # ===== VIDEO CALL SIGN RECOGNITION STREAMING =====
# @app.route('/api/call/sign_recognition_feed')
# def call_sign_recognition_feed():
#     """Stream for video call sign recognition camera"""
#     if not is_call_sign_running:
#         return jsonify({'error': 'Video call sign recognition not running'}), 400
    
#     def generate_call_sign_frames():
#         while is_call_sign_running:
#             with call_sign_frame_lock:
#                 if call_sign_frame is None:
#                     time.sleep(0.1)
#                     continue
#                 frame = call_sign_frame.copy()
            
#             ret, buffer = cv2.imencode('.jpg', frame, [cv2.IMWRITE_JPEG_QUALITY, 85])
#             if not ret:
#                 continue
            
#             yield (b'--frame\r\n'
#                    b'Content-Type: image/jpeg\r\n\r\n' + buffer.tobytes() + b'\r\n')
            
#             time.sleep(0.033)
    
#     return Response(generate_call_sign_frames(), 
#                    mimetype='multipart/x-mixed-replace; boundary=frame')

# # ===== VIDEO CALL SIGN RECOGNITION ROUTES =====

# @app.route('/api/call/start_sign_recognition', methods=['POST'])
# def start_call_sign_recognition():
#     """Start sign recognition specifically for video calls"""
#     try:
#         data = request.json
#         language = data.get('language', 'asl')
#         session_id = data.get('session_id', 'default')
        
#         if language not in ['asl', 'bsl', 'isl']:
#             language = 'asl'
        
#         success = init_call_sign_recognition(language)
        
#         if success:
#             return jsonify({
#                 'success': True,
#                 'message': f'Video call sign recognition started for {language.upper()}',
#                 'language': language.upper(),
#                 'session_id': session_id
#             })
#         else:
#             return jsonify({'success': False, 'error': 'Failed to start sign recognition'})
            
#     except Exception as e:
#         return jsonify({'success': False, 'error': str(e)})

# @app.route('/api/call/stop_sign_recognition', methods=['POST'])
# def stop_call_sign_recognition_route():
#     """Stop sign recognition for video calls"""
#     try:
#         stop_call_sign_recognition()
#         return jsonify({'success': True, 'message': 'Video call sign recognition stopped'})
#     except Exception as e:
#         return jsonify({'success': False, 'error': str(e)})

# @app.route('/api/call/get_sign_recognized_text', methods=['GET'])
# def get_call_sign_recognized_text():
#     """Get currently recognized text from video call sign recognition"""
#     try:
#         return jsonify({
#             'success': True,
#             'text': call_sign_sentence.strip(),
#             'current_gesture': call_sign_gesture,
#             'gesture_count': len(call_sign_session_gestures),
#             'running': is_call_sign_running
#         })
#     except Exception as e:
#         return jsonify({'success': False, 'error': str(e)})

# @app.route('/api/call/start_bidirectional_recognition', methods=['POST'])
# def start_call_bidirectional_recognition():
#     """Start bidirectional translation specifically for video calls"""
#     try:
#         data = request.json
#         source_lang = data.get('source', 'asl')
#         target_lang = data.get('target', 'bsl')
#         session_id = data.get('session_id', 'default')
        
#         if source_lang not in ['asl', 'bsl', 'isl']:
#             source_lang = 'asl'
#         if target_lang not in ['asl', 'bsl', 'isl']:
#             target_lang = 'bsl'
        
#         success = init_call_bidirectional_recognition(source_lang, target_lang)
        
#         if success:
#             return jsonify({
#                 'success': True,
#                 'message': f'Video call bidirectional translation started: {source_lang.upper()} → {target_lang.upper()}',
#                 'source': source_lang.upper(),
#                 'target': target_lang.upper(),
#                 'session_id': session_id
#             })
#         else:
#             return jsonify({'success': False, 'error': 'Failed to start bidirectional translation'})
            
#     except Exception as e:
#         return jsonify({'success': False, 'error': str(e)})

# @app.route('/api/call/get_bidirectional_video', methods=['GET'])
# def get_call_bidirectional_video():
#     """Get the latest bidirectional translation video for video calls"""
#     try:
#         with video_queue_lock:
#             latest_video = current_translated_video.copy() if current_translated_video else None
        
#         # Check if latest combined video exists
#         latest_video_path = os.path.join("static", "latest_combined.mp4")
#         has_latest_video = os.path.exists(latest_video_path)
        
#         return jsonify({
#             'success': True,
#             'has_video': has_latest_video,
#             'latest_video': latest_video,
#             'buffer_count': len(gesture_buffer),
#             'buffer_max': COMBINE_AFTER_GESTURES,
#             'recognized_text': call_sign_sentence.strip()
#         })
#     except Exception as e:
#         return jsonify({'success': False, 'error': str(e)})

# @app.route('/api/call/clear_sign_text', methods=['POST'])
# def clear_call_sign_text():
#     """Clear the recognized text for video call sign recognition"""
#     try:
#         global call_sign_sentence, call_sign_session_gestures
#         call_sign_sentence = ""
#         call_sign_session_gestures = []
#         return jsonify({'success': True, 'message': 'Video call sign text cleared'})
#     except Exception as e:
#         return jsonify({'success': False, 'error': str(e)})

# # ===== VIDEO CALL ROUTES =====

# @app.route('/api/call/start_recognition', methods=['POST'])
# def start_call_recognition():
#     """Start sign recognition for video call"""
#     try:
#         data = request.json
#         language = data.get('language', 'asl')
#         session_id = data.get('session_id', 'default')
        
#         if language not in ['asl', 'bsl', 'isl']:
#             language = 'asl'
        
#         success = init_call_recognition(language, session_id)
        
#         if success:
#             return jsonify({
#                 'success': True,
#                 'message': f'Call recognition started for {language.upper()}',
#                 'language': language.upper(),
#                 'session_id': session_id
#             })
#         else:
#             return jsonify({'success': False, 'error': 'Failed to start recognition'})
            
#     except Exception as e:
#         return jsonify({'success': False, 'error': str(e)})

# @app.route('/api/call/stop_recognition', methods=['POST'])
# def stop_call_recognition_route():
#     """Stop sign recognition for video call"""
#     try:
#         stop_call_recognition()
#         return jsonify({'success': True, 'message': 'Call recognition stopped'})
#     except Exception as e:
#         return jsonify({'success': False, 'error': str(e)})

# @app.route('/api/call/get_recognized_text', methods=['GET'])
# def get_call_recognized_text():
#     """Get currently recognized text from video call"""
#     try:
#         return jsonify({
#             'success': True,
#             'text': call_sentence.strip(),
#             'current_gesture': call_gesture,
#             'gesture_count': len(call_session_gestures),
#             'running': is_call_running
#         })
#     except Exception as e:
#         return jsonify({'success': False, 'error': str(e)})

# @app.route('/api/call/translate_text', methods=['POST'])
# def call_translate_text():
#     """Translate text to sign language video for video call"""
#     try:
#         data = request.json
#         text = data.get('text', '').strip()
#         language = data.get('language', 'asl')
#         session_id = data.get('session_id', 'default')
        
#         if not text:
#             return jsonify({'success': False, 'error': 'No text provided'})
        
#         if language not in SIGN_LANGUAGES:
#             language = DEFAULT_LANGUAGE
        
#         # Create unique filename for this call session
#         output_filename = f"call_{session_id}.mp4"
#         output_path = os.path.join("static", output_filename)
        
#         # Remove previous video if exists
#         if os.path.exists(output_path):
#             try:
#                 os.remove(output_path)
#             except Exception as e:
#                 print(f"⚠️ Could not remove previous video: {e}")
        
#         success = text_to_sign(text, language, output_path)
        
#         if success and os.path.exists(output_path):
#             return jsonify({
#                 'success': True,
#                 'video_url': f'/video/call/{output_filename}?t={int(time.time() * 1000)}',
#                 'message': f'Video created for: {text}',
#                 'filename': output_filename
#             })
#         else:
#             return jsonify({'success': False, 'error': 'Could not generate video'})
            
#     except Exception as e:
#         return jsonify({'success': False, 'error': str(e)})

# @app.route('/api/call/start_bidirectional', methods=['POST'])
# def call_start_bidirectional():
#     """Start bidirectional translation for video call"""
#     try:
#         data = request.json
#         source_lang = data.get('source', 'asl')
#         target_lang = data.get('target', 'bsl')
#         session_id = data.get('session_id', 'default')
        
#         if source_lang not in ['asl', 'bsl', 'isl']:
#             source_lang = 'asl'
#         if target_lang not in ['asl', 'bsl', 'isl']:
#             target_lang = 'bsl'
        
#         # For video calls, we'll use a simpler approach
#         # Start recognition in source language
#         success = init_call_recognition(source_lang, session_id)
        
#         if success:
#             return jsonify({
#                 'success': True,
#                 'message': f'Bidirectional translation started: {source_lang.upper()} → {target_lang.upper()}',
#                 'source': source_lang.upper(),
#                 'target': target_lang.upper(),
#                 'session_id': session_id
#             })
#         else:
#             return jsonify({'success': False, 'error': 'Failed to start translation'})
            
#     except Exception as e:
#         return jsonify({'success': False, 'error': str(e)})

# @app.route('/api/call/get_bidirectional_video_legacy', methods=['POST'])
# def get_call_bidirectional_video_legacy():
#     """Generate bidirectional translation video for video call"""
#     try:
#         data = request.json
#         source_lang = data.get('source', 'asl')
#         target_lang = data.get('target', 'bsl')
#         session_id = data.get('session_id', 'default')
        
#         # Get the recognized gestures
#         if not call_session_gestures:
#             return jsonify({'success': False, 'error': 'No gestures recognized yet'})
        
#         # Translate gestures to target language
#         translated_gestures = []
#         for gesture in call_session_gestures:
#             translated = translate_gesture_to_language(gesture, source_lang, target_lang)
#             if translated:
#                 translated_gestures.append(translated)
        
#         if not translated_gestures:
#             return jsonify({'success': False, 'error': 'No valid gestures to translate'})
        
#         # Create video
#         output_filename = f"call_bidirectional_{session_id}.mp4"
#         output_path = os.path.join("static", output_filename)
        
#         if os.path.exists(output_path):
#             try:
#                 os.remove(output_path)
#             except Exception as e:
#                 print(f"⚠️ Could not remove previous video: {e}")
        
#         success = merge_signs(translated_gestures, target_lang, output_path)
        
#         if success and os.path.exists(output_path):
#             return jsonify({
#                 'success': True,
#                 'video_url': f'/video/call/{output_filename}?t={int(time.time() * 1000)}',
#                 'message': f'Translated {len(translated_gestures)} gestures',
#                 'filename': output_filename,
#                 'gestures': translated_gestures
#             })
#         else:
#             return jsonify({'success': False, 'error': 'Could not generate translation video'})
            
#     except Exception as e:
#         return jsonify({'success': False, 'error': str(e)})

# @app.route('/video/call/<filename>')
# def serve_call_video(filename):
#     """Serve video files for video calls"""
#     video_path = os.path.join("static", filename)
#     if os.path.exists(video_path):
#         return send_file(video_path, as_attachment=False, mimetype='video/mp4')
#     else:
#         return jsonify({'error': 'Video not found'}), 404

# # ===== INDIVIDUAL SIGN TO TEXT ROUTES =====
# @app.route('/start_individual')
# def start_individual():
#     global individual_sentence, last_individual_gesture
#     try:
#         language = request.args.get('language', 'asl')
#         if language not in ['asl', 'bsl', 'isl']:
#             language = 'asl'
            
#         print(f"🔄 [INDIVIDUAL] Starting {language.upper()}...")
        
#         stop_individual_recognition()
#         time.sleep(2)
        
#         success = init_individual_recognition(language)
#         if success:
#             individual_sentence = ""
#             last_individual_gesture = ""
#             return jsonify({
#                 'success': True, 
#                 'message': f'{language.upper()} Individual recognition started', 
#                 'language': language.upper()
#             })
#         else:
#             return jsonify({'success': False, 'error': f'Failed to start {language.upper()}'})
#     except Exception as e:
#         return jsonify({'success': False, 'error': str(e)})

# @app.route('/stop_individual')
# def stop_individual():
#     stop_individual_recognition()
#     return jsonify({'success': True, 'message': 'Individual recognition stopped'})

# @app.route('/individual_feed')
# def individual_feed():
#     if not is_individual_running:
#         return jsonify({'error': 'Individual recognition not running'}), 400
#     return Response(generate_individual_frames(), 
#                    mimetype='multipart/x-mixed-replace; boundary=frame')

# @app.route('/get_individual_data')
# def get_individual_data():
#     return jsonify({
#         'current_gesture': individual_gesture,
#         'sentence': individual_sentence.strip(),
#         'running': is_individual_running,
#         'language': individual_language.upper()
#     })

# @app.route('/clear_individual')
# def clear_individual():
#     global individual_sentence, last_individual_gesture
#     individual_sentence = ""
#     last_individual_gesture = ""
#     return jsonify({'success': True, 'message': 'Text cleared'})

# # ===== BIDIRECTIONAL TRANSLATION ROUTES =====
# @app.route('/start_bidirectional')
# def start_bidirectional():
#     global bidirectional_text, translated_video_queue, current_translated_video, gesture_buffer
#     try:
#         source = request.args.get('source', 'asl')
#         target = request.args.get('target', 'bsl')
        
#         if source not in ['asl', 'bsl', 'isl']:
#             source = 'asl'
#         if target not in ['asl', 'bsl', 'isl']:
#             target = 'bsl'
            
#         print(f"🔄 [BIDIRECTIONAL] Starting: {source.upper()} → {target.upper()}...")
        
#         stop_bidirectional_recognition()
#         time.sleep(2)
        
#         success = init_bidirectional_recognition(source, target)
#         if success:
#             bidirectional_text = ""
#             translated_video_queue = []
#             current_translated_video = None
#             gesture_buffer = []
#             return jsonify({
#                 'success': True, 
#                 'message': f'Translation started: {source.upper()} → {target.upper()}',
#                 'source': source.upper(),
#                 'target': target.upper()
#             })
#         else:
#             return jsonify({'success': False, 'error': 'Failed to start translation'})
#     except Exception as e:
#         return jsonify({'success': False, 'error': str(e)})

# @app.route('/stop_bidirectional')
# def stop_bidirectional():
#     stop_bidirectional_recognition()
#     return jsonify({'success': True, 'message': 'Translation stopped'})

# @app.route('/bidirectional_feed')
# def bidirectional_feed():
#     if not is_bidirectional_running:
#         return jsonify({'error': 'Translation not running'}), 400
#     return Response(generate_bidirectional_frames(), 
#                    mimetype='multipart/x-mixed-replace; boundary=frame')

# @app.route('/get_bidirectional_data')
# def get_bidirectional_data():
#     with video_queue_lock:
#         latest_video = current_translated_video.copy() if current_translated_video else None
    
#     # Check if latest combined video exists
#     latest_video_path = os.path.join("static", "latest_combined.mp4")
#     has_latest_video = os.path.exists(latest_video_path)
    
#     return jsonify({
#         'current_gesture': bidirectional_gesture,
#         'text': bidirectional_text.strip(),
#         'running': is_bidirectional_running,
#         'source_language': source_language.upper(),
#         'target_language': target_language.upper(),
#         'latest_video': latest_video,
#         'has_combined_video': has_latest_video,
#         'video_count': len(translated_video_queue),
#         'buffer_count': len(gesture_buffer),
#         'buffer_max': COMBINE_AFTER_GESTURES
#     })

# @app.route('/clear_bidirectional')
# def clear_bidirectional():
#     global bidirectional_text, gesture_buffer
#     bidirectional_text = ""
#     gesture_buffer = []  # Clear buffer when clearing text
#     return jsonify({'success': True, 'message': 'Translation text and buffer cleared'})

# @app.route('/get_translated_videos')
# def get_translated_videos():
#     """Get list of all translated videos"""
#     with video_queue_lock:
#         videos = translated_video_queue.copy()
    
#     # Check if latest combined video exists
#     latest_video_path = os.path.join("static", "latest_combined.mp4")
#     has_latest_video = os.path.exists(latest_video_path)
    
#     return jsonify({
#         'success': True,
#         'videos': videos,
#         'has_latest_video': has_latest_video,
#         'buffer_count': len(gesture_buffer),
#         'buffer_max': COMBINE_AFTER_GESTURES
#     })

# # ===== DEBUG ROUTE =====
# @app.route('/debug')
# def debug_info():
#     # Check if latest videos exist
#     text_to_sign_exists = os.path.exists(os.path.join("static", "latest_text_to_sign.mp4"))
#     bidirectional_exists = os.path.exists(os.path.join("static", "latest_combined.mp4"))
    
#     return jsonify({
#         'text_to_sign': {
#             'languages': list(SIGN_LANGUAGES.keys()),
#             'has_latest_video': text_to_sign_exists,
#             'video_path': 'latest_text_to_sign.mp4'
#         },
#         'individual': {
#             'language': individual_language,
#             'status': 'running' if is_individual_running else 'stopped',
#             'sentence': individual_sentence,
#             'streaming': is_individual_streaming
#         },
#         'bidirectional': {
#             'source': source_language,
#             'target': target_language,
#             'status': 'running' if is_bidirectional_running else 'stopped',
#             'text': bidirectional_text,
#             'streaming': is_bidirectional_streaming,
#             'video_count': len(translated_video_queue),
#             'has_latest_video': bidirectional_exists,
#             'video_path': 'latest_combined.mp4',
#             'buffer_count': len(gesture_buffer),
#             'buffer_max': COMBINE_AFTER_GESTURES
#         },
#         'video_call': {
#             'status': 'running' if is_call_running else 'stopped',
#             'language': call_language,
#             'sentence': call_sentence,
#             'gesture_count': len(call_session_gestures)
#         },
#         'video_call_sign': {
#             'status': 'running' if is_call_sign_running else 'stopped',
#             'language': call_sign_language,
#             'sentence': call_sign_sentence,
#             'gesture_count': len(call_sign_session_gestures)
#         }
#     })

# if __name__ == '__main__':
#     os.makedirs("static", exist_ok=True)
    
#     print("🚀 Starting Complete Sign Language Translation App...")
#     print("\n📁 Available Sign Languages:")
#     for lang in SIGN_LANGUAGES:
#         signs = get_words_in_database(lang)
#         print(f"   - {lang.upper()}: {len(signs)} signs")
    
#     print(f"\n🔄 Bidirectional Translation: Combines videos every {COMBINE_AFTER_GESTURES} gestures")
#     print("🎬 Video Features:")
#     print("   - EXTRA LARGE output frames (500px height)")
#     print("   - Latest videos REPLACE previous ones")
#     print("   - High quality encoding (3000k bitrate)")
#     print("\n🌐 Server starting on http://localhost:5001")
#     print("\n✨ Features:")
#     print("   1️⃣  Text to Sign - Convert text to LARGE sign language videos")
#     print("   2️⃣  Individual Sign to Text - Simple sign recognition → text")
#     print("   3️⃣  Bidirectional Translation - Sign in one language → COMBINED video in another")
#     print("   4️⃣  Video Call - Real-time video calls with translation")
#     print("   5️⃣  Video Call Sign Recognition - Dedicated camera for sign recognition during calls")
#     print("\n   Supported Languages: ASL, BSL, ISL (with 2-hand detection for BSL & ISL)")
#     print("\n" + "="*60)
    
#     app.run(host='0.0.0.0', port=5001, debug=True, threaded=True)




#v16-trying to make text to sign bidirectional over the video call(text-to-sign and vice versa happen but need to 
# happen between 2 devices, should be able to choose mode instead of automatically being texttosign)
# from flask import Flask, render_template, request, jsonify, send_file, Response
# import sys
# import os
# import nltk
# import re
# import cv2
# import time
# import threading
# from nltk.tokenize import word_tokenize
# from difflib import SequenceMatcher
# from moviepy.editor import VideoFileClip, concatenate_videoclips

# sys.path.append(os.path.dirname(__file__))

# app = Flask(__name__)

# try:
#     nltk.data.find("tokenizers/punkt")
# except LookupError:
#     nltk.download("punkt")

# # CONSTANTS
# BASE_DIR = os.path.dirname(os.path.abspath(__file__))
# SIGN_LANGUAGES = {
#     "asl": "signs",
#     "bsl": "signs_bsl", 
#     "isl": "signs_isl"
# }
# DEFAULT_LANGUAGE = "asl"
# SIMILARITY_RATIO = 0.9

# # Global variables for VIDEO CALL recognition
# call_recognizer = None
# call_camera = None
# is_call_running = False
# call_gesture = "No gesture detected"
# call_sentence = ""
# last_call_time = time.time()
# call_frame = None
# call_frame_lock = threading.Lock()
# call_language = "asl"
# call_session_gestures = []

# # Global variables for BIDIRECTIONAL translation
# bidirectional_recognizer = None
# bidirectional_camera = None
# is_bidirectional_running = False
# bidirectional_gesture = "No gesture detected"
# bidirectional_text = ""
# last_bidirectional_time = time.time()
# bidirectional_frame = None
# bidirectional_frame_lock = threading.Lock()
# is_bidirectional_streaming = False
# source_language = "asl"
# target_language = "bsl"
# translated_video_queue = []  # Queue to store generated videos
# current_translated_video = None
# video_queue_lock = threading.Lock()
# gesture_buffer = []  # Buffer to store gestures for combined video
# COMBINE_AFTER_GESTURES = 7  # Combine videos after 7 gestures

# # ==================== TEXT TO SIGN ====================

# def get_signs_path(language):
#     folder_name = SIGN_LANGUAGES.get(language, SIGN_LANGUAGES[DEFAULT_LANGUAGE])
#     return os.path.join(BASE_DIR, folder_name)

# def get_words_in_database(language):
#     signs_path = get_signs_path(language)
#     if not os.path.exists(signs_path):
#         return []
#     vids = [f for f in os.listdir(signs_path) if f.endswith(".mp4")]
#     vid_names = [v[:-4].lower() for v in vids]
#     return vid_names

# def similar(a, b):
#     return SequenceMatcher(None, a, b).ratio()

# def find_in_db(w, language):
#     phrase_match = f"{w.replace(' ', '_')}".lower()
#     available_signs = get_words_in_database(language)
#     if phrase_match in available_signs:
#         return phrase_match
#     best_score = -1.0
#     best_vid_name = None
#     for v in available_signs:
#         s = similar(w, v)
#         if s > best_score:
#             best_score = s
#             best_vid_name = v
#     if best_score >= SIMILARITY_RATIO:
#         return best_vid_name
#     return None

# def spell_word(word, language):
#     available_signs = get_words_in_database(language)
#     spelled = []
#     for ch in word:
#         if ch in available_signs:
#             spelled.append(ch)
#         else:
#             return None
#     return spelled

# def merge_signs(sign_sequence, language, output_path):
#     """Merge multiple signs into one video with larger frame"""
#     clips = []
#     signs_path = get_signs_path(language)
#     for sign in sign_sequence:
#         sign_path = os.path.join(signs_path, f"{sign}.mp4")
#         if os.path.exists(sign_path):
#             try:
#                 clip = VideoFileClip(sign_path, audio=False)
#                 # Increase frame size significantly - much larger and wider
#                 clip = clip.resize(height=500)  # Increased to 500px for better visibility
#                 clip = clip.without_audio()
#                 clips.append(clip)
#             except Exception as e:
#                 print(f"❌ Error loading sign {sign}: {e}")
#                 return False
#         else:
#             print(f"❌ Sign not found: {sign_path}")
#             return False
#     if clips:
#         try:
#             final_clip = concatenate_videoclips(clips, method="compose")
#             os.makedirs(os.path.dirname(output_path), exist_ok=True)
            
#             # Use higher quality settings for better output
#             final_clip.write_videofile(
#                 output_path, 
#                 codec="libx264", 
#                 audio=False, 
#                 fps=24,
#                 bitrate="3000k"  # Higher bitrate for better quality
#             )
#             for clip in clips:
#                 clip.close()
#             final_clip.close()
#             return True
#         except Exception as e:
#             print(f"❌ Error merging signs: {e}")
#             return False
#     return False

# def text_to_sign(text, language, output_path):
#     sanitized_text = re.sub(r"[^a-zA-Z\s]", "", text).lower()
#     phrase_mappings = {
#         "what is your name": "what_is_your_name",
#         "how are you": "how_are_you",
#         "im great": "im_great",
#         "my name is": "my_name_is",
#         "good morning": "goodmorning"
#     }
#     if sanitized_text in phrase_mappings:
#         return merge_signs([phrase_mappings[sanitized_text]], language, output_path)
#     words = sanitized_text.split()
#     final_sequence = []
#     for w in words:
#         db_match = find_in_db(w, language)
#         if db_match:
#             final_sequence.append(db_match)
#         else:
#             spelled = spell_word(w, language)
#             if spelled:
#                 final_sequence.extend(spelled)
#     if final_sequence:
#         return merge_signs(final_sequence, language, output_path)
#     return False

# # ==================== BIDIRECTIONAL TRANSLATION ====================

# def translate_gesture_to_language(gesture_text, source_lang, target_lang):
#     """Translate gesture between sign languages"""
#     if not gesture_text or gesture_text in ["No hand detected", "Unknown", "Hand detected", "Error", "Analyzing...", "No gesture detected"]:
#         return None
    
#     gesture_text_upper = gesture_text.upper()
    
#     # For alphabets and common signs
#     if len(gesture_text_upper) == 1 and gesture_text_upper.isalpha():
#         return gesture_text_upper.lower()
    
#     # ISL specific mappings
#     if target_lang == "isl":
#         isl_mappings = {
#             "hello": "namaste",
#             "thank you": "dhanyavad",
#             "please": "kripaya",
#             "yes": "haan",
#             "no": "nahi",
#             "sorry": "ksama",
#             "help": "madad"
#         }
#         if gesture_text.lower() in isl_mappings:
#             return isl_mappings[gesture_text.lower()]
    
#     return gesture_text.lower()

# def create_combined_video(gesture_sequence, target_language):
#     """Create a combined video from multiple gestures - REPLACE previous"""
#     if not gesture_sequence:
#         return None
    
#     # Use fixed filename to REPLACE previous video
#     video_filename = "latest_combined.mp4"
#     video_path = os.path.join("static", video_filename)
    
#     # Remove previous video if exists (this ensures replacement)
#     if os.path.exists(video_path):
#         try:
#             os.remove(video_path)
#             print(f"🗑️ Removed previous combined video to make space for new one")
#         except Exception as e:
#             print(f"⚠️ Could not remove previous video: {e}")
    
#     success = merge_signs(gesture_sequence, target_language, video_path)
    
#     if success:
#         return {
#             'filename': video_filename,
#             'path': video_path,
#             'timestamp': int(time.time() * 1000),
#             'gestures': gesture_sequence,
#             'count': len(gesture_sequence),
#             'source_lang': source_language,
#             'target_lang': target_language
#         }
#     return None

# def init_bidirectional_recognition(source_lang="asl", target_lang="bsl"):
#     """Initialize BIDIRECTIONAL translation"""
#     global bidirectional_recognizer, bidirectional_camera, is_bidirectional_running
#     global source_language, target_language, gesture_buffer
    
#     print(f"🔧 [BIDIRECTIONAL] Initializing: {source_lang.upper()} → {target_lang.upper()}...")
#     source_language = source_lang
#     target_language = target_lang
    
#     try:
#         if bidirectional_camera is not None:
#             print("🔄 [BIDIRECTIONAL] Releasing existing camera...")
#             try:
#                 bidirectional_camera.release()
#             except:
#                 pass
#             time.sleep(1)
#             bidirectional_camera = None
        
#         if bidirectional_recognizer is not None:
#             try:
#                 del bidirectional_recognizer
#             except:
#                 pass
#             bidirectional_recognizer = None
        
#         from gesture_recognition import GestureRecognizer
#         bidirectional_recognizer = GestureRecognizer(language=source_lang)
        
#         print("📷 [BIDIRECTIONAL] Opening camera...")
#         bidirectional_camera = cv2.VideoCapture(0, cv2.CAP_DSHOW)
        
#         if not bidirectional_camera.isOpened():
#             print("❌ [BIDIRECTIONAL] Failed with DirectShow, trying default...")
#             bidirectional_camera = cv2.VideoCapture(0)
            
#         if not bidirectional_camera.isOpened():
#             print("❌ [BIDIRECTIONAL] Failed to open camera")
#             return False
            
#         bidirectional_camera.set(cv2.CAP_PROP_FRAME_WIDTH, 640)
#         bidirectional_camera.set(cv2.CAP_PROP_FRAME_HEIGHT, 480)
#         bidirectional_camera.set(cv2.CAP_PROP_BUFFERSIZE, 1)
        
#         ret, frame = bidirectional_camera.read()
#         if not ret:
#             print("❌ [BIDIRECTIONAL] Failed to read from camera")
#             bidirectional_camera.release()
#             bidirectional_camera = None
#             return False
        
#         is_bidirectional_running = True
#         print(f"✅ [BIDIRECTIONAL] Translation initialized")
        
#         global bidirectional_text, translated_video_queue, current_translated_video, gesture_buffer
#         bidirectional_text = ""
#         translated_video_queue = []
#         current_translated_video = None
#         gesture_buffer = []  # Reset gesture buffer
        
#         thread = threading.Thread(target=process_bidirectional_frames, daemon=True)
#         thread.start()
        
#         return True
        
#     except Exception as e:
#         print(f"❌ [BIDIRECTIONAL] Failed to initialize: {e}")
#         if bidirectional_camera:
#             bidirectional_camera.release()
#         bidirectional_camera = None
#         is_bidirectional_running = False
#         return False

# def process_bidirectional_frames():
#     """Process frames for BIDIRECTIONAL translation"""
#     global bidirectional_frame, bidirectional_gesture, bidirectional_text
#     global last_bidirectional_time, translated_video_queue, current_translated_video, gesture_buffer
    
#     print(f"🎥 [BIDIRECTIONAL] Starting processing: {source_language.upper()} → {target_language.upper()}...")
    
#     while is_bidirectional_running:
#         try:
#             if not bidirectional_camera or not bidirectional_camera.isOpened():
#                 time.sleep(0.1)
#                 continue
            
#             ret, frame = bidirectional_camera.read()
#             if not ret:
#                 time.sleep(0.1)
#                 continue
            
#             frame = cv2.flip(frame, 1)
            
#             if bidirectional_recognizer:
#                 try:
#                     processed_frame, detected_gesture = bidirectional_recognizer.recognize_gesture(frame)
#                     bidirectional_gesture = detected_gesture
                    
#                     current_time = time.time()
#                     if (current_time - last_bidirectional_time > 2.0 and
#                         detected_gesture not in ["No hand detected", "Unknown", "Hand detected", "Error", "Analyzing...", "No gesture detected"]):
                        
#                         bidirectional_text += detected_gesture + " "
#                         last_bidirectional_time = current_time
                        
#                         # Translate the gesture
#                         translated_gesture = translate_gesture_to_language(
#                             detected_gesture, 
#                             source_language, 
#                             target_language
#                         )
                        
#                         if translated_gesture:
#                             # Add to gesture buffer
#                             gesture_buffer.append(translated_gesture)
#                             print(f"📝 [BIDIRECTIONAL] Added to buffer: {detected_gesture} → {translated_gesture} (Buffer: {len(gesture_buffer)}/{COMBINE_AFTER_GESTURES})")
                            
#                             # Check if we have enough gestures to combine
#                             if len(gesture_buffer) >= COMBINE_AFTER_GESTURES:
#                                 print(f"🎬 [BIDIRECTIONAL] Creating LARGE combined video with {len(gesture_buffer)} gestures...")
                                
#                                 # Create combined video (will REPLACE previous)
#                                 combined_video = create_combined_video(gesture_buffer, target_language)
                                
#                                 if combined_video:
#                                     with video_queue_lock:
#                                         # REPLACE the queue with only the latest video
#                                         translated_video_queue = [combined_video]
#                                         current_translated_video = combined_video
                                    
#                                     print(f"✅ [BIDIRECTIONAL] Created LARGE combined video: {combined_video['filename']}")
#                                     print(f"   ↳ REPLACED previous video with new one")
#                                     print(f"   ↳ Gestures: {', '.join(gesture_buffer)}")
                                    
#                                     # Clear buffer after creating combined video
#                                     gesture_buffer = []
#                                 else:
#                                     print(f"❌ [BIDIRECTIONAL] Failed to create combined video")
                    
#                     # Display buffer status on frame
#                     height, width = processed_frame.shape[:2]
#                     overlay = processed_frame.copy()
#                     cv2.rectangle(overlay, (10, 10), (width - 10, 160), (0, 0, 0), -1)
#                     cv2.rectangle(overlay, (10, height - 60), (width - 10, height - 10), (0, 0, 0), -1)
#                     processed_frame = cv2.addWeighted(processed_frame, 0.7, overlay, 0.3, 0)
                    
#                     cv2.putText(processed_frame, f"Mode: Bidirectional Translation", 
#                                (20, 30), cv2.FONT_HERSHEY_SIMPLEX, 0.6, (255, 255, 0), 2)
#                     cv2.putText(processed_frame, f"Input: {source_language.upper()}", 
#                                (20, 60), cv2.FONT_HERSHEY_SIMPLEX, 0.6, (0, 255, 255), 2)
#                     cv2.putText(processed_frame, f"Output: {target_language.upper()}", 
#                                (20, 90), cv2.FONT_HERSHEY_SIMPLEX, 0.6, (255, 0, 255), 2)
#                     cv2.putText(processed_frame, f"Gesture: {bidirectional_gesture}", 
#                                (20, 120), cv2.FONT_HERSHEY_SIMPLEX, 0.6, (0, 255, 0), 2)
#                     cv2.putText(processed_frame, f"Buffer: {len(gesture_buffer)}/{COMBINE_AFTER_GESTURES}", 
#                                (20, 150), cv2.FONT_HERSHEY_SIMPLEX, 0.6, (255, 255, 255), 2)
#                     cv2.putText(processed_frame, "Hold gesture for 2 seconds", 
#                                (20, height - 30), cv2.FONT_HERSHEY_SIMPLEX, 0.4, (255, 255, 0), 1)
                    
#                     with bidirectional_frame_lock:
#                         bidirectional_frame = processed_frame.copy()
                        
#                 except Exception as e:
#                     print(f"❌ [BIDIRECTIONAL] Processing error: {e}")
#                     with bidirectional_frame_lock:
#                         bidirectional_frame = frame.copy()
#             else:
#                 with bidirectional_frame_lock:
#                     bidirectional_frame = frame.copy()
            
#         except Exception as e:
#             print(f"❌ [BIDIRECTIONAL] Frame error: {e}")
#             time.sleep(0.1)
    
#     print("🛑 [BIDIRECTIONAL] Processing stopped")

# def generate_bidirectional_frames():
#     """Generate frames for BIDIRECTIONAL streaming"""
#     global is_bidirectional_streaming
    
#     if is_bidirectional_streaming:
#         print("⚠️ [BIDIRECTIONAL] Already streaming")
#         return
    
#     is_bidirectional_streaming = True
#     print("📡 [BIDIRECTIONAL] Starting stream...")
    
#     try:
#         while is_bidirectional_running:
#             with bidirectional_frame_lock:
#                 if bidirectional_frame is None:
#                     time.sleep(0.1)
#                     continue
#                 frame = bidirectional_frame.copy()
            
#             ret, buffer = cv2.imencode('.jpg', frame, [cv2.IMWRITE_JPEG_QUALITY, 85])
#             if not ret:
#                 continue
            
#             yield (b'--frame\r\n'
#                    b'Content-Type: image/jpeg\r\n\r\n' + buffer.tobytes() + b'\r\n')
            
#             time.sleep(0.033)
#     except Exception as e:
#         print(f"❌ [BIDIRECTIONAL] Stream error: {e}")
#     finally:
#         is_bidirectional_streaming = False
#         print("📡 [BIDIRECTIONAL] Stream ended")

# def stop_bidirectional_recognition():
#     """Stop BIDIRECTIONAL translation"""
#     global is_bidirectional_running, bidirectional_camera, bidirectional_frame, bidirectional_recognizer
#     global gesture_buffer
    
#     print("🔄 [BIDIRECTIONAL] Stopping...")
#     is_bidirectional_running = False
#     time.sleep(1)
    
#     if bidirectional_camera:
#         try:
#             bidirectional_camera.release()
#             print("✅ [BIDIRECTIONAL] Camera released")
#         except Exception as e:
#             print(f"❌ [BIDIRECTIONAL] Error releasing camera: {e}")
#         bidirectional_camera = None
    
#     if bidirectional_recognizer:
#         try:
#             del bidirectional_recognizer
#             print("✅ [BIDIRECTIONAL] Recognizer cleaned up")
#         except Exception as e:
#             print(f"❌ [BIDIRECTIONAL] Error cleaning up: {e}")
#         bidirectional_recognizer = None
    
#     bidirectional_frame = None
#     gesture_buffer = []  # Clear buffer
#     cv2.destroyAllWindows()
#     print("✅ [BIDIRECTIONAL] Stopped")

# # ==================== VIDEO CALL RECOGNITION ====================

# def init_call_recognition(language="asl", session_id="default"):
#     """Initialize VIDEO CALL sign recognition"""
#     global call_recognizer, call_camera, is_call_running, call_language, call_session_gestures
    
#     print(f"🔧 [CALL] Initializing {language.upper()} recognition for session {session_id}...")
#     call_language = language
    
#     try:
#         if call_camera is not None:
#             print("🔄 [CALL] Releasing existing camera...")
#             try:
#                 call_camera.release()
#             except:
#                 pass
#             time.sleep(1)
#             call_camera = None
        
#         if call_recognizer is not None:
#             try:
#                 del call_recognizer
#             except:
#                 pass
#             call_recognizer = None
        
#         from gesture_recognition import GestureRecognizer
#         call_recognizer = GestureRecognizer(language=language)
        
#         print("📷 [CALL] Opening camera...")
#         call_camera = cv2.VideoCapture(0, cv2.CAP_DSHOW)
        
#         if not call_camera.isOpened():
#             print("❌ [CALL] Failed with DirectShow, trying default...")
#             call_camera = cv2.VideoCapture(0)
            
#         if not call_camera.isOpened():
#             print("❌ [CALL] Failed to open camera")
#             return False
            
#         call_camera.set(cv2.CAP_PROP_FRAME_WIDTH, 640)
#         call_camera.set(cv2.CAP_PROP_FRAME_HEIGHT, 480)
#         call_camera.set(cv2.CAP_PROP_BUFFERSIZE, 1)
        
#         ret, frame = call_camera.read()
#         if not ret:
#             print("❌ [CALL] Failed to read from camera")
#             call_camera.release()
#             call_camera = None
#             return False
        
#         is_call_running = True
#         print(f"✅ [CALL] {language.upper()} recognition initialized")
        
#         global call_sentence
#         call_sentence = ""
#         call_session_gestures = []
        
#         thread = threading.Thread(target=process_call_frames, daemon=True)
#         thread.start()
        
#         return True
        
#     except Exception as e:
#         print(f"❌ [CALL] Failed to initialize: {e}")
#         if call_camera:
#             call_camera.release()
#         call_camera = None
#         is_call_running = False
#         return False

# def process_call_frames():
#     """Process frames for VIDEO CALL recognition"""
#     global call_frame, call_gesture, call_sentence, call_language
#     global last_call_time, call_session_gestures
    
#     print(f"🎥 [CALL] Starting frame processing...")
    
#     while is_call_running:
#         try:
#             if not call_camera or not call_camera.isOpened():
#                 time.sleep(0.1)
#                 continue
            
#             ret, frame = call_camera.read()
#             if not ret:
#                 time.sleep(0.1)
#                 continue
            
#             frame = cv2.flip(frame, 1)
            
#             if call_recognizer:
#                 try:
#                     processed_frame, detected_gesture = call_recognizer.recognize_gesture(frame)
#                     call_gesture = detected_gesture
                    
#                     current_time = time.time()
#                     if (current_time - last_call_time > 2.0 and
#                         detected_gesture not in ["No hand detected", "Unknown", "Hand detected", "Error", "Analyzing...", "No gesture detected"]):
#                         call_sentence += detected_gesture + " "
#                         call_session_gestures.append(detected_gesture)
#                         last_call_time = current_time
#                         print(f"📝 [CALL] Added: {detected_gesture}")
                    
#                     # Add UI overlay for call mode
#                     height, width = processed_frame.shape[:2]
#                     overlay = processed_frame.copy()
#                     cv2.rectangle(overlay, (10, 10), (width - 10, 120), (0, 0, 0), -1)
#                     cv2.rectangle(overlay, (10, height - 60), (width - 10, height - 10), (0, 0, 0), -1)
#                     processed_frame = cv2.addWeighted(processed_frame, 0.7, overlay, 0.3, 0)
                    
#                     cv2.putText(processed_frame, f"Mode: Video Call - {call_language.upper()}", 
#                                (20, 30), cv2.FONT_HERSHEY_SIMPLEX, 0.6, (255, 255, 0), 2)
#                     cv2.putText(processed_frame, f"Gesture: {call_gesture}", 
#                                (20, 60), cv2.FONT_HERSHEY_SIMPLEX, 0.6, (0, 255, 0), 2)
#                     cv2.putText(processed_frame, f"Text: {call_sentence.strip()}", 
#                                (20, 90), cv2.FONT_HERSHEY_SIMPLEX, 0.5, (255, 255, 255), 1)
#                     cv2.putText(processed_frame, "Hold gesture for 2 seconds", 
#                                (20, height - 30), cv2.FONT_HERSHEY_SIMPLEX, 0.4, (255, 255, 0), 1)
                    
#                     with call_frame_lock:
#                         call_frame = processed_frame.copy()
                        
#                 except Exception as e:
#                     print(f"❌ [CALL] Processing error: {e}")
#                     with call_frame_lock:
#                         call_frame = frame.copy()
#             else:
#                 with call_frame_lock:
#                     call_frame = frame.copy()
            
#         except Exception as e:
#             print(f"❌ [CALL] Frame error: {e}")
#             time.sleep(0.1)
    
#     print("🛑 [CALL] Frame processing stopped")

# def generate_call_frames():
#     """Generate frames for VIDEO CALL streaming"""
#     print("📡 [CALL] Starting call stream...")
    
#     try:
#         while is_call_running:
#             with call_frame_lock:
#                 if call_frame is None:
#                     time.sleep(0.1)
#                     continue
#                 frame = call_frame.copy()
            
#             ret, buffer = cv2.imencode('.jpg', frame, [cv2.IMWRITE_JPEG_QUALITY, 85])
#             if not ret:
#                 continue
            
#             yield (b'--frame\r\n'
#                    b'Content-Type: image/jpeg\r\n\r\n' + buffer.tobytes() + b'\r\n')
            
#             time.sleep(0.033)
#     except Exception as e:
#         print(f"❌ [CALL] Stream error: {e}")

# def stop_call_recognition():
#     """Stop VIDEO CALL recognition"""
#     global is_call_running, call_camera, call_frame, call_recognizer, call_session_gestures
    
#     print("🔄 [CALL] Stopping recognition...")
#     is_call_running = False
#     time.sleep(1)
    
#     if call_camera:
#         try:
#             call_camera.release()
#             print("✅ [CALL] Camera released")
#         except Exception as e:
#             print(f"❌ [CALL] Error releasing camera: {e}")
#         call_camera = None
    
#     if call_recognizer:
#         try:
#             del call_recognizer
#             print("✅ [CALL] Recognizer cleaned up")
#         except Exception as e:
#             print(f"❌ [CALL] Error cleaning up: {e}")
#         call_recognizer = None
    
#     call_frame = None
#     call_session_gestures = []
#     cv2.destroyAllWindows()
#     print("✅ [CALL] Stopped")

# # ==================== FLASK ROUTES ====================

# @app.route('/')
# def index():
#     return render_template('index.html')

# # ===== TEXT TO SIGN ROUTES =====
# @app.route('/translate', methods=['POST'])
# def translate_text():
#     try:
#         data = request.json
#         text = data.get('text', '').strip()
#         language = data.get('language', 'asl')
        
#         if not text:
#             return jsonify({'success': False, 'error': 'No text provided'})
        
#         if language not in SIGN_LANGUAGES:
#             language = DEFAULT_LANGUAGE
        
#         # Use fixed filename for text-to-sign - REPLACES previous
#         output_path = os.path.join("static", "latest_text_to_sign.mp4")
        
#         # Remove previous video if exists (ensures replacement)
#         if os.path.exists(output_path):
#             try:
#                 os.remove(output_path)
#                 print(f"🗑️ Removed previous text-to-sign video to make space for new one")
#             except Exception as e:
#                 print(f"⚠️ Could not remove previous video: {e}")
        
#         success = text_to_sign(text, language, output_path)
        
#         if success and os.path.exists(output_path):
#             return jsonify({
#                 'success': True,
#                 'message': f'LARGE video created for: {text} (REPLACED previous)',
#                 'video_url': f'/video/text_to_sign?t={int(time.time() * 1000)}'  # Cache busting
#             })
#         else:
#             return jsonify({'success': False, 'error': 'Could not generate video'})
#     except Exception as e:
#         return jsonify({'success': False, 'error': str(e)})

# # New route for text-to-sign video
# @app.route('/video/text_to_sign')
# def serve_text_to_sign_video():
#     video_path = os.path.join("static", "latest_text_to_sign.mp4")
#     if os.path.exists(video_path):
#         print(f"🎬 Serving text-to-sign video: {video_path}")
#         return send_file(video_path, as_attachment=False, mimetype='video/mp4')
#     else:
#         print(f"❌ Text-to-sign video not found: {video_path}")
#         return jsonify({'error': 'Video not found'}), 404

# # Updated route for bidirectional video
# @app.route('/video/bidirectional')
# def serve_bidirectional_video():
#     video_path = os.path.join("static", "latest_combined.mp4")
#     if os.path.exists(video_path):
#         print(f"🎬 Serving bidirectional video: {video_path}")
#         return send_file(video_path, as_attachment=False, mimetype='video/mp4')
#     else:
#         print(f"❌ Bidirectional video not found: {video_path}")
#         return jsonify({'error': 'Video not found'}), 404

# # ===== VIDEO CALL ROUTES =====

# @app.route('/api/call/start_recognition', methods=['POST'])
# def start_call_recognition():
#     """Start sign recognition for video call"""
#     try:
#         data = request.json
#         language = data.get('language', 'asl')
#         session_id = data.get('session_id', 'default')
        
#         if language not in ['asl', 'bsl', 'isl']:
#             language = 'asl'
        
#         success = init_call_recognition(language, session_id)
        
#         if success:
#             return jsonify({
#                 'success': True,
#                 'message': f'Call recognition started for {language.upper()}',
#                 'language': language.upper(),
#                 'session_id': session_id
#             })
#         else:
#             return jsonify({'success': False, 'error': 'Failed to start recognition'})
            
#     except Exception as e:
#         return jsonify({'success': False, 'error': str(e)})

# @app.route('/api/call/stop_recognition', methods=['POST'])
# def stop_call_recognition_route():
#     """Stop sign recognition for video call"""
#     try:
#         stop_call_recognition()
#         return jsonify({'success': True, 'message': 'Call recognition stopped'})
#     except Exception as e:
#         return jsonify({'success': False, 'error': str(e)})

# @app.route('/api/call/get_recognized_text', methods=['GET'])
# def get_call_recognized_text():
#     """Get currently recognized text from video call"""
#     try:
#         return jsonify({
#             'success': True,
#             'text': call_sentence.strip(),
#             'current_gesture': call_gesture,
#             'gesture_count': len(call_session_gestures),
#             'running': is_call_running,
#             'language': call_language.upper()
#         })
#     except Exception as e:
#         return jsonify({'success': False, 'error': str(e)})

# @app.route('/api/call/translate_text', methods=['POST'])
# def call_translate_text():
#     """Translate text to sign language video for video call"""
#     try:
#         data = request.json
#         text = data.get('text', '').strip()
#         language = data.get('language', 'asl')
#         session_id = data.get('session_id', 'default')
        
#         if not text:
#             return jsonify({'success': False, 'error': 'No text provided'})
        
#         if language not in SIGN_LANGUAGES:
#             language = DEFAULT_LANGUAGE
        
#         # Create unique filename for this call session
#         output_filename = f"call_{session_id}.mp4"
#         output_path = os.path.join("static", output_filename)
        
#         # Remove previous video if exists
#         if os.path.exists(output_path):
#             try:
#                 os.remove(output_path)
#             except Exception as e:
#                 print(f"⚠️ Could not remove previous video: {e}")
        
#         success = text_to_sign(text, language, output_path)
        
#         if success and os.path.exists(output_path):
#             return jsonify({
#                 'success': True,
#                 'video_url': f'/video/call/{output_filename}?t={int(time.time() * 1000)}',
#                 'message': f'Video created for: {text}',
#                 'filename': output_filename
#             })
#         else:
#             return jsonify({'success': False, 'error': 'Could not generate video'})
            
#     except Exception as e:
#         return jsonify({'success': False, 'error': str(e)})

# @app.route('/api/call/feed')
# def call_feed():
#     """Video feed for call recognition"""
#     if not is_call_running:
#         return jsonify({'error': 'Call recognition not running'}), 400
#     return Response(generate_call_frames(), 
#                    mimetype='multipart/x-mixed-replace; boundary=frame')

# @app.route('/api/call/clear_text', methods=['POST'])
# def clear_call_text():
#     """Clear the recognized text for video call"""
#     global call_sentence, call_session_gestures
#     call_sentence = ""
#     call_session_gestures = []
#     return jsonify({'success': True, 'message': 'Call text cleared'})

# @app.route('/video/call/<filename>')
# def serve_call_video(filename):
#     """Serve video files for video calls"""
#     video_path = os.path.join("static", filename)
#     if os.path.exists(video_path):
#         return send_file(video_path, as_attachment=False, mimetype='video/mp4')
#     else:
#         return jsonify({'error': 'Video not found'}), 404

# # ===== BIDIRECTIONAL TRANSLATION ROUTES =====
# @app.route('/start_bidirectional')
# def start_bidirectional():
#     global bidirectional_text, translated_video_queue, current_translated_video, gesture_buffer
#     try:
#         source = request.args.get('source', 'asl')
#         target = request.args.get('target', 'bsl')
        
#         if source not in ['asl', 'bsl', 'isl']:
#             source = 'asl'
#         if target not in ['asl', 'bsl', 'isl']:
#             target = 'bsl'
            
#         print(f"🔄 [BIDIRECTIONAL] Starting: {source.upper()} → {target.upper()}...")
        
#         stop_bidirectional_recognition()
#         time.sleep(2)
        
#         success = init_bidirectional_recognition(source, target)
#         if success:
#             bidirectional_text = ""
#             translated_video_queue = []
#             current_translated_video = None
#             gesture_buffer = []
#             return jsonify({
#                 'success': True, 
#                 'message': f'Translation started: {source.upper()} → {target.upper()}',
#                 'source': source.upper(),
#                 'target': target.upper()
#             })
#         else:
#             return jsonify({'success': False, 'error': 'Failed to start translation'})
#     except Exception as e:
#         return jsonify({'success': False, 'error': str(e)})

# @app.route('/stop_bidirectional')
# def stop_bidirectional():
#     stop_bidirectional_recognition()
#     return jsonify({'success': True, 'message': 'Translation stopped'})

# @app.route('/bidirectional_feed')
# def bidirectional_feed():
#     if not is_bidirectional_running:
#         return jsonify({'error': 'Translation not running'}), 400
#     return Response(generate_bidirectional_frames(), 
#                    mimetype='multipart/x-mixed-replace; boundary=frame')

# @app.route('/get_bidirectional_data')
# def get_bidirectional_data():
#     with video_queue_lock:
#         latest_video = current_translated_video.copy() if current_translated_video else None
    
#     # Check if latest combined video exists
#     latest_video_path = os.path.join("static", "latest_combined.mp4")
#     has_latest_video = os.path.exists(latest_video_path)
    
#     return jsonify({
#         'current_gesture': bidirectional_gesture,
#         'text': bidirectional_text.strip(),
#         'running': is_bidirectional_running,
#         'source_language': source_language.upper(),
#         'target_language': target_language.upper(),
#         'latest_video': latest_video,
#         'has_combined_video': has_latest_video,
#         'video_count': len(translated_video_queue),
#         'buffer_count': len(gesture_buffer),
#         'buffer_max': COMBINE_AFTER_GESTURES
#     })

# @app.route('/clear_bidirectional')
# def clear_bidirectional():
#     global bidirectional_text, gesture_buffer
#     bidirectional_text = ""
#     gesture_buffer = []  # Clear buffer when clearing text
#     return jsonify({'success': True, 'message': 'Translation text and buffer cleared'})

# @app.route('/get_translated_videos')
# def get_translated_videos():
#     """Get list of all translated videos"""
#     with video_queue_lock:
#         videos = translated_video_queue.copy()
    
#     # Check if latest combined video exists
#     latest_video_path = os.path.join("static", "latest_combined.mp4")
#     has_latest_video = os.path.exists(latest_video_path)
    
#     return jsonify({
#         'success': True,
#         'videos': videos,
#         'has_latest_video': has_latest_video,
#         'buffer_count': len(gesture_buffer),
#         'buffer_max': COMBINE_AFTER_GESTURES
#     })

# # ===== DEBUG ROUTE =====
# @app.route('/debug')
# def debug_info():
#     # Check if latest videos exist
#     text_to_sign_exists = os.path.exists(os.path.join("static", "latest_text_to_sign.mp4"))
#     bidirectional_exists = os.path.exists(os.path.join("static", "latest_combined.mp4"))
    
#     return jsonify({
#         'text_to_sign': {
#             'languages': list(SIGN_LANGUAGES.keys()),
#             'has_latest_video': text_to_sign_exists,
#             'video_path': 'latest_text_to_sign.mp4'
#         },
#         'bidirectional': {
#             'source': source_language,
#             'target': target_language,
#             'status': 'running' if is_bidirectional_running else 'stopped',
#             'text': bidirectional_text,
#             'streaming': is_bidirectional_streaming,
#             'video_count': len(translated_video_queue),
#             'has_latest_video': bidirectional_exists,
#             'video_path': 'latest_combined.mp4',
#             'buffer_count': len(gesture_buffer),
#             'buffer_max': COMBINE_AFTER_GESTURES
#         },
#         'video_call': {
#             'status': 'running' if is_call_running else 'stopped',
#             'language': call_language,
#             'sentence': call_sentence,
#             'gesture_count': len(call_session_gestures)
#         }
#     })

# if __name__ == '__main__':
#     os.makedirs("static", exist_ok=True)
    
#     print("🚀 Starting Complete Sign Language Translation App...")
#     print("\n📁 Available Sign Languages:")
#     for lang in SIGN_LANGUAGES:
#         signs = get_words_in_database(lang)
#         print(f"   - {lang.upper()}: {len(signs)} signs")
    
#     print(f"\n🔄 Bidirectional Translation: Combines videos every {COMBINE_AFTER_GESTURES} gestures")
#     print("🎬 Video Features:")
#     print("   - EXTRA LARGE output frames (500px height)")
#     print("   - Latest videos REPLACE previous ones")
#     print("   - High quality encoding (3000k bitrate)")
#     print("\n🌐 Server starting on http://localhost:5001")
#     print("\n✨ Features:")
#     print("   1️⃣  Text to Sign - Convert text to LARGE sign language videos")
#     print("   2️⃣  Bidirectional Translation - Sign in one language → COMBINED video in another")
#     print("   3️⃣  Video Call - Real-time video calls with translation")
#     print("\n   Supported Languages: ASL, BSL, ISL (with 2-hand detection for BSL & ISL)")
#     print("\n" + "="*60)
    
#     app.run(host='0.0.0.0', port=5001, debug=True, threaded=True)


# v17- loops output videos
# from flask import Flask, render_template, request, jsonify, send_file, Response
# import sys
# import os
# import nltk
# import re
# import cv2
# import time
# import threading
# from nltk.tokenize import word_tokenize
# from difflib import SequenceMatcher
# from moviepy.editor import VideoFileClip, concatenate_videoclips

# sys.path.append(os.path.dirname(__file__))

# app = Flask(__name__)

# try:
#     nltk.data.find("tokenizers/punkt")
# except LookupError:
#     nltk.download("punkt")

# # CONSTANTS
# BASE_DIR = os.path.dirname(os.path.abspath(__file__))
# SIGN_LANGUAGES = {
#     "asl": "signs",
#     "bsl": "signs_bsl", 
#     "isl": "signs_isl"
# }
# DEFAULT_LANGUAGE = "asl"
# SIMILARITY_RATIO = 0.9

# # Global variables for VIDEO CALL recognition
# call_recognizer = None
# call_camera = None
# is_call_running = False
# call_gesture = "No gesture detected"
# call_sentence = ""
# last_call_time = time.time()
# call_frame = None
# call_frame_lock = threading.Lock()
# call_language = "asl"
# call_session_gestures = []

# # Global variables for BIDIRECTIONAL translation
# bidirectional_recognizer = None
# bidirectional_camera = None
# is_bidirectional_running = False
# bidirectional_gesture = "No gesture detected"
# bidirectional_text = ""
# last_bidirectional_time = time.time()
# bidirectional_frame = None
# bidirectional_frame_lock = threading.Lock()
# is_bidirectional_streaming = False
# source_language = "asl"
# target_language = "bsl"
# translated_video_queue = []  # Queue to store generated videos
# current_translated_video = None
# video_queue_lock = threading.Lock()
# gesture_buffer = []  # Buffer to store gestures for combined video
# COMBINE_AFTER_GESTURES = 7  # Combine videos after 7 gestures

# # ==================== SESSION MANAGEMENT ====================

# # Global session variables
# session_data = {
#     'caller': None,
#     'answerer': None,
#     'call_active': False,
#     'mode': 'text-to-sign',
#     'language': 'asl',
#     'messages': [],
#     'caller_text': '',
#     'answerer_text': '',
#     'last_video_filename': None,
#     'last_video_sender': None
# }

# @app.route('/')
# def index():
#     return render_template('index.html')

# @app.route('/caller')
# def caller():
#     return render_template('caller.html')

# @app.route('/answerer')
# def answerer():
#     return render_template('answerer.html')

# @app.route('/api/session/join', methods=['POST'])
# def join_session():
#     try:
#         data = request.json
#         device_id = data.get('device_id')
        
#         if not session_data['caller']:
#             # First person becomes caller
#             session_data['caller'] = device_id
#             return jsonify({
#                 'success': True,
#                 'role': 'caller',
#                 'message': 'You are the caller'
#             })
#         elif not session_data['answerer']:
#             # Second person becomes answerer
#             session_data['answerer'] = device_id
#             return jsonify({
#                 'success': True,
#                 'role': 'answerer', 
#                 'message': 'You are the answerer'
#             })
#         else:
#             return jsonify({
#                 'success': False,
#                 'error': 'Session is full (2 participants maximum)'
#             })
            
#     except Exception as e:
#         return jsonify({'success': False, 'error': str(e)})

# @app.route('/api/session/start_call', methods=['POST'])
# def start_call():
#     try:
#         data = request.json
#         session_data['call_active'] = True
#         session_data['mode'] = data.get('mode', 'text-to-sign')
#         session_data['language'] = data.get('language', 'asl')
#         session_data['messages'] = []
#         session_data['caller_text'] = ''
#         session_data['answerer_text'] = ''
#         session_data['last_video_filename'] = None
#         session_data['last_video_sender'] = None
        
#         return jsonify({
#             'success': True,
#             'message': 'Call started'
#         })
#     except Exception as e:
#         return jsonify({'success': False, 'error': str(e)})

# @app.route('/api/session/end_call', methods=['POST'])
# def end_call():
#     try:
#         session_data['call_active'] = False
#         return jsonify({'success': True, 'message': 'Call ended'})
#     except Exception as e:
#         return jsonify({'success': False, 'error': str(e)})

# @app.route('/api/session/join_call', methods=['POST'])
# def join_call():
#     try:
#         return jsonify({'success': True, 'message': 'Joined call'})
#     except Exception as e:
#         return jsonify({'success': False, 'error': str(e)})

# @app.route('/api/session/leave_call', methods=['POST'])
# def leave_call():
#     try:
#         return jsonify({'success': True, 'message': 'Left call'})
#     except Exception as e:
#         return jsonify({'success': False, 'error': str(e)})

# @app.route('/api/session/send_message', methods=['POST'])
# def send_message():
#     try:
#         data = request.json
#         message = {
#             'from': data.get('from'),
#             'type': data.get('type', 'text'),
#             'content': data.get('content'),
#             'video_url': data.get('video_url'),
#             'timestamp': time.time()
#         }
#         session_data['messages'].append(message)
        
#         # Keep only last 50 messages
#         if len(session_data['messages']) > 50:
#             session_data['messages'] = session_data['messages'][-50:]
            
#         return jsonify({'success': True, 'message': 'Message sent'})
#     except Exception as e:
#         return jsonify({'success': False, 'error': str(e)})

# @app.route('/api/session/send_video', methods=['POST'])
# def send_video():
#     try:
#         data = request.json
#         from_user = data.get('from')
#         video_url = data.get('video_url')
#         text_content = data.get('text_content', 'Sign language video')
        
#         # Extract filename from video URL
#         if video_url:
#             # Extract filename from URL like '/video/text_to_sign?t=123456'
#             if 'text_to_sign' in video_url:
#                 filename = "latest_text_to_sign.mp4"
#             elif 'combined' in video_url:
#                 filename = "latest_combined.mp4"
#             else:
#                 filename = video_url.split('/')[-1].split('?')[0]
            
#             session_data['last_video_filename'] = filename
#             session_data['last_video_sender'] = from_user
        
#         message = {
#             'from': from_user,
#             'type': 'video',
#             'content': text_content,
#             'video_filename': session_data['last_video_filename'],
#             'timestamp': time.time()
#         }
#         session_data['messages'].append(message)
        
#         return jsonify({
#             'success': True, 
#             'message': 'Video sent',
#             'video_filename': session_data['last_video_filename'],
#             'sender': from_user
#         })
#     except Exception as e:
#         return jsonify({'success': False, 'error': str(e)})

# @app.route('/api/session/update_text', methods=['POST'])
# def update_text():
#     try:
#         data = request.json
#         from_user = data.get('from')
#         text = data.get('text', '')
        
#         if from_user == 'caller':
#             session_data['caller_text'] = text
#         else:
#             session_data['answerer_text'] = text
            
#         # Also add as a message if it's meaningful text
#         if text and text not in ['No text recognized yet...', 'Text from your signs will appear here...', 'Text cleared']:
#             message = {
#                 'from': from_user,
#                 'type': 'text',
#                 'content': text,
#                 'timestamp': time.time()
#             }
#             session_data['messages'].append(message)
        
#         return jsonify({'success': True, 'message': 'Text updated'})
#     except Exception as e:
#         return jsonify({'success': False, 'error': str(e)})

# @app.route('/api/session/caller_status')
# def caller_status():
#     try:
#         return jsonify({
#             'success': True,
#             'call_active': session_data['call_active'],
#             'mode': session_data['mode'],
#             'language': session_data['language'],
#             'messages': session_data['messages'],
#             'answerer_text': session_data['answerer_text'],
#             'last_video_filename': session_data['last_video_filename'],
#             'last_video_sender': session_data['last_video_sender']
#         })
#     except Exception as e:
#         return jsonify({'success': False, 'error': str(e)})

# @app.route('/api/session/answerer_status')
# def answerer_status():
#     try:
#         return jsonify({
#             'success': True,
#             'call_active': session_data['call_active'],
#             'mode': session_data['mode'],
#             'language': session_data['language'],
#             'messages': session_data['messages'],
#             'caller_text': session_data['caller_text'],
#             'last_video_filename': session_data['last_video_filename'],
#             'last_video_sender': session_data['last_video_sender']
#         })
#     except Exception as e:
#         return jsonify({'success': False, 'error': str(e)})

# @app.route('/api/session/get_video/<filename>')
# def get_video_file(filename):
#     """Serve any video file from static directory"""
#     try:
#         video_path = os.path.join("static", filename)
#         if os.path.exists(video_path):
#             return send_file(video_path, as_attachment=False, mimetype='video/mp4')
#         return jsonify({'error': 'Video not found'}), 404
#     except Exception as e:
#         return jsonify({'error': str(e)}), 500

# # ==================== TEXT TO SIGN ====================

# def get_signs_path(language):
#     folder_name = SIGN_LANGUAGES.get(language, SIGN_LANGUAGES[DEFAULT_LANGUAGE])
#     return os.path.join(BASE_DIR, folder_name)

# def get_words_in_database(language):
#     signs_path = get_signs_path(language)
#     if not os.path.exists(signs_path):
#         return []
#     vids = [f for f in os.listdir(signs_path) if f.endswith(".mp4")]
#     vid_names = [v[:-4].lower() for v in vids]
#     return vid_names

# def similar(a, b):
#     return SequenceMatcher(None, a, b).ratio()

# def find_in_db(w, language):
#     phrase_match = f"{w.replace(' ', '_')}".lower()
#     available_signs = get_words_in_database(language)
#     if phrase_match in available_signs:
#         return phrase_match
#     best_score = -1.0
#     best_vid_name = None
#     for v in available_signs:
#         s = similar(w, v)
#         if s > best_score:
#             best_score = s
#             best_vid_name = v
#     if best_score >= SIMILARITY_RATIO:
#         return best_vid_name
#     return None

# def spell_word(word, language):
#     available_signs = get_words_in_database(language)
#     spelled = []
#     for ch in word:
#         if ch in available_signs:
#             spelled.append(ch)
#         else:
#             return None
#     return spelled

# def merge_signs(sign_sequence, language, output_path):
#     """Merge multiple signs into one video with larger frame"""
#     clips = []
#     signs_path = get_signs_path(language)
#     for sign in sign_sequence:
#         sign_path = os.path.join(signs_path, f"{sign}.mp4")
#         if os.path.exists(sign_path):
#             try:
#                 clip = VideoFileClip(sign_path, audio=False)
#                 # Increase frame size significantly - much larger and wider
#                 clip = clip.resize(height=500)  # Increased to 500px for better visibility
#                 clip = clip.without_audio()
#                 clips.append(clip)
#             except Exception as e:
#                 print(f"❌ Error loading sign {sign}: {e}")
#                 return False
#         else:
#             print(f"❌ Sign not found: {sign_path}")
#             return False
#     if clips:
#         try:
#             final_clip = concatenate_videoclips(clips, method="compose")
#             os.makedirs(os.path.dirname(output_path), exist_ok=True)
            
#             # Use higher quality settings for better output
#             final_clip.write_videofile(
#                 output_path, 
#                 codec="libx264", 
#                 audio=False, 
#                 fps=24,
#                 bitrate="3000k"  # Higher bitrate for better quality
#             )
#             for clip in clips:
#                 clip.close()
#             final_clip.close()
#             return True
#         except Exception as e:
#             print(f"❌ Error merging signs: {e}")
#             return False
#     return False

# def text_to_sign(text, language, output_path):
#     sanitized_text = re.sub(r"[^a-zA-Z\s]", "", text).lower()
#     phrase_mappings = {
#         "what is your name": "what_is_your_name",
#         "how are you": "how_are_you",
#         "im great": "im_great",
#         "my name is": "my_name_is",
#         "good morning": "goodmorning"
#     }
#     if sanitized_text in phrase_mappings:
#         return merge_signs([phrase_mappings[sanitized_text]], language, output_path)
#     words = sanitized_text.split()
#     final_sequence = []
#     for w in words:
#         db_match = find_in_db(w, language)
#         if db_match:
#             final_sequence.append(db_match)
#         else:
#             spelled = spell_word(w, language)
#             if spelled:
#                 final_sequence.extend(spelled)
#     if final_sequence:
#         return merge_signs(final_sequence, language, output_path)
#     return False

# # ==================== BIDIRECTIONAL TRANSLATION ====================

# def translate_gesture_to_language(gesture_text, source_lang, target_lang):
#     """Translate gesture between sign languages"""
#     if not gesture_text or gesture_text in ["No hand detected", "Unknown", "Hand detected", "Error", "Analyzing...", "No gesture detected"]:
#         return None
    
#     gesture_text_upper = gesture_text.upper()
    
#     # For alphabets and common signs
#     if len(gesture_text_upper) == 1 and gesture_text_upper.isalpha():
#         return gesture_text_upper.lower()
    
#     # ISL specific mappings
#     if target_lang == "isl":
#         isl_mappings = {
#             "hello": "namaste",
#             "thank you": "dhanyavad",
#             "please": "kripaya",
#             "yes": "haan",
#             "no": "nahi",
#             "sorry": "ksama",
#             "help": "madad"
#         }
#         if gesture_text.lower() in isl_mappings:
#             return isl_mappings[gesture_text.lower()]
    
#     return gesture_text.lower()

# def create_combined_video(gesture_sequence, target_language):
#     """Create a combined video from multiple gestures - REPLACE previous"""
#     if not gesture_sequence:
#         return None
    
#     # Use fixed filename to REPLACE previous video
#     video_filename = "latest_combined.mp4"
#     video_path = os.path.join("static", video_filename)
    
#     # Remove previous video if exists (this ensures replacement)
#     if os.path.exists(video_path):
#         try:
#             os.remove(video_path)
#             print(f"🗑️ Removed previous combined video to make space for new one")
#         except Exception as e:
#             print(f"⚠️ Could not remove previous video: {e}")
    
#     success = merge_signs(gesture_sequence, target_language, video_path)
    
#     if success:
#         return {
#             'filename': video_filename,
#             'path': video_path,
#             'timestamp': int(time.time() * 1000),
#             'gestures': gesture_sequence,
#             'count': len(gesture_sequence),
#             'source_lang': source_language,
#             'target_lang': target_language
#         }
#     return None

# def init_bidirectional_recognition(source_lang="asl", target_lang="bsl"):
#     """Initialize BIDIRECTIONAL translation"""
#     global bidirectional_recognizer, bidirectional_camera, is_bidirectional_running
#     global source_language, target_language, gesture_buffer
    
#     print(f"🔧 [BIDIRECTIONAL] Initializing: {source_lang.upper()} → {target_lang.upper()}...")
#     source_language = source_lang
#     target_language = target_lang
    
#     try:
#         if bidirectional_camera is not None:
#             print("🔄 [BIDIRECTIONAL] Releasing existing camera...")
#             try:
#                 bidirectional_camera.release()
#             except:
#                 pass
#             time.sleep(1)
#             bidirectional_camera = None
        
#         if bidirectional_recognizer is not None:
#             try:
#                 del bidirectional_recognizer
#             except:
#                 pass
#             bidirectional_recognizer = None
        
#         from gesture_recognition import GestureRecognizer
#         bidirectional_recognizer = GestureRecognizer(language=source_lang)
        
#         print("📷 [BIDIRECTIONAL] Opening camera...")
#         bidirectional_camera = cv2.VideoCapture(0, cv2.CAP_DSHOW)
        
#         if not bidirectional_camera.isOpened():
#             print("❌ [BIDIRECTIONAL] Failed with DirectShow, trying default...")
#             bidirectional_camera = cv2.VideoCapture(0)
            
#         if not bidirectional_camera.isOpened():
#             print("❌ [BIDIRECTIONAL] Failed to open camera")
#             return False
            
#         bidirectional_camera.set(cv2.CAP_PROP_FRAME_WIDTH, 640)
#         bidirectional_camera.set(cv2.CAP_PROP_FRAME_HEIGHT, 480)
#         bidirectional_camera.set(cv2.CAP_PROP_BUFFERSIZE, 1)
        
#         ret, frame = bidirectional_camera.read()
#         if not ret:
#             print("❌ [BIDIRECTIONAL] Failed to read from camera")
#             bidirectional_camera.release()
#             bidirectional_camera = None
#             return False
        
#         is_bidirectional_running = True
#         print(f"✅ [BIDIRECTIONAL] Translation initialized")
        
#         global bidirectional_text, translated_video_queue, current_translated_video, gesture_buffer
#         bidirectional_text = ""
#         translated_video_queue = []
#         current_translated_video = None
#         gesture_buffer = []  # Reset gesture buffer
        
#         thread = threading.Thread(target=process_bidirectional_frames, daemon=True)
#         thread.start()
        
#         return True
        
#     except Exception as e:
#         print(f"❌ [BIDIRECTIONAL] Failed to initialize: {e}")
#         if bidirectional_camera:
#             bidirectional_camera.release()
#         bidirectional_camera = None
#         is_bidirectional_running = False
#         return False

# def process_bidirectional_frames():
#     """Process frames for BIDIRECTIONAL translation"""
#     global bidirectional_frame, bidirectional_gesture, bidirectional_text
#     global last_bidirectional_time, translated_video_queue, current_translated_video, gesture_buffer
    
#     print(f"🎥 [BIDIRECTIONAL] Starting processing: {source_language.upper()} → {target_language.upper()}...")
    
#     while is_bidirectional_running:
#         try:
#             if not bidirectional_camera or not bidirectional_camera.isOpened():
#                 time.sleep(0.1)
#                 continue
            
#             ret, frame = bidirectional_camera.read()
#             if not ret:
#                 time.sleep(0.1)
#                 continue
            
#             frame = cv2.flip(frame, 1)
            
#             if bidirectional_recognizer:
#                 try:
#                     processed_frame, detected_gesture = bidirectional_recognizer.recognize_gesture(frame)
#                     bidirectional_gesture = detected_gesture
                    
#                     current_time = time.time()
#                     if (current_time - last_bidirectional_time > 2.0 and
#                         detected_gesture not in ["No hand detected", "Unknown", "Hand detected", "Error", "Analyzing...", "No gesture detected"]):
                        
#                         bidirectional_text += detected_gesture + " "
#                         last_bidirectional_time = current_time
                        
#                         # Translate the gesture
#                         translated_gesture = translate_gesture_to_language(
#                             detected_gesture, 
#                             source_language, 
#                             target_language
#                         )
                        
#                         if translated_gesture:
#                             # Add to gesture buffer
#                             gesture_buffer.append(translated_gesture)
#                             print(f"📝 [BIDIRECTIONAL] Added to buffer: {detected_gesture} → {translated_gesture} (Buffer: {len(gesture_buffer)}/{COMBINE_AFTER_GESTURES})")
                            
#                             # Check if we have enough gestures to combine
#                             if len(gesture_buffer) >= COMBINE_AFTER_GESTURES:
#                                 print(f"🎬 [BIDIRECTIONAL] Creating LARGE combined video with {len(gesture_buffer)} gestures...")
                                
#                                 # Create combined video (will REPLACE previous)
#                                 combined_video = create_combined_video(gesture_buffer, target_language)
                                
#                                 if combined_video:
#                                     with video_queue_lock:
#                                         # REPLACE the queue with only the latest video
#                                         translated_video_queue = [combined_video]
#                                         current_translated_video = combined_video
                                    
#                                     print(f"✅ [BIDIRECTIONAL] Created LARGE combined video: {combined_video['filename']}")
#                                     print(f"   ↳ REPLACED previous video with new one")
#                                     print(f"   ↳ Gestures: {', '.join(gesture_buffer)}")
                                    
#                                     # Clear buffer after creating combined video
#                                     gesture_buffer = []
#                                 else:
#                                     print(f"❌ [BIDIRECTIONAL] Failed to create combined video")
                    
#                     # Display buffer status on frame
#                     height, width = processed_frame.shape[:2]
#                     overlay = processed_frame.copy()
#                     cv2.rectangle(overlay, (10, 10), (width - 10, 160), (0, 0, 0), -1)
#                     cv2.rectangle(overlay, (10, height - 60), (width - 10, height - 10), (0, 0, 0), -1)
#                     processed_frame = cv2.addWeighted(processed_frame, 0.7, overlay, 0.3, 0)
                    
#                     cv2.putText(processed_frame, f"Mode: Bidirectional Translation", 
#                                (20, 30), cv2.FONT_HERSHEY_SIMPLEX, 0.6, (255, 255, 0), 2)
#                     cv2.putText(processed_frame, f"Input: {source_language.upper()}", 
#                                (20, 60), cv2.FONT_HERSHEY_SIMPLEX, 0.6, (0, 255, 255), 2)
#                     cv2.putText(processed_frame, f"Output: {target_language.upper()}", 
#                                (20, 90), cv2.FONT_HERSHEY_SIMPLEX, 0.6, (255, 0, 255), 2)
#                     cv2.putText(processed_frame, f"Gesture: {bidirectional_gesture}", 
#                                (20, 120), cv2.FONT_HERSHEY_SIMPLEX, 0.6, (0, 255, 0), 2)
#                     cv2.putText(processed_frame, f"Buffer: {len(gesture_buffer)}/{COMBINE_AFTER_GESTURES}", 
#                                (20, 150), cv2.FONT_HERSHEY_SIMPLEX, 0.6, (255, 255, 255), 2)
#                     cv2.putText(processed_frame, "Hold gesture for 2 seconds", 
#                                (20, height - 30), cv2.FONT_HERSHEY_SIMPLEX, 0.4, (255, 255, 0), 1)
                    
#                     with bidirectional_frame_lock:
#                         bidirectional_frame = processed_frame.copy()
                        
#                 except Exception as e:
#                     print(f"❌ [BIDIRECTIONAL] Processing error: {e}")
#                     with bidirectional_frame_lock:
#                         bidirectional_frame = frame.copy()
#             else:
#                 with bidirectional_frame_lock:
#                     bidirectional_frame = frame.copy()
            
#         except Exception as e:
#             print(f"❌ [BIDIRECTIONAL] Frame error: {e}")
#             time.sleep(0.1)
    
#     print("🛑 [BIDIRECTIONAL] Processing stopped")

# def generate_bidirectional_frames():
#     """Generate frames for BIDIRECTIONAL streaming"""
#     global is_bidirectional_streaming
    
#     if is_bidirectional_streaming:
#         print("⚠️ [BIDIRECTIONAL] Already streaming")
#         return
    
#     is_bidirectional_streaming = True
#     print("📡 [BIDIRECTIONAL] Starting stream...")
    
#     try:
#         while is_bidirectional_running:
#             with bidirectional_frame_lock:
#                 if bidirectional_frame is None:
#                     time.sleep(0.1)
#                     continue
#                 frame = bidirectional_frame.copy()
            
#             ret, buffer = cv2.imencode('.jpg', frame, [cv2.IMWRITE_JPEG_QUALITY, 85])
#             if not ret:
#                 continue
            
#             yield (b'--frame\r\n'
#                    b'Content-Type: image/jpeg\r\n\r\n' + buffer.tobytes() + b'\r\n')
            
#             time.sleep(0.033)
#     except Exception as e:
#         print(f"❌ [BIDIRECTIONAL] Stream error: {e}")
#     finally:
#         is_bidirectional_streaming = False
#         print("📡 [BIDIRECTIONAL] Stream ended")

# def stop_bidirectional_recognition():
#     """Stop BIDIRECTIONAL translation"""
#     global is_bidirectional_running, bidirectional_camera, bidirectional_frame, bidirectional_recognizer
#     global gesture_buffer
    
#     print("🔄 [BIDIRECTIONAL] Stopping...")
#     is_bidirectional_running = False
#     time.sleep(1)
    
#     if bidirectional_camera:
#         try:
#             bidirectional_camera.release()
#             print("✅ [BIDIRECTIONAL] Camera released")
#         except Exception as e:
#             print(f"❌ [BIDIRECTIONAL] Error releasing camera: {e}")
#         bidirectional_camera = None
    
#     if bidirectional_recognizer:
#         try:
#             del bidirectional_recognizer
#             print("✅ [BIDIRECTIONAL] Recognizer cleaned up")
#         except Exception as e:
#             print(f"❌ [BIDIRECTIONAL] Error cleaning up: {e}")
#         bidirectional_recognizer = None
    
#     bidirectional_frame = None
#     gesture_buffer = []  # Clear buffer
#     cv2.destroyAllWindows()
#     print("✅ [BIDIRECTIONAL] Stopped")

# # ==================== VIDEO CALL RECOGNITION ====================

# def init_call_recognition(language="asl", session_id="default"):
#     """Initialize VIDEO CALL sign recognition"""
#     global call_recognizer, call_camera, is_call_running, call_language, call_session_gestures
    
#     print(f"🔧 [CALL] Initializing {language.upper()} recognition for session {session_id}...")
#     call_language = language
    
#     try:
#         if call_camera is not None:
#             print("🔄 [CALL] Releasing existing camera...")
#             try:
#                 call_camera.release()
#             except:
#                 pass
#             time.sleep(1)
#             call_camera = None
        
#         if call_recognizer is not None:
#             try:
#                 del call_recognizer
#             except:
#                 pass
#             call_recognizer = None
        
#         from gesture_recognition import GestureRecognizer
#         call_recognizer = GestureRecognizer(language=language)
        
#         print("📷 [CALL] Opening camera...")
#         call_camera = cv2.VideoCapture(0, cv2.CAP_DSHOW)
        
#         if not call_camera.isOpened():
#             print("❌ [CALL] Failed with DirectShow, trying default...")
#             call_camera = cv2.VideoCapture(0)
            
#         if not call_camera.isOpened():
#             print("❌ [CALL] Failed to open camera")
#             return False
            
#         call_camera.set(cv2.CAP_PROP_FRAME_WIDTH, 640)
#         call_camera.set(cv2.CAP_PROP_FRAME_HEIGHT, 480)
#         call_camera.set(cv2.CAP_PROP_BUFFERSIZE, 1)
        
#         ret, frame = call_camera.read()
#         if not ret:
#             print("❌ [CALL] Failed to read from camera")
#             call_camera.release()
#             call_camera = None
#             return False
        
#         is_call_running = True
#         print(f"✅ [CALL] {language.upper()} recognition initialized")
        
#         global call_sentence
#         call_sentence = ""
#         call_session_gestures = []
        
#         thread = threading.Thread(target=process_call_frames, daemon=True)
#         thread.start()
        
#         return True
        
#     except Exception as e:
#         print(f"❌ [CALL] Failed to initialize: {e}")
#         if call_camera:
#             call_camera.release()
#         call_camera = None
#         is_call_running = False
#         return False

# def process_call_frames():
#     """Process frames for VIDEO CALL recognition"""
#     global call_frame, call_gesture, call_sentence, call_language
#     global last_call_time, call_session_gestures
    
#     print(f"🎥 [CALL] Starting frame processing...")
    
#     while is_call_running:
#         try:
#             if not call_camera or not call_camera.isOpened():
#                 time.sleep(0.1)
#                 continue
            
#             ret, frame = call_camera.read()
#             if not ret:
#                 time.sleep(0.1)
#                 continue
            
#             frame = cv2.flip(frame, 1)
            
#             if call_recognizer:
#                 try:
#                     processed_frame, detected_gesture = call_recognizer.recognize_gesture(frame)
#                     call_gesture = detected_gesture
                    
#                     current_time = time.time()
#                     if (current_time - last_call_time > 2.0 and
#                         detected_gesture not in ["No hand detected", "Unknown", "Hand detected", "Error", "Analyzing...", "No gesture detected"]):
#                         call_sentence += detected_gesture + " "
#                         call_session_gestures.append(detected_gesture)
#                         last_call_time = current_time
#                         print(f"📝 [CALL] Added: {detected_gesture}")
                    
#                     # Add UI overlay for call mode
#                     height, width = processed_frame.shape[:2]
#                     overlay = processed_frame.copy()
#                     cv2.rectangle(overlay, (10, 10), (width - 10, 120), (0, 0, 0), -1)
#                     cv2.rectangle(overlay, (10, height - 60), (width - 10, height - 10), (0, 0, 0), -1)
#                     processed_frame = cv2.addWeighted(processed_frame, 0.7, overlay, 0.3, 0)
                    
#                     cv2.putText(processed_frame, f"Mode: Video Call - {call_language.upper()}", 
#                                (20, 30), cv2.FONT_HERSHEY_SIMPLEX, 0.6, (255, 255, 0), 2)
#                     cv2.putText(processed_frame, f"Gesture: {call_gesture}", 
#                                (20, 60), cv2.FONT_HERSHEY_SIMPLEX, 0.6, (0, 255, 0), 2)
#                     cv2.putText(processed_frame, f"Text: {call_sentence.strip()}", 
#                                (20, 90), cv2.FONT_HERSHEY_SIMPLEX, 0.5, (255, 255, 255), 1)
#                     cv2.putText(processed_frame, "Hold gesture for 2 seconds", 
#                                (20, height - 30), cv2.FONT_HERSHEY_SIMPLEX, 0.4, (255, 255, 0), 1)
                    
#                     with call_frame_lock:
#                         call_frame = processed_frame.copy()
                        
#                 except Exception as e:
#                     print(f"❌ [CALL] Processing error: {e}")
#                     with call_frame_lock:
#                         call_frame = frame.copy()
#             else:
#                 with call_frame_lock:
#                     call_frame = frame.copy()
            
#         except Exception as e:
#             print(f"❌ [CALL] Frame error: {e}")
#             time.sleep(0.1)
    
#     print("🛑 [CALL] Frame processing stopped")

# def generate_call_frames():
#     """Generate frames for VIDEO CALL streaming"""
#     print("📡 [CALL] Starting call stream...")
    
#     try:
#         while is_call_running:
#             with call_frame_lock:
#                 if call_frame is None:
#                     time.sleep(0.1)
#                     continue
#                 frame = call_frame.copy()
            
#             ret, buffer = cv2.imencode('.jpg', frame, [cv2.IMWRITE_JPEG_QUALITY, 85])
#             if not ret:
#                 continue
            
#             yield (b'--frame\r\n'
#                    b'Content-Type: image/jpeg\r\n\r\n' + buffer.tobytes() + b'\r\n')
            
#             time.sleep(0.033)
#     except Exception as e:
#         print(f"❌ [CALL] Stream error: {e}")

# def stop_call_recognition():
#     """Stop VIDEO CALL recognition"""
#     global is_call_running, call_camera, call_frame, call_recognizer, call_session_gestures
    
#     print("🔄 [CALL] Stopping recognition...")
#     is_call_running = False
#     time.sleep(1)
    
#     if call_camera:
#         try:
#             call_camera.release()
#             print("✅ [CALL] Camera released")
#         except Exception as e:
#             print(f"❌ [CALL] Error releasing camera: {e}")
#         call_camera = None
    
#     if call_recognizer:
#         try:
#             del call_recognizer
#             print("✅ [CALL] Recognizer cleaned up")
#         except Exception as e:
#             print(f"❌ [CALL] Error cleaning up: {e}")
#         call_recognizer = None
    
#     call_frame = None
#     call_session_gestures = []
#     cv2.destroyAllWindows()
#     print("✅ [CALL] Stopped")

# # ==================== FLASK ROUTES ====================

# # ===== TEXT TO SIGN ROUTES =====
# @app.route('/translate', methods=['POST'])
# def translate_text():
#     try:
#         data = request.json
#         text = data.get('text', '').strip()
#         language = data.get('language', 'asl')
#         sender = data.get('sender', 'caller')  # Add sender parameter
        
#         if not text:
#             return jsonify({'success': False, 'error': 'No text provided'})
        
#         if language not in SIGN_LANGUAGES:
#             language = DEFAULT_LANGUAGE
        
#         # Use sender-specific filename to avoid conflicts
#         if sender == 'caller':
#             output_filename = "caller_video.mp4"
#         else:
#             output_filename = "answerer_video.mp4"
            
#         output_path = os.path.join("static", output_filename)
        
#         # Remove previous video if exists
#         if os.path.exists(output_path):
#             try:
#                 os.remove(output_path)
#                 print(f"🗑️ Removed previous {sender} video")
#             except Exception as e:
#                 print(f"⚠️ Could not remove previous video: {e}")
        
#         success = text_to_sign(text, language, output_path)
        
#         if success and os.path.exists(output_path):
#             return jsonify({
#                 'success': True,
#                 'message': f'Video created for: {text}',
#                 'video_url': f'/api/session/get_video/{output_filename}',
#                 'video_filename': output_filename
#             })
#         else:
#             return jsonify({'success': False, 'error': 'Could not generate video'})
#     except Exception as e:
#         return jsonify({'success': False, 'error': str(e)})

# # New route for text-to-sign video
# @app.route('/video/text_to_sign')
# def serve_text_to_sign_video():
#     video_path = os.path.join("static", "latest_text_to_sign.mp4")
#     if os.path.exists(video_path):
#         print(f"🎬 Serving text-to-sign video: {video_path}")
#         return send_file(video_path, as_attachment=False, mimetype='video/mp4')
#     else:
#         print(f"❌ Text-to-sign video not found: {video_path}")
#         return jsonify({'error': 'Video not found'}), 404

# # Updated route for bidirectional video
# @app.route('/video/bidirectional')
# def serve_bidirectional_video():
#     video_path = os.path.join("static", "latest_combined.mp4")
#     if os.path.exists(video_path):
#         print(f"🎬 Serving bidirectional video: {video_path}")
#         return send_file(video_path, as_attachment=False, mimetype='video/mp4')
#     else:
#         print(f"❌ Bidirectional video not found: {video_path}")
#         return jsonify({'error': 'Video not found'}), 404

# # ===== VIDEO CALL ROUTES =====

# @app.route('/api/call/start_recognition', methods=['POST'])
# def start_call_recognition():
#     """Start sign recognition for video call"""
#     try:
#         data = request.json
#         language = data.get('language', 'asl')
#         session_id = data.get('session_id', 'default')
        
#         if language not in ['asl', 'bsl', 'isl']:
#             language = 'asl'
        
#         success = init_call_recognition(language, session_id)
        
#         if success:
#             return jsonify({
#                 'success': True,
#                 'message': f'Call recognition started for {language.upper()}',
#                 'language': language.upper(),
#                 'session_id': session_id
#             })
#         else:
#             return jsonify({'success': False, 'error': 'Failed to start recognition'})
            
#     except Exception as e:
#         return jsonify({'success': False, 'error': str(e)})

# @app.route('/api/call/stop_recognition', methods=['POST'])
# def stop_call_recognition_route():
#     """Stop sign recognition for video call"""
#     try:
#         stop_call_recognition()
#         return jsonify({'success': True, 'message': 'Call recognition stopped'})
#     except Exception as e:
#         return jsonify({'success': False, 'error': str(e)})

# @app.route('/api/call/get_recognized_text', methods=['GET'])
# def get_call_recognized_text():
#     """Get currently recognized text from video call"""
#     try:
#         return jsonify({
#             'success': True,
#             'text': call_sentence.strip(),
#             'current_gesture': call_gesture,
#             'gesture_count': len(call_session_gestures),
#             'running': is_call_running,
#             'language': call_language.upper()
#         })
#     except Exception as e:
#         return jsonify({'success': False, 'error': str(e)})

# @app.route('/api/call/translate_text', methods=['POST'])
# def call_translate_text():
#     """Translate text to sign language video for video call"""
#     try:
#         data = request.json
#         text = data.get('text', '').strip()
#         language = data.get('language', 'asl')
#         session_id = data.get('session_id', 'default')
        
#         if not text:
#             return jsonify({'success': False, 'error': 'No text provided'})
        
#         if language not in SIGN_LANGUAGES:
#             language = DEFAULT_LANGUAGE
        
#         # Create unique filename for this call session
#         output_filename = f"call_{session_id}.mp4"
#         output_path = os.path.join("static", output_filename)
        
#         # Remove previous video if exists
#         if os.path.exists(output_path):
#             try:
#                 os.remove(output_path)
#             except Exception as e:
#                 print(f"⚠️ Could not remove previous video: {e}")
        
#         success = text_to_sign(text, language, output_path)
        
#         if success and os.path.exists(output_path):
#             return jsonify({
#                 'success': True,
#                 'video_url': f'/api/session/get_video/{output_filename}?t={int(time.time() * 1000)}',
#                 'message': f'Video created for: {text}',
#                 'filename': output_filename
#             })
#         else:
#             return jsonify({'success': False, 'error': 'Could not generate video'})
            
#     except Exception as e:
#         return jsonify({'success': False, 'error': str(e)})

# @app.route('/api/call/feed')
# def call_feed():
#     """Video feed for call recognition"""
#     if not is_call_running:
#         return jsonify({'error': 'Call recognition not running'}), 400
#     return Response(generate_call_frames(), 
#                    mimetype='multipart/x-mixed-replace; boundary=frame')

# @app.route('/api/call/clear_text', methods=['POST'])
# def clear_call_text():
#     """Clear the recognized text for video call"""
#     global call_sentence, call_session_gestures
#     call_sentence = ""
#     call_session_gestures = []
#     return jsonify({'success': True, 'message': 'Call text cleared'})

# # ===== BIDIRECTIONAL TRANSLATION ROUTES =====
# @app.route('/start_bidirectional')
# def start_bidirectional():
#     global bidirectional_text, translated_video_queue, current_translated_video, gesture_buffer
#     try:
#         source = request.args.get('source', 'asl')
#         target = request.args.get('target', 'bsl')
        
#         if source not in ['asl', 'bsl', 'isl']:
#             source = 'asl'
#         if target not in ['asl', 'bsl', 'isl']:
#             target = 'bsl'
            
#         print(f"🔄 [BIDIRECTIONAL] Starting: {source.upper()} → {target.upper()}...")
        
#         stop_bidirectional_recognition()
#         time.sleep(2)
        
#         success = init_bidirectional_recognition(source, target)
#         if success:
#             bidirectional_text = ""
#             translated_video_queue = []
#             current_translated_video = None
#             gesture_buffer = []
#             return jsonify({
#                 'success': True, 
#                 'message': f'Translation started: {source.upper()} → {target.upper()}',
#                 'source': source.upper(),
#                 'target': target.upper()
#             })
#         else:
#             return jsonify({'success': False, 'error': 'Failed to start translation'})
#     except Exception as e:
#         return jsonify({'success': False, 'error': str(e)})

# @app.route('/stop_bidirectional')
# def stop_bidirectional():
#     stop_bidirectional_recognition()
#     return jsonify({'success': True, 'message': 'Translation stopped'})

# @app.route('/bidirectional_feed')
# def bidirectional_feed():
#     if not is_bidirectional_running:
#         return jsonify({'error': 'Translation not running'}), 400
#     return Response(generate_bidirectional_frames(), 
#                    mimetype='multipart/x-mixed-replace; boundary=frame')

# @app.route('/get_bidirectional_data')
# def get_bidirectional_data():
#     with video_queue_lock:
#         latest_video = current_translated_video.copy() if current_translated_video else None
    
#     # Check if latest combined video exists
#     latest_video_path = os.path.join("static", "latest_combined.mp4")
#     has_latest_video = os.path.exists(latest_video_path)
    
#     return jsonify({
#         'current_gesture': bidirectional_gesture,
#         'text': bidirectional_text.strip(),
#         'running': is_bidirectional_running,
#         'source_language': source_language.upper(),
#         'target_language': target_language.upper(),
#         'latest_video': latest_video,
#         'has_combined_video': has_latest_video,
#         'video_count': len(translated_video_queue),
#         'buffer_count': len(gesture_buffer),
#         'buffer_max': COMBINE_AFTER_GESTURES
#     })

# @app.route('/clear_bidirectional')
# def clear_bidirectional():
#     global bidirectional_text, gesture_buffer
#     bidirectional_text = ""
#     gesture_buffer = []  # Clear buffer when clearing text
#     return jsonify({'success': True, 'message': 'Translation text and buffer cleared'})

# @app.route('/get_translated_videos')
# def get_translated_videos():
#     """Get list of all translated videos"""
#     with video_queue_lock:
#         videos = translated_video_queue.copy()
    
#     # Check if latest combined video exists
#     latest_video_path = os.path.join("static", "latest_combined.mp4")
#     has_latest_video = os.path.exists(latest_video_path)
    
#     return jsonify({
#         'success': True,
#         'videos': videos,
#         'has_latest_video': has_latest_video,
#         'buffer_count': len(gesture_buffer),
#         'buffer_max': COMBINE_AFTER_GESTURES
#     })

# # ===== DEBUG ROUTE =====
# @app.route('/debug')
# def debug_info():
#     # Check if latest videos exist
#     text_to_sign_exists = os.path.exists(os.path.join("static", "latest_text_to_sign.mp4"))
#     bidirectional_exists = os.path.exists(os.path.join("static", "latest_combined.mp4"))
#     caller_video_exists = os.path.exists(os.path.join("static", "caller_video.mp4"))
#     answerer_video_exists = os.path.exists(os.path.join("static", "answerer_video.mp4"))
    
#     return jsonify({
#         'text_to_sign': {
#             'languages': list(SIGN_LANGUAGES.keys()),
#             'has_latest_video': text_to_sign_exists,
#             'video_path': 'latest_text_to_sign.mp4',
#             'caller_video': caller_video_exists,
#             'answerer_video': answerer_video_exists
#         },
#         'bidirectional': {
#             'source': source_language,
#             'target': target_language,
#             'status': 'running' if is_bidirectional_running else 'stopped',
#             'text': bidirectional_text,
#             'streaming': is_bidirectional_streaming,
#             'video_count': len(translated_video_queue),
#             'has_latest_video': bidirectional_exists,
#             'video_path': 'latest_combined.mp4',
#             'buffer_count': len(gesture_buffer),
#             'buffer_max': COMBINE_AFTER_GESTURES
#         },
#         'video_call': {
#             'status': 'running' if is_call_running else 'stopped',
#             'language': call_language,
#             'sentence': call_sentence,
#             'gesture_count': len(call_session_gestures)
#         },
#         'session': {
#             'caller': session_data['caller'],
#             'answerer': session_data['answerer'],
#             'call_active': session_data['call_active'],
#             'mode': session_data['mode'],
#             'language': session_data['language'],
#             'message_count': len(session_data['messages']),
#             'caller_text': session_data['caller_text'],
#             'answerer_text': session_data['answerer_text'],
#             'last_video_filename': session_data['last_video_filename'],
#             'last_video_sender': session_data['last_video_sender']
#         }
#     })

# if __name__ == '__main__':
#     os.makedirs("static", exist_ok=True)
    
#     print("🚀 Starting Complete Sign Language Translation App...")
#     print("\n📁 Available Sign Languages:")
#     for lang in SIGN_LANGUAGES:
#         signs = get_words_in_database(lang)
#         print(f"   - {lang.upper()}: {len(signs)} signs")
    
#     print(f"\n🔄 Bidirectional Translation: Combines videos every {COMBINE_AFTER_GESTURES} gestures")
#     print("🎬 Video Features:")
#     print("   - EXTRA LARGE output frames (500px height)")
#     print("   - Latest videos REPLACE previous ones")
#     print("   - High quality encoding (3000k bitrate)")
#     print("   - Separate caller/answerer video files")
#     print("\n🌐 Server starting on http://localhost:5001")
#     print("\n✨ Features:")
#     print("   1️⃣  Text to Sign - Convert text to LARGE sign language videos")
#     print("   2️⃣  Bidirectional Translation - Sign in one language → COMBINED video in another")
#     print("   3️⃣  Video Call - Real-time video calls with translation")
#     print("   4️⃣  Session Management - Multi-user call sessions with video tracking")
#     print("\n   Supported Languages: ASL, BSL, ISL (with 2-hand detection for BSL & ISL)")
#     print("\n" + "="*60)
    
#     app.run(host='0.0.0.0', port=5001, debug=True, threaded=True)


# v18
# from flask import Flask, render_template, request, jsonify, send_file, Response
# import sys
# import os
# import nltk
# import re
# import cv2
# import time
# import threading
# from nltk.tokenize import word_tokenize
# from difflib import SequenceMatcher
# from moviepy.editor import VideoFileClip, concatenate_videoclips

# sys.path.append(os.path.dirname(__file__))

# app = Flask(__name__)

# try:
#     nltk.data.find("tokenizers/punkt")
# except LookupError:
#     nltk.download("punkt")

# # CONSTANTS
# BASE_DIR = os.path.dirname(os.path.abspath(__file__))
# SIGN_LANGUAGES = {
#     "asl": "signs",
#     "bsl": "signs_bsl", 
#     "isl": "signs_isl"
# }
# DEFAULT_LANGUAGE = "asl"
# SIMILARITY_RATIO = 0.9

# # Global variables for VIDEO CALL recognition
# call_recognizer = None
# call_camera = None
# is_call_running = False
# call_gesture = "No gesture detected"
# call_sentence = ""
# last_call_time = time.time()
# call_frame = None
# call_frame_lock = threading.Lock()
# call_language = "asl"
# call_session_gestures = []

# # Global variables for BIDIRECTIONAL translation
# bidirectional_recognizer = None
# bidirectional_camera = None
# is_bidirectional_running = False
# bidirectional_gesture = "No gesture detected"
# bidirectional_text = ""
# last_bidirectional_time = time.time()
# bidirectional_frame = None
# bidirectional_frame_lock = threading.Lock()
# is_bidirectional_streaming = False
# source_language = "asl"
# target_language = "bsl"
# translated_video_queue = []  # Queue to store generated videos
# current_translated_video = None
# video_queue_lock = threading.Lock()
# gesture_buffer = []  # Buffer to store gestures for combined video
# COMBINE_AFTER_GESTURES = 7  # Combine videos after 7 gestures

# # ==================== SESSION MANAGEMENT ====================

# # Enhanced session variables with call status tracking
# session_data = {
#     'caller': None,
#     'answerer': None,
#     'call_active': False,
#     'mode': 'text-to-sign',
#     'language': 'asl',
#     'messages': [],
#     'caller_text': '',
#     'answerer_text': '',
#     'last_video_filename': None,
#     'last_video_sender': None,
#     'call_start_time': None,
#     'participants_online': {
#         'caller': False,
#         'answerer': False
#     }
# }

# # Session cleanup thread
# def session_cleanup_worker():
#     """Background thread to clean up old sessions and videos"""
#     while True:
#         try:
#             # Clean up old video files (older than 1 hour)
#             static_dir = "static"
#             if os.path.exists(static_dir):
#                 for filename in os.listdir(static_dir):
#                     if filename.endswith('.mp4'):
#                         file_path = os.path.join(static_dir, filename)
#                         # Skip latest files
#                         if filename not in ['latest_text_to_sign.mp4', 'latest_combined.mp4', 
#                                           'caller_video.mp4', 'answerer_video.mp4']:
#                             file_age = time.time() - os.path.getctime(file_path)
#                             if file_age > 3600:  # 1 hour
#                                 try:
#                                     os.remove(file_path)
#                                     print(f"🧹 Cleaned up old video: {filename}")
#                                 except Exception as e:
#                                     print(f"⚠️ Could not clean up {filename}: {e}")
            
#             # Clean up old messages (keep only last 100)
#             if len(session_data['messages']) > 100:
#                 session_data['messages'] = session_data['messages'][-100:]
                
#         except Exception as e:
#             print(f"❌ Session cleanup error: {e}")
        
#         time.sleep(300)  # Run every 5 minutes

# # Start cleanup thread
# cleanup_thread = threading.Thread(target=session_cleanup_worker, daemon=True)
# cleanup_thread.start()

# @app.route('/')
# def index():
#     return render_template('index.html')

# @app.route('/caller')
# def caller():
#     return render_template('caller.html')

# @app.route('/answerer')
# def answerer():
#     return render_template('answerer.html')

# @app.route('/api/session/join', methods=['POST'])
# def join_session():
#     try:
#         data = request.json
#         device_id = data.get('device_id')
#         role = data.get('role')  # Optional: allow specifying role
        
#         if not session_data['caller']:
#             # First person becomes caller
#             session_data['caller'] = device_id
#             session_data['participants_online']['caller'] = True
#             return jsonify({
#                 'success': True,
#                 'role': 'caller',
#                 'message': 'You are the caller',
#                 'session_id': device_id
#             })
#         elif not session_data['answerer']:
#             # Second person becomes answerer
#             session_data['answerer'] = device_id
#             session_data['participants_online']['answerer'] = True
#             return jsonify({
#                 'success': True,
#                 'role': 'answerer', 
#                 'message': 'You are the answerer',
#                 'session_id': device_id
#             })
#         else:
#             # Check if it's a reconnection
#             if device_id == session_data['caller']:
#                 session_data['participants_online']['caller'] = True
#                 return jsonify({
#                     'success': True,
#                     'role': 'caller',
#                     'message': 'Reconnected as caller',
#                     'session_id': device_id
#                 })
#             elif device_id == session_data['answerer']:
#                 session_data['participants_online']['answerer'] = True
#                 return jsonify({
#                     'success': True,
#                     'role': 'answerer',
#                     'message': 'Reconnected as answerer',
#                     'session_id': device_id
#                 })
#             else:
#                 return jsonify({
#                     'success': False,
#                     'error': 'Session is full (2 participants maximum)'
#                 })
            
#     except Exception as e:
#         return jsonify({'success': False, 'error': str(e)})

# @app.route('/api/session/start_call', methods=['POST'])
# def start_call():
#     try:
#         data = request.json
#         session_data['call_active'] = True
#         session_data['mode'] = data.get('mode', 'text-to-sign')
#         session_data['language'] = data.get('language', 'asl')
#         session_data['messages'] = []
#         session_data['caller_text'] = ''
#         session_data['answerer_text'] = ''
#         session_data['last_video_filename'] = None
#         session_data['last_video_sender'] = None
#         session_data['call_start_time'] = time.time()
        
#         # Add call start message
#         start_message = {
#             'from': 'system',
#             'type': 'system',
#             'content': 'Call started',
#             'timestamp': session_data['call_start_time']
#         }
#         session_data['messages'].append(start_message)
        
#         return jsonify({
#             'success': True,
#             'message': 'Call started',
#             'call_start_time': session_data['call_start_time']
#         })
#     except Exception as e:
#         return jsonify({'success': False, 'error': str(e)})

# @app.route('/api/session/end_call', methods=['POST'])
# def end_call():
#     try:
#         call_duration = None
#         if session_data['call_start_time']:
#             call_duration = time.time() - session_data['call_start_time']
        
#         # Add call end message
#         end_message = {
#             'from': 'system',
#             'type': 'system',
#             'content': f'Call ended. Duration: {int(call_duration)} seconds' if call_duration else 'Call ended',
#             'timestamp': time.time()
#         }
#         session_data['messages'].append(end_message)
        
#         session_data['call_active'] = False
#         session_data['call_start_time'] = None
        
#         return jsonify({
#             'success': True, 
#             'message': 'Call ended',
#             'call_duration': call_duration
#         })
#     except Exception as e:
#         return jsonify({'success': False, 'error': str(e)})

# @app.route('/api/session/join_call', methods=['POST'])
# def join_call():
#     try:
#         data = request.json
#         role = data.get('role')
        
#         if role == 'caller':
#             session_data['participants_online']['caller'] = True
#         elif role == 'answerer':
#             session_data['participants_online']['answerer'] = True
            
#         join_message = {
#             'from': 'system',
#             'type': 'system',
#             'content': f'{role.capitalize()} joined the call',
#             'timestamp': time.time()
#         }
#         session_data['messages'].append(join_message)
        
#         return jsonify({'success': True, 'message': 'Joined call'})
#     except Exception as e:
#         return jsonify({'success': False, 'error': str(e)})

# @app.route('/api/session/leave_call', methods=['POST'])
# def leave_call():
#     try:
#         data = request.json
#         role = data.get('role')
        
#         if role == 'caller':
#             session_data['participants_online']['caller'] = False
#         elif role == 'answerer':
#             session_data['participants_online']['answerer'] = False
            
#         leave_message = {
#             'from': 'system',
#             'type': 'system',
#             'content': f'{role.capitalize()} left the call',
#             'timestamp': time.time()
#         }
#         session_data['messages'].append(leave_message)
        
#         # If both participants leave, end the call
#         if not session_data['participants_online']['caller'] and not session_data['participants_online']['answerer']:
#             session_data['call_active'] = False
#             session_data['call_start_time'] = None
        
#         return jsonify({'success': True, 'message': 'Left call'})
#     except Exception as e:
#         return jsonify({'success': False, 'error': str(e)})

# @app.route('/api/session/send_message', methods=['POST'])
# def send_message():
#     try:
#         data = request.json
#         message = {
#             'from': data.get('from'),
#             'type': data.get('type', 'text'),
#             'content': data.get('content'),
#             'video_url': data.get('video_url'),
#             'video_filename': data.get('video_filename'),
#             'timestamp': time.time()
#         }
#         session_data['messages'].append(message)
        
#         # Keep only last 100 messages
#         if len(session_data['messages']) > 100:
#             session_data['messages'] = session_data['messages'][-100:]
            
#         return jsonify({'success': True, 'message': 'Message sent'})
#     except Exception as e:
#         return jsonify({'success': False, 'error': str(e)})

# @app.route('/api/session/send_video', methods=['POST'])
# def send_video():
#     try:
#         data = request.json
#         from_user = data.get('from')
#         video_url = data.get('video_url')
#         text_content = data.get('text_content', 'Sign language video')
#         video_filename = data.get('video_filename')
        
#         # Extract filename from video URL if not provided
#         if not video_filename and video_url:
#             if 'text_to_sign' in video_url:
#                 filename = "latest_text_to_sign.mp4"
#             elif 'combined' in video_url:
#                 filename = "latest_combined.mp4"
#             else:
#                 filename = video_url.split('/')[-1].split('?')[0]
#             video_filename = filename
        
#         session_data['last_video_filename'] = video_filename
#         session_data['last_video_sender'] = from_user
        
#         message = {
#             'from': from_user,
#             'type': 'video',
#             'content': text_content,
#             'video_filename': video_filename,
#             'timestamp': time.time()
#         }
#         session_data['messages'].append(message)
        
#         return jsonify({
#             'success': True, 
#             'message': 'Video sent',
#             'video_filename': video_filename,
#             'sender': from_user
#         })
#     except Exception as e:
#         return jsonify({'success': False, 'error': str(e)})

# @app.route('/api/session/update_text', methods=['POST'])
# def update_text():
#     try:
#         data = request.json
#         from_user = data.get('from')
#         text = data.get('text', '')
        
#         if from_user == 'caller':
#             session_data['caller_text'] = text
#         else:
#             session_data['answerer_text'] = text
            
#         # Also add as a message if it's meaningful text
#         if text and text not in ['No text recognized yet...', 'Text from your signs will appear here...', 'Text cleared']:
#             message = {
#                 'from': from_user,
#                 'type': 'text',
#                 'content': text,
#                 'timestamp': time.time()
#             }
#             session_data['messages'].append(message)
        
#         return jsonify({'success': True, 'message': 'Text updated'})
#     except Exception as e:
#         return jsonify({'success': False, 'error': str(e)})

# @app.route('/api/session/caller_status')
# def caller_status():
#     try:
#         call_duration = None
#         if session_data['call_start_time']:
#             call_duration = time.time() - session_data['call_start_time']
            
#         return jsonify({
#             'success': True,
#             'call_active': session_data['call_active'],
#             'mode': session_data['mode'],
#             'language': session_data['language'],
#             'messages': session_data['messages'],
#             'answerer_text': session_data['answerer_text'],
#             'last_video_filename': session_data['last_video_filename'],
#             'last_video_sender': session_data['last_video_sender'],
#             'call_duration': call_duration,
#             'participants_online': session_data['participants_online']
#         })
#     except Exception as e:
#         return jsonify({'success': False, 'error': str(e)})

# @app.route('/api/session/answerer_status')
# def answerer_status():
#     try:
#         call_duration = None
#         if session_data['call_start_time']:
#             call_duration = time.time() - session_data['call_start_time']
            
#         return jsonify({
#             'success': True,
#             'call_active': session_data['call_active'],
#             'mode': session_data['mode'],
#             'language': session_data['language'],
#             'messages': session_data['messages'],
#             'caller_text': session_data['caller_text'],
#             'last_video_filename': session_data['last_video_filename'],
#             'last_video_sender': session_data['last_video_sender'],
#             'call_duration': call_duration,
#             'participants_online': session_data['participants_online']
#         })
#     except Exception as e:
#         return jsonify({'success': False, 'error': str(e)})

# @app.route('/api/session/get_video/<filename>')
# def get_video_file(filename):
#     """Serve any video file from static directory"""
#     try:
#         # Security check: prevent directory traversal
#         if '..' in filename or filename.startswith('/'):
#             return jsonify({'error': 'Invalid filename'}), 400
            
#         video_path = os.path.join("static", filename)
#         if os.path.exists(video_path):
#             # Add cache busting for videos
#             cache_buster = f"?t={int(time.time())}"
#             return send_file(video_path, as_attachment=False, mimetype='video/mp4')
#         return jsonify({'error': 'Video not found'}), 404
#     except Exception as e:
#         return jsonify({'error': str(e)}), 500

# @app.route('/api/session/reset', methods=['POST'])
# def reset_session():
#     """Reset the entire session (admin function)"""
#     try:
#         global session_data
#         session_data = {
#             'caller': None,
#             'answerer': None,
#             'call_active': False,
#             'mode': 'text-to-sign',
#             'language': 'asl',
#             'messages': [],
#             'caller_text': '',
#             'answerer_text': '',
#             'last_video_filename': None,
#             'last_video_sender': None,
#             'call_start_time': None,
#             'participants_online': {
#                 'caller': False,
#                 'answerer': False
#             }
#         }
#         return jsonify({'success': True, 'message': 'Session reset'})
#     except Exception as e:
#         return jsonify({'success': False, 'error': str(e)})

# # ==================== TEXT TO SIGN ====================

# def get_signs_path(language):
#     folder_name = SIGN_LANGUAGES.get(language, SIGN_LANGUAGES[DEFAULT_LANGUAGE])
#     return os.path.join(BASE_DIR, folder_name)

# def get_words_in_database(language):
#     signs_path = get_signs_path(language)
#     if not os.path.exists(signs_path):
#         return []
#     vids = [f for f in os.listdir(signs_path) if f.endswith(".mp4")]
#     vid_names = [v[:-4].lower() for v in vids]
#     return vid_names

# def similar(a, b):
#     return SequenceMatcher(None, a, b).ratio()

# def find_in_db(w, language):
#     phrase_match = f"{w.replace(' ', '_')}".lower()
#     available_signs = get_words_in_database(language)
#     if phrase_match in available_signs:
#         return phrase_match
#     best_score = -1.0
#     best_vid_name = None
#     for v in available_signs:
#         s = similar(w, v)
#         if s > best_score:
#             best_score = s
#             best_vid_name = v
#     if best_score >= SIMILARITY_RATIO:
#         return best_vid_name
#     return None

# def spell_word(word, language):
#     available_signs = get_words_in_database(language)
#     spelled = []
#     for ch in word:
#         if ch in available_signs:
#             spelled.append(ch)
#         else:
#             return None
#     return spelled

# def merge_signs(sign_sequence, language, output_path):
#     """Merge multiple signs into one video with larger frame"""
#     clips = []
#     signs_path = get_signs_path(language)
#     for sign in sign_sequence:
#         sign_path = os.path.join(signs_path, f"{sign}.mp4")
#         if os.path.exists(sign_path):
#             try:
#                 clip = VideoFileClip(sign_path, audio=False)
#                 # Increase frame size significantly - much larger and wider
#                 clip = clip.resize(height=500)  # Increased to 500px for better visibility
#                 clip = clip.without_audio()
#                 clips.append(clip)
#             except Exception as e:
#                 print(f"❌ Error loading sign {sign}: {e}")
#                 return False
#         else:
#             print(f"❌ Sign not found: {sign_path}")
#             return False
#     if clips:
#         try:
#             final_clip = concatenate_videoclips(clips, method="compose")
#             os.makedirs(os.path.dirname(output_path), exist_ok=True)
            
#             # Use higher quality settings for better output
#             final_clip.write_videofile(
#                 output_path, 
#                 codec="libx264", 
#                 audio=False, 
#                 fps=24,
#                 bitrate="3000k"  # Higher bitrate for better quality
#             )
#             for clip in clips:
#                 clip.close()
#             final_clip.close()
#             return True
#         except Exception as e:
#             print(f"❌ Error merging signs: {e}")
#             return False
#     return False

# def text_to_sign(text, language, output_path):
#     sanitized_text = re.sub(r"[^a-zA-Z\s]", "", text).lower()
#     phrase_mappings = {
#         "what is your name": "what_is_your_name",
#         "how are you": "how_are_you",
#         "im great": "im_great",
#         "my name is": "my_name_is",
#         "good morning": "goodmorning"
#     }
#     if sanitized_text in phrase_mappings:
#         return merge_signs([phrase_mappings[sanitized_text]], language, output_path)
#     words = sanitized_text.split()
#     final_sequence = []
#     for w in words:
#         db_match = find_in_db(w, language)
#         if db_match:
#             final_sequence.append(db_match)
#         else:
#             spelled = spell_word(w, language)
#             if spelled:
#                 final_sequence.extend(spelled)
#     if final_sequence:
#         return merge_signs(final_sequence, language, output_path)
#     return False

# # ==================== BIDIRECTIONAL TRANSLATION ====================

# def translate_gesture_to_language(gesture_text, source_lang, target_lang):
#     """Translate gesture between sign languages"""
#     if not gesture_text or gesture_text in ["No hand detected", "Unknown", "Hand detected", "Error", "Analyzing...", "No gesture detected"]:
#         return None
    
#     gesture_text_upper = gesture_text.upper()
    
#     # For alphabets and common signs
#     if len(gesture_text_upper) == 1 and gesture_text_upper.isalpha():
#         return gesture_text_upper.lower()
    
#     # ISL specific mappings
#     if target_lang == "isl":
#         isl_mappings = {
#             "hello": "namaste",
#             "thank you": "dhanyavad",
#             "please": "kripaya",
#             "yes": "haan",
#             "no": "nahi",
#             "sorry": "ksama",
#             "help": "madad"
#         }
#         if gesture_text.lower() in isl_mappings:
#             return isl_mappings[gesture_text.lower()]
    
#     return gesture_text.lower()

# def create_combined_video(gesture_sequence, target_language):
#     """Create a combined video from multiple gestures - REPLACE previous"""
#     if not gesture_sequence:
#         return None
    
#     # Use fixed filename to REPLACE previous video
#     video_filename = "latest_combined.mp4"
#     video_path = os.path.join("static", video_filename)
    
#     # Remove previous video if exists (this ensures replacement)
#     if os.path.exists(video_path):
#         try:
#             os.remove(video_path)
#             print(f"🗑️ Removed previous combined video to make space for new one")
#         except Exception as e:
#             print(f"⚠️ Could not remove previous video: {e}")
    
#     success = merge_signs(gesture_sequence, target_language, video_path)
    
#     if success:
#         return {
#             'filename': video_filename,
#             'path': video_path,
#             'timestamp': int(time.time() * 1000),
#             'gestures': gesture_sequence,
#             'count': len(gesture_sequence),
#             'source_lang': source_language,
#             'target_lang': target_language
#         }
#     return None

# def init_bidirectional_recognition(source_lang="asl", target_lang="bsl"):
#     """Initialize BIDIRECTIONAL translation"""
#     global bidirectional_recognizer, bidirectional_camera, is_bidirectional_running
#     global source_language, target_language, gesture_buffer
    
#     print(f"🔧 [BIDIRECTIONAL] Initializing: {source_lang.upper()} → {target_lang.upper()}...")
#     source_language = source_lang
#     target_language = target_lang
    
#     try:
#         if bidirectional_camera is not None:
#             print("🔄 [BIDIRECTIONAL] Releasing existing camera...")
#             try:
#                 bidirectional_camera.release()
#             except:
#                 pass
#             time.sleep(1)
#             bidirectional_camera = None
        
#         if bidirectional_recognizer is not None:
#             try:
#                 del bidirectional_recognizer
#             except:
#                 pass
#             bidirectional_recognizer = None
        
#         from gesture_recognition import GestureRecognizer
#         bidirectional_recognizer = GestureRecognizer(language=source_lang)
        
#         print("📷 [BIDIRECTIONAL] Opening camera...")
#         bidirectional_camera = cv2.VideoCapture(0, cv2.CAP_DSHOW)
        
#         if not bidirectional_camera.isOpened():
#             print("❌ [BIDIRECTIONAL] Failed with DirectShow, trying default...")
#             bidirectional_camera = cv2.VideoCapture(0)
            
#         if not bidirectional_camera.isOpened():
#             print("❌ [BIDIRECTIONAL] Failed to open camera")
#             return False
            
#         bidirectional_camera.set(cv2.CAP_PROP_FRAME_WIDTH, 640)
#         bidirectional_camera.set(cv2.CAP_PROP_FRAME_HEIGHT, 480)
#         bidirectional_camera.set(cv2.CAP_PROP_BUFFERSIZE, 1)
        
#         ret, frame = bidirectional_camera.read()
#         if not ret:
#             print("❌ [BIDIRECTIONAL] Failed to read from camera")
#             bidirectional_camera.release()
#             bidirectional_camera = None
#             return False
        
#         is_bidirectional_running = True
#         print(f"✅ [BIDIRECTIONAL] Translation initialized")
        
#         global bidirectional_text, translated_video_queue, current_translated_video, gesture_buffer
#         bidirectional_text = ""
#         translated_video_queue = []
#         current_translated_video = None
#         gesture_buffer = []  # Reset gesture buffer
        
#         thread = threading.Thread(target=process_bidirectional_frames, daemon=True)
#         thread.start()
        
#         return True
        
#     except Exception as e:
#         print(f"❌ [BIDIRECTIONAL] Failed to initialize: {e}")
#         if bidirectional_camera:
#             bidirectional_camera.release()
#         bidirectional_camera = None
#         is_bidirectional_running = False
#         return False

# def process_bidirectional_frames():
#     """Process frames for BIDIRECTIONAL translation"""
#     global bidirectional_frame, bidirectional_gesture, bidirectional_text
#     global last_bidirectional_time, translated_video_queue, current_translated_video, gesture_buffer
    
#     print(f"🎥 [BIDIRECTIONAL] Starting processing: {source_language.upper()} → {target_language.upper()}...")
    
#     while is_bidirectional_running:
#         try:
#             if not bidirectional_camera or not bidirectional_camera.isOpened():
#                 time.sleep(0.1)
#                 continue
            
#             ret, frame = bidirectional_camera.read()
#             if not ret:
#                 time.sleep(0.1)
#                 continue
            
#             frame = cv2.flip(frame, 1)
            
#             if bidirectional_recognizer:
#                 try:
#                     processed_frame, detected_gesture = bidirectional_recognizer.recognize_gesture(frame)
#                     bidirectional_gesture = detected_gesture
                    
#                     current_time = time.time()
#                     if (current_time - last_bidirectional_time > 2.0 and
#                         detected_gesture not in ["No hand detected", "Unknown", "Hand detected", "Error", "Analyzing...", "No gesture detected"]):
                        
#                         bidirectional_text += detected_gesture + " "
#                         last_bidirectional_time = current_time
                        
#                         # Translate the gesture
#                         translated_gesture = translate_gesture_to_language(
#                             detected_gesture, 
#                             source_language, 
#                             target_language
#                         )
                        
#                         if translated_gesture:
#                             # Add to gesture buffer
#                             gesture_buffer.append(translated_gesture)
#                             print(f"📝 [BIDIRECTIONAL] Added to buffer: {detected_gesture} → {translated_gesture} (Buffer: {len(gesture_buffer)}/{COMBINE_AFTER_GESTURES})")
                            
#                             # Check if we have enough gestures to combine
#                             if len(gesture_buffer) >= COMBINE_AFTER_GESTURES:
#                                 print(f"🎬 [BIDIRECTIONAL] Creating LARGE combined video with {len(gesture_buffer)} gestures...")
                                
#                                 # Create combined video (will REPLACE previous)
#                                 combined_video = create_combined_video(gesture_buffer, target_language)
                                
#                                 if combined_video:
#                                     with video_queue_lock:
#                                         # REPLACE the queue with only the latest video
#                                         translated_video_queue = [combined_video]
#                                         current_translated_video = combined_video
                                    
#                                     print(f"✅ [BIDIRECTIONAL] Created LARGE combined video: {combined_video['filename']}")
#                                     print(f"   ↳ REPLACED previous video with new one")
#                                     print(f"   ↳ Gestures: {', '.join(gesture_buffer)}")
                                    
#                                     # Clear buffer after creating combined video
#                                     gesture_buffer = []
#                                 else:
#                                     print(f"❌ [BIDIRECTIONAL] Failed to create combined video")
                    
#                     # Display buffer status on frame
#                     height, width = processed_frame.shape[:2]
#                     overlay = processed_frame.copy()
#                     cv2.rectangle(overlay, (10, 10), (width - 10, 160), (0, 0, 0), -1)
#                     cv2.rectangle(overlay, (10, height - 60), (width - 10, height - 10), (0, 0, 0), -1)
#                     processed_frame = cv2.addWeighted(processed_frame, 0.7, overlay, 0.3, 0)
                    
#                     cv2.putText(processed_frame, f"Mode: Bidirectional Translation", 
#                                (20, 30), cv2.FONT_HERSHEY_SIMPLEX, 0.6, (255, 255, 0), 2)
#                     cv2.putText(processed_frame, f"Input: {source_language.upper()}", 
#                                (20, 60), cv2.FONT_HERSHEY_SIMPLEX, 0.6, (0, 255, 255), 2)
#                     cv2.putText(processed_frame, f"Output: {target_language.upper()}", 
#                                (20, 90), cv2.FONT_HERSHEY_SIMPLEX, 0.6, (255, 0, 255), 2)
#                     cv2.putText(processed_frame, f"Gesture: {bidirectional_gesture}", 
#                                (20, 120), cv2.FONT_HERSHEY_SIMPLEX, 0.6, (0, 255, 0), 2)
#                     cv2.putText(processed_frame, f"Buffer: {len(gesture_buffer)}/{COMBINE_AFTER_GESTURES}", 
#                                (20, 150), cv2.FONT_HERSHEY_SIMPLEX, 0.6, (255, 255, 255), 2)
#                     cv2.putText(processed_frame, "Hold gesture for 2 seconds", 
#                                (20, height - 30), cv2.FONT_HERSHEY_SIMPLEX, 0.4, (255, 255, 0), 1)
                    
#                     with bidirectional_frame_lock:
#                         bidirectional_frame = processed_frame.copy()
                        
#                 except Exception as e:
#                     print(f"❌ [BIDIRECTIONAL] Processing error: {e}")
#                     with bidirectional_frame_lock:
#                         bidirectional_frame = frame.copy()
#             else:
#                 with bidirectional_frame_lock:
#                     bidirectional_frame = frame.copy()
            
#         except Exception as e:
#             print(f"❌ [BIDIRECTIONAL] Frame error: {e}")
#             time.sleep(0.1)
    
#     print("🛑 [BIDIRECTIONAL] Processing stopped")

# def generate_bidirectional_frames():
#     """Generate frames for BIDIRECTIONAL streaming"""
#     global is_bidirectional_streaming
    
#     if is_bidirectional_streaming:
#         print("⚠️ [BIDIRECTIONAL] Already streaming")
#         return
    
#     is_bidirectional_streaming = True
#     print("📡 [BIDIRECTIONAL] Starting stream...")
    
#     try:
#         while is_bidirectional_running:
#             with bidirectional_frame_lock:
#                 if bidirectional_frame is None:
#                     time.sleep(0.1)
#                     continue
#                 frame = bidirectional_frame.copy()
            
#             ret, buffer = cv2.imencode('.jpg', frame, [cv2.IMWRITE_JPEG_QUALITY, 85])
#             if not ret:
#                 continue
            
#             yield (b'--frame\r\n'
#                    b'Content-Type: image/jpeg\r\n\r\n' + buffer.tobytes() + b'\r\n')
            
#             time.sleep(0.033)
#     except Exception as e:
#         print(f"❌ [BIDIRECTIONAL] Stream error: {e}")
#     finally:
#         is_bidirectional_streaming = False
#         print("📡 [BIDIRECTIONAL] Stream ended")

# def stop_bidirectional_recognition():
#     """Stop BIDIRECTIONAL translation"""
#     global is_bidirectional_running, bidirectional_camera, bidirectional_frame, bidirectional_recognizer
#     global gesture_buffer
    
#     print("🔄 [BIDIRECTIONAL] Stopping...")
#     is_bidirectional_running = False
#     time.sleep(1)
    
#     if bidirectional_camera:
#         try:
#             bidirectional_camera.release()
#             print("✅ [BIDIRECTIONAL] Camera released")
#         except Exception as e:
#             print(f"❌ [BIDIRECTIONAL] Error releasing camera: {e}")
#         bidirectional_camera = None
    
#     if bidirectional_recognizer:
#         try:
#             del bidirectional_recognizer
#             print("✅ [BIDIRECTIONAL] Recognizer cleaned up")
#         except Exception as e:
#             print(f"❌ [BIDIRECTIONAL] Error cleaning up: {e}")
#         bidirectional_recognizer = None
    
#     bidirectional_frame = None
#     gesture_buffer = []  # Clear buffer
#     cv2.destroyAllWindows()
#     print("✅ [BIDIRECTIONAL] Stopped")

# # ==================== VIDEO CALL RECOGNITION ====================

# def init_call_recognition(language="asl", session_id="default"):
#     """Initialize VIDEO CALL sign recognition"""
#     global call_recognizer, call_camera, is_call_running, call_language, call_session_gestures
    
#     print(f"🔧 [CALL] Initializing {language.upper()} recognition for session {session_id}...")
#     call_language = language
    
#     try:
#         if call_camera is not None:
#             print("🔄 [CALL] Releasing existing camera...")
#             try:
#                 call_camera.release()
#             except:
#                 pass
#             time.sleep(1)
#             call_camera = None
        
#         if call_recognizer is not None:
#             try:
#                 del call_recognizer
#             except:
#                 pass
#             call_recognizer = None
        
#         from gesture_recognition import GestureRecognizer
#         call_recognizer = GestureRecognizer(language=language)
        
#         print("📷 [CALL] Opening camera...")
#         call_camera = cv2.VideoCapture(0, cv2.CAP_DSHOW)
        
#         if not call_camera.isOpened():
#             print("❌ [CALL] Failed with DirectShow, trying default...")
#             call_camera = cv2.VideoCapture(0)
            
#         if not call_camera.isOpened():
#             print("❌ [CALL] Failed to open camera")
#             return False
            
#         call_camera.set(cv2.CAP_PROP_FRAME_WIDTH, 640)
#         call_camera.set(cv2.CAP_PROP_FRAME_HEIGHT, 480)
#         call_camera.set(cv2.CAP_PROP_BUFFERSIZE, 1)
        
#         ret, frame = call_camera.read()
#         if not ret:
#             print("❌ [CALL] Failed to read from camera")
#             call_camera.release()
#             call_camera = None
#             return False
        
#         is_call_running = True
#         print(f"✅ [CALL] {language.upper()} recognition initialized")
        
#         global call_sentence
#         call_sentence = ""
#         call_session_gestures = []
        
#         thread = threading.Thread(target=process_call_frames, daemon=True)
#         thread.start()
        
#         return True
        
#     except Exception as e:
#         print(f"❌ [CALL] Failed to initialize: {e}")
#         if call_camera:
#             call_camera.release()
#         call_camera = None
#         is_call_running = False
#         return False

# def process_call_frames():
#     """Process frames for VIDEO CALL recognition"""
#     global call_frame, call_gesture, call_sentence, call_language
#     global last_call_time, call_session_gestures
    
#     print(f"🎥 [CALL] Starting frame processing...")
    
#     while is_call_running:
#         try:
#             if not call_camera or not call_camera.isOpened():
#                 time.sleep(0.1)
#                 continue
            
#             ret, frame = call_camera.read()
#             if not ret:
#                 time.sleep(0.1)
#                 continue
            
#             frame = cv2.flip(frame, 1)
            
#             if call_recognizer:
#                 try:
#                     processed_frame, detected_gesture = call_recognizer.recognize_gesture(frame)
#                     call_gesture = detected_gesture
                    
#                     current_time = time.time()
#                     if (current_time - last_call_time > 2.0 and
#                         detected_gesture not in ["No hand detected", "Unknown", "Hand detected", "Error", "Analyzing...", "No gesture detected"]):
#                         call_sentence += detected_gesture + " "
#                         call_session_gestures.append(detected_gesture)
#                         last_call_time = current_time
#                         print(f"📝 [CALL] Added: {detected_gesture}")
                    
#                     # Add UI overlay for call mode
#                     height, width = processed_frame.shape[:2]
#                     overlay = processed_frame.copy()
#                     cv2.rectangle(overlay, (10, 10), (width - 10, 120), (0, 0, 0), -1)
#                     cv2.rectangle(overlay, (10, height - 60), (width - 10, height - 10), (0, 0, 0), -1)
#                     processed_frame = cv2.addWeighted(processed_frame, 0.7, overlay, 0.3, 0)
                    
#                     cv2.putText(processed_frame, f"Mode: Video Call - {call_language.upper()}", 
#                                (20, 30), cv2.FONT_HERSHEY_SIMPLEX, 0.6, (255, 255, 0), 2)
#                     cv2.putText(processed_frame, f"Gesture: {call_gesture}", 
#                                (20, 60), cv2.FONT_HERSHEY_SIMPLEX, 0.6, (0, 255, 0), 2)
#                     cv2.putText(processed_frame, f"Text: {call_sentence.strip()}", 
#                                (20, 90), cv2.FONT_HERSHEY_SIMPLEX, 0.5, (255, 255, 255), 1)
#                     cv2.putText(processed_frame, "Hold gesture for 2 seconds", 
#                                (20, height - 30), cv2.FONT_HERSHEY_SIMPLEX, 0.4, (255, 255, 0), 1)
                    
#                     with call_frame_lock:
#                         call_frame = processed_frame.copy()
                        
#                 except Exception as e:
#                     print(f"❌ [CALL] Processing error: {e}")
#                     with call_frame_lock:
#                         call_frame = frame.copy()
#             else:
#                 with call_frame_lock:
#                     call_frame = frame.copy()
            
#         except Exception as e:
#             print(f"❌ [CALL] Frame error: {e}")
#             time.sleep(0.1)
    
#     print("🛑 [CALL] Frame processing stopped")

# def generate_call_frames():
#     """Generate frames for VIDEO CALL streaming"""
#     print("📡 [CALL] Starting call stream...")
    
#     try:
#         while is_call_running:
#             with call_frame_lock:
#                 if call_frame is None:
#                     time.sleep(0.1)
#                     continue
#                 frame = call_frame.copy()
            
#             ret, buffer = cv2.imencode('.jpg', frame, [cv2.IMWRITE_JPEG_QUALITY, 85])
#             if not ret:
#                 continue
            
#             yield (b'--frame\r\n'
#                    b'Content-Type: image/jpeg\r\n\r\n' + buffer.tobytes() + b'\r\n')
            
#             time.sleep(0.033)
#     except Exception as e:
#         print(f"❌ [CALL] Stream error: {e}")

# def stop_call_recognition():
#     """Stop VIDEO CALL recognition"""
#     global is_call_running, call_camera, call_frame, call_recognizer, call_session_gestures
    
#     print("🔄 [CALL] Stopping recognition...")
#     is_call_running = False
#     time.sleep(1)
    
#     if call_camera:
#         try:
#             call_camera.release()
#             print("✅ [CALL] Camera released")
#         except Exception as e:
#             print(f"❌ [CALL] Error releasing camera: {e}")
#         call_camera = None
    
#     if call_recognizer:
#         try:
#             del call_recognizer
#             print("✅ [CALL] Recognizer cleaned up")
#         except Exception as e:
#             print(f"❌ [CALL] Error cleaning up: {e}")
#         call_recognizer = None
    
#     call_frame = None
#     call_session_gestures = []
#     cv2.destroyAllWindows()
#     print("✅ [CALL] Stopped")

# # ==================== FLASK ROUTES ====================

# # ===== TEXT TO SIGN ROUTES =====
# @app.route('/translate', methods=['POST'])
# def translate_text():
#     try:
#         data = request.json
#         text = data.get('text', '').strip()
#         language = data.get('language', 'asl')
#         sender = data.get('sender', 'caller')  # Add sender parameter
        
#         if not text:
#             return jsonify({'success': False, 'error': 'No text provided'})
        
#         if language not in SIGN_LANGUAGES:
#             language = DEFAULT_LANGUAGE
        
#         # Use sender-specific filename to avoid conflicts
#         if sender == 'caller':
#             output_filename = "caller_video.mp4"
#         else:
#             output_filename = "answerer_video.mp4"
            
#         output_path = os.path.join("static", output_filename)
        
#         # Remove previous video if exists
#         if os.path.exists(output_path):
#             try:
#                 os.remove(output_path)
#                 print(f"🗑️ Removed previous {sender} video")
#             except Exception as e:
#                 print(f"⚠️ Could not remove previous video: {e}")
        
#         success = text_to_sign(text, language, output_path)
        
#         if success and os.path.exists(output_path):
#             return jsonify({
#                 'success': True,
#                 'message': f'Video created for: {text}',
#                 'video_url': f'/api/session/get_video/{output_filename}',
#                 'video_filename': output_filename
#             })
#         else:
#             return jsonify({'success': False, 'error': 'Could not generate video'})
#     except Exception as e:
#         return jsonify({'success': False, 'error': str(e)})

# # New route for text-to-sign video
# @app.route('/video/text_to_sign')
# def serve_text_to_sign_video():
#     video_path = os.path.join("static", "latest_text_to_sign.mp4")
#     if os.path.exists(video_path):
#         print(f"🎬 Serving text-to-sign video: {video_path}")
#         return send_file(video_path, as_attachment=False, mimetype='video/mp4')
#     else:
#         print(f"❌ Text-to-sign video not found: {video_path}")
#         return jsonify({'error': 'Video not found'}), 404

# # Updated route for bidirectional video
# @app.route('/video/bidirectional')
# def serve_bidirectional_video():
#     video_path = os.path.join("static", "latest_combined.mp4")
#     if os.path.exists(video_path):
#         print(f"🎬 Serving bidirectional video: {video_path}")
#         return send_file(video_path, as_attachment=False, mimetype='video/mp4')
#     else:
#         print(f"❌ Bidirectional video not found: {video_path}")
#         return jsonify({'error': 'Video not found'}), 404

# # ===== VIDEO CALL ROUTES =====

# @app.route('/api/call/start_recognition', methods=['POST'])
# def start_call_recognition():
#     """Start sign recognition for video call"""
#     try:
#         data = request.json
#         language = data.get('language', 'asl')
#         session_id = data.get('session_id', 'default')
        
#         if language not in ['asl', 'bsl', 'isl']:
#             language = 'asl'
        
#         success = init_call_recognition(language, session_id)
        
#         if success:
#             return jsonify({
#                 'success': True,
#                 'message': f'Call recognition started for {language.upper()}',
#                 'language': language.upper(),
#                 'session_id': session_id
#             })
#         else:
#             return jsonify({'success': False, 'error': 'Failed to start recognition'})
            
#     except Exception as e:
#         return jsonify({'success': False, 'error': str(e)})

# @app.route('/api/call/stop_recognition', methods=['POST'])
# def stop_call_recognition_route():
#     """Stop sign recognition for video call"""
#     try:
#         stop_call_recognition()
#         return jsonify({'success': True, 'message': 'Call recognition stopped'})
#     except Exception as e:
#         return jsonify({'success': False, 'error': str(e)})

# @app.route('/api/call/get_recognized_text', methods=['GET'])
# def get_call_recognized_text():
#     """Get currently recognized text from video call"""
#     try:
#         return jsonify({
#             'success': True,
#             'text': call_sentence.strip(),
#             'current_gesture': call_gesture,
#             'gesture_count': len(call_session_gestures),
#             'running': is_call_running,
#             'language': call_language.upper()
#         })
#     except Exception as e:
#         return jsonify({'success': False, 'error': str(e)})

# @app.route('/api/call/translate_text', methods=['POST'])
# def call_translate_text():
#     """Translate text to sign language video for video call"""
#     try:
#         data = request.json
#         text = data.get('text', '').strip()
#         language = data.get('language', 'asl')
#         session_id = data.get('session_id', 'default')
        
#         if not text:
#             return jsonify({'success': False, 'error': 'No text provided'})
        
#         if language not in SIGN_LANGUAGES:
#             language = DEFAULT_LANGUAGE
        
#         # Create unique filename for this call session
#         output_filename = f"call_{session_id}.mp4"
#         output_path = os.path.join("static", output_filename)
        
#         # Remove previous video if exists
#         if os.path.exists(output_path):
#             try:
#                 os.remove(output_path)
#             except Exception as e:
#                 print(f"⚠️ Could not remove previous video: {e}")
        
#         success = text_to_sign(text, language, output_path)
        
#         if success and os.path.exists(output_path):
#             return jsonify({
#                 'success': True,
#                 'video_url': f'/api/session/get_video/{output_filename}?t={int(time.time() * 1000)}',
#                 'message': f'Video created for: {text}',
#                 'filename': output_filename
#             })
#         else:
#             return jsonify({'success': False, 'error': 'Could not generate video'})
            
#     except Exception as e:
#         return jsonify({'success': False, 'error': str(e)})

# @app.route('/api/call/feed')
# def call_feed():
#     """Video feed for call recognition"""
#     if not is_call_running:
#         return jsonify({'error': 'Call recognition not running'}), 400
#     return Response(generate_call_frames(), 
#                    mimetype='multipart/x-mixed-replace; boundary=frame')

# @app.route('/api/call/clear_text', methods=['POST'])
# def clear_call_text():
#     """Clear the recognized text for video call"""
#     global call_sentence, call_session_gestures
#     call_sentence = ""
#     call_session_gestures = []
#     return jsonify({'success': True, 'message': 'Call text cleared'})

# # ===== BIDIRECTIONAL TRANSLATION ROUTES =====
# @app.route('/start_bidirectional')
# def start_bidirectional():
#     global bidirectional_text, translated_video_queue, current_translated_video, gesture_buffer
#     try:
#         source = request.args.get('source', 'asl')
#         target = request.args.get('target', 'bsl')
        
#         if source not in ['asl', 'bsl', 'isl']:
#             source = 'asl'
#         if target not in ['asl', 'bsl', 'isl']:
#             target = 'bsl'
            
#         print(f"🔄 [BIDIRECTIONAL] Starting: {source.upper()} → {target.upper()}...")
        
#         stop_bidirectional_recognition()
#         time.sleep(2)
        
#         success = init_bidirectional_recognition(source, target)
#         if success:
#             bidirectional_text = ""
#             translated_video_queue = []
#             current_translated_video = None
#             gesture_buffer = []
#             return jsonify({
#                 'success': True, 
#                 'message': f'Translation started: {source.upper()} → {target.upper()}',
#                 'source': source.upper(),
#                 'target': target.upper()
#             })
#         else:
#             return jsonify({'success': False, 'error': 'Failed to start translation'})
#     except Exception as e:
#         return jsonify({'success': False, 'error': str(e)})

# @app.route('/stop_bidirectional')
# def stop_bidirectional():
#     stop_bidirectional_recognition()
#     return jsonify({'success': True, 'message': 'Translation stopped'})

# @app.route('/bidirectional_feed')
# def bidirectional_feed():
#     if not is_bidirectional_running:
#         return jsonify({'error': 'Translation not running'}), 400
#     return Response(generate_bidirectional_frames(), 
#                    mimetype='multipart/x-mixed-replace; boundary=frame')

# @app.route('/get_bidirectional_data')
# def get_bidirectional_data():
#     with video_queue_lock:
#         latest_video = current_translated_video.copy() if current_translated_video else None
    
#     # Check if latest combined video exists
#     latest_video_path = os.path.join("static", "latest_combined.mp4")
#     has_latest_video = os.path.exists(latest_video_path)
    
#     return jsonify({
#         'current_gesture': bidirectional_gesture,
#         'text': bidirectional_text.strip(),
#         'running': is_bidirectional_running,
#         'source_language': source_language.upper(),
#         'target_language': target_language.upper(),
#         'latest_video': latest_video,
#         'has_combined_video': has_latest_video,
#         'video_count': len(translated_video_queue),
#         'buffer_count': len(gesture_buffer),
#         'buffer_max': COMBINE_AFTER_GESTURES
#     })

# @app.route('/clear_bidirectional')
# def clear_bidirectional():
#     global bidirectional_text, gesture_buffer
#     bidirectional_text = ""
#     gesture_buffer = []  # Clear buffer when clearing text
#     return jsonify({'success': True, 'message': 'Translation text and buffer cleared'})

# @app.route('/get_translated_videos')
# def get_translated_videos():
#     """Get list of all translated videos"""
#     with video_queue_lock:
#         videos = translated_video_queue.copy()
    
#     # Check if latest combined video exists
#     latest_video_path = os.path.join("static", "latest_combined.mp4")
#     has_latest_video = os.path.exists(latest_video_path)
    
#     return jsonify({
#         'success': True,
#         'videos': videos,
#         'has_latest_video': has_latest_video,
#         'buffer_count': len(gesture_buffer),
#         'buffer_max': COMBINE_AFTER_GESTURES
#     })

# # ===== DEBUG ROUTE =====
# @app.route('/debug')
# def debug_info():
#     # Check if latest videos exist
#     text_to_sign_exists = os.path.exists(os.path.join("static", "latest_text_to_sign.mp4"))
#     bidirectional_exists = os.path.exists(os.path.join("static", "latest_combined.mp4"))
#     caller_video_exists = os.path.exists(os.path.join("static", "caller_video.mp4"))
#     answerer_video_exists = os.path.exists(os.path.join("static", "answerer_video.mp4"))
    
#     return jsonify({
#         'text_to_sign': {
#             'languages': list(SIGN_LANGUAGES.keys()),
#             'has_latest_video': text_to_sign_exists,
#             'video_path': 'latest_text_to_sign.mp4',
#             'caller_video': caller_video_exists,
#             'answerer_video': answerer_video_exists
#         },
#         'bidirectional': {
#             'source': source_language,
#             'target': target_language,
#             'status': 'running' if is_bidirectional_running else 'stopped',
#             'text': bidirectional_text,
#             'streaming': is_bidirectional_streaming,
#             'video_count': len(translated_video_queue),
#             'has_latest_video': bidirectional_exists,
#             'video_path': 'latest_combined.mp4',
#             'buffer_count': len(gesture_buffer),
#             'buffer_max': COMBINE_AFTER_GESTURES
#         },
#         'video_call': {
#             'status': 'running' if is_call_running else 'stopped',
#             'language': call_language,
#             'sentence': call_sentence,
#             'gesture_count': len(call_session_gestures)
#         },
#         'session': {
#             'caller': session_data['caller'],
#             'answerer': session_data['answerer'],
#             'call_active': session_data['call_active'],
#             'mode': session_data['mode'],
#             'language': session_data['language'],
#             'message_count': len(session_data['messages']),
#             'caller_text': session_data['caller_text'],
#             'answerer_text': session_data['answerer_text'],
#             'last_video_filename': session_data['last_video_filename'],
#             'last_video_sender': session_data['last_video_sender'],
#             'call_start_time': session_data['call_start_time'],
#             'participants_online': session_data['participants_online']
#         }
#     })

# if __name__ == '__main__':
#     os.makedirs("static", exist_ok=True)
    
#     print("🚀 Starting Complete Sign Language Translation App...")
#     print("\n📁 Available Sign Languages:")
#     for lang in SIGN_LANGUAGES:
#         signs = get_words_in_database(lang)
#         print(f"   - {lang.upper()}: {len(signs)} signs")
    
#     print(f"\n🔄 Bidirectional Translation: Combines videos every {COMBINE_AFTER_GESTURES} gestures")
#     print("🎬 Video Features:")
#     print("   - EXTRA LARGE output frames (500px height)")
#     print("   - Latest videos REPLACE previous ones")
#     print("   - High quality encoding (3000k bitrate)")
#     print("   - Separate caller/answerer video files")
#     print("   - Automatic session cleanup (every 5 minutes)")
#     print("\n🌐 Server starting on http://localhost:5001")
#     print("\n✨ Features:")
#     print("   1️⃣  Text to Sign - Convert text to LARGE sign language videos")
#     print("   2️⃣  Bidirectional Translation - Sign in one language → COMBINED video in another")
#     print("   3️⃣  Video Call - Real-time video calls with translation")
#     print("   4️⃣  Session Management - Multi-user call sessions with video tracking")
#     print("   5️⃣  Enhanced session features - Online status, call duration, reconnection support")
#     print("\n   Supported Languages: ASL, BSL, ISL (with 2-hand detection for BSL & ISL)")
#     print("\n" + "="*60)
    
#     app.run(host='0.0.0.0', port=5001, debug=True, threaded=True)


# v19: does bidirectional text-to-sign and sign-to-text
# from flask import Flask, render_template, request, jsonify, send_file, Response
# import sys
# import os
# import nltk
# import re
# import cv2
# import time
# import threading
# from nltk.tokenize import word_tokenize
# from difflib import SequenceMatcher
# from moviepy.editor import VideoFileClip, concatenate_videoclips

# sys.path.append(os.path.dirname(__file__))

# app = Flask(__name__)

# try:
#     nltk.data.find("tokenizers/punkt")
# except LookupError:
#     nltk.download("punkt")

# # CONSTANTS
# BASE_DIR = os.path.dirname(os.path.abspath(__file__))
# SIGN_LANGUAGES = {
#     "asl": "signs",
#     "bsl": "signs_bsl", 
#     "isl": "signs_isl"
# }
# DEFAULT_LANGUAGE = "asl"
# SIMILARITY_RATIO = 0.9

# # Global variables for VIDEO CALL recognition
# call_recognizer = None
# call_camera = None
# is_call_running = False
# call_gesture = "No gesture detected"
# call_sentence = ""
# last_call_time = time.time()
# call_frame = None
# call_frame_lock = threading.Lock()
# call_language = "asl"
# call_session_gestures = []

# # Global variables for BIDIRECTIONAL translation
# bidirectional_recognizer = None
# bidirectional_camera = None
# is_bidirectional_running = False
# bidirectional_gesture = "No gesture detected"
# bidirectional_text = ""
# last_bidirectional_time = time.time()
# bidirectional_frame = None
# bidirectional_frame_lock = threading.Lock()
# is_bidirectional_streaming = False
# source_language = "asl"
# target_language = "bsl"
# translated_video_queue = []  # Queue to store generated videos
# current_translated_video = None
# video_queue_lock = threading.Lock()
# gesture_buffer = []  # Buffer to store gestures for combined video
# COMBINE_AFTER_GESTURES = 7  # Combine videos after 7 gestures

# # ==================== SESSION MANAGEMENT ====================

# # Enhanced session variables with call status tracking
# session_data = {
#     'caller': None,
#     'answerer': None,
#     'call_active': False,
#     'mode': 'text-to-sign',
#     'language': 'asl',
#     'messages': [],
#     'caller_text': '',
#     'answerer_text': '',
#     'last_video_filename': None,
#     'last_video_sender': None,
#     'call_start_time': None,
#     'participants_online': {
#         'caller': False,
#         'answerer': False
#     }
# }

# # Session cleanup thread
# def session_cleanup_worker():
#     """Background thread to clean up old sessions and videos"""
#     while True:
#         try:
#             # Clean up old video files (older than 1 hour)
#             static_dir = "static"
#             if os.path.exists(static_dir):
#                 for filename in os.listdir(static_dir):
#                     if filename.endswith('.mp4'):
#                         file_path = os.path.join(static_dir, filename)
#                         # Skip latest files
#                         if filename not in ['latest_text_to_sign.mp4', 'latest_combined.mp4', 
#                                           'caller_video.mp4', 'answerer_video.mp4']:
#                             file_age = time.time() - os.path.getctime(file_path)
#                             if file_age > 3600:  # 1 hour
#                                 try:
#                                     os.remove(file_path)
#                                     print(f"🧹 Cleaned up old video: {filename}")
#                                 except Exception as e:
#                                     print(f"⚠️ Could not clean up {filename}: {e}")
            
#             # Clean up old messages (keep only last 100)
#             if len(session_data['messages']) > 100:
#                 session_data['messages'] = session_data['messages'][-100:]
                
#         except Exception as e:
#             print(f"❌ Session cleanup error: {e}")
        
#         time.sleep(300)  # Run every 5 minutes

# # Start cleanup thread
# cleanup_thread = threading.Thread(target=session_cleanup_worker, daemon=True)
# cleanup_thread.start()

# @app.route('/')
# def index():
#     return render_template('index.html')

# @app.route('/caller')
# def caller():
#     return render_template('caller.html')

# @app.route('/answerer')
# def answerer():
#     return render_template('answerer.html')

# @app.route('/api/session/join', methods=['POST'])
# def join_session():
#     try:
#         data = request.json
#         device_id = data.get('device_id')
#         role = data.get('role')  # Optional: allow specifying role
        
#         if not session_data['caller']:
#             # First person becomes caller
#             session_data['caller'] = device_id
#             session_data['participants_online']['caller'] = True
#             return jsonify({
#                 'success': True,
#                 'role': 'caller',
#                 'message': 'You are the caller',
#                 'session_id': device_id
#             })
#         elif not session_data['answerer']:
#             # Second person becomes answerer
#             session_data['answerer'] = device_id
#             session_data['participants_online']['answerer'] = True
#             return jsonify({
#                 'success': True,
#                 'role': 'answerer', 
#                 'message': 'You are the answerer',
#                 'session_id': device_id
#             })
#         else:
#             # Check if it's a reconnection
#             if device_id == session_data['caller']:
#                 session_data['participants_online']['caller'] = True
#                 return jsonify({
#                     'success': True,
#                     'role': 'caller',
#                     'message': 'Reconnected as caller',
#                     'session_id': device_id
#                 })
#             elif device_id == session_data['answerer']:
#                 session_data['participants_online']['answerer'] = True
#                 return jsonify({
#                     'success': True,
#                     'role': 'answerer',
#                     'message': 'Reconnected as answerer',
#                     'session_id': device_id
#                 })
#             else:
#                 return jsonify({
#                     'success': False,
#                     'error': 'Session is full (2 participants maximum)'
#                 })
            
#     except Exception as e:
#         return jsonify({'success': False, 'error': str(e)})

# @app.route('/api/session/start_call', methods=['POST'])
# def start_call():
#     try:
#         data = request.json
#         session_data['call_active'] = True
#         session_data['mode'] = data.get('mode', 'text-to-sign')
#         session_data['language'] = data.get('language', 'asl')
#         session_data['messages'] = []
#         session_data['caller_text'] = ''
#         session_data['answerer_text'] = ''
#         session_data['last_video_filename'] = None
#         session_data['last_video_sender'] = None
#         session_data['call_start_time'] = time.time()
        
#         # Add call start message
#         start_message = {
#             'from': 'system',
#             'type': 'system',
#             'content': 'Call started',
#             'timestamp': session_data['call_start_time']
#         }
#         session_data['messages'].append(start_message)
        
#         return jsonify({
#             'success': True,
#             'message': 'Call started',
#             'call_start_time': session_data['call_start_time']
#         })
#     except Exception as e:
#         return jsonify({'success': False, 'error': str(e)})

# @app.route('/api/session/end_call', methods=['POST'])
# def end_call():
#     try:
#         call_duration = None
#         if session_data['call_start_time']:
#             call_duration = time.time() - session_data['call_start_time']
        
#         # Add call end message
#         end_message = {
#             'from': 'system',
#             'type': 'system',
#             'content': f'Call ended. Duration: {int(call_duration)} seconds' if call_duration else 'Call ended',
#             'timestamp': time.time()
#         }
#         session_data['messages'].append(end_message)
        
#         session_data['call_active'] = False
#         session_data['call_start_time'] = None
        
#         return jsonify({
#             'success': True, 
#             'message': 'Call ended',
#             'call_duration': call_duration
#         })
#     except Exception as e:
#         return jsonify({'success': False, 'error': str(e)})

# @app.route('/api/session/join_call', methods=['POST'])
# def join_call():
#     try:
#         data = request.json
#         role = data.get('role')
        
#         if role == 'caller':
#             session_data['participants_online']['caller'] = True
#         elif role == 'answerer':
#             session_data['participants_online']['answerer'] = True
            
#         join_message = {
#             'from': 'system',
#             'type': 'system',
#             'content': f'{role.capitalize()} joined the call',
#             'timestamp': time.time()
#         }
#         session_data['messages'].append(join_message)
        
#         return jsonify({'success': True, 'message': 'Joined call'})
#     except Exception as e:
#         return jsonify({'success': False, 'error': str(e)})

# @app.route('/api/session/leave_call', methods=['POST'])
# def leave_call():
#     try:
#         data = request.json
#         role = data.get('role')
        
#         if role == 'caller':
#             session_data['participants_online']['caller'] = False
#         elif role == 'answerer':
#             session_data['participants_online']['answerer'] = False
            
#         leave_message = {
#             'from': 'system',
#             'type': 'system',
#             'content': f'{role.capitalize()} left the call',
#             'timestamp': time.time()
#         }
#         session_data['messages'].append(leave_message)
        
#         # If both participants leave, end the call
#         if not session_data['participants_online']['caller'] and not session_data['participants_online']['answerer']:
#             session_data['call_active'] = False
#             session_data['call_start_time'] = None
        
#         return jsonify({'success': True, 'message': 'Left call'})
#     except Exception as e:
#         return jsonify({'success': False, 'error': str(e)})

# @app.route('/api/session/send_message', methods=['POST'])
# def send_message():
#     try:
#         data = request.json
#         message = {
#             'from': data.get('from'),
#             'type': data.get('type', 'text'),
#             'content': data.get('content'),
#             'video_url': data.get('video_url'),
#             'video_filename': data.get('video_filename'),
#             'timestamp': time.time()
#         }
#         session_data['messages'].append(message)
        
#         # Keep only last 100 messages
#         if len(session_data['messages']) > 100:
#             session_data['messages'] = session_data['messages'][-100:]
            
#         return jsonify({'success': True, 'message': 'Message sent'})
#     except Exception as e:
#         return jsonify({'success': False, 'error': str(e)})

# @app.route('/api/session/send_video', methods=['POST'])
# def send_video():
#     try:
#         data = request.json
#         from_user = data.get('from')
#         video_url = data.get('video_url')
#         text_content = data.get('text_content', 'Sign language video')
#         video_filename = data.get('video_filename')
        
#         # Extract filename from video URL if not provided
#         if not video_filename and video_url:
#             if 'text_to_sign' in video_url:
#                 filename = "latest_text_to_sign.mp4"
#             elif 'combined' in video_url:
#                 filename = "latest_combined.mp4"
#             else:
#                 filename = video_url.split('/')[-1].split('?')[0]
#             video_filename = filename
        
#         session_data['last_video_filename'] = video_filename
#         session_data['last_video_sender'] = from_user
        
#         message = {
#             'from': from_user,
#             'type': 'video',
#             'content': text_content,
#             'video_filename': video_filename,
#             'timestamp': time.time()
#         }
#         session_data['messages'].append(message)
        
#         return jsonify({
#             'success': True, 
#             'message': 'Video sent',
#             'video_filename': video_filename,
#             'sender': from_user
#         })
#     except Exception as e:
#         return jsonify({'success': False, 'error': str(e)})

# @app.route('/api/session/update_text', methods=['POST'])
# def update_text():
#     try:
#         data = request.json
#         from_user = data.get('from')
#         text = data.get('text', '')
        
#         if from_user == 'caller':
#             session_data['caller_text'] = text
#         else:
#             session_data['answerer_text'] = text
            
#         # Also add as a message if it's meaningful text
#         if text and text not in ['No text recognized yet...', 'Text from your signs will appear here...', 'Text cleared']:
#             message = {
#                 'from': from_user,
#                 'type': 'text',
#                 'content': text,
#                 'timestamp': time.time()
#             }
#             session_data['messages'].append(message)
        
#         return jsonify({'success': True, 'message': 'Text updated'})
#     except Exception as e:
#         return jsonify({'success': False, 'error': str(e)})

# @app.route('/api/session/caller_status')
# def caller_status():
#     try:
#         call_duration = None
#         if session_data['call_start_time']:
#             call_duration = time.time() - session_data['call_start_time']
            
#         return jsonify({
#             'success': True,
#             'call_active': session_data['call_active'],
#             'mode': session_data['mode'],
#             'language': session_data['language'],
#             'messages': session_data['messages'],
#             'answerer_text': session_data['answerer_text'],
#             'last_video_filename': session_data['last_video_filename'],
#             'last_video_sender': session_data['last_video_sender'],
#             'call_duration': call_duration,
#             'participants_online': session_data['participants_online']
#         })
#     except Exception as e:
#         return jsonify({'success': False, 'error': str(e)})

# @app.route('/api/session/answerer_status')
# def answerer_status():
#     try:
#         call_duration = None
#         if session_data['call_start_time']:
#             call_duration = time.time() - session_data['call_start_time']
            
#         return jsonify({
#             'success': True,
#             'call_active': session_data['call_active'],
#             'mode': session_data['mode'],
#             'language': session_data['language'],
#             'messages': session_data['messages'],
#             'caller_text': session_data['caller_text'],
#             'last_video_filename': session_data['last_video_filename'],
#             'last_video_sender': session_data['last_video_sender'],
#             'call_duration': call_duration,
#             'participants_online': session_data['participants_online']
#         })
#     except Exception as e:
#         return jsonify({'success': False, 'error': str(e)})

# @app.route('/api/session/get_video/<filename>')
# def get_video_file(filename):
#     """Serve any video file from static directory"""
#     try:
#         # Security check: prevent directory traversal
#         if '..' in filename or filename.startswith('/'):
#             return jsonify({'error': 'Invalid filename'}), 400
            
#         video_path = os.path.join("static", filename)
#         if os.path.exists(video_path):
#             # Add cache busting for videos
#             cache_buster = f"?t={int(time.time())}"
#             return send_file(video_path, as_attachment=False, mimetype='video/mp4')
#         return jsonify({'error': 'Video not found'}), 404
#     except Exception as e:
#         return jsonify({'error': str(e)}), 500

# @app.route('/api/session/reset', methods=['POST'])
# def reset_session():
#     """Reset the entire session (admin function)"""
#     try:
#         global session_data
#         session_data = {
#             'caller': None,
#             'answerer': None,
#             'call_active': False,
#             'mode': 'text-to-sign',
#             'language': 'asl',
#             'messages': [],
#             'caller_text': '',
#             'answerer_text': '',
#             'last_video_filename': None,
#             'last_video_sender': None,
#             'call_start_time': None,
#             'participants_online': {
#                 'caller': False,
#                 'answerer': False
#             }
#         }
#         return jsonify({'success': True, 'message': 'Session reset'})
#     except Exception as e:
#         return jsonify({'success': False, 'error': str(e)})

# # ==================== TEXT TO SIGN ====================

# def get_signs_path(language):
#     folder_name = SIGN_LANGUAGES.get(language, SIGN_LANGUAGES[DEFAULT_LANGUAGE])
#     return os.path.join(BASE_DIR, folder_name)

# def get_words_in_database(language):
#     signs_path = get_signs_path(language)
#     if not os.path.exists(signs_path):
#         return []
#     vids = [f for f in os.listdir(signs_path) if f.endswith(".mp4")]
#     vid_names = [v[:-4].lower() for v in vids]
#     return vid_names

# def similar(a, b):
#     return SequenceMatcher(None, a, b).ratio()

# def find_in_db(w, language):
#     phrase_match = f"{w.replace(' ', '_')}".lower()
#     available_signs = get_words_in_database(language)
#     if phrase_match in available_signs:
#         return phrase_match
#     best_score = -1.0
#     best_vid_name = None
#     for v in available_signs:
#         s = similar(w, v)
#         if s > best_score:
#             best_score = s
#             best_vid_name = v
#     if best_score >= SIMILARITY_RATIO:
#         return best_vid_name
#     return None

# def spell_word(word, language):
#     available_signs = get_words_in_database(language)
#     spelled = []
#     for ch in word:
#         if ch in available_signs:
#             spelled.append(ch)
#         else:
#             return None
#     return spelled

# def merge_signs(sign_sequence, language, output_path):
#     """Merge multiple signs into one video with larger frame"""
#     clips = []
#     signs_path = get_signs_path(language)
#     for sign in sign_sequence:
#         sign_path = os.path.join(signs_path, f"{sign}.mp4")
#         if os.path.exists(sign_path):
#             try:
#                 clip = VideoFileClip(sign_path, audio=False)
#                 # Increase frame size significantly - much larger and wider
#                 clip = clip.resize(height=500)  # Increased to 500px for better visibility
#                 clip = clip.without_audio()
#                 clips.append(clip)
#             except Exception as e:
#                 print(f"❌ Error loading sign {sign}: {e}")
#                 return False
#         else:
#             print(f"❌ Sign not found: {sign_path}")
#             return False
#     if clips:
#         try:
#             final_clip = concatenate_videoclips(clips, method="compose")
#             os.makedirs(os.path.dirname(output_path), exist_ok=True)
            
#             # Use higher quality settings for better output
#             final_clip.write_videofile(
#                 output_path, 
#                 codec="libx264", 
#                 audio=False, 
#                 fps=24,
#                 bitrate="3000k"  # Higher bitrate for better quality
#             )
#             for clip in clips:
#                 clip.close()
#             final_clip.close()
#             return True
#         except Exception as e:
#             print(f"❌ Error merging signs: {e}")
#             return False
#     return False

# def text_to_sign(text, language, output_path):
#     sanitized_text = re.sub(r"[^a-zA-Z\s]", "", text).lower()
#     phrase_mappings = {
#         "what is your name": "what_is_your_name",
#         "how are you": "how_are_you",
#         "im great": "im_great",
#         "my name is": "my_name_is",
#         "good morning": "goodmorning"
#     }
#     if sanitized_text in phrase_mappings:
#         return merge_signs([phrase_mappings[sanitized_text]], language, output_path)
#     words = sanitized_text.split()
#     final_sequence = []
#     for w in words:
#         db_match = find_in_db(w, language)
#         if db_match:
#             final_sequence.append(db_match)
#         else:
#             spelled = spell_word(w, language)
#             if spelled:
#                 final_sequence.extend(spelled)
#     if final_sequence:
#         return merge_signs(final_sequence, language, output_path)
#     return False

# # ==================== BIDIRECTIONAL TRANSLATION ====================

# def translate_gesture_to_language(gesture_text, source_lang, target_lang):
#     """Translate gesture between sign languages"""
#     if not gesture_text or gesture_text in ["No hand detected", "Unknown", "Hand detected", "Error", "Analyzing...", "No gesture detected"]:
#         return None
    
#     gesture_text_upper = gesture_text.upper()
    
#     # For alphabets and common signs
#     if len(gesture_text_upper) == 1 and gesture_text_upper.isalpha():
#         return gesture_text_upper.lower()
    
#     # ISL specific mappings
#     if target_lang == "isl":
#         isl_mappings = {
#             "hello": "namaste",
#             "thank you": "dhanyavad",
#             "please": "kripaya",
#             "yes": "haan",
#             "no": "nahi",
#             "sorry": "ksama",
#             "help": "madad"
#         }
#         if gesture_text.lower() in isl_mappings:
#             return isl_mappings[gesture_text.lower()]
    
#     return gesture_text.lower()

# def create_combined_video(gesture_sequence, target_language):
#     """Create a combined video from multiple gestures - REPLACE previous"""
#     if not gesture_sequence:
#         return None
    
#     # Use fixed filename to REPLACE previous video
#     video_filename = "latest_combined.mp4"
#     video_path = os.path.join("static", video_filename)
    
#     # Remove previous video if exists (this ensures replacement)
#     if os.path.exists(video_path):
#         try:
#             os.remove(video_path)
#             print(f"🗑️ Removed previous combined video to make space for new one")
#         except Exception as e:
#             print(f"⚠️ Could not remove previous video: {e}")
    
#     success = merge_signs(gesture_sequence, target_language, video_path)
    
#     if success:
#         return {
#             'filename': video_filename,
#             'path': video_path,
#             'timestamp': int(time.time() * 1000),
#             'gestures': gesture_sequence,
#             'count': len(gesture_sequence),
#             'source_lang': source_language,
#             'target_lang': target_language
#         }
#     return None

# def init_bidirectional_recognition(source_lang="asl", target_lang="bsl"):
#     """Initialize BIDIRECTIONAL translation"""
#     global bidirectional_recognizer, bidirectional_camera, is_bidirectional_running
#     global source_language, target_language, gesture_buffer
    
#     print(f"🔧 [BIDIRECTIONAL] Initializing: {source_lang.upper()} → {target_lang.upper()}...")
#     source_language = source_lang
#     target_language = target_lang
    
#     try:
#         if bidirectional_camera is not None:
#             print("🔄 [BIDIRECTIONAL] Releasing existing camera...")
#             try:
#                 bidirectional_camera.release()
#             except:
#                 pass
#             time.sleep(1)
#             bidirectional_camera = None
        
#         if bidirectional_recognizer is not None:
#             try:
#                 del bidirectional_recognizer
#             except:
#                 pass
#             bidirectional_recognizer = None
        
#         from gesture_recognition import GestureRecognizer
#         bidirectional_recognizer = GestureRecognizer(language=source_lang)
        
#         print("📷 [BIDIRECTIONAL] Opening camera...")
#         bidirectional_camera = cv2.VideoCapture(0, cv2.CAP_DSHOW)
        
#         if not bidirectional_camera.isOpened():
#             print("❌ [BIDIRECTIONAL] Failed with DirectShow, trying default...")
#             bidirectional_camera = cv2.VideoCapture(0)
            
#         if not bidirectional_camera.isOpened():
#             print("❌ [BIDIRECTIONAL] Failed to open camera")
#             return False
            
#         bidirectional_camera.set(cv2.CAP_PROP_FRAME_WIDTH, 640)
#         bidirectional_camera.set(cv2.CAP_PROP_FRAME_HEIGHT, 480)
#         bidirectional_camera.set(cv2.CAP_PROP_BUFFERSIZE, 1)
        
#         ret, frame = bidirectional_camera.read()
#         if not ret:
#             print("❌ [BIDIRECTIONAL] Failed to read from camera")
#             bidirectional_camera.release()
#             bidirectional_camera = None
#             return False
        
#         is_bidirectional_running = True
#         print(f"✅ [BIDIRECTIONAL] Translation initialized")
        
#         global bidirectional_text, translated_video_queue, current_translated_video, gesture_buffer
#         bidirectional_text = ""
#         translated_video_queue = []
#         current_translated_video = None
#         gesture_buffer = []  # Reset gesture buffer
        
#         thread = threading.Thread(target=process_bidirectional_frames, daemon=True)
#         thread.start()
        
#         return True
        
#     except Exception as e:
#         print(f"❌ [BIDIRECTIONAL] Failed to initialize: {e}")
#         if bidirectional_camera:
#             bidirectional_camera.release()
#         bidirectional_camera = None
#         is_bidirectional_running = False
#         return False

# def process_bidirectional_frames():
#     """Process frames for BIDIRECTIONAL translation"""
#     global bidirectional_frame, bidirectional_gesture, bidirectional_text
#     global last_bidirectional_time, translated_video_queue, current_translated_video, gesture_buffer
    
#     print(f"🎥 [BIDIRECTIONAL] Starting processing: {source_language.upper()} → {target_language.upper()}...")
    
#     while is_bidirectional_running:
#         try:
#             if not bidirectional_camera or not bidirectional_camera.isOpened():
#                 time.sleep(0.1)
#                 continue
            
#             ret, frame = bidirectional_camera.read()
#             if not ret:
#                 time.sleep(0.1)
#                 continue
            
#             frame = cv2.flip(frame, 1)
            
#             if bidirectional_recognizer:
#                 try:
#                     processed_frame, detected_gesture = bidirectional_recognizer.recognize_gesture(frame)
#                     bidirectional_gesture = detected_gesture
                    
#                     current_time = time.time()
#                     if (current_time - last_bidirectional_time > 2.0 and
#                         detected_gesture not in ["No hand detected", "Unknown", "Hand detected", "Error", "Analyzing...", "No gesture detected"]):
                        
#                         bidirectional_text += detected_gesture + " "
#                         last_bidirectional_time = current_time
                        
#                         # Translate the gesture
#                         translated_gesture = translate_gesture_to_language(
#                             detected_gesture, 
#                             source_language, 
#                             target_language
#                         )
                        
#                         if translated_gesture:
#                             # Add to gesture buffer
#                             gesture_buffer.append(translated_gesture)
#                             print(f"📝 [BIDIRECTIONAL] Added to buffer: {detected_gesture} → {translated_gesture} (Buffer: {len(gesture_buffer)}/{COMBINE_AFTER_GESTURES})")
                            
#                             # Check if we have enough gestures to combine
#                             if len(gesture_buffer) >= COMBINE_AFTER_GESTURES:
#                                 print(f"🎬 [BIDIRECTIONAL] Creating LARGE combined video with {len(gesture_buffer)} gestures...")
                                
#                                 # Create combined video (will REPLACE previous)
#                                 combined_video = create_combined_video(gesture_buffer, target_language)
                                
#                                 if combined_video:
#                                     with video_queue_lock:
#                                         # REPLACE the queue with only the latest video
#                                         translated_video_queue = [combined_video]
#                                         current_translated_video = combined_video
                                    
#                                     print(f"✅ [BIDIRECTIONAL] Created LARGE combined video: {combined_video['filename']}")
#                                     print(f"   ↳ REPLACED previous video with new one")
#                                     print(f"   ↳ Gestures: {', '.join(gesture_buffer)}")
                                    
#                                     # Clear buffer after creating combined video
#                                     gesture_buffer = []
#                                 else:
#                                     print(f"❌ [BIDIRECTIONAL] Failed to create combined video")
                    
#                     # Display buffer status on frame
#                     height, width = processed_frame.shape[:2]
#                     overlay = processed_frame.copy()
#                     cv2.rectangle(overlay, (10, 10), (width - 10, 160), (0, 0, 0), -1)
#                     cv2.rectangle(overlay, (10, height - 60), (width - 10, height - 10), (0, 0, 0), -1)
#                     processed_frame = cv2.addWeighted(processed_frame, 0.7, overlay, 0.3, 0)
                    
#                     cv2.putText(processed_frame, f"Mode: Bidirectional Translation", 
#                                (20, 30), cv2.FONT_HERSHEY_SIMPLEX, 0.6, (255, 255, 0), 2)
#                     cv2.putText(processed_frame, f"Input: {source_language.upper()}", 
#                                (20, 60), cv2.FONT_HERSHEY_SIMPLEX, 0.6, (0, 255, 255), 2)
#                     cv2.putText(processed_frame, f"Output: {target_language.upper()}", 
#                                (20, 90), cv2.FONT_HERSHEY_SIMPLEX, 0.6, (255, 0, 255), 2)
#                     cv2.putText(processed_frame, f"Gesture: {bidirectional_gesture}", 
#                                (20, 120), cv2.FONT_HERSHEY_SIMPLEX, 0.6, (0, 255, 0), 2)
#                     cv2.putText(processed_frame, f"Buffer: {len(gesture_buffer)}/{COMBINE_AFTER_GESTURES}", 
#                                (20, 150), cv2.FONT_HERSHEY_SIMPLEX, 0.6, (255, 255, 255), 2)
#                     cv2.putText(processed_frame, "Hold gesture for 2 seconds", 
#                                (20, height - 30), cv2.FONT_HERSHEY_SIMPLEX, 0.4, (255, 255, 0), 1)
                    
#                     with bidirectional_frame_lock:
#                         bidirectional_frame = processed_frame.copy()
                        
#                 except Exception as e:
#                     print(f"❌ [BIDIRECTIONAL] Processing error: {e}")
#                     with bidirectional_frame_lock:
#                         bidirectional_frame = frame.copy()
#             else:
#                 with bidirectional_frame_lock:
#                     bidirectional_frame = frame.copy()
            
#         except Exception as e:
#             print(f"❌ [BIDIRECTIONAL] Frame error: {e}")
#             time.sleep(0.1)
    
#     print("🛑 [BIDIRECTIONAL] Processing stopped")

# def generate_bidirectional_frames():
#     """Generate frames for BIDIRECTIONAL streaming"""
#     global is_bidirectional_streaming
    
#     if is_bidirectional_streaming:
#         print("⚠️ [BIDIRECTIONAL] Already streaming")
#         return
    
#     is_bidirectional_streaming = True
#     print("📡 [BIDIRECTIONAL] Starting stream...")
    
#     try:
#         while is_bidirectional_running:
#             with bidirectional_frame_lock:
#                 if bidirectional_frame is None:
#                     time.sleep(0.1)
#                     continue
#                 frame = bidirectional_frame.copy()
            
#             ret, buffer = cv2.imencode('.jpg', frame, [cv2.IMWRITE_JPEG_QUALITY, 85])
#             if not ret:
#                 continue
            
#             yield (b'--frame\r\n'
#                    b'Content-Type: image/jpeg\r\n\r\n' + buffer.tobytes() + b'\r\n')
            
#             time.sleep(0.033)
#     except Exception as e:
#         print(f"❌ [BIDIRECTIONAL] Stream error: {e}")
#     finally:
#         is_bidirectional_streaming = False
#         print("📡 [BIDIRECTIONAL] Stream ended")

# def stop_bidirectional_recognition():
#     """Stop BIDIRECTIONAL translation"""
#     global is_bidirectional_running, bidirectional_camera, bidirectional_frame, bidirectional_recognizer
#     global gesture_buffer
    
#     print("🔄 [BIDIRECTIONAL] Stopping...")
#     is_bidirectional_running = False
#     time.sleep(1)
    
#     if bidirectional_camera:
#         try:
#             bidirectional_camera.release()
#             print("✅ [BIDIRECTIONAL] Camera released")
#         except Exception as e:
#             print(f"❌ [BIDIRECTIONAL] Error releasing camera: {e}")
#         bidirectional_camera = None
    
#     if bidirectional_recognizer:
#         try:
#             del bidirectional_recognizer
#             print("✅ [BIDIRECTIONAL] Recognizer cleaned up")
#         except Exception as e:
#             print(f"❌ [BIDIRECTIONAL] Error cleaning up: {e}")
#         bidirectional_recognizer = None
    
#     bidirectional_frame = None
#     gesture_buffer = []  # Clear buffer
#     cv2.destroyAllWindows()
#     print("✅ [BIDIRECTIONAL] Stopped")

# # ==================== VIDEO CALL RECOGNITION ====================

# def init_call_recognition(language="asl", session_id="default"):
#     """Initialize VIDEO CALL sign recognition"""
#     global call_recognizer, call_camera, is_call_running, call_language, call_session_gestures
    
#     print(f"🔧 [CALL] Initializing {language.upper()} recognition for session {session_id}...")
#     call_language = language
    
#     try:
#         if call_camera is not None:
#             print("🔄 [CALL] Releasing existing camera...")
#             try:
#                 call_camera.release()
#             except:
#                 pass
#             time.sleep(1)
#             call_camera = None
        
#         if call_recognizer is not None:
#             try:
#                 del call_recognizer
#             except:
#                 pass
#             call_recognizer = None
        
#         from gesture_recognition import GestureRecognizer
#         call_recognizer = GestureRecognizer(language=language)
        
#         print("📷 [CALL] Opening camera...")
#         call_camera = cv2.VideoCapture(0, cv2.CAP_DSHOW)
        
#         if not call_camera.isOpened():
#             print("❌ [CALL] Failed with DirectShow, trying default...")
#             call_camera = cv2.VideoCapture(0)
            
#         if not call_camera.isOpened():
#             print("❌ [CALL] Failed to open camera")
#             return False
            
#         call_camera.set(cv2.CAP_PROP_FRAME_WIDTH, 640)
#         call_camera.set(cv2.CAP_PROP_FRAME_HEIGHT, 480)
#         call_camera.set(cv2.CAP_PROP_BUFFERSIZE, 1)
        
#         ret, frame = call_camera.read()
#         if not ret:
#             print("❌ [CALL] Failed to read from camera")
#             call_camera.release()
#             call_camera = None
#             return False
        
#         is_call_running = True
#         print(f"✅ [CALL] {language.upper()} recognition initialized")
        
#         global call_sentence
#         call_sentence = ""
#         call_session_gestures = []
        
#         thread = threading.Thread(target=process_call_frames, daemon=True)
#         thread.start()
        
#         return True
        
#     except Exception as e:
#         print(f"❌ [CALL] Failed to initialize: {e}")
#         if call_camera:
#             call_camera.release()
#         call_camera = None
#         is_call_running = False
#         return False

# def process_call_frames():
#     """Process frames for VIDEO CALL recognition"""
#     global call_frame, call_gesture, call_sentence, call_language
#     global last_call_time, call_session_gestures
    
#     print(f"🎥 [CALL] Starting frame processing...")
    
#     while is_call_running:
#         try:
#             if not call_camera or not call_camera.isOpened():
#                 time.sleep(0.1)
#                 continue
            
#             ret, frame = call_camera.read()
#             if not ret:
#                 time.sleep(0.1)
#                 continue
            
#             frame = cv2.flip(frame, 1)
            
#             if call_recognizer:
#                 try:
#                     processed_frame, detected_gesture = call_recognizer.recognize_gesture(frame)
#                     call_gesture = detected_gesture
                    
#                     current_time = time.time()
#                     if (current_time - last_call_time > 2.0 and
#                         detected_gesture not in ["No hand detected", "Unknown", "Hand detected", "Error", "Analyzing...", "No gesture detected"]):
#                         call_sentence += detected_gesture + " "
#                         call_session_gestures.append(detected_gesture)
#                         last_call_time = current_time
#                         print(f"📝 [CALL] Added: {detected_gesture}")
                    
#                     # Add UI overlay for call mode
#                     height, width = processed_frame.shape[:2]
#                     overlay = processed_frame.copy()
#                     cv2.rectangle(overlay, (10, 10), (width - 10, 120), (0, 0, 0), -1)
#                     cv2.rectangle(overlay, (10, height - 60), (width - 10, height - 10), (0, 0, 0), -1)
#                     processed_frame = cv2.addWeighted(processed_frame, 0.7, overlay, 0.3, 0)
                    
#                     cv2.putText(processed_frame, f"Mode: Video Call - {call_language.upper()}", 
#                                (20, 30), cv2.FONT_HERSHEY_SIMPLEX, 0.6, (255, 255, 0), 2)
#                     cv2.putText(processed_frame, f"Gesture: {call_gesture}", 
#                                (20, 60), cv2.FONT_HERSHEY_SIMPLEX, 0.6, (0, 255, 0), 2)
#                     cv2.putText(processed_frame, f"Text: {call_sentence.strip()}", 
#                                (20, 90), cv2.FONT_HERSHEY_SIMPLEX, 0.5, (255, 255, 255), 1)
#                     cv2.putText(processed_frame, "Hold gesture for 2 seconds", 
#                                (20, height - 30), cv2.FONT_HERSHEY_SIMPLEX, 0.4, (255, 255, 0), 1)
                    
#                     with call_frame_lock:
#                         call_frame = processed_frame.copy()
                        
#                 except Exception as e:
#                     print(f"❌ [CALL] Processing error: {e}")
#                     with call_frame_lock:
#                         call_frame = frame.copy()
#             else:
#                 with call_frame_lock:
#                     call_frame = frame.copy()
            
#         except Exception as e:
#             print(f"❌ [CALL] Frame error: {e}")
#             time.sleep(0.1)
    
#     print("🛑 [CALL] Frame processing stopped")

# def generate_call_frames():
#     """Generate frames for VIDEO CALL streaming"""
#     print("📡 [CALL] Starting call stream...")
    
#     try:
#         while is_call_running:
#             with call_frame_lock:
#                 if call_frame is None:
#                     time.sleep(0.1)
#                     continue
#                 frame = call_frame.copy()
            
#             ret, buffer = cv2.imencode('.jpg', frame, [cv2.IMWRITE_JPEG_QUALITY, 85])
#             if not ret:
#                 continue
            
#             yield (b'--frame\r\n'
#                    b'Content-Type: image/jpeg\r\n\r\n' + buffer.tobytes() + b'\r\n')
            
#             time.sleep(0.033)
#     except Exception as e:
#         print(f"❌ [CALL] Stream error: {e}")

# def stop_call_recognition():
#     """Stop VIDEO CALL recognition"""
#     global is_call_running, call_camera, call_frame, call_recognizer, call_session_gestures
    
#     print("🔄 [CALL] Stopping recognition...")
#     is_call_running = False
#     time.sleep(1)
    
#     if call_camera:
#         try:
#             call_camera.release()
#             print("✅ [CALL] Camera released")
#         except Exception as e:
#             print(f"❌ [CALL] Error releasing camera: {e}")
#         call_camera = None
    
#     if call_recognizer:
#         try:
#             del call_recognizer
#             print("✅ [CALL] Recognizer cleaned up")
#         except Exception as e:
#             print(f"❌ [CALL] Error cleaning up: {e}")
#         call_recognizer = None
    
#     call_frame = None
#     call_session_gestures = []
#     cv2.destroyAllWindows()
#     print("✅ [CALL] Stopped")

# # ==================== FLASK ROUTES ====================

# # ===== TEXT TO SIGN ROUTES =====
# @app.route('/translate', methods=['POST'])
# def translate_text():
#     try:
#         data = request.json
#         text = data.get('text', '').strip()
#         language = data.get('language', 'asl')
#         sender = data.get('sender', 'caller')  # Add sender parameter
        
#         if not text:
#             return jsonify({'success': False, 'error': 'No text provided'})
        
#         if language not in SIGN_LANGUAGES:
#             language = DEFAULT_LANGUAGE
        
#         # Use sender-specific filename to avoid conflicts
#         if sender == 'caller':
#             output_filename = "caller_video.mp4"
#         else:
#             output_filename = "answerer_video.mp4"
            
#         output_path = os.path.join("static", output_filename)
        
#         # Remove previous video if exists
#         if os.path.exists(output_path):
#             try:
#                 os.remove(output_path)
#                 print(f"🗑️ Removed previous {sender} video")
#             except Exception as e:
#                 print(f"⚠️ Could not remove previous video: {e}")
        
#         success = text_to_sign(text, language, output_path)
        
#         if success and os.path.exists(output_path):
#             return jsonify({
#                 'success': True,
#                 'message': f'Video created for: {text}',
#                 'video_url': f'/api/session/get_video/{output_filename}',
#                 'video_filename': output_filename
#             })
#         else:
#             return jsonify({'success': False, 'error': 'Could not generate video'})
#     except Exception as e:
#         return jsonify({'success': False, 'error': str(e)})

# # New route for text-to-sign video
# @app.route('/video/text_to_sign')
# def serve_text_to_sign_video():
#     video_path = os.path.join("static", "latest_text_to_sign.mp4")
#     if os.path.exists(video_path):
#         print(f"🎬 Serving text-to-sign video: {video_path}")
#         return send_file(video_path, as_attachment=False, mimetype='video/mp4')
#     else:
#         print(f"❌ Text-to-sign video not found: {video_path}")
#         return jsonify({'error': 'Video not found'}), 404

# # Updated route for bidirectional video
# @app.route('/video/bidirectional')
# def serve_bidirectional_video():
#     video_path = os.path.join("static", "latest_combined.mp4")
#     if os.path.exists(video_path):
#         print(f"🎬 Serving bidirectional video: {video_path}")
#         return send_file(video_path, as_attachment=False, mimetype='video/mp4')
#     else:
#         print(f"❌ Bidirectional video not found: {video_path}")
#         return jsonify({'error': 'Video not found'}), 404

# # ===== VIDEO CALL ROUTES =====

# @app.route('/api/call/start_recognition', methods=['POST'])
# def start_call_recognition():
#     """Start sign recognition for video call"""
#     try:
#         data = request.json
#         language = data.get('language', 'asl')
#         session_id = data.get('session_id', 'default')
        
#         if language not in ['asl', 'bsl', 'isl']:
#             language = 'asl'
        
#         success = init_call_recognition(language, session_id)
        
#         if success:
#             return jsonify({
#                 'success': True,
#                 'message': f'Call recognition started for {language.upper()}',
#                 'language': language.upper(),
#                 'session_id': session_id
#             })
#         else:
#             return jsonify({'success': False, 'error': 'Failed to start recognition'})
            
#     except Exception as e:
#         return jsonify({'success': False, 'error': str(e)})

# @app.route('/api/call/stop_recognition', methods=['POST'])
# def stop_call_recognition_route():
#     """Stop sign recognition for video call"""
#     try:
#         stop_call_recognition()
#         return jsonify({'success': True, 'message': 'Call recognition stopped'})
#     except Exception as e:
#         return jsonify({'success': False, 'error': str(e)})

# @app.route('/api/call/get_recognized_text', methods=['GET'])
# def get_call_recognized_text():
#     """Get currently recognized text from video call"""
#     try:
#         return jsonify({
#             'success': True,
#             'text': call_sentence.strip(),
#             'current_gesture': call_gesture,
#             'gesture_count': len(call_session_gestures),
#             'running': is_call_running,
#             'language': call_language.upper()
#         })
#     except Exception as e:
#         return jsonify({'success': False, 'error': str(e)})

# @app.route('/api/call/translate_text', methods=['POST'])
# def call_translate_text():
#     """Translate text to sign language video for video call"""
#     try:
#         data = request.json
#         text = data.get('text', '').strip()
#         language = data.get('language', 'asl')
#         session_id = data.get('session_id', 'default')
        
#         if not text:
#             return jsonify({'success': False, 'error': 'No text provided'})
        
#         if language not in SIGN_LANGUAGES:
#             language = DEFAULT_LANGUAGE
        
#         # Create unique filename for this call session
#         output_filename = f"call_{session_id}.mp4"
#         output_path = os.path.join("static", output_filename)
        
#         # Remove previous video if exists
#         if os.path.exists(output_path):
#             try:
#                 os.remove(output_path)
#             except Exception as e:
#                 print(f"⚠️ Could not remove previous video: {e}")
        
#         success = text_to_sign(text, language, output_path)
        
#         if success and os.path.exists(output_path):
#             return jsonify({
#                 'success': True,
#                 'video_url': f'/api/session/get_video/{output_filename}?t={int(time.time() * 1000)}',
#                 'message': f'Video created for: {text}',
#                 'filename': output_filename
#             })
#         else:
#             return jsonify({'success': False, 'error': 'Could not generate video'})
            
#     except Exception as e:
#         return jsonify({'success': False, 'error': str(e)})

# @app.route('/api/call/feed')
# def call_feed():
#     """Video feed for call recognition"""
#     if not is_call_running:
#         return jsonify({'error': 'Call recognition not running'}), 400
#     return Response(generate_call_frames(), 
#                    mimetype='multipart/x-mixed-replace; boundary=frame')

# @app.route('/api/call/clear_text', methods=['POST'])
# def clear_call_text():
#     """Clear the recognized text for video call"""
#     global call_sentence, call_session_gestures
#     call_sentence = ""
#     call_session_gestures = []
#     return jsonify({'success': True, 'message': 'Call text cleared'})

# # ===== BIDIRECTIONAL TRANSLATION ROUTES =====
# @app.route('/start_bidirectional')
# def start_bidirectional():
#     global bidirectional_text, translated_video_queue, current_translated_video, gesture_buffer
#     try:
#         source = request.args.get('source', 'asl')
#         target = request.args.get('target', 'bsl')
        
#         if source not in ['asl', 'bsl', 'isl']:
#             source = 'asl'
#         if target not in ['asl', 'bsl', 'isl']:
#             target = 'bsl'
            
#         print(f"🔄 [BIDIRECTIONAL] Starting: {source.upper()} → {target.upper()}...")
        
#         stop_bidirectional_recognition()
#         time.sleep(2)
        
#         success = init_bidirectional_recognition(source, target)
#         if success:
#             bidirectional_text = ""
#             translated_video_queue = []
#             current_translated_video = None
#             gesture_buffer = []
#             return jsonify({
#                 'success': True, 
#                 'message': f'Translation started: {source.upper()} → {target.upper()}',
#                 'source': source.upper(),
#                 'target': target.upper()
#             })
#         else:
#             return jsonify({'success': False, 'error': 'Failed to start translation'})
#     except Exception as e:
#         return jsonify({'success': False, 'error': str(e)})

# @app.route('/stop_bidirectional')
# def stop_bidirectional():
#     stop_bidirectional_recognition()
#     return jsonify({'success': True, 'message': 'Translation stopped'})

# @app.route('/bidirectional_feed')
# def bidirectional_feed():
#     if not is_bidirectional_running:
#         return jsonify({'error': 'Translation not running'}), 400
#     return Response(generate_bidirectional_frames(), 
#                    mimetype='multipart/x-mixed-replace; boundary=frame')

# @app.route('/get_bidirectional_data')
# def get_bidirectional_data():
#     with video_queue_lock:
#         latest_video = current_translated_video.copy() if current_translated_video else None
    
#     # Check if latest combined video exists
#     latest_video_path = os.path.join("static", "latest_combined.mp4")
#     has_latest_video = os.path.exists(latest_video_path)
    
#     return jsonify({
#         'current_gesture': bidirectional_gesture,
#         'text': bidirectional_text.strip(),
#         'running': is_bidirectional_running,
#         'source_language': source_language.upper(),
#         'target_language': target_language.upper(),
#         'latest_video': latest_video,
#         'has_combined_video': has_latest_video,
#         'video_count': len(translated_video_queue),
#         'buffer_count': len(gesture_buffer),
#         'buffer_max': COMBINE_AFTER_GESTURES
#     })

# @app.route('/clear_bidirectional')
# def clear_bidirectional():
#     global bidirectional_text, gesture_buffer
#     bidirectional_text = ""
#     gesture_buffer = []  # Clear buffer when clearing text
#     return jsonify({'success': True, 'message': 'Translation text and buffer cleared'})

# @app.route('/get_translated_videos')
# def get_translated_videos():
#     """Get list of all translated videos"""
#     with video_queue_lock:
#         videos = translated_video_queue.copy()
    
#     # Check if latest combined video exists
#     latest_video_path = os.path.join("static", "latest_combined.mp4")
#     has_latest_video = os.path.exists(latest_video_path)
    
#     return jsonify({
#         'success': True,
#         'videos': videos,
#         'has_latest_video': has_latest_video,
#         'buffer_count': len(gesture_buffer),
#         'buffer_max': COMBINE_AFTER_GESTURES
#     })

# # ===== DEBUG ROUTE =====
# @app.route('/debug')
# def debug_info():
#     # Check if latest videos exist
#     text_to_sign_exists = os.path.exists(os.path.join("static", "latest_text_to_sign.mp4"))
#     bidirectional_exists = os.path.exists(os.path.join("static", "latest_combined.mp4"))
#     caller_video_exists = os.path.exists(os.path.join("static", "caller_video.mp4"))
#     answerer_video_exists = os.path.exists(os.path.join("static", "answerer_video.mp4"))
    
#     return jsonify({
#         'text_to_sign': {
#             'languages': list(SIGN_LANGUAGES.keys()),
#             'has_latest_video': text_to_sign_exists,
#             'video_path': 'latest_text_to_sign.mp4',
#             'caller_video': caller_video_exists,
#             'answerer_video': answerer_video_exists
#         },
#         'bidirectional': {
#             'source': source_language,
#             'target': target_language,
#             'status': 'running' if is_bidirectional_running else 'stopped',
#             'text': bidirectional_text,
#             'streaming': is_bidirectional_streaming,
#             'video_count': len(translated_video_queue),
#             'has_latest_video': bidirectional_exists,
#             'video_path': 'latest_combined.mp4',
#             'buffer_count': len(gesture_buffer),
#             'buffer_max': COMBINE_AFTER_GESTURES
#         },
#         'video_call': {
#             'status': 'running' if is_call_running else 'stopped',
#             'language': call_language,
#             'sentence': call_sentence,
#             'gesture_count': len(call_session_gestures)
#         },
#         'session': {
#             'caller': session_data['caller'],
#             'answerer': session_data['answerer'],
#             'call_active': session_data['call_active'],
#             'mode': session_data['mode'],
#             'language': session_data['language'],
#             'message_count': len(session_data['messages']),
#             'caller_text': session_data['caller_text'],
#             'answerer_text': session_data['answerer_text'],
#             'last_video_filename': session_data['last_video_filename'],
#             'last_video_sender': session_data['last_video_sender'],
#             'call_start_time': session_data['call_start_time'],
#             'participants_online': session_data['participants_online']
#         }
#     })

# if __name__ == '__main__':
#     os.makedirs("static", exist_ok=True)
    
#     print("🚀 Starting Complete Sign Language Translation App...")
#     print("\n📁 Available Sign Languages:")
#     for lang in SIGN_LANGUAGES:
#         signs = get_words_in_database(lang)
#         print(f"   - {lang.upper()}: {len(signs)} signs")
    
#     print(f"\n🔄 Bidirectional Translation: Combines videos every {COMBINE_AFTER_GESTURES} gestures")
#     print("🎬 Video Features:")
#     print("   - EXTRA LARGE output frames (500px height)")
#     print("   - Latest videos REPLACE previous ones")
#     print("   - High quality encoding (3000k bitrate)")
#     print("   - Separate caller/answerer video files")
#     print("   - Automatic session cleanup (every 5 minutes)")
#     print("\n🌐 Server starting on http://localhost:5001")
#     print("\n✨ Features:")
#     print("   1️⃣  Text to Sign - Convert text to LARGE sign language videos")
#     print("   2️⃣  Bidirectional Translation - Sign in one language → COMBINED video in another")
#     print("   3️⃣  Video Call - Real-time video calls with translation")
#     print("   4️⃣  Session Management - Multi-user call sessions with video tracking")
#     print("   5️⃣  Enhanced session features - Online status, call duration, reconnection support")
#     print("\n   Supported Languages: ASL, BSL, ISL (with 2-hand detection for BSL & ISL)")
#     print("\n" + "="*60)
    
#     app.run(host='0.0.0.0', port=5001, debug=True, threaded=True)


# v20
# from flask import Flask, render_template, request, jsonify, send_file, Response
# import sys
# import os
# import nltk
# import re
# import cv2
# import time
# import threading
# from nltk.tokenize import word_tokenize
# from difflib import SequenceMatcher
# from moviepy.editor import VideoFileClip, concatenate_videoclips

# sys.path.append(os.path.dirname(__file__))

# app = Flask(__name__)

# try:
#     nltk.data.find("tokenizers/punkt")
# except LookupError:
#     nltk.download("punkt")

# # CONSTANTS
# BASE_DIR = os.path.dirname(os.path.abspath(__file__))
# SIGN_LANGUAGES = {
#     "asl": "signs",
#     "bsl": "signs_bsl", 
#     "isl": "signs_isl"
# }
# DEFAULT_LANGUAGE = "asl"
# SIMILARITY_RATIO = 0.9

# # Global variables for VIDEO CALL recognition
# call_recognizer = None
# call_camera = None
# is_call_running = False
# call_gesture = "No gesture detected"
# call_sentence = ""
# last_call_time = time.time()
# call_frame = None
# call_frame_lock = threading.Lock()
# call_language = "asl"
# call_session_gestures = []

# # Global variables for BIDIRECTIONAL translation
# bidirectional_recognizer = None
# bidirectional_camera = None
# is_bidirectional_running = False
# bidirectional_gesture = "No gesture detected"
# bidirectional_text = ""
# last_bidirectional_time = time.time()
# bidirectional_frame = None
# bidirectional_frame_lock = threading.Lock()
# is_bidirectional_streaming = False
# source_language = "asl"
# target_language = "bsl"
# translated_video_queue = []  # Queue to store generated videos
# current_translated_video = None
# video_queue_lock = threading.Lock()
# gesture_buffer = []  # Buffer to store gestures for combined video
# COMBINE_AFTER_GESTURES = 7  # Combine videos after 7 gestures

# # ==================== SESSION MANAGEMENT ====================

# # Enhanced session variables with bidirectional mode support
# session_data = {
#     'caller': None,
#     'answerer': None,
#     'call_active': False,
#     'mode': 'text-to-sign',
#     'language': 'asl',
#     'caller_language': 'asl',  # For bidirectional mode
#     'answerer_language': 'bsl',  # For bidirectional mode
#     'messages': [],
#     'caller_text': '',
#     'answerer_text': '',
#     'last_video_filename': None,
#     'last_video_sender': None,
#     'call_start_time': None,
#     'participants_online': {
#         'caller': False,
#         'answerer': False
#     }
# }

# # Session cleanup thread
# def session_cleanup_worker():
#     """Background thread to clean up old sessions and videos"""
#     while True:
#         try:
#             # Clean up old video files (older than 1 hour)
#             static_dir = "static"
#             if os.path.exists(static_dir):
#                 for filename in os.listdir(static_dir):
#                     if filename.endswith('.mp4'):
#                         file_path = os.path.join(static_dir, filename)
#                         # Skip latest files
#                         if filename not in ['latest_text_to_sign.mp4', 'latest_combined.mp4', 
#                                           'caller_video.mp4', 'answerer_video.mp4',
#                                           'caller_bidirectional.mp4', 'answerer_bidirectional.mp4']:
#                             file_age = time.time() - os.path.getctime(file_path)
#                             if file_age > 3600:  # 1 hour
#                                 try:
#                                     os.remove(file_path)
#                                     print(f"🧹 Cleaned up old video: {filename}")
#                                 except Exception as e:
#                                     print(f"⚠️ Could not clean up {filename}: {e}")
            
#             # Clean up old messages (keep only last 100)
#             if len(session_data['messages']) > 100:
#                 session_data['messages'] = session_data['messages'][-100:]
                
#         except Exception as e:
#             print(f"❌ Session cleanup error: {e}")
        
#         time.sleep(300)  # Run every 5 minutes

# # Start cleanup thread
# cleanup_thread = threading.Thread(target=session_cleanup_worker, daemon=True)
# cleanup_thread.start()

# @app.route('/')
# def index():
#     return render_template('index.html')

# @app.route('/caller')
# def caller():
#     return render_template('caller.html')

# @app.route('/answerer')
# def answerer():
#     return render_template('answerer.html')

# @app.route('/api/session/join', methods=['POST'])
# def join_session():
#     try:
#         data = request.json
#         device_id = data.get('device_id')
#         role = data.get('role')  # Optional: allow specifying role
        
#         if not session_data['caller']:
#             # First person becomes caller
#             session_data['caller'] = device_id
#             session_data['participants_online']['caller'] = True
#             return jsonify({
#                 'success': True,
#                 'role': 'caller',
#                 'message': 'You are the caller',
#                 'session_id': device_id
#             })
#         elif not session_data['answerer']:
#             # Second person becomes answerer
#             session_data['answerer'] = device_id
#             session_data['participants_online']['answerer'] = True
#             return jsonify({
#                 'success': True,
#                 'role': 'answerer', 
#                 'message': 'You are the answerer',
#                 'session_id': device_id
#             })
#         else:
#             # Check if it's a reconnection
#             if device_id == session_data['caller']:
#                 session_data['participants_online']['caller'] = True
#                 return jsonify({
#                     'success': True,
#                     'role': 'caller',
#                     'message': 'Reconnected as caller',
#                     'session_id': device_id
#                 })
#             elif device_id == session_data['answerer']:
#                 session_data['participants_online']['answerer'] = True
#                 return jsonify({
#                     'success': True,
#                     'role': 'answerer',
#                     'message': 'Reconnected as answerer',
#                     'session_id': device_id
#                 })
#             else:
#                 return jsonify({
#                     'success': False,
#                     'error': 'Session is full (2 participants maximum)'
#                 })
            
#     except Exception as e:
#         return jsonify({'success': False, 'error': str(e)})

# @app.route('/api/session/start_call', methods=['POST'])
# def start_call():
#     try:
#         data = request.json
#         session_data['call_active'] = True
#         session_data['mode'] = data.get('mode', 'text-to-sign')
#         session_data['language'] = data.get('language', 'asl')
#         session_data['caller_language'] = data.get('caller_language', 'asl')
#         session_data['answerer_language'] = data.get('answerer_language', 'bsl')
#         session_data['messages'] = []
#         session_data['caller_text'] = ''
#         session_data['answerer_text'] = ''
#         session_data['last_video_filename'] = None
#         session_data['last_video_sender'] = None
#         session_data['call_start_time'] = time.time()
        
#         # Add call start message
#         start_message = {
#             'from': 'system',
#             'type': 'system',
#             'content': 'Call started',
#             'timestamp': session_data['call_start_time']
#         }
#         session_data['messages'].append(start_message)
        
#         return jsonify({
#             'success': True,
#             'message': 'Call started',
#             'call_start_time': session_data['call_start_time'],
#             'mode': session_data['mode'],
#             'caller_language': session_data['caller_language'],
#             'answerer_language': session_data['answerer_language']
#         })
#     except Exception as e:
#         return jsonify({'success': False, 'error': str(e)})

# @app.route('/api/session/end_call', methods=['POST'])
# def end_call():
#     try:
#         call_duration = None
#         if session_data['call_start_time']:
#             call_duration = time.time() - session_data['call_start_time']
        
#         # Add call end message
#         end_message = {
#             'from': 'system',
#             'type': 'system',
#             'content': f'Call ended. Duration: {int(call_duration)} seconds' if call_duration else 'Call ended',
#             'timestamp': time.time()
#         }
#         session_data['messages'].append(end_message)
        
#         session_data['call_active'] = False
#         session_data['call_start_time'] = None
        
#         return jsonify({
#             'success': True, 
#             'message': 'Call ended',
#             'call_duration': call_duration
#         })
#     except Exception as e:
#         return jsonify({'success': False, 'error': str(e)})

# @app.route('/api/session/join_call', methods=['POST'])
# def join_call():
#     try:
#         data = request.json
#         role = data.get('role')
        
#         if role == 'caller':
#             session_data['participants_online']['caller'] = True
#         elif role == 'answerer':
#             session_data['participants_online']['answerer'] = True
            
#         join_message = {
#             'from': 'system',
#             'type': 'system',
#             'content': f'{role.capitalize()} joined the call',
#             'timestamp': time.time()
#         }
#         session_data['messages'].append(join_message)
        
#         return jsonify({'success': True, 'message': 'Joined call'})
#     except Exception as e:
#         return jsonify({'success': False, 'error': str(e)})

# @app.route('/api/session/leave_call', methods=['POST'])
# def leave_call():
#     try:
#         data = request.json
#         role = data.get('role')
        
#         if role == 'caller':
#             session_data['participants_online']['caller'] = False
#         elif role == 'answerer':
#             session_data['participants_online']['answerer'] = False
            
#         leave_message = {
#             'from': 'system',
#             'type': 'system',
#             'content': f'{role.capitalize()} left the call',
#             'timestamp': time.time()
#         }
#         session_data['messages'].append(leave_message)
        
#         # If both participants leave, end the call
#         if not session_data['participants_online']['caller'] and not session_data['participants_online']['answerer']:
#             session_data['call_active'] = False
#             session_data['call_start_time'] = None
        
#         return jsonify({'success': True, 'message': 'Left call'})
#     except Exception as e:
#         return jsonify({'success': False, 'error': str(e)})

# @app.route('/api/session/send_message', methods=['POST'])
# def send_message():
#     try:
#         data = request.json
#         message = {
#             'from': data.get('from'),
#             'type': data.get('type', 'text'),
#             'content': data.get('content'),
#             'video_url': data.get('video_url'),
#             'video_filename': data.get('video_filename'),
#             'timestamp': time.time()
#         }
#         session_data['messages'].append(message)
        
#         # Keep only last 100 messages
#         if len(session_data['messages']) > 100:
#             session_data['messages'] = session_data['messages'][-100:]
            
#         return jsonify({'success': True, 'message': 'Message sent'})
#     except Exception as e:
#         return jsonify({'success': False, 'error': str(e)})

# @app.route('/api/session/send_video', methods=['POST'])
# def send_video():
#     try:
#         data = request.json
#         from_user = data.get('from')
#         video_url = data.get('video_url')
#         text_content = data.get('text_content', 'Sign language video')
#         video_filename = data.get('video_filename')
        
#         # Extract filename from video URL if not provided
#         if not video_filename and video_url:
#             if 'text_to_sign' in video_url:
#                 filename = "latest_text_to_sign.mp4"
#             elif 'combined' in video_url:
#                 filename = "latest_combined.mp4"
#             else:
#                 filename = video_url.split('/')[-1].split('?')[0]
#             video_filename = filename
        
#         session_data['last_video_filename'] = video_filename
#         session_data['last_video_sender'] = from_user
        
#         message = {
#             'from': from_user,
#             'type': 'video',
#             'content': text_content,
#             'video_filename': video_filename,
#             'timestamp': time.time()
#         }
#         session_data['messages'].append(message)
        
#         return jsonify({
#             'success': True, 
#             'message': 'Video sent',
#             'video_filename': video_filename,
#             'sender': from_user
#         })
#     except Exception as e:
#         return jsonify({'success': False, 'error': str(e)})

# @app.route('/api/session/update_text', methods=['POST'])
# def update_text():
#     try:
#         data = request.json
#         from_user = data.get('from')
#         text = data.get('text', '')
        
#         if from_user == 'caller':
#             session_data['caller_text'] = text
#         else:
#             session_data['answerer_text'] = text
            
#         # Also add as a message if it's meaningful text
#         if text and text not in ['No text recognized yet...', 'Text from your signs will appear here...', 'Text cleared']:
#             message = {
#                 'from': from_user,
#                 'type': 'text',
#                 'content': text,
#                 'timestamp': time.time()
#             }
#             session_data['messages'].append(message)
        
#         return jsonify({'success': True, 'message': 'Text updated'})
#     except Exception as e:
#         return jsonify({'success': False, 'error': str(e)})

# @app.route('/api/session/caller_status')
# def caller_status():
#     try:
#         call_duration = None
#         if session_data['call_start_time']:
#             call_duration = time.time() - session_data['call_start_time']
            
#         return jsonify({
#             'success': True,
#             'call_active': session_data['call_active'],
#             'mode': session_data['mode'],
#             'language': session_data['language'],
#             'caller_language': session_data['caller_language'],
#             'answerer_language': session_data['answerer_language'],
#             'messages': session_data['messages'],
#             'answerer_text': session_data['answerer_text'],
#             'last_video_filename': session_data['last_video_filename'],
#             'last_video_sender': session_data['last_video_sender'],
#             'call_duration': call_duration,
#             'participants_online': session_data['participants_online']
#         })
#     except Exception as e:
#         return jsonify({'success': False, 'error': str(e)})

# @app.route('/api/session/answerer_status')
# def answerer_status():
#     try:
#         call_duration = None
#         if session_data['call_start_time']:
#             call_duration = time.time() - session_data['call_start_time']
            
#         return jsonify({
#             'success': True,
#             'call_active': session_data['call_active'],
#             'mode': session_data['mode'],
#             'language': session_data['language'],
#             'caller_language': session_data['caller_language'],
#             'answerer_language': session_data['answerer_language'],
#             'messages': session_data['messages'],
#             'caller_text': session_data['caller_text'],
#             'last_video_filename': session_data['last_video_filename'],
#             'last_video_sender': session_data['last_video_sender'],
#             'call_duration': call_duration,
#             'participants_online': session_data['participants_online']
#         })
#     except Exception as e:
#         return jsonify({'success': False, 'error': str(e)})

# @app.route('/api/session/get_video/<filename>')
# def get_video_file(filename):
#     """Serve any video file from static directory"""
#     try:
#         # Security check: prevent directory traversal
#         if '..' in filename or filename.startswith('/'):
#             return jsonify({'error': 'Invalid filename'}), 400
            
#         video_path = os.path.join("static", filename)
#         if os.path.exists(video_path):
#             # Add cache busting for videos
#             cache_buster = f"?t={int(time.time())}"
#             return send_file(video_path, as_attachment=False, mimetype='video/mp4')
#         return jsonify({'error': 'Video not found'}), 404
#     except Exception as e:
#         return jsonify({'error': str(e)}), 500

# @app.route('/api/session/reset', methods=['POST'])
# def reset_session():
#     """Reset the entire session (admin function)"""
#     try:
#         global session_data
#         session_data = {
#             'caller': None,
#             'answerer': None,
#             'call_active': False,
#             'mode': 'text-to-sign',
#             'language': 'asl',
#             'caller_language': 'asl',
#             'answerer_language': 'bsl',
#             'messages': [],
#             'caller_text': '',
#             'answerer_text': '',
#             'last_video_filename': None,
#             'last_video_sender': None,
#             'call_start_time': None,
#             'participants_online': {
#                 'caller': False,
#                 'answerer': False
#             }
#         }
#         return jsonify({'success': True, 'message': 'Session reset'})
#     except Exception as e:
#         return jsonify({'success': False, 'error': str(e)})

# # ==================== TEXT TO SIGN ====================

# def get_signs_path(language):
#     folder_name = SIGN_LANGUAGES.get(language, SIGN_LANGUAGES[DEFAULT_LANGUAGE])
#     return os.path.join(BASE_DIR, folder_name)

# def get_words_in_database(language):
#     signs_path = get_signs_path(language)
#     if not os.path.exists(signs_path):
#         return []
#     vids = [f for f in os.listdir(signs_path) if f.endswith(".mp4")]
#     vid_names = [v[:-4].lower() for v in vids]
#     return vid_names

# def similar(a, b):
#     return SequenceMatcher(None, a, b).ratio()

# def find_in_db(w, language):
#     phrase_match = f"{w.replace(' ', '_')}".lower()
#     available_signs = get_words_in_database(language)
#     if phrase_match in available_signs:
#         return phrase_match
#     best_score = -1.0
#     best_vid_name = None
#     for v in available_signs:
#         s = similar(w, v)
#         if s > best_score:
#             best_score = s
#             best_vid_name = v
#     if best_score >= SIMILARITY_RATIO:
#         return best_vid_name
#     return None

# def spell_word(word, language):
#     available_signs = get_words_in_database(language)
#     spelled = []
#     for ch in word:
#         if ch in available_signs:
#             spelled.append(ch)
#         else:
#             return None
#     return spelled

# def merge_signs(sign_sequence, language, output_path):
#     """Merge multiple signs into one video with larger frame"""
#     clips = []
#     signs_path = get_signs_path(language)
#     for sign in sign_sequence:
#         sign_path = os.path.join(signs_path, f"{sign}.mp4")
#         if os.path.exists(sign_path):
#             try:
#                 clip = VideoFileClip(sign_path, audio=False)
#                 # Increase frame size significantly - much larger and wider
#                 clip = clip.resize(height=500)  # Increased to 500px for better visibility
#                 clip = clip.without_audio()
#                 clips.append(clip)
#             except Exception as e:
#                 print(f"❌ Error loading sign {sign}: {e}")
#                 return False
#         else:
#             print(f"❌ Sign not found: {sign_path}")
#             return False
#     if clips:
#         try:
#             final_clip = concatenate_videoclips(clips, method="compose")
#             os.makedirs(os.path.dirname(output_path), exist_ok=True)
            
#             # Use higher quality settings for better output
#             final_clip.write_videofile(
#                 output_path, 
#                 codec="libx264", 
#                 audio=False, 
#                 fps=24,
#                 bitrate="3000k"  # Higher bitrate for better quality
#             )
#             for clip in clips:
#                 clip.close()
#             final_clip.close()
#             return True
#         except Exception as e:
#             print(f"❌ Error merging signs: {e}")
#             return False
#     return False

# def text_to_sign(text, language, output_path):
#     sanitized_text = re.sub(r"[^a-zA-Z\s]", "", text).lower()
#     phrase_mappings = {
#         "what is your name": "what_is_your_name",
#         "how are you": "how_are_you",
#         "im great": "im_great",
#         "my name is": "my_name_is",
#         "good morning": "goodmorning"
#     }
#     if sanitized_text in phrase_mappings:
#         return merge_signs([phrase_mappings[sanitized_text]], language, output_path)
#     words = sanitized_text.split()
#     final_sequence = []
#     for w in words:
#         db_match = find_in_db(w, language)
#         if db_match:
#             final_sequence.append(db_match)
#         else:
#             spelled = spell_word(w, language)
#             if spelled:
#                 final_sequence.extend(spelled)
#     if final_sequence:
#         return merge_signs(final_sequence, language, output_path)
#     return False

# # ==================== BIDIRECTIONAL TRANSLATION ====================

# def translate_gesture_to_language(gesture_text, source_lang, target_lang):
#     """Translate gesture between sign languages"""
#     if not gesture_text or gesture_text in ["No hand detected", "Unknown", "Hand detected", "Error", "Analyzing...", "No gesture detected"]:
#         return None
    
#     gesture_text_upper = gesture_text.upper()
    
#     # For alphabets and common signs
#     if len(gesture_text_upper) == 1 and gesture_text_upper.isalpha():
#         return gesture_text_upper.lower()
    
#     # ISL specific mappings
#     if target_lang == "isl":
#         isl_mappings = {
#             "hello": "namaste",
#             "thank you": "dhanyavad",
#             "please": "kripaya",
#             "yes": "haan",
#             "no": "nahi",
#             "sorry": "ksama",
#             "help": "madad"
#         }
#         if gesture_text.lower() in isl_mappings:
#             return isl_mappings[gesture_text.lower()]
    
#     return gesture_text.lower()

# def create_combined_video(gesture_sequence, target_language):
#     """Create a combined video from multiple gestures - REPLACE previous"""
#     if not gesture_sequence:
#         return None
    
#     # Use fixed filename to REPLACE previous video
#     video_filename = "latest_combined.mp4"
#     video_path = os.path.join("static", video_filename)
    
#     # Remove previous video if exists (this ensures replacement)
#     if os.path.exists(video_path):
#         try:
#             os.remove(video_path)
#             print(f"🗑️ Removed previous combined video to make space for new one")
#         except Exception as e:
#             print(f"⚠️ Could not remove previous video: {e}")
    
#     success = merge_signs(gesture_sequence, target_language, video_path)
    
#     if success:
#         return {
#             'filename': video_filename,
#             'path': video_path,
#             'timestamp': int(time.time() * 1000),
#             'gestures': gesture_sequence,
#             'count': len(gesture_sequence),
#             'source_lang': source_language,
#             'target_lang': target_language
#         }
#     return None

# def init_bidirectional_recognition(source_lang="asl", target_lang="bsl"):
#     """Initialize BIDIRECTIONAL translation"""
#     global bidirectional_recognizer, bidirectional_camera, is_bidirectional_running
#     global source_language, target_language, gesture_buffer
    
#     print(f"🔧 [BIDIRECTIONAL] Initializing: {source_lang.upper()} → {target_lang.upper()}...")
#     source_language = source_lang
#     target_language = target_lang
    
#     try:
#         if bidirectional_camera is not None:
#             print("🔄 [BIDIRECTIONAL] Releasing existing camera...")
#             try:
#                 bidirectional_camera.release()
#             except:
#                 pass
#             time.sleep(1)
#             bidirectional_camera = None
        
#         if bidirectional_recognizer is not None:
#             try:
#                 del bidirectional_recognizer
#             except:
#                 pass
#             bidirectional_recognizer = None
        
#         from gesture_recognition import GestureRecognizer
#         bidirectional_recognizer = GestureRecognizer(language=source_lang)
        
#         print("📷 [BIDIRECTIONAL] Opening camera...")
#         bidirectional_camera = cv2.VideoCapture(0, cv2.CAP_DSHOW)
        
#         if not bidirectional_camera.isOpened():
#             print("❌ [BIDIRECTIONAL] Failed with DirectShow, trying default...")
#             bidirectional_camera = cv2.VideoCapture(0)
            
#         if not bidirectional_camera.isOpened():
#             print("❌ [BIDIRECTIONAL] Failed to open camera")
#             return False
            
#         bidirectional_camera.set(cv2.CAP_PROP_FRAME_WIDTH, 640)
#         bidirectional_camera.set(cv2.CAP_PROP_FRAME_HEIGHT, 480)
#         bidirectional_camera.set(cv2.CAP_PROP_BUFFERSIZE, 1)
        
#         ret, frame = bidirectional_camera.read()
#         if not ret:
#             print("❌ [BIDIRECTIONAL] Failed to read from camera")
#             bidirectional_camera.release()
#             bidirectional_camera = None
#             return False
        
#         is_bidirectional_running = True
#         print(f"✅ [BIDIRECTIONAL] Translation initialized")
        
#         global bidirectional_text, translated_video_queue, current_translated_video, gesture_buffer
#         bidirectional_text = ""
#         translated_video_queue = []
#         current_translated_video = None
#         gesture_buffer = []  # Reset gesture buffer
        
#         thread = threading.Thread(target=process_bidirectional_frames, daemon=True)
#         thread.start()
        
#         return True
        
#     except Exception as e:
#         print(f"❌ [BIDIRECTIONAL] Failed to initialize: {e}")
#         if bidirectional_camera:
#             bidirectional_camera.release()
#         bidirectional_camera = None
#         is_bidirectional_running = False
#         return False

# def process_bidirectional_frames():
#     """Process frames for BIDIRECTIONAL translation"""
#     global bidirectional_frame, bidirectional_gesture, bidirectional_text
#     global last_bidirectional_time, translated_video_queue, current_translated_video, gesture_buffer
    
#     print(f"🎥 [BIDIRECTIONAL] Starting processing: {source_language.upper()} → {target_language.upper()}...")
    
#     while is_bidirectional_running:
#         try:
#             if not bidirectional_camera or not bidirectional_camera.isOpened():
#                 time.sleep(0.1)
#                 continue
            
#             ret, frame = bidirectional_camera.read()
#             if not ret:
#                 time.sleep(0.1)
#                 continue
            
#             frame = cv2.flip(frame, 1)
            
#             if bidirectional_recognizer:
#                 try:
#                     processed_frame, detected_gesture = bidirectional_recognizer.recognize_gesture(frame)
#                     bidirectional_gesture = detected_gesture
                    
#                     current_time = time.time()
#                     if (current_time - last_bidirectional_time > 2.0 and
#                         detected_gesture not in ["No hand detected", "Unknown", "Hand detected", "Error", "Analyzing...", "No gesture detected"]):
                        
#                         bidirectional_text += detected_gesture + " "
#                         last_bidirectional_time = current_time
                        
#                         # Translate the gesture
#                         translated_gesture = translate_gesture_to_language(
#                             detected_gesture, 
#                             source_language, 
#                             target_language
#                         )
                        
#                         if translated_gesture:
#                             # Add to gesture buffer
#                             gesture_buffer.append(translated_gesture)
#                             print(f"📝 [BIDIRECTIONAL] Added to buffer: {detected_gesture} → {translated_gesture} (Buffer: {len(gesture_buffer)}/{COMBINE_AFTER_GESTURES})")
                            
#                             # Check if we have enough gestures to combine
#                             if len(gesture_buffer) >= COMBINE_AFTER_GESTURES:
#                                 print(f"🎬 [BIDIRECTIONAL] Creating LARGE combined video with {len(gesture_buffer)} gestures...")
                                
#                                 # Create combined video (will REPLACE previous)
#                                 combined_video = create_combined_video(gesture_buffer, target_language)
                                
#                                 if combined_video:
#                                     with video_queue_lock:
#                                         # REPLACE the queue with only the latest video
#                                         translated_video_queue = [combined_video]
#                                         current_translated_video = combined_video
                                    
#                                     print(f"✅ [BIDIRECTIONAL] Created LARGE combined video: {combined_video['filename']}")
#                                     print(f"   ↳ REPLACED previous video with new one")
#                                     print(f"   ↳ Gestures: {', '.join(gesture_buffer)}")
                                    
#                                     # Clear buffer after creating combined video
#                                     gesture_buffer = []
#                                 else:
#                                     print(f"❌ [BIDIRECTIONAL] Failed to create combined video")
                    
#                     # Display buffer status on frame
#                     height, width = processed_frame.shape[:2]
#                     overlay = processed_frame.copy()
#                     cv2.rectangle(overlay, (10, 10), (width - 10, 160), (0, 0, 0), -1)
#                     cv2.rectangle(overlay, (10, height - 60), (width - 10, height - 10), (0, 0, 0), -1)
#                     processed_frame = cv2.addWeighted(processed_frame, 0.7, overlay, 0.3, 0)
                    
#                     cv2.putText(processed_frame, f"Mode: Bidirectional Translation", 
#                                (20, 30), cv2.FONT_HERSHEY_SIMPLEX, 0.6, (255, 255, 0), 2)
#                     cv2.putText(processed_frame, f"Input: {source_language.upper()}", 
#                                (20, 60), cv2.FONT_HERSHEY_SIMPLEX, 0.6, (0, 255, 255), 2)
#                     cv2.putText(processed_frame, f"Output: {target_language.upper()}", 
#                                (20, 90), cv2.FONT_HERSHEY_SIMPLEX, 0.6, (255, 0, 255), 2)
#                     cv2.putText(processed_frame, f"Gesture: {bidirectional_gesture}", 
#                                (20, 120), cv2.FONT_HERSHEY_SIMPLEX, 0.6, (0, 255, 0), 2)
#                     cv2.putText(processed_frame, f"Buffer: {len(gesture_buffer)}/{COMBINE_AFTER_GESTURES}", 
#                                (20, 150), cv2.FONT_HERSHEY_SIMPLEX, 0.6, (255, 255, 255), 2)
#                     cv2.putText(processed_frame, "Hold gesture for 2 seconds", 
#                                (20, height - 30), cv2.FONT_HERSHEY_SIMPLEX, 0.4, (255, 255, 0), 1)
                    
#                     with bidirectional_frame_lock:
#                         bidirectional_frame = processed_frame.copy()
                        
#                 except Exception as e:
#                     print(f"❌ [BIDIRECTIONAL] Processing error: {e}")
#                     with bidirectional_frame_lock:
#                         bidirectional_frame = frame.copy()
#             else:
#                 with bidirectional_frame_lock:
#                     bidirectional_frame = frame.copy()
            
#         except Exception as e:
#             print(f"❌ [BIDIRECTIONAL] Frame error: {e}")
#             time.sleep(0.1)
    
#     print("🛑 [BIDIRECTIONAL] Processing stopped")

# def generate_bidirectional_frames():
#     """Generate frames for BIDIRECTIONAL streaming"""
#     global is_bidirectional_streaming
    
#     if is_bidirectional_streaming:
#         print("⚠️ [BIDIRECTIONAL] Already streaming")
#         return
    
#     is_bidirectional_streaming = True
#     print("📡 [BIDIRECTIONAL] Starting stream...")
    
#     try:
#         while is_bidirectional_running:
#             with bidirectional_frame_lock:
#                 if bidirectional_frame is None:
#                     time.sleep(0.1)
#                     continue
#                 frame = bidirectional_frame.copy()
            
#             ret, buffer = cv2.imencode('.jpg', frame, [cv2.IMWRITE_JPEG_QUALITY, 85])
#             if not ret:
#                 continue
            
#             yield (b'--frame\r\n'
#                    b'Content-Type: image/jpeg\r\n\r\n' + buffer.tobytes() + b'\r\n')
            
#             time.sleep(0.033)
#     except Exception as e:
#         print(f"❌ [BIDIRECTIONAL] Stream error: {e}")
#     finally:
#         is_bidirectional_streaming = False
#         print("📡 [BIDIRECTIONAL] Stream ended")

# def stop_bidirectional_recognition():
#     """Stop BIDIRECTIONAL translation"""
#     global is_bidirectional_running, bidirectional_camera, bidirectional_frame, bidirectional_recognizer
#     global gesture_buffer
    
#     print("🔄 [BIDIRECTIONAL] Stopping...")
#     is_bidirectional_running = False
#     time.sleep(1)
    
#     if bidirectional_camera:
#         try:
#             bidirectional_camera.release()
#             print("✅ [BIDIRECTIONAL] Camera released")
#         except Exception as e:
#             print(f"❌ [BIDIRECTIONAL] Error releasing camera: {e}")
#         bidirectional_camera = None
    
#     if bidirectional_recognizer:
#         try:
#             del bidirectional_recognizer
#             print("✅ [BIDIRECTIONAL] Recognizer cleaned up")
#         except Exception as e:
#             print(f"❌ [BIDIRECTIONAL] Error cleaning up: {e}")
#         bidirectional_recognizer = None
    
#     bidirectional_frame = None
#     gesture_buffer = []  # Clear buffer
#     cv2.destroyAllWindows()
#     print("✅ [BIDIRECTIONAL] Stopped")

# # ==================== VIDEO CALL RECOGNITION ====================

# def init_call_recognition(language="asl", session_id="default"):
#     """Initialize VIDEO CALL sign recognition"""
#     global call_recognizer, call_camera, is_call_running, call_language, call_session_gestures
    
#     print(f"🔧 [CALL] Initializing {language.upper()} recognition for session {session_id}...")
#     call_language = language
    
#     try:
#         if call_camera is not None:
#             print("🔄 [CALL] Releasing existing camera...")
#             try:
#                 call_camera.release()
#             except:
#                 pass
#             time.sleep(1)
#             call_camera = None
        
#         if call_recognizer is not None:
#             try:
#                 del call_recognizer
#             except:
#                 pass
#             call_recognizer = None
        
#         from gesture_recognition import GestureRecognizer
#         call_recognizer = GestureRecognizer(language=language)
        
#         print("📷 [CALL] Opening camera...")
#         call_camera = cv2.VideoCapture(0, cv2.CAP_DSHOW)
        
#         if not call_camera.isOpened():
#             print("❌ [CALL] Failed with DirectShow, trying default...")
#             call_camera = cv2.VideoCapture(0)
            
#         if not call_camera.isOpened():
#             print("❌ [CALL] Failed to open camera")
#             return False
            
#         call_camera.set(cv2.CAP_PROP_FRAME_WIDTH, 640)
#         call_camera.set(cv2.CAP_PROP_FRAME_HEIGHT, 480)
#         call_camera.set(cv2.CAP_PROP_BUFFERSIZE, 1)
        
#         ret, frame = call_camera.read()
#         if not ret:
#             print("❌ [CALL] Failed to read from camera")
#             call_camera.release()
#             call_camera = None
#             return False
        
#         is_call_running = True
#         print(f"✅ [CALL] {language.upper()} recognition initialized")
        
#         global call_sentence
#         call_sentence = ""
#         call_session_gestures = []
        
#         thread = threading.Thread(target=process_call_frames, daemon=True)
#         thread.start()
        
#         return True
        
#     except Exception as e:
#         print(f"❌ [CALL] Failed to initialize: {e}")
#         if call_camera:
#             call_camera.release()
#         call_camera = None
#         is_call_running = False
#         return False

# def process_call_frames():
#     """Process frames for VIDEO CALL recognition"""
#     global call_frame, call_gesture, call_sentence, call_language
#     global last_call_time, call_session_gestures
    
#     print(f"🎥 [CALL] Starting frame processing...")
    
#     while is_call_running:
#         try:
#             if not call_camera or not call_camera.isOpened():
#                 time.sleep(0.1)
#                 continue
            
#             ret, frame = call_camera.read()
#             if not ret:
#                 time.sleep(0.1)
#                 continue
            
#             frame = cv2.flip(frame, 1)
            
#             if call_recognizer:
#                 try:
#                     processed_frame, detected_gesture = call_recognizer.recognize_gesture(frame)
#                     call_gesture = detected_gesture
                    
#                     current_time = time.time()
#                     if (current_time - last_call_time > 2.0 and
#                         detected_gesture not in ["No hand detected", "Unknown", "Hand detected", "Error", "Analyzing...", "No gesture detected"]):
#                         call_sentence += detected_gesture + " "
#                         call_session_gestures.append(detected_gesture)
#                         last_call_time = current_time
#                         print(f"📝 [CALL] Added: {detected_gesture}")
                    
#                     # Add UI overlay for call mode
#                     height, width = processed_frame.shape[:2]
#                     overlay = processed_frame.copy()
#                     cv2.rectangle(overlay, (10, 10), (width - 10, 120), (0, 0, 0), -1)
#                     cv2.rectangle(overlay, (10, height - 60), (width - 10, height - 10), (0, 0, 0), -1)
#                     processed_frame = cv2.addWeighted(processed_frame, 0.7, overlay, 0.3, 0)
                    
#                     cv2.putText(processed_frame, f"Mode: Video Call - {call_language.upper()}", 
#                                (20, 30), cv2.FONT_HERSHEY_SIMPLEX, 0.6, (255, 255, 0), 2)
#                     cv2.putText(processed_frame, f"Gesture: {call_gesture}", 
#                                (20, 60), cv2.FONT_HERSHEY_SIMPLEX, 0.6, (0, 255, 0), 2)
#                     cv2.putText(processed_frame, f"Text: {call_sentence.strip()}", 
#                                (20, 90), cv2.FONT_HERSHEY_SIMPLEX, 0.5, (255, 255, 255), 1)
#                     cv2.putText(processed_frame, "Hold gesture for 2 seconds", 
#                                (20, height - 30), cv2.FONT_HERSHEY_SIMPLEX, 0.4, (255, 255, 0), 1)
                    
#                     with call_frame_lock:
#                         call_frame = processed_frame.copy()
                        
#                 except Exception as e:
#                     print(f"❌ [CALL] Processing error: {e}")
#                     with call_frame_lock:
#                         call_frame = frame.copy()
#             else:
#                 with call_frame_lock:
#                     call_frame = frame.copy()
            
#         except Exception as e:
#             print(f"❌ [CALL] Frame error: {e}")
#             time.sleep(0.1)
    
#     print("🛑 [CALL] Frame processing stopped")

# def generate_call_frames():
#     """Generate frames for VIDEO CALL streaming"""
#     print("📡 [CALL] Starting call stream...")
    
#     try:
#         while is_call_running:
#             with call_frame_lock:
#                 if call_frame is None:
#                     time.sleep(0.1)
#                     continue
#                 frame = call_frame.copy()
            
#             ret, buffer = cv2.imencode('.jpg', frame, [cv2.IMWRITE_JPEG_QUALITY, 85])
#             if not ret:
#                 continue
            
#             yield (b'--frame\r\n'
#                    b'Content-Type: image/jpeg\r\n\r\n' + buffer.tobytes() + b'\r\n')
            
#             time.sleep(0.033)
#     except Exception as e:
#         print(f"❌ [CALL] Stream error: {e}")

# def stop_call_recognition():
#     """Stop VIDEO CALL recognition"""
#     global is_call_running, call_camera, call_frame, call_recognizer, call_session_gestures
    
#     print("🔄 [CALL] Stopping recognition...")
#     is_call_running = False
#     time.sleep(1)
    
#     if call_camera:
#         try:
#             call_camera.release()
#             print("✅ [CALL] Camera released")
#         except Exception as e:
#             print(f"❌ [CALL] Error releasing camera: {e}")
#         call_camera = None
    
#     if call_recognizer:
#         try:
#             del call_recognizer
#             print("✅ [CALL] Recognizer cleaned up")
#         except Exception as e:
#             print(f"❌ [CALL] Error cleaning up: {e}")
#         call_recognizer = None
    
#     call_frame = None
#     call_session_gestures = []
#     cv2.destroyAllWindows()
#     print("✅ [CALL] Stopped")

# # ==================== FLASK ROUTES ====================

# # ===== TEXT TO SIGN ROUTES =====
# @app.route('/translate', methods=['POST'])
# def translate_text():
#     try:
#         data = request.json
#         text = data.get('text', '').strip()
#         language = data.get('language', 'asl')
#         sender = data.get('sender', 'caller')  # Add sender parameter
        
#         if not text:
#             return jsonify({'success': False, 'error': 'No text provided'})
        
#         if language not in SIGN_LANGUAGES:
#             language = DEFAULT_LANGUAGE
        
#         # Use sender-specific filename to avoid conflicts
#         if sender == 'caller':
#             output_filename = "caller_video.mp4"
#         else:
#             output_filename = "answerer_video.mp4"
            
#         output_path = os.path.join("static", output_filename)
        
#         # Remove previous video if exists
#         if os.path.exists(output_path):
#             try:
#                 os.remove(output_path)
#                 print(f"🗑️ Removed previous {sender} video")
#             except Exception as e:
#                 print(f"⚠️ Could not remove previous video: {e}")
        
#         success = text_to_sign(text, language, output_path)
        
#         if success and os.path.exists(output_path):
#             return jsonify({
#                 'success': True,
#                 'message': f'Video created for: {text}',
#                 'video_url': f'/api/session/get_video/{output_filename}',
#                 'video_filename': output_filename
#             })
#         else:
#             return jsonify({'success': False, 'error': 'Could not generate video'})
#     except Exception as e:
#         return jsonify({'success': False, 'error': str(e)})

# # New route for text-to-sign video
# @app.route('/video/text_to_sign')
# def serve_text_to_sign_video():
#     video_path = os.path.join("static", "latest_text_to_sign.mp4")
#     if os.path.exists(video_path):
#         print(f"🎬 Serving text-to-sign video: {video_path}")
#         return send_file(video_path, as_attachment=False, mimetype='video/mp4')
#     else:
#         print(f"❌ Text-to-sign video not found: {video_path}")
#         return jsonify({'error': 'Video not found'}), 404

# # Updated route for bidirectional video
# @app.route('/video/bidirectional')
# def serve_bidirectional_video():
#     video_path = os.path.join("static", "latest_combined.mp4")
#     if os.path.exists(video_path):
#         print(f"🎬 Serving bidirectional video: {video_path}")
#         return send_file(video_path, as_attachment=False, mimetype='video/mp4')
#     else:
#         print(f"❌ Bidirectional video not found: {video_path}")
#         return jsonify({'error': 'Video not found'}), 404

# # ===== VIDEO CALL ROUTES =====

# @app.route('/api/call/start_recognition', methods=['POST'])
# def start_call_recognition():
#     """Start sign recognition for video call"""
#     try:
#         data = request.json
#         language = data.get('language', 'asl')
#         session_id = data.get('session_id', 'default')
        
#         if language not in ['asl', 'bsl', 'isl']:
#             language = 'asl'
        
#         success = init_call_recognition(language, session_id)
        
#         if success:
#             return jsonify({
#                 'success': True,
#                 'message': f'Call recognition started for {language.upper()}',
#                 'language': language.upper(),
#                 'session_id': session_id
#             })
#         else:
#             return jsonify({'success': False, 'error': 'Failed to start recognition'})
            
#     except Exception as e:
#         return jsonify({'success': False, 'error': str(e)})

# @app.route('/api/call/stop_recognition', methods=['POST'])
# def stop_call_recognition_route():
#     """Stop sign recognition for video call"""
#     try:
#         stop_call_recognition()
#         return jsonify({'success': True, 'message': 'Call recognition stopped'})
#     except Exception as e:
#         return jsonify({'success': False, 'error': str(e)})

# @app.route('/api/call/get_recognized_text', methods=['GET'])
# def get_call_recognized_text():
#     """Get currently recognized text from video call"""
#     try:
#         return jsonify({
#             'success': True,
#             'text': call_sentence.strip(),
#             'current_gesture': call_gesture,
#             'gesture_count': len(call_session_gestures),
#             'running': is_call_running,
#             'language': call_language.upper()
#         })
#     except Exception as e:
#         return jsonify({'success': False, 'error': str(e)})

# @app.route('/api/call/translate_text', methods=['POST'])
# def call_translate_text():
#     """Translate text to sign language video for video call"""
#     try:
#         data = request.json
#         text = data.get('text', '').strip()
#         language = data.get('language', 'asl')
#         session_id = data.get('session_id', 'default')
        
#         if not text:
#             return jsonify({'success': False, 'error': 'No text provided'})
        
#         if language not in SIGN_LANGUAGES:
#             language = DEFAULT_LANGUAGE
        
#         # Create unique filename for this call session
#         output_filename = f"call_{session_id}.mp4"
#         output_path = os.path.join("static", output_filename)
        
#         # Remove previous video if exists
#         if os.path.exists(output_path):
#             try:
#                 os.remove(output_path)
#             except Exception as e:
#                 print(f"⚠️ Could not remove previous video: {e}")
        
#         success = text_to_sign(text, language, output_path)
        
#         if success and os.path.exists(output_path):
#             return jsonify({
#                 'success': True,
#                 'video_url': f'/api/session/get_video/{output_filename}?t={int(time.time() * 1000)}',
#                 'message': f'Video created for: {text}',
#                 'filename': output_filename
#             })
#         else:
#             return jsonify({'success': False, 'error': 'Could not generate video'})
            
#     except Exception as e:
#         return jsonify({'success': False, 'error': str(e)})

# @app.route('/api/call/feed')
# def call_feed():
#     """Video feed for call recognition"""
#     if not is_call_running:
#         return jsonify({'error': 'Call recognition not running'}), 400
#     return Response(generate_call_frames(), 
#                    mimetype='multipart/x-mixed-replace; boundary=frame')

# @app.route('/api/call/clear_text', methods=['POST'])
# def clear_call_text():
#     """Clear the recognized text for video call"""
#     global call_sentence, call_session_gestures
#     call_sentence = ""
#     call_session_gestures = []
#     return jsonify({'success': True, 'message': 'Call text cleared'})

# # ===== BIDIRECTIONAL TRANSLATION ROUTES =====
# @app.route('/start_bidirectional')
# def start_bidirectional():
#     global bidirectional_text, translated_video_queue, current_translated_video, gesture_buffer
#     try:
#         source = request.args.get('source', 'asl')
#         target = request.args.get('target', 'bsl')
        
#         if source not in ['asl', 'bsl', 'isl']:
#             source = 'asl'
#         if target not in ['asl', 'bsl', 'isl']:
#             target = 'bsl'
            
#         print(f"🔄 [BIDIRECTIONAL] Starting: {source.upper()} → {target.upper()}...")
        
#         stop_bidirectional_recognition()
#         time.sleep(2)
        
#         success = init_bidirectional_recognition(source, target)
#         if success:
#             bidirectional_text = ""
#             translated_video_queue = []
#             current_translated_video = None
#             gesture_buffer = []
#             return jsonify({
#                 'success': True, 
#                 'message': f'Translation started: {source.upper()} → {target.upper()}',
#                 'source': source.upper(),
#                 'target': target.upper()
#             })
#         else:
#             return jsonify({'success': False, 'error': 'Failed to start translation'})
#     except Exception as e:
#         return jsonify({'success': False, 'error': str(e)})

# @app.route('/stop_bidirectional')
# def stop_bidirectional():
#     stop_bidirectional_recognition()
#     return jsonify({'success': True, 'message': 'Translation stopped'})

# @app.route('/bidirectional_feed')
# def bidirectional_feed():
#     if not is_bidirectional_running:
#         return jsonify({'error': 'Translation not running'}), 400
#     return Response(generate_bidirectional_frames(), 
#                    mimetype='multipart/x-mixed-replace; boundary=frame')

# @app.route('/get_bidirectional_data')
# def get_bidirectional_data():
#     with video_queue_lock:
#         latest_video = current_translated_video.copy() if current_translated_video else None
    
#     # Check if latest combined video exists
#     latest_video_path = os.path.join("static", "latest_combined.mp4")
#     has_latest_video = os.path.exists(latest_video_path)
    
#     return jsonify({
#         'current_gesture': bidirectional_gesture,
#         'text': bidirectional_text.strip(),
#         'running': is_bidirectional_running,
#         'source_language': source_language.upper(),
#         'target_language': target_language.upper(),
#         'latest_video': latest_video,
#         'has_combined_video': has_latest_video,
#         'video_count': len(translated_video_queue),
#         'buffer_count': len(gesture_buffer),
#         'buffer_max': COMBINE_AFTER_GESTURES
#     })

# @app.route('/clear_bidirectional')
# def clear_bidirectional():
#     global bidirectional_text, gesture_buffer
#     bidirectional_text = ""
#     gesture_buffer = []  # Clear buffer when clearing text
#     return jsonify({'success': True, 'message': 'Translation text and buffer cleared'})

# @app.route('/get_translated_videos')
# def get_translated_videos():
#     """Get list of all translated videos"""
#     with video_queue_lock:
#         videos = translated_video_queue.copy()
    
#     # Check if latest combined video exists
#     latest_video_path = os.path.join("static", "latest_combined.mp4")
#     has_latest_video = os.path.exists(latest_video_path)
    
#     return jsonify({
#         'success': True,
#         'videos': videos,
#         'has_latest_video': has_latest_video,
#         'buffer_count': len(gesture_buffer),
#         'buffer_max': COMBINE_AFTER_GESTURES
#     })

# # ===== DEBUG ROUTE =====
# @app.route('/debug')
# def debug_info():
#     # Check if latest videos exist
#     text_to_sign_exists = os.path.exists(os.path.join("static", "latest_text_to_sign.mp4"))
#     bidirectional_exists = os.path.exists(os.path.join("static", "latest_combined.mp4"))
#     caller_video_exists = os.path.exists(os.path.join("static", "caller_video.mp4"))
#     answerer_video_exists = os.path.exists(os.path.join("static", "answerer_video.mp4"))
    
#     return jsonify({
#         'text_to_sign': {
#             'languages': list(SIGN_LANGUAGES.keys()),
#             'has_latest_video': text_to_sign_exists,
#             'video_path': 'latest_text_to_sign.mp4',
#             'caller_video': caller_video_exists,
#             'answerer_video': answerer_video_exists
#         },
#         'bidirectional': {
#             'source': source_language,
#             'target': target_language,
#             'status': 'running' if is_bidirectional_running else 'stopped',
#             'text': bidirectional_text,
#             'streaming': is_bidirectional_streaming,
#             'video_count': len(translated_video_queue),
#             'has_latest_video': bidirectional_exists,
#             'video_path': 'latest_combined.mp4',
#             'buffer_count': len(gesture_buffer),
#             'buffer_max': COMBINE_AFTER_GESTURES
#         },
#         'video_call': {
#             'status': 'running' if is_call_running else 'stopped',
#             'language': call_language,
#             'sentence': call_sentence,
#             'gesture_count': len(call_session_gestures)
#         },
#         'session': {
#             'caller': session_data['caller'],
#             'answerer': session_data['answerer'],
#             'call_active': session_data['call_active'],
#             'mode': session_data['mode'],
#             'language': session_data['language'],
#             'caller_language': session_data['caller_language'],
#             'answerer_language': session_data['answerer_language'],
#             'message_count': len(session_data['messages']),
#             'caller_text': session_data['caller_text'],
#             'answerer_text': session_data['answerer_text'],
#             'last_video_filename': session_data['last_video_filename'],
#             'last_video_sender': session_data['last_video_sender'],
#             'call_start_time': session_data['call_start_time'],
#             'participants_online': session_data['participants_online']
#         }
#     })

# if __name__ == '__main__':
#     os.makedirs("static", exist_ok=True)
    
#     print("🚀 Starting Complete Sign Language Translation App...")
#     print("\n📁 Available Sign Languages:")
#     for lang in SIGN_LANGUAGES:
#         signs = get_words_in_database(lang)
#         print(f"   - {lang.upper()}: {len(signs)} signs")
    
#     print(f"\n🔄 Bidirectional Translation: Combines videos every {COMBINE_AFTER_GESTURES} gestures")
#     print("🎬 Video Features:")
#     print("   - EXTRA LARGE output frames (500px height)")
#     print("   - Latest videos REPLACE previous ones")
#     print("   - High quality encoding (3000k bitrate)")
#     print("   - Separate caller/answerer video files")
#     print("   - Automatic session cleanup (every 5 minutes)")
#     print("\n🌐 Server starting on http://localhost:5001")
#     print("\n✨ Features:")
#     print("   1️⃣  Text to Sign - Convert text to LARGE sign language videos")
#     print("   2️⃣  Sign to Text - Convert signs to text")
#     print("   3️⃣  Bidirectional Mode - Real-time cross-language translation")
#     print("   4️⃣  Video Call - Real-time video calls with translation")
#     print("   5️⃣  Session Management - Multi-user call sessions with video tracking")
#     print("\n   Supported Languages: ASL, BSL, ISL (with 2-hand detection for BSL & ISL)")
#     print("\n" + "="*60)
    
#     app.run(host='0.0.0.0', port=5001, debug=True, threaded=True)



# v21-works best, trying to fix word stitching issue
# from flask import Flask, render_template, request, jsonify, send_file, Response
# import sys
# import os
# import nltk
# import re
# import cv2
# import time
# import threading
# import uuid
# import shutil
# from nltk.tokenize import word_tokenize
# from difflib import SequenceMatcher
# from moviepy.editor import VideoFileClip, concatenate_videoclips

# sys.path.append(os.path.dirname(__file__))

# app = Flask(__name__)

# try:
#     nltk.data.find("tokenizers/punkt")
# except LookupError:
#     nltk.download("punkt")

# # CONSTANTS
# BASE_DIR = os.path.dirname(os.path.abspath(__file__))
# SIGN_LANGUAGES = {
#     "asl": "signs",
#     "bsl": "signs_bsl", 
#     "isl": "signs_isl"
# }
# DEFAULT_LANGUAGE = "asl"
# SIMILARITY_RATIO = 0.9

# # Global variables for VIDEO CALL recognition
# call_recognizer = None
# call_camera = None
# is_call_running = False
# call_gesture = "No gesture detected"
# call_sentence = ""
# last_call_time = time.time()
# call_frame = None
# call_frame_lock = threading.Lock()
# call_language = "asl"
# call_session_gestures = []

# # Global variables for BIDIRECTIONAL translation
# bidirectional_recognizer = None
# bidirectional_camera = None
# is_bidirectional_running = False
# bidirectional_gesture = "No gesture detected"
# bidirectional_text = ""
# last_bidirectional_time = time.time()
# bidirectional_frame = None
# bidirectional_frame_lock = threading.Lock()
# is_bidirectional_streaming = False
# source_language = "asl"
# target_language = "bsl"
# translated_video_queue = []  # Queue to store generated videos
# current_translated_video = None
# video_queue_lock = threading.Lock()
# gesture_buffer = []  # Buffer to store gestures for combined video
# COMBINE_AFTER_GESTURES = 7  # Combine videos after 7 gestures

# # ==================== SESSION MANAGEMENT ====================

# # Enhanced session variables with bidirectional mode support
# session_data = {
#     'caller': None,
#     'answerer': None,
#     'call_active': False,
#     'mode': 'text-to-sign',
#     'language': 'asl',
#     'caller_language': 'asl',  # For bidirectional mode
#     'answerer_language': 'bsl',  # For bidirectional mode
#     'messages': [],
#     'caller_text': '',
#     'answerer_text': '',
#     'last_video_filename': None,
#     'last_video_sender': None,
#     'call_start_time': None,
#     'participants_online': {
#         'caller': False,
#         'answerer': False
#     }
# }

# # ==================== BIDIRECTIONAL TRANSLATION FUNCTIONS ====================

# def create_combined_video(gesture_sequence, target_language, session_type="caller"):
#     """Create a combined video from multiple gestures with unique filename"""
#     if not gesture_sequence:
#         return None
    
#     # Use unique filename for each video generation
#     unique_id = str(uuid.uuid4())[:8]
#     video_filename = f"bidirectional_{session_type}_{unique_id}.mp4"
#     video_path = os.path.join("static", video_filename)
    
#     success = merge_signs(gesture_sequence, target_language, video_path)
    
#     if success:
#         return {
#             'filename': video_filename,
#             'path': video_path,
#             'timestamp': int(time.time() * 1000),
#             'gestures': gesture_sequence,
#             'count': len(gesture_sequence),
#             'source_lang': source_language,
#             'target_lang': target_language,
#             'session_type': session_type
#         }
#     return None

# def process_bidirectional_frames():
#     """Process frames for BIDIRECTIONAL translation"""
#     global bidirectional_frame, bidirectional_gesture, bidirectional_text
#     global last_bidirectional_time, translated_video_queue, current_translated_video, gesture_buffer
    
#     print(f"🎥 [BIDIRECTIONAL] Starting processing: {source_language.upper()} → {target_language.upper()}...")
    
#     # Track which session is using bidirectional
#     session_type = "unknown"
    
#     while is_bidirectional_running:
#         try:
#             if not bidirectional_camera or not bidirectional_camera.isOpened():
#                 time.sleep(0.1)
#                 continue
            
#             ret, frame = bidirectional_camera.read()
#             if not ret:
#                 time.sleep(0.1)
#                 continue
            
#             frame = cv2.flip(frame, 1)
            
#             if bidirectional_recognizer:
#                 try:
#                     processed_frame, detected_gesture = bidirectional_recognizer.recognize_gesture(frame)
#                     bidirectional_gesture = detected_gesture
                    
#                     current_time = time.time()
#                     if (current_time - last_bidirectional_time > 2.0 and
#                         detected_gesture not in ["No hand detected", "Unknown", "Hand detected", "Error", "Analyzing...", "No gesture detected"]):
                        
#                         bidirectional_text += detected_gesture + " "
#                         last_bidirectional_time = current_time
                        
#                         # Translate the gesture
#                         translated_gesture = translate_gesture_to_language(
#                             detected_gesture, 
#                             source_language, 
#                             target_language
#                         )
                        
#                         if translated_gesture:
#                             # Add to gesture buffer
#                             gesture_buffer.append(translated_gesture)
#                             print(f"📝 [BIDIRECTIONAL] Added to buffer: {detected_gesture} → {translated_gesture} (Buffer: {len(gesture_buffer)}/{COMBINE_AFTER_GESTURES})")
                            
#                             # Check if we have enough gestures to combine
#                             if len(gesture_buffer) >= COMBINE_AFTER_GESTURES:
#                                 print(f"🎬 [BIDIRECTIONAL] Creating combined video with {len(gesture_buffer)} gestures...")
                                
#                                 # Determine session type based on current languages
#                                 if source_language == session_data.get('caller_language', 'asl'):
#                                     session_type = "caller"
#                                 else:
#                                     session_type = "answerer"
                                
#                                 # Create combined video with unique filename
#                                 combined_video = create_combined_video(gesture_buffer, target_language, session_type)
                                
#                                 if combined_video:
#                                     with video_queue_lock:
#                                         # Add to queue and set as current
#                                         translated_video_queue.append(combined_video)
#                                         current_translated_video = combined_video
                                    
#                                     print(f"✅ [BIDIRECTIONAL] Created combined video: {combined_video['filename']}")
#                                     print(f"   ↳ Session: {session_type}")
#                                     print(f"   ↳ Gestures: {', '.join(gesture_buffer)}")
                                    
#                                     # Clear buffer after creating combined video
#                                     gesture_buffer = []
#                                 else:
#                                     print(f"❌ [BIDIRECTIONAL] Failed to create combined video")
                    
#                     # Display buffer status on frame
#                     height, width = processed_frame.shape[:2]
#                     overlay = processed_frame.copy()
#                     cv2.rectangle(overlay, (10, 10), (width - 10, 160), (0, 0, 0), -1)
#                     cv2.rectangle(overlay, (10, height - 60), (width - 10, height - 10), (0, 0, 0), -1)
#                     processed_frame = cv2.addWeighted(processed_frame, 0.7, overlay, 0.3, 0)
                    
#                     cv2.putText(processed_frame, f"Mode: Bidirectional Translation", 
#                                (20, 30), cv2.FONT_HERSHEY_SIMPLEX, 0.6, (255, 255, 0), 2)
#                     cv2.putText(processed_frame, f"Input: {source_language.upper()}", 
#                                (20, 60), cv2.FONT_HERSHEY_SIMPLEX, 0.6, (0, 255, 255), 2)
#                     cv2.putText(processed_frame, f"Output: {target_language.upper()}", 
#                                (20, 90), cv2.FONT_HERSHEY_SIMPLEX, 0.6, (255, 0, 255), 2)
#                     cv2.putText(processed_frame, f"Gesture: {bidirectional_gesture}", 
#                                (20, 120), cv2.FONT_HERSHEY_SIMPLEX, 0.6, (0, 255, 0), 2)
#                     cv2.putText(processed_frame, f"Buffer: {len(gesture_buffer)}/{COMBINE_AFTER_GESTURES}", 
#                                (20, 150), cv2.FONT_HERSHEY_SIMPLEX, 0.6, (255, 255, 255), 2)
#                     cv2.putText(processed_frame, "Hold gesture for 2 seconds", 
#                                (20, height - 30), cv2.FONT_HERSHEY_SIMPLEX, 0.4, (255, 255, 0), 1)
                    
#                     with bidirectional_frame_lock:
#                         bidirectional_frame = processed_frame.copy()
                        
#                 except Exception as e:
#                     print(f"❌ [BIDIRECTIONAL] Processing error: {e}")
#                     with bidirectional_frame_lock:
#                         bidirectional_frame = frame.copy()
#             else:
#                 with bidirectional_frame_lock:
#                     bidirectional_frame = frame.copy()
            
#         except Exception as e:
#             print(f"❌ [BIDIRECTIONAL] Frame error: {e}")
#             time.sleep(0.1)
    
#     print("🛑 [BIDIRECTIONAL] Processing stopped")

# # Session cleanup thread
# def session_cleanup_worker():
#     """Background thread to clean up old sessions and videos"""
#     while True:
#         try:
#             # Clean up old video files (older than 1 hour)
#             static_dir = "static"
#             if os.path.exists(static_dir):
#                 for filename in os.listdir(static_dir):
#                     if filename.endswith('.mp4'):
#                         file_path = os.path.join(static_dir, filename)
#                         # Skip latest files and keep recent bidirectional videos
#                         if (filename not in ['latest_text_to_sign.mp4', 'latest_combined.mp4', 
#                                           'caller_video.mp4', 'answerer_video.mp4'] and
#                             not filename.startswith('bidirectional_')):
#                             file_age = time.time() - os.path.getctime(file_path)
#                             if file_age > 3600:  # 1 hour
#                                 try:
#                                     os.remove(file_path)
#                                     print(f"🧹 Cleaned up old video: {filename}")
#                                 except Exception as e:
#                                     print(f"⚠️ Could not clean up {filename}: {e}")
                        
#                         # Clean up old bidirectional videos (keep only last 10)
#                         if filename.startswith('bidirectional_'):
#                             file_age = time.time() - os.path.getctime(file_path)
#                             if file_age > 7200:  # 2 hours
#                                 try:
#                                     os.remove(file_path)
#                                     print(f"🧹 Cleaned up old bidirectional video: {filename}")
#                                 except Exception as e:
#                                     print(f"⚠️ Could not clean up {filename}: {e}")
            
#             # Clean up old messages (keep only last 100)
#             if len(session_data['messages']) > 100:
#                 session_data['messages'] = session_data['messages'][-100:]
                
#         except Exception as e:
#             print(f"❌ Session cleanup error: {e}")
        
#         time.sleep(300)  # Run every 5 minutes

# # Start cleanup thread
# cleanup_thread = threading.Thread(target=session_cleanup_worker, daemon=True)
# cleanup_thread.start()

# @app.route('/')
# def index():
#     return render_template('index.html')

# @app.route('/caller')
# def caller():
#     return render_template('caller.html')

# @app.route('/answerer')
# def answerer():
#     return render_template('answerer.html')

# @app.route('/api/session/join', methods=['POST'])
# def join_session():
#     try:
#         data = request.json
#         device_id = data.get('device_id')
#         role = data.get('role')  # Optional: allow specifying role
        
#         if not session_data['caller']:
#             # First person becomes caller
#             session_data['caller'] = device_id
#             session_data['participants_online']['caller'] = True
#             return jsonify({
#                 'success': True,
#                 'role': 'caller',
#                 'message': 'You are the caller',
#                 'session_id': device_id
#             })
#         elif not session_data['answerer']:
#             # Second person becomes answerer
#             session_data['answerer'] = device_id
#             session_data['participants_online']['answerer'] = True
#             return jsonify({
#                 'success': True,
#                 'role': 'answerer', 
#                 'message': 'You are the answerer',
#                 'session_id': device_id
#             })
#         else:
#             # Check if it's a reconnection
#             if device_id == session_data['caller']:
#                 session_data['participants_online']['caller'] = True
#                 return jsonify({
#                     'success': True,
#                     'role': 'caller',
#                     'message': 'Reconnected as caller',
#                     'session_id': device_id
#                 })
#             elif device_id == session_data['answerer']:
#                 session_data['participants_online']['answerer'] = True
#                 return jsonify({
#                     'success': True,
#                     'role': 'answerer',
#                     'message': 'Reconnected as answerer',
#                     'session_id': device_id
#                 })
#             else:
#                 return jsonify({
#                     'success': False,
#                     'error': 'Session is full (2 participants maximum)'
#                 })
            
#     except Exception as e:
#         return jsonify({'success': False, 'error': str(e)})

# @app.route('/api/session/start_call', methods=['POST'])
# def start_call():
#     try:
#         data = request.json
#         session_data['call_active'] = True
#         session_data['mode'] = data.get('mode', 'text-to-sign')
#         session_data['language'] = data.get('language', 'asl')
#         session_data['caller_language'] = data.get('caller_language', 'asl')
#         session_data['answerer_language'] = data.get('answerer_language', 'bsl')
#         session_data['messages'] = []
#         session_data['caller_text'] = ''
#         session_data['answerer_text'] = ''
#         session_data['last_video_filename'] = None
#         session_data['last_video_sender'] = None
#         session_data['call_start_time'] = time.time()
        
#         # Add call start message
#         start_message = {
#             'from': 'system',
#             'type': 'system',
#             'content': 'Call started',
#             'timestamp': session_data['call_start_time']
#         }
#         session_data['messages'].append(start_message)
        
#         return jsonify({
#             'success': True,
#             'message': 'Call started',
#             'call_start_time': session_data['call_start_time'],
#             'mode': session_data['mode'],
#             'caller_language': session_data['caller_language'],
#             'answerer_language': session_data['answerer_language']
#         })
#     except Exception as e:
#         return jsonify({'success': False, 'error': str(e)})

# @app.route('/api/session/end_call', methods=['POST'])
# def end_call():
#     try:
#         call_duration = None
#         if session_data['call_start_time']:
#             call_duration = time.time() - session_data['call_start_time']
        
#         # Add call end message
#         end_message = {
#             'from': 'system',
#             'type': 'system',
#             'content': f'Call ended. Duration: {int(call_duration)} seconds' if call_duration else 'Call ended',
#             'timestamp': time.time()
#         }
#         session_data['messages'].append(end_message)
        
#         session_data['call_active'] = False
#         session_data['call_start_time'] = None
        
#         return jsonify({
#             'success': True, 
#             'message': 'Call ended',
#             'call_duration': call_duration
#         })
#     except Exception as e:
#         return jsonify({'success': False, 'error': str(e)})

# @app.route('/api/session/join_call', methods=['POST'])
# def join_call():
#     try:
#         data = request.json
#         role = data.get('role')
        
#         if role == 'caller':
#             session_data['participants_online']['caller'] = True
#         elif role == 'answerer':
#             session_data['participants_online']['answerer'] = True
            
#         join_message = {
#             'from': 'system',
#             'type': 'system',
#             'content': f'{role.capitalize()} joined the call',
#             'timestamp': time.time()
#         }
#         session_data['messages'].append(join_message)
        
#         return jsonify({'success': True, 'message': 'Joined call'})
#     except Exception as e:
#         return jsonify({'success': False, 'error': str(e)})

# @app.route('/api/session/leave_call', methods=['POST'])
# def leave_call():
#     try:
#         data = request.json
#         role = data.get('role')
        
#         if role == 'caller':
#             session_data['participants_online']['caller'] = False
#         elif role == 'answerer':
#             session_data['participants_online']['answerer'] = False
            
#         leave_message = {
#             'from': 'system',
#             'type': 'system',
#             'content': f'{role.capitalize()} left the call',
#             'timestamp': time.time()
#         }
#         session_data['messages'].append(leave_message)
        
#         # If both participants leave, end the call
#         if not session_data['participants_online']['caller'] and not session_data['participants_online']['answerer']:
#             session_data['call_active'] = False
#             session_data['call_start_time'] = None
        
#         return jsonify({'success': True, 'message': 'Left call'})
#     except Exception as e:
#         return jsonify({'success': False, 'error': str(e)})

# @app.route('/api/session/send_message', methods=['POST'])
# def send_message():
#     try:
#         data = request.json
#         message = {
#             'from': data.get('from'),
#             'type': data.get('type', 'text'),
#             'content': data.get('content'),
#             'video_url': data.get('video_url'),
#             'video_filename': data.get('video_filename'),
#             'timestamp': time.time()
#         }
#         session_data['messages'].append(message)
        
#         # Keep only last 100 messages
#         if len(session_data['messages']) > 100:
#             session_data['messages'] = session_data['messages'][-100:]
            
#         return jsonify({'success': True, 'message': 'Message sent'})
#     except Exception as e:
#         return jsonify({'success': False, 'error': str(e)})

# @app.route('/api/session/send_video', methods=['POST'])
# def send_video():
#     try:
#         data = request.json
#         from_user = data.get('from')
#         video_url = data.get('video_url')
#         text_content = data.get('text_content', 'Sign language video')
#         video_filename = data.get('video_filename')
        
#         # Extract filename from video URL if not provided
#         if not video_filename and video_url:
#             if 'text_to_sign' in video_url:
#                 filename = "latest_text_to_sign.mp4"
#             elif 'combined' in video_url:
#                 filename = "latest_combined.mp4"
#             else:
#                 filename = video_url.split('/')[-1].split('?')[0]
#             video_filename = filename
        
#         session_data['last_video_filename'] = video_filename
#         session_data['last_video_sender'] = from_user
        
#         message = {
#             'from': from_user,
#             'type': 'video',
#             'content': text_content,
#             'video_filename': video_filename,
#             'timestamp': time.time()
#         }
#         session_data['messages'].append(message)
        
#         return jsonify({
#             'success': True, 
#             'message': 'Video sent',
#             'video_filename': video_filename,
#             'sender': from_user
#         })
#     except Exception as e:
#         return jsonify({'success': False, 'error': str(e)})

# @app.route('/api/session/update_text', methods=['POST'])
# def update_text():
#     try:
#         data = request.json
#         from_user = data.get('from')
#         text = data.get('text', '')
        
#         if from_user == 'caller':
#             session_data['caller_text'] = text
#         else:
#             session_data['answerer_text'] = text
            
#         # Also add as a message if it's meaningful text
#         if text and text not in ['No text recognized yet...', 'Text from your signs will appear here...', 'Text cleared']:
#             message = {
#                 'from': from_user,
#                 'type': 'text',
#                 'content': text,
#                 'timestamp': time.time()
#             }
#             session_data['messages'].append(message)
        
#         return jsonify({'success': True, 'message': 'Text updated'})
#     except Exception as e:
#         return jsonify({'success': False, 'error': str(e)})

# @app.route('/api/session/caller_status')
# def caller_status():
#     try:
#         call_duration = None
#         if session_data['call_start_time']:
#             call_duration = time.time() - session_data['call_start_time']
            
#         return jsonify({
#             'success': True,
#             'call_active': session_data['call_active'],
#             'mode': session_data['mode'],
#             'language': session_data['language'],
#             'caller_language': session_data['caller_language'],
#             'answerer_language': session_data['answerer_language'],
#             'messages': session_data['messages'],
#             'answerer_text': session_data['answerer_text'],
#             'last_video_filename': session_data['last_video_filename'],
#             'last_video_sender': session_data['last_video_sender'],
#             'call_duration': call_duration,
#             'participants_online': session_data['participants_online']
#         })
#     except Exception as e:
#         return jsonify({'success': False, 'error': str(e)})

# @app.route('/api/session/answerer_status')
# def answerer_status():
#     try:
#         call_duration = None
#         if session_data['call_start_time']:
#             call_duration = time.time() - session_data['call_start_time']
            
#         return jsonify({
#             'success': True,
#             'call_active': session_data['call_active'],
#             'mode': session_data['mode'],
#             'language': session_data['language'],
#             'caller_language': session_data['caller_language'],
#             'answerer_language': session_data['answerer_language'],
#             'messages': session_data['messages'],
#             'caller_text': session_data['caller_text'],
#             'last_video_filename': session_data['last_video_filename'],
#             'last_video_sender': session_data['last_video_sender'],
#             'call_duration': call_duration,
#             'participants_online': session_data['participants_online']
#         })
#     except Exception as e:
#         return jsonify({'success': False, 'error': str(e)})

# @app.route('/api/session/get_video/<filename>')
# def get_video_file(filename):
#     """Serve any video file from static directory"""
#     try:
#         # Security check: prevent directory traversal
#         if '..' in filename or filename.startswith('/'):
#             return jsonify({'error': 'Invalid filename'}), 400
            
#         video_path = os.path.join("static", filename)
#         if os.path.exists(video_path):
#             # Add cache busting for videos
#             cache_buster = f"?t={int(time.time())}"
#             return send_file(video_path, as_attachment=False, mimetype='video/mp4')
#         return jsonify({'error': 'Video not found'}), 404
#     except Exception as e:
#         return jsonify({'error': str(e)}), 500

# @app.route('/api/session/reset', methods=['POST'])
# def reset_session():
#     """Reset the entire session (admin function)"""
#     try:
#         global session_data
#         session_data = {
#             'caller': None,
#             'answerer': None,
#             'call_active': False,
#             'mode': 'text-to-sign',
#             'language': 'asl',
#             'caller_language': 'asl',
#             'answerer_language': 'bsl',
#             'messages': [],
#             'caller_text': '',
#             'answerer_text': '',
#             'last_video_filename': None,
#             'last_video_sender': None,
#             'call_start_time': None,
#             'participants_online': {
#                 'caller': False,
#                 'answerer': False
#             }
#         }
#         return jsonify({'success': True, 'message': 'Session reset'})
#     except Exception as e:
#         return jsonify({'success': False, 'error': str(e)})

# # ==================== TEXT TO SIGN ====================

# def get_signs_path(language):
#     folder_name = SIGN_LANGUAGES.get(language, SIGN_LANGUAGES[DEFAULT_LANGUAGE])
#     return os.path.join(BASE_DIR, folder_name)

# def get_words_in_database(language):
#     signs_path = get_signs_path(language)
#     if not os.path.exists(signs_path):
#         return []
#     vids = [f for f in os.listdir(signs_path) if f.endswith(".mp4")]
#     vid_names = [v[:-4].lower() for v in vids]
#     return vid_names

# def similar(a, b):
#     return SequenceMatcher(None, a, b).ratio()

# def find_in_db(w, language):
#     phrase_match = f"{w.replace(' ', '_')}".lower()
#     available_signs = get_words_in_database(language)
#     if phrase_match in available_signs:
#         return phrase_match
#     best_score = -1.0
#     best_vid_name = None
#     for v in available_signs:
#         s = similar(w, v)
#         if s > best_score:
#             best_score = s
#             best_vid_name = v
#     if best_score >= SIMILARITY_RATIO:
#         return best_vid_name
#     return None

# def spell_word(word, language):
#     available_signs = get_words_in_database(language)
#     spelled = []
#     for ch in word:
#         if ch in available_signs:
#             spelled.append(ch)
#         else:
#             return None
#     return spelled

# def merge_signs(sign_sequence, language, output_path):
#     """Merge multiple signs into one video with larger frame"""
#     clips = []
#     signs_path = get_signs_path(language)
#     for sign in sign_sequence:
#         sign_path = os.path.join(signs_path, f"{sign}.mp4")
#         if os.path.exists(sign_path):
#             try:
#                 clip = VideoFileClip(sign_path, audio=False)
#                 # Increase frame size significantly - much larger and wider
#                 clip = clip.resize(height=500)  # Increased to 500px for better visibility
#                 clip = clip.without_audio()
#                 clips.append(clip)
#             except Exception as e:
#                 print(f"❌ Error loading sign {sign}: {e}")
#                 return False
#         else:
#             print(f"❌ Sign not found: {sign_path}")
#             return False
#     if clips:
#         try:
#             final_clip = concatenate_videoclips(clips, method="compose")
#             os.makedirs(os.path.dirname(output_path), exist_ok=True)
            
#             # Use higher quality settings for better output
#             final_clip.write_videofile(
#                 output_path, 
#                 codec="libx264", 
#                 audio=False, 
#                 fps=24,
#                 bitrate="3000k"  # Higher bitrate for better quality
#             )
#             for clip in clips:
#                 clip.close()
#             final_clip.close()
#             return True
#         except Exception as e:
#             print(f"❌ Error merging signs: {e}")
#             return False
#     return False

# def text_to_sign(text, language, output_path):
#     sanitized_text = re.sub(r"[^a-zA-Z\s]", "", text).lower()
#     phrase_mappings = {
#         "what is your name": "what_is_your_name",
#         "how are you": "how_are_you",
#         "im great": "im_great",
#         "my name is": "my_name_is",
#         "good morning": "goodmorning"
#     }
#     if sanitized_text in phrase_mappings:
#         return merge_signs([phrase_mappings[sanitized_text]], language, output_path)
#     words = sanitized_text.split()
#     final_sequence = []
#     for w in words:
#         db_match = find_in_db(w, language)
#         if db_match:
#             final_sequence.append(db_match)
#         else:
#             spelled = spell_word(w, language)
#             if spelled:
#                 final_sequence.extend(spelled)
#     if final_sequence:
#         return merge_signs(final_sequence, language, output_path)
#     return False

# # ==================== BIDIRECTIONAL TRANSLATION ====================

# def translate_gesture_to_language(gesture_text, source_lang, target_lang):
#     """Translate gesture between sign languages"""
#     if not gesture_text or gesture_text in ["No hand detected", "Unknown", "Hand detected", "Error", "Analyzing...", "No gesture detected"]:
#         return None
    
#     gesture_text_upper = gesture_text.upper()
    
#     # For alphabets and common signs
#     if len(gesture_text_upper) == 1 and gesture_text_upper.isalpha():
#         return gesture_text_upper.lower()
    
#     # ISL specific mappings
#     if target_lang == "isl":
#         isl_mappings = {
#             "hello": "namaste",
#             "thank you": "dhanyavad",
#             "please": "kripaya",
#             "yes": "haan",
#             "no": "nahi",
#             "sorry": "ksama",
#             "help": "madad"
#         }
#         if gesture_text.lower() in isl_mappings:
#             return isl_mappings[gesture_text.lower()]
    
#     return gesture_text.lower()

# def init_bidirectional_recognition(source_lang="asl", target_lang="bsl"):
#     """Initialize BIDIRECTIONAL translation"""
#     global bidirectional_recognizer, bidirectional_camera, is_bidirectional_running
#     global source_language, target_language, gesture_buffer
    
#     print(f"🔧 [BIDIRECTIONAL] Initializing: {source_lang.upper()} → {target_lang.upper()}...")
#     source_language = source_lang
#     target_language = target_lang
    
#     try:
#         if bidirectional_camera is not None:
#             print("🔄 [BIDIRECTIONAL] Releasing existing camera...")
#             try:
#                 bidirectional_camera.release()
#             except:
#                 pass
#             time.sleep(1)
#             bidirectional_camera = None
        
#         if bidirectional_recognizer is not None:
#             try:
#                 del bidirectional_recognizer
#             except:
#                 pass
#             bidirectional_recognizer = None
        
#         from gesture_recognition import GestureRecognizer
#         bidirectional_recognizer = GestureRecognizer(language=source_lang)
        
#         print("📷 [BIDIRECTIONAL] Opening camera...")
#         bidirectional_camera = cv2.VideoCapture(0, cv2.CAP_DSHOW)
        
#         if not bidirectional_camera.isOpened():
#             print("❌ [BIDIRECTIONAL] Failed with DirectShow, trying default...")
#             bidirectional_camera = cv2.VideoCapture(0)
            
#         if not bidirectional_camera.isOpened():
#             print("❌ [BIDIRECTIONAL] Failed to open camera")
#             return False
            
#         bidirectional_camera.set(cv2.CAP_PROP_FRAME_WIDTH, 640)
#         bidirectional_camera.set(cv2.CAP_PROP_FRAME_HEIGHT, 480)
#         bidirectional_camera.set(cv2.CAP_PROP_BUFFERSIZE, 1)
        
#         ret, frame = bidirectional_camera.read()
#         if not ret:
#             print("❌ [BIDIRECTIONAL] Failed to read from camera")
#             bidirectional_camera.release()
#             bidirectional_camera = None
#             return False
        
#         is_bidirectional_running = True
#         print(f"✅ [BIDIRECTIONAL] Translation initialized")
        
#         global bidirectional_text, translated_video_queue, current_translated_video, gesture_buffer
#         bidirectional_text = ""
#         translated_video_queue = []
#         current_translated_video = None
#         gesture_buffer = []  # Reset gesture buffer
        
#         thread = threading.Thread(target=process_bidirectional_frames, daemon=True)
#         thread.start()
        
#         return True
        
#     except Exception as e:
#         print(f"❌ [BIDIRECTIONAL] Failed to initialize: {e}")
#         if bidirectional_camera:
#             bidirectional_camera.release()
#         bidirectional_camera = None
#         is_bidirectional_running = False
#         return False

# def generate_bidirectional_frames():
#     """Generate frames for BIDIRECTIONAL streaming"""
#     global is_bidirectional_streaming
    
#     if is_bidirectional_streaming:
#         print("⚠️ [BIDIRECTIONAL] Already streaming")
#         return
    
#     is_bidirectional_streaming = True
#     print("📡 [BIDIRECTIONAL] Starting stream...")
    
#     try:
#         while is_bidirectional_running:
#             with bidirectional_frame_lock:
#                 if bidirectional_frame is None:
#                     time.sleep(0.1)
#                     continue
#                 frame = bidirectional_frame.copy()
            
#             ret, buffer = cv2.imencode('.jpg', frame, [cv2.IMWRITE_JPEG_QUALITY, 85])
#             if not ret:
#                 continue
            
#             yield (b'--frame\r\n'
#                    b'Content-Type: image/jpeg\r\n\r\n' + buffer.tobytes() + b'\r\n')
            
#             time.sleep(0.033)
#     except Exception as e:
#         print(f"❌ [BIDIRECTIONAL] Stream error: {e}")
#     finally:
#         is_bidirectional_streaming = False
#         print("📡 [BIDIRECTIONAL] Stream ended")

# def stop_bidirectional_recognition():
#     """Stop BIDIRECTIONAL translation"""
#     global is_bidirectional_running, bidirectional_camera, bidirectional_frame, bidirectional_recognizer
#     global gesture_buffer
    
#     print("🔄 [BIDIRECTIONAL] Stopping...")
#     is_bidirectional_running = False
#     time.sleep(1)
    
#     if bidirectional_camera:
#         try:
#             bidirectional_camera.release()
#             print("✅ [BIDIRECTIONAL] Camera released")
#         except Exception as e:
#             print(f"❌ [BIDIRECTIONAL] Error releasing camera: {e}")
#         bidirectional_camera = None
    
#     if bidirectional_recognizer:
#         try:
#             del bidirectional_recognizer
#             print("✅ [BIDIRECTIONAL] Recognizer cleaned up")
#         except Exception as e:
#             print(f"❌ [BIDIRECTIONAL] Error cleaning up: {e}")
#         bidirectional_recognizer = None
    
#     bidirectional_frame = None
#     gesture_buffer = []  # Clear buffer
#     cv2.destroyAllWindows()
#     print("✅ [BIDIRECTIONAL] Stopped")

# # ==================== VIDEO CALL RECOGNITION ====================

# def init_call_recognition(language="asl", session_id="default"):
#     """Initialize VIDEO CALL sign recognition"""
#     global call_recognizer, call_camera, is_call_running, call_language, call_session_gestures
    
#     print(f"🔧 [CALL] Initializing {language.upper()} recognition for session {session_id}...")
#     call_language = language
    
#     try:
#         if call_camera is not None:
#             print("🔄 [CALL] Releasing existing camera...")
#             try:
#                 call_camera.release()
#             except:
#                 pass
#             time.sleep(1)
#             call_camera = None
        
#         if call_recognizer is not None:
#             try:
#                 del call_recognizer
#             except:
#                 pass
#             call_recognizer = None
        
#         from gesture_recognition import GestureRecognizer
#         call_recognizer = GestureRecognizer(language=language)
        
#         print("📷 [CALL] Opening camera...")
#         call_camera = cv2.VideoCapture(0, cv2.CAP_DSHOW)
        
#         if not call_camera.isOpened():
#             print("❌ [CALL] Failed with DirectShow, trying default...")
#             call_camera = cv2.VideoCapture(0)
            
#         if not call_camera.isOpened():
#             print("❌ [CALL] Failed to open camera")
#             return False
            
#         call_camera.set(cv2.CAP_PROP_FRAME_WIDTH, 640)
#         call_camera.set(cv2.CAP_PROP_FRAME_HEIGHT, 480)
#         call_camera.set(cv2.CAP_PROP_BUFFERSIZE, 1)
        
#         ret, frame = call_camera.read()
#         if not ret:
#             print("❌ [CALL] Failed to read from camera")
#             call_camera.release()
#             call_camera = None
#             return False
        
#         is_call_running = True
#         print(f"✅ [CALL] {language.upper()} recognition initialized")
        
#         global call_sentence
#         call_sentence = ""
#         call_session_gestures = []
        
#         thread = threading.Thread(target=process_call_frames, daemon=True)
#         thread.start()
        
#         return True
        
#     except Exception as e:
#         print(f"❌ [CALL] Failed to initialize: {e}")
#         if call_camera:
#             call_camera.release()
#         call_camera = None
#         is_call_running = False
#         return False

# def process_call_frames():
#     """Process frames for VIDEO CALL recognition"""
#     global call_frame, call_gesture, call_sentence, call_language
#     global last_call_time, call_session_gestures
    
#     print(f"🎥 [CALL] Starting frame processing...")
    
#     while is_call_running:
#         try:
#             if not call_camera or not call_camera.isOpened():
#                 time.sleep(0.1)
#                 continue
            
#             ret, frame = call_camera.read()
#             if not ret:
#                 time.sleep(0.1)
#                 continue
            
#             frame = cv2.flip(frame, 1)
            
#             if call_recognizer:
#                 try:
#                     processed_frame, detected_gesture = call_recognizer.recognize_gesture(frame)
#                     call_gesture = detected_gesture
                    
#                     current_time = time.time()
#                     if (current_time - last_call_time > 2.0 and
#                         detected_gesture not in ["No hand detected", "Unknown", "Hand detected", "Error", "Analyzing...", "No gesture detected"]):
#                         call_sentence += detected_gesture + " "
#                         call_session_gestures.append(detected_gesture)
#                         last_call_time = current_time
#                         print(f"📝 [CALL] Added: {detected_gesture}")
                    
#                     # Add UI overlay for call mode
#                     height, width = processed_frame.shape[:2]
#                     overlay = processed_frame.copy()
#                     cv2.rectangle(overlay, (10, 10), (width - 10, 120), (0, 0, 0), -1)
#                     cv2.rectangle(overlay, (10, height - 60), (width - 10, height - 10), (0, 0, 0), -1)
#                     processed_frame = cv2.addWeighted(processed_frame, 0.7, overlay, 0.3, 0)
                    
#                     cv2.putText(processed_frame, f"Mode: Video Call - {call_language.upper()}", 
#                                (20, 30), cv2.FONT_HERSHEY_SIMPLEX, 0.6, (255, 255, 0), 2)
#                     cv2.putText(processed_frame, f"Gesture: {call_gesture}", 
#                                (20, 60), cv2.FONT_HERSHEY_SIMPLEX, 0.6, (0, 255, 0), 2)
#                     cv2.putText(processed_frame, f"Text: {call_sentence.strip()}", 
#                                (20, 90), cv2.FONT_HERSHEY_SIMPLEX, 0.5, (255, 255, 255), 1)
#                     cv2.putText(processed_frame, "Hold gesture for 2 seconds", 
#                                (20, height - 30), cv2.FONT_HERSHEY_SIMPLEX, 0.4, (255, 255, 0), 1)
                    
#                     with call_frame_lock:
#                         call_frame = processed_frame.copy()
                        
#                 except Exception as e:
#                     print(f"❌ [CALL] Processing error: {e}")
#                     with call_frame_lock:
#                         call_frame = frame.copy()
#             else:
#                 with call_frame_lock:
#                     call_frame = frame.copy()
            
#         except Exception as e:
#             print(f"❌ [CALL] Frame error: {e}")
#             time.sleep(0.1)
    
#     print("🛑 [CALL] Frame processing stopped")

# def generate_call_frames():
#     """Generate frames for VIDEO CALL streaming"""
#     print("📡 [CALL] Starting call stream...")
    
#     try:
#         while is_call_running:
#             with call_frame_lock:
#                 if call_frame is None:
#                     time.sleep(0.1)
#                     continue
#                 frame = call_frame.copy()
            
#             ret, buffer = cv2.imencode('.jpg', frame, [cv2.IMWRITE_JPEG_QUALITY, 85])
#             if not ret:
#                 continue
            
#             yield (b'--frame\r\n'
#                    b'Content-Type: image/jpeg\r\n\r\n' + buffer.tobytes() + b'\r\n')
            
#             time.sleep(0.033)
#     except Exception as e:
#         print(f"❌ [CALL] Stream error: {e}")

# def stop_call_recognition():
#     """Stop VIDEO CALL recognition"""
#     global is_call_running, call_camera, call_frame, call_recognizer, call_session_gestures
    
#     print("🔄 [CALL] Stopping recognition...")
#     is_call_running = False
#     time.sleep(1)
    
#     if call_camera:
#         try:
#             call_camera.release()
#             print("✅ [CALL] Camera released")
#         except Exception as e:
#             print(f"❌ [CALL] Error releasing camera: {e}")
#         call_camera = None
    
#     if call_recognizer:
#         try:
#             del call_recognizer
#             print("✅ [CALL] Recognizer cleaned up")
#         except Exception as e:
#             print(f"❌ [CALL] Error cleaning up: {e}")
#         call_recognizer = None
    
#     call_frame = None
#     call_session_gestures = []
#     cv2.destroyAllWindows()
#     print("✅ [CALL] Stopped")

# # ==================== FLASK ROUTES ====================

# # ===== TEXT TO SIGN ROUTES =====
# @app.route('/translate', methods=['POST'])
# def translate_text():
#     try:
#         data = request.json
#         text = data.get('text', '').strip()
#         language = data.get('language', 'asl')
#         sender = data.get('sender', 'caller')  # Add sender parameter
        
#         if not text:
#             return jsonify({'success': False, 'error': 'No text provided'})
        
#         if language not in SIGN_LANGUAGES:
#             language = DEFAULT_LANGUAGE
        
#         # Use sender-specific filename to avoid conflicts
#         if sender == 'caller':
#             output_filename = "caller_video.mp4"
#         else:
#             output_filename = "answerer_video.mp4"
            
#         output_path = os.path.join("static", output_filename)
        
#         # Remove previous video if exists
#         if os.path.exists(output_path):
#             try:
#                 os.remove(output_path)
#                 print(f"🗑️ Removed previous {sender} video")
#             except Exception as e:
#                 print(f"⚠️ Could not remove previous video: {e}")
        
#         success = text_to_sign(text, language, output_path)
        
#         if success and os.path.exists(output_path):
#             return jsonify({
#                 'success': True,
#                 'message': f'Video created for: {text}',
#                 'video_url': f'/api/session/get_video/{output_filename}',
#                 'video_filename': output_filename
#             })
#         else:
#             return jsonify({'success': False, 'error': 'Could not generate video'})
#     except Exception as e:
#         return jsonify({'success': False, 'error': str(e)})

# # New route for text-to-sign video
# @app.route('/video/text_to_sign')
# def serve_text_to_sign_video():
#     video_path = os.path.join("static", "latest_text_to_sign.mp4")
#     if os.path.exists(video_path):
#         print(f"🎬 Serving text-to-sign video: {video_path}")
#         return send_file(video_path, as_attachment=False, mimetype='video/mp4')
#     else:
#         print(f"❌ Text-to-sign video not found: {video_path}")
#         return jsonify({'error': 'Video not found'}), 404

# # Updated route for bidirectional video
# @app.route('/video/bidirectional')
# def serve_bidirectional_video():
#     video_path = os.path.join("static", "latest_combined.mp4")
#     if os.path.exists(video_path):
#         print(f"🎬 Serving bidirectional video: {video_path}")
#         return send_file(video_path, as_attachment=False, mimetype='video/mp4')
#     else:
#         print(f"❌ Bidirectional video not found: {video_path}")
#         return jsonify({'error': 'Video not found'}), 404

# # ===== VIDEO CALL ROUTES =====

# @app.route('/api/call/start_recognition', methods=['POST'])
# def start_call_recognition():
#     """Start sign recognition for video call"""
#     try:
#         data = request.json
#         language = data.get('language', 'asl')
#         session_id = data.get('session_id', 'default')
        
#         if language not in ['asl', 'bsl', 'isl']:
#             language = 'asl'
        
#         success = init_call_recognition(language, session_id)
        
#         if success:
#             return jsonify({
#                 'success': True,
#                 'message': f'Call recognition started for {language.upper()}',
#                 'language': language.upper(),
#                 'session_id': session_id
#             })
#         else:
#             return jsonify({'success': False, 'error': 'Failed to start recognition'})
            
#     except Exception as e:
#         return jsonify({'success': False, 'error': str(e)})

# @app.route('/api/call/stop_recognition', methods=['POST'])
# def stop_call_recognition_route():
#     """Stop sign recognition for video call"""
#     try:
#         stop_call_recognition()
#         return jsonify({'success': True, 'message': 'Call recognition stopped'})
#     except Exception as e:
#         return jsonify({'success': False, 'error': str(e)})

# @app.route('/api/call/get_recognized_text', methods=['GET'])
# def get_call_recognized_text():
#     """Get currently recognized text from video call"""
#     try:
#         return jsonify({
#             'success': True,
#             'text': call_sentence.strip(),
#             'current_gesture': call_gesture,
#             'gesture_count': len(call_session_gestures),
#             'running': is_call_running,
#             'language': call_language.upper()
#         })
#     except Exception as e:
#         return jsonify({'success': False, 'error': str(e)})

# @app.route('/api/call/translate_text', methods=['POST'])
# def call_translate_text():
#     """Translate text to sign language video for video call"""
#     try:
#         data = request.json
#         text = data.get('text', '').strip()
#         language = data.get('language', 'asl')
#         session_id = data.get('session_id', 'default')
        
#         if not text:
#             return jsonify({'success': False, 'error': 'No text provided'})
        
#         if language not in SIGN_LANGUAGES:
#             language = DEFAULT_LANGUAGE
        
#         # Create unique filename for this call session
#         output_filename = f"call_{session_id}.mp4"
#         output_path = os.path.join("static", output_filename)
        
#         # Remove previous video if exists
#         if os.path.exists(output_path):
#             try:
#                 os.remove(output_path)
#             except Exception as e:
#                 print(f"⚠️ Could not remove previous video: {e}")
        
#         success = text_to_sign(text, language, output_path)
        
#         if success and os.path.exists(output_path):
#             return jsonify({
#                 'success': True,
#                 'video_url': f'/api/session/get_video/{output_filename}?t={int(time.time() * 1000)}',
#                 'message': f'Video created for: {text}',
#                 'filename': output_filename
#             })
#         else:
#             return jsonify({'success': False, 'error': 'Could not generate video'})
            
#     except Exception as e:
#         return jsonify({'success': False, 'error': str(e)})

# @app.route('/api/call/feed')
# def call_feed():
#     """Video feed for call recognition"""
#     if not is_call_running:
#         return jsonify({'error': 'Call recognition not running'}), 400
#     return Response(generate_call_frames(), 
#                    mimetype='multipart/x-mixed-replace; boundary=frame')

# @app.route('/api/call/clear_text', methods=['POST'])
# def clear_call_text():
#     """Clear the recognized text for video call"""
#     global call_sentence, call_session_gestures
#     call_sentence = ""
#     call_session_gestures = []
#     return jsonify({'success': True, 'message': 'Call text cleared'})

# # ===== BIDIRECTIONAL TRANSLATION ROUTES =====
# @app.route('/start_bidirectional')
# def start_bidirectional():
#     global bidirectional_text, translated_video_queue, current_translated_video, gesture_buffer
#     try:
#         source = request.args.get('source', 'asl')
#         target = request.args.get('target', 'bsl')
        
#         if source not in ['asl', 'bsl', 'isl']:
#             source = 'asl'
#         if target not in ['asl', 'bsl', 'isl']:
#             target = 'bsl'
            
#         print(f"🔄 [BIDIRECTIONAL] Starting: {source.upper()} → {target.upper()}...")
        
#         stop_bidirectional_recognition()
#         time.sleep(2)
        
#         success = init_bidirectional_recognition(source, target)
#         if success:
#             bidirectional_text = ""
#             translated_video_queue = []
#             current_translated_video = None
#             gesture_buffer = []
#             return jsonify({
#                 'success': True, 
#                 'message': f'Translation started: {source.upper()} → {target.upper()}',
#                 'source': source.upper(),
#                 'target': target.upper()
#             })
#         else:
#             return jsonify({'success': False, 'error': 'Failed to start translation'})
#     except Exception as e:
#         return jsonify({'success': False, 'error': str(e)})

# @app.route('/stop_bidirectional')
# def stop_bidirectional():
#     stop_bidirectional_recognition()
#     return jsonify({'success': True, 'message': 'Translation stopped'})

# @app.route('/bidirectional_feed')
# def bidirectional_feed():
#     if not is_bidirectional_running:
#         return jsonify({'error': 'Translation not running'}), 400
#     return Response(generate_bidirectional_frames(), 
#                    mimetype='multipart/x-mixed-replace; boundary=frame')

# # Add a new route to get specific bidirectional video
# @app.route('/api/bidirectional/video/<filename>')
# def get_bidirectional_video(filename):
#     """Serve bidirectional video files"""
#     try:
#         # Security check
#         if '..' in filename or filename.startswith('/'):
#             return jsonify({'error': 'Invalid filename'}), 400
            
#         video_path = os.path.join("static", filename)
#         if os.path.exists(video_path):
#             return send_file(video_path, as_attachment=False, mimetype='video/mp4')
#         return jsonify({'error': 'Video not found'}), 404
#     except Exception as e:
#         return jsonify({'error': str(e)}), 500

# # Update the get_bidirectional_data route
# @app.route('/get_bidirectional_data')
# def get_bidirectional_data():
#     with video_queue_lock:
#         latest_video = current_translated_video.copy() if current_translated_video else None
    
#     # Get all bidirectional videos
#     bidirectional_videos = []
#     static_dir = "static"
#     if os.path.exists(static_dir):
#         for filename in os.listdir(static_dir):
#             if filename.startswith('bidirectional_') and filename.endswith('.mp4'):
#                 file_path = os.path.join(static_dir, filename)
#                 file_time = os.path.getctime(file_path)
#                 bidirectional_videos.append({
#                     'filename': filename,
#                     'timestamp': file_time,
#                     'url': f'/api/bidirectional/video/{filename}'
#                 })
        
#         # Sort by timestamp (newest first)
#         bidirectional_videos.sort(key=lambda x: x['timestamp'], reverse=True)
    
#     return jsonify({
#         'current_gesture': bidirectional_gesture,
#         'text': bidirectional_text.strip(),
#         'running': is_bidirectional_running,
#         'source_language': source_language.upper(),
#         'target_language': target_language.upper(),
#         'latest_video': latest_video,
#         'all_videos': bidirectional_videos[:5],  # Return last 5 videos
#         'buffer_count': len(gesture_buffer),
#         'buffer_max': COMBINE_AFTER_GESTURES
#     })

# @app.route('/clear_bidirectional')
# def clear_bidirectional():
#     global bidirectional_text, gesture_buffer
#     bidirectional_text = ""
#     gesture_buffer = []  # Clear buffer when clearing text
#     return jsonify({'success': True, 'message': 'Translation text and buffer cleared'})

# @app.route('/get_translated_videos')
# def get_translated_videos():
#     """Get list of all translated videos"""
#     with video_queue_lock:
#         videos = translated_video_queue.copy()
    
#     # Check if latest combined video exists
#     latest_video_path = os.path.join("static", "latest_combined.mp4")
#     has_latest_video = os.path.exists(latest_video_path)
    
#     return jsonify({
#         'success': True,
#         'videos': videos,
#         'has_latest_video': has_latest_video,
#         'buffer_count': len(gesture_buffer),
#         'buffer_max': COMBINE_AFTER_GESTURES
#     })

# # ===== DEBUG ROUTE =====
# @app.route('/debug')
# def debug_info():
#     # Check if latest videos exist
#     text_to_sign_exists = os.path.exists(os.path.join("static", "latest_text_to_sign.mp4"))
#     bidirectional_exists = os.path.exists(os.path.join("static", "latest_combined.mp4"))
#     caller_video_exists = os.path.exists(os.path.join("static", "caller_video.mp4"))
#     answerer_video_exists = os.path.exists(os.path.join("static", "answerer_video.mp4"))
    
#     return jsonify({
#         'text_to_sign': {
#             'languages': list(SIGN_LANGUAGES.keys()),
#             'has_latest_video': text_to_sign_exists,
#             'video_path': 'latest_text_to_sign.mp4',
#             'caller_video': caller_video_exists,
#             'answerer_video': answerer_video_exists
#         },
#         'bidirectional': {
#             'source': source_language,
#             'target': target_language,
#             'status': 'running' if is_bidirectional_running else 'stopped',
#             'text': bidirectional_text,
#             'streaming': is_bidirectional_streaming,
#             'video_count': len(translated_video_queue),
#             'has_latest_video': bidirectional_exists,
#             'video_path': 'latest_combined.mp4',
#             'buffer_count': len(gesture_buffer),
#             'buffer_max': COMBINE_AFTER_GESTURES
#         },
#         'video_call': {
#             'status': 'running' if is_call_running else 'stopped',
#             'language': call_language,
#             'sentence': call_sentence,
#             'gesture_count': len(call_session_gestures)
#         },
#         'session': {
#             'caller': session_data['caller'],
#             'answerer': session_data['answerer'],
#             'call_active': session_data['call_active'],
#             'mode': session_data['mode'],
#             'language': session_data['language'],
#             'caller_language': session_data['caller_language'],
#             'answerer_language': session_data['answerer_language'],
#             'message_count': len(session_data['messages']),
#             'caller_text': session_data['caller_text'],
#             'answerer_text': session_data['answerer_text'],
#             'last_video_filename': session_data['last_video_filename'],
#             'last_video_sender': session_data['last_video_sender'],
#             'call_start_time': session_data['call_start_time'],
#             'participants_online': session_data['participants_online']
#         }
#     })

# if __name__ == '__main__':
#     os.makedirs("static", exist_ok=True)
    
#     print("🚀 Starting Complete Sign Language Translation App...")
#     print("\n📁 Available Sign Languages:")
#     for lang in SIGN_LANGUAGES:
#         signs = get_words_in_database(lang)
#         print(f"   - {lang.upper()}: {len(signs)} signs")
    
#     print(f"\n🔄 Bidirectional Translation: Combines videos every {COMBINE_AFTER_GESTURES} gestures")
#     print("🎬 Video Features:")
#     print("   - EXTRA LARGE output frames (500px height)")
#     print("   - Latest videos REPLACE previous ones")
#     print("   - High quality encoding (3000k bitrate)")
#     print("   - Separate caller/answerer video files")
#     print("   - Automatic session cleanup (every 5 minutes)")
#     print("\n🌐 Server starting on http://localhost:5001")
#     print("\n✨ Features:")
#     print("   1️⃣  Text to Sign - Convert text to LARGE sign language videos")
#     print("   2️⃣  Sign to Text - Convert signs to text")
#     print("   3️⃣  Bidirectional Mode - Real-time cross-language translation")
#     print("   4️⃣  Video Call - Real-time video calls with translation")
#     print("   5️⃣  Session Management - Multi-user call sessions with video tracking")
#     print("\n   Supported Languages: ASL, BSL, ISL (with 2-hand detection for BSL & ISL)")
#     print("\n" + "="*60)
    
#     app.run(host='0.0.0.0', port=5001, debug=True, threaded=True)



# v22-trying to make dataset worthwhile
from flask import Flask, render_template, request, jsonify, send_file, Response
import sys
import os
import nltk
import re
import cv2
import time
import threading
import uuid
import shutil
from nltk.tokenize import word_tokenize
from difflib import SequenceMatcher
from moviepy.editor import VideoFileClip, concatenate_videoclips

sys.path.append(os.path.dirname(__file__))

app = Flask(__name__)

try:
    nltk.data.find("tokenizers/punkt")
except LookupError:
    nltk.download("punkt")

# CONSTANTS
BASE_DIR = os.path.dirname(os.path.abspath(__file__))
SIGN_LANGUAGES = {
    "asl": "signs",
    "bsl": "signs_bsl", 
    "isl": "signs_isl"
}
DEFAULT_LANGUAGE = "asl"
SIMILARITY_RATIO = 0.9

# Global variables for VIDEO CALL recognition
call_recognizer = None
call_camera = None
is_call_running = False
call_gesture = "No gesture detected"
call_sentence = ""
last_call_time = time.time()
call_frame = None
call_frame_lock = threading.Lock()
call_language = "asl"
call_session_gestures = []

# Global variables for BIDIRECTIONAL translation
bidirectional_recognizer = None
bidirectional_camera = None
is_bidirectional_running = False
bidirectional_gesture = "No gesture detected"
bidirectional_text = ""
last_bidirectional_time = time.time()
bidirectional_frame = None
bidirectional_frame_lock = threading.Lock()
is_bidirectional_streaming = False
source_language = "asl"
target_language = "bsl"
translated_video_queue = []  # Queue to store generated videos
current_translated_video = None
video_queue_lock = threading.Lock()
gesture_buffer = []  # Buffer to store gestures for combined video
COMBINE_AFTER_GESTURES = 7  # Combine videos after 7 gestures

# ==================== SESSION MANAGEMENT ====================

# Enhanced session variables with bidirectional mode support
session_data = {
    'caller': None,
    'answerer': None,
    'call_active': False,
    'mode': 'text-to-sign',
    'language': 'asl',
    'caller_language': 'asl',  # For bidirectional mode
    'answerer_language': 'bsl',  # For bidirectional mode
    'messages': [],
    'caller_text': '',
    'answerer_text': '',
    'last_video_filename': None,
    'last_video_sender': None,
    'call_start_time': None,
    'participants_online': {
        'caller': False,
        'answerer': False
    }
}

# ==================== TEXT TO SIGN FUNCTIONS ====================

def get_signs_path(language):
    folder_name = SIGN_LANGUAGES.get(language, SIGN_LANGUAGES[DEFAULT_LANGUAGE])
    return os.path.join(BASE_DIR, folder_name)

def get_words_in_database(language):
    signs_path = get_signs_path(language)
    if not os.path.exists(signs_path):
        return []
    vids = [f for f in os.listdir(signs_path) if f.endswith(".mp4")]
    vid_names = [v[:-4].lower() for v in vids]
    return vid_names

def similar(a, b):
    return SequenceMatcher(None, a, b).ratio()

def find_in_db(w, language):
    phrase_match = f"{w.replace(' ', '_')}".lower()
    available_signs = get_words_in_database(language)
    if phrase_match in available_signs:
        return phrase_match
    best_score = -1.0
    best_vid_name = None
    for v in available_signs:
        s = similar(w, v)
        if s > best_score:
            best_score = s
            best_vid_name = v
    if best_score >= SIMILARITY_RATIO:
        return best_vid_name
    return None

def spell_word(word, language):
    available_signs = get_words_in_database(language)
    spelled = []
    for ch in word:
        if ch in available_signs:
            spelled.append(ch)
        else:
            return None
    return spelled

def merge_signs(sign_sequence, language, output_path):
    """Merge multiple signs into one video with larger frame"""
    clips = []
    signs_path = get_signs_path(language)
    for sign in sign_sequence:
        sign_path = os.path.join(signs_path, f"{sign}.mp4")
        if os.path.exists(sign_path):
            try:
                clip = VideoFileClip(sign_path, audio=False)
                # Increase frame size significantly - much larger and wider
                clip = clip.resize(height=500)  # Increased to 500px for better visibility
                clip = clip.without_audio()
                clips.append(clip)
            except Exception as e:
                print(f"❌ Error loading sign {sign}: {e}")
                return False
        else:
            print(f"❌ Sign not found: {sign_path}")
            return False
    if clips:
        try:
            final_clip = concatenate_videoclips(clips, method="compose")
            os.makedirs(os.path.dirname(output_path), exist_ok=True)
            
            # Use higher quality settings for better output
            final_clip.write_videofile(
                output_path, 
                codec="libx264", 
                audio=False, 
                fps=24,
                bitrate="3000k"  # Higher bitrate for better quality
            )
            for clip in clips:
                clip.close()
            final_clip.close()
            return True
        except Exception as e:
            print(f"❌ Error merging signs: {e}")
            return False
    return False

def text_to_sign(text, language, output_path):
    """Enhanced text to sign translation with phrase matching and fuzzy search"""
    sanitized_text = re.sub(r"[^a-zA-Z\s]", "", text).lower()
    
    # Get all available signs for this language
    available_signs = get_words_in_database(language)
    
    # First, try to find the longest possible phrases
    words = sanitized_text.split()
    final_sequence = []
    i = 0
    
    while i < len(words):
        # Try to find the longest phrase starting from current position
        longest_match = None
        longest_length = 0
        
        # Check phrases of decreasing length (from longest possible to single word)
        for length in range(min(5, len(words) - i), 0, -1):  # Check up to 5-word phrases
            phrase = "_".join(words[i:i+length])
            
            # Direct match
            if phrase in available_signs:
                if length > longest_length:
                    longest_match = phrase
                    longest_length = length
                    break  # Found the longest match, no need to check shorter ones
            
            # Fuzzy match
            else:
                best_score = -1.0
                best_match = None
                for sign in available_signs:
                    s = similar(phrase, sign)
                    if s > best_score and s >= SIMILARITY_RATIO:
                        best_score = s
                        best_match = sign
                if best_match and length > longest_length:
                    longest_match = best_match
                    longest_length = length
                    break
        
        # If we found a phrase match
        if longest_match:
            final_sequence.append(longest_match)
            i += longest_length  # Skip the words we just matched
        else:
            # No phrase found, try single word
            w = words[i]
            db_match = find_in_db(w, language)
            if db_match:
                final_sequence.append(db_match)
            else:
                # Try spelling the word
                spelled = spell_word(w, language)
                if spelled:
                    final_sequence.extend(spelled)
                else:
                    # If we can't find or spell the word, just skip it
                    print(f"⚠️ Could not find sign for: {w}")
            i += 1
    
    if final_sequence:
        print(f"🔍 Translation sequence: {final_sequence}")
        return merge_signs(final_sequence, language, output_path)
    return False

# ==================== BIDIRECTIONAL TRANSLATION FUNCTIONS ====================

def create_combined_video(gesture_sequence, target_language, session_type="caller"):
    """Create a combined video from multiple gestures with unique filename"""
    if not gesture_sequence:
        return None
    
    # Use unique filename for each video generation
    unique_id = str(uuid.uuid4())[:8]
    video_filename = f"bidirectional_{session_type}_{unique_id}.mp4"
    video_path = os.path.join("static", video_filename)
    
    success = merge_signs(gesture_sequence, target_language, video_path)
    
    if success:
        return {
            'filename': video_filename,
            'path': video_path,
            'timestamp': int(time.time() * 1000),
            'gestures': gesture_sequence,
            'count': len(gesture_sequence),
            'source_lang': source_language,
            'target_lang': target_language,
            'session_type': session_type
        }
    return None

def process_bidirectional_frames():
    """Process frames for BIDIRECTIONAL translation"""
    global bidirectional_frame, bidirectional_gesture, bidirectional_text
    global last_bidirectional_time, translated_video_queue, current_translated_video, gesture_buffer
    
    print(f"🎥 [BIDIRECTIONAL] Starting processing: {source_language.upper()} → {target_language.upper()}...")
    
    # Track which session is using bidirectional
    session_type = "unknown"
    
    while is_bidirectional_running:
        try:
            if not bidirectional_camera or not bidirectional_camera.isOpened():
                time.sleep(0.1)
                continue
            
            ret, frame = bidirectional_camera.read()
            if not ret:
                time.sleep(0.1)
                continue
            
            frame = cv2.flip(frame, 1)
            
            if bidirectional_recognizer:
                try:
                    processed_frame, detected_gesture = bidirectional_recognizer.recognize_gesture(frame)
                    bidirectional_gesture = detected_gesture
                    
                    current_time = time.time()
                    if (current_time - last_bidirectional_time > 2.0 and
                        detected_gesture not in ["No hand detected", "Unknown", "Hand detected", "Error", "Analyzing...", "No gesture detected"]):
                        
                        bidirectional_text += detected_gesture + " "
                        last_bidirectional_time = current_time
                        
                        # Translate the gesture
                        translated_gesture = translate_gesture_to_language(
                            detected_gesture, 
                            source_language, 
                            target_language
                        )
                        
                        if translated_gesture:
                            # Add to gesture buffer
                            gesture_buffer.append(translated_gesture)
                            print(f"📝 [BIDIRECTIONAL] Added to buffer: {detected_gesture} → {translated_gesture} (Buffer: {len(gesture_buffer)}/{COMBINE_AFTER_GESTURES})")
                            
                            # Check if we have enough gestures to combine
                            if len(gesture_buffer) >= COMBINE_AFTER_GESTURES:
                                print(f"🎬 [BIDIRECTIONAL] Creating combined video with {len(gesture_buffer)} gestures...")
                                
                                # Determine session type based on current languages
                                if source_language == session_data.get('caller_language', 'asl'):
                                    session_type = "caller"
                                else:
                                    session_type = "answerer"
                                
                                # Create combined video with unique filename
                                combined_video = create_combined_video(gesture_buffer, target_language, session_type)
                                
                                if combined_video:
                                    with video_queue_lock:
                                        # Add to queue and set as current
                                        translated_video_queue.append(combined_video)
                                        current_translated_video = combined_video
                                    
                                    print(f"✅ [BIDIRECTIONAL] Created combined video: {combined_video['filename']}")
                                    print(f"   ↳ Session: {session_type}")
                                    print(f"   ↳ Gestures: {', '.join(gesture_buffer)}")
                                    
                                    # Clear buffer after creating combined video
                                    gesture_buffer = []
                                else:
                                    print(f"❌ [BIDIRECTIONAL] Failed to create combined video")
                    
                    # Display buffer status on frame
                    height, width = processed_frame.shape[:2]
                    overlay = processed_frame.copy()
                    cv2.rectangle(overlay, (10, 10), (width - 10, 160), (0, 0, 0), -1)
                    cv2.rectangle(overlay, (10, height - 60), (width - 10, height - 10), (0, 0, 0), -1)
                    processed_frame = cv2.addWeighted(processed_frame, 0.7, overlay, 0.3, 0)
                    
                    cv2.putText(processed_frame, f"Mode: Bidirectional Translation", 
                               (20, 30), cv2.FONT_HERSHEY_SIMPLEX, 0.6, (255, 255, 0), 2)
                    cv2.putText(processed_frame, f"Input: {source_language.upper()}", 
                               (20, 60), cv2.FONT_HERSHEY_SIMPLEX, 0.6, (0, 255, 255), 2)
                    cv2.putText(processed_frame, f"Output: {target_language.upper()}", 
                               (20, 90), cv2.FONT_HERSHEY_SIMPLEX, 0.6, (255, 0, 255), 2)
                    cv2.putText(processed_frame, f"Gesture: {bidirectional_gesture}", 
                               (20, 120), cv2.FONT_HERSHEY_SIMPLEX, 0.6, (0, 255, 0), 2)
                    cv2.putText(processed_frame, f"Buffer: {len(gesture_buffer)}/{COMBINE_AFTER_GESTURES}", 
                               (20, 150), cv2.FONT_HERSHEY_SIMPLEX, 0.6, (255, 255, 255), 2)
                    cv2.putText(processed_frame, "Hold gesture for 2 seconds", 
                               (20, height - 30), cv2.FONT_HERSHEY_SIMPLEX, 0.4, (255, 255, 0), 1)
                    
                    with bidirectional_frame_lock:
                        bidirectional_frame = processed_frame.copy()
                        
                except Exception as e:
                    print(f"❌ [BIDIRECTIONAL] Processing error: {e}")
                    with bidirectional_frame_lock:
                        bidirectional_frame = frame.copy()
            else:
                with bidirectional_frame_lock:
                    bidirectional_frame = frame.copy()
            
        except Exception as e:
            print(f"❌ [BIDIRECTIONAL] Frame error: {e}")
            time.sleep(0.1)
    
    print("🛑 [BIDIRECTIONAL] Processing stopped")

def translate_gesture_to_language(gesture_text, source_lang, target_lang):
    """Translate gesture between sign languages"""
    if not gesture_text or gesture_text in ["No hand detected", "Unknown", "Hand detected", "Error", "Analyzing...", "No gesture detected"]:
        return None
    
    gesture_text_upper = gesture_text.upper()
    
    # For alphabets and common signs
    if len(gesture_text_upper) == 1 and gesture_text_upper.isalpha():
        return gesture_text_upper.lower()
    
    # ISL specific mappings
    if target_lang == "isl":
        isl_mappings = {
            "hello": "namaste",
            "thank you": "dhanyavad",
            "please": "kripaya",
            "yes": "haan",
            "no": "nahi",
            "sorry": "ksama",
            "help": "madad"
        }
        if gesture_text.lower() in isl_mappings:
            return isl_mappings[gesture_text.lower()]
    
    return gesture_text.lower()

def init_bidirectional_recognition(source_lang="asl", target_lang="bsl"):
    """Initialize BIDIRECTIONAL translation"""
    global bidirectional_recognizer, bidirectional_camera, is_bidirectional_running
    global source_language, target_language, gesture_buffer
    
    print(f"🔧 [BIDIRECTIONAL] Initializing: {source_lang.upper()} → {target_lang.upper()}...")
    source_language = source_lang
    target_language = target_lang
    
    try:
        if bidirectional_camera is not None:
            print("🔄 [BIDIRECTIONAL] Releasing existing camera...")
            try:
                bidirectional_camera.release()
            except:
                pass
            time.sleep(1)
            bidirectional_camera = None
        
        if bidirectional_recognizer is not None:
            try:
                del bidirectional_recognizer
            except:
                pass
            bidirectional_recognizer = None
        
        from gesture_recognition import GestureRecognizer
        bidirectional_recognizer = GestureRecognizer(language=source_lang)
        
        print("📷 [BIDIRECTIONAL] Opening camera...")
        bidirectional_camera = cv2.VideoCapture(0, cv2.CAP_DSHOW)
        
        if not bidirectional_camera.isOpened():
            print("❌ [BIDIRECTIONAL] Failed with DirectShow, trying default...")
            bidirectional_camera = cv2.VideoCapture(0)
            
        if not bidirectional_camera.isOpened():
            print("❌ [BIDIRECTIONAL] Failed to open camera")
            return False
            
        bidirectional_camera.set(cv2.CAP_PROP_FRAME_WIDTH, 640)
        bidirectional_camera.set(cv2.CAP_PROP_FRAME_HEIGHT, 480)
        bidirectional_camera.set(cv2.CAP_PROP_BUFFERSIZE, 1)
        
        ret, frame = bidirectional_camera.read()
        if not ret:
            print("❌ [BIDIRECTIONAL] Failed to read from camera")
            bidirectional_camera.release()
            bidirectional_camera = None
            return False
        
        is_bidirectional_running = True
        print(f"✅ [BIDIRECTIONAL] Translation initialized")
        
        global bidirectional_text, translated_video_queue, current_translated_video, gesture_buffer
        bidirectional_text = ""
        translated_video_queue = []
        current_translated_video = None
        gesture_buffer = []  # Reset gesture buffer
        
        thread = threading.Thread(target=process_bidirectional_frames, daemon=True)
        thread.start()
        
        return True
        
    except Exception as e:
        print(f"❌ [BIDIRECTIONAL] Failed to initialize: {e}")
        if bidirectional_camera:
            bidirectional_camera.release()
        bidirectional_camera = None
        is_bidirectional_running = False
        return False

def generate_bidirectional_frames():
    """Generate frames for BIDIRECTIONAL streaming"""
    global is_bidirectional_streaming
    
    if is_bidirectional_streaming:
        print("⚠️ [BIDIRECTIONAL] Already streaming")
        return
    
    is_bidirectional_streaming = True
    print("📡 [BIDIRECTIONAL] Starting stream...")
    
    try:
        while is_bidirectional_running:
            with bidirectional_frame_lock:
                if bidirectional_frame is None:
                    time.sleep(0.1)
                    continue
                frame = bidirectional_frame.copy()
            
            ret, buffer = cv2.imencode('.jpg', frame, [cv2.IMWRITE_JPEG_QUALITY, 85])
            if not ret:
                continue
            
            yield (b'--frame\r\n'
                   b'Content-Type: image/jpeg\r\n\r\n' + buffer.tobytes() + b'\r\n')
            
            time.sleep(0.033)
    except Exception as e:
        print(f"❌ [BIDIRECTIONAL] Stream error: {e}")
    finally:
        is_bidirectional_streaming = False
        print("📡 [BIDIRECTIONAL] Stream ended")

def stop_bidirectional_recognition():
    """Stop BIDIRECTIONAL translation"""
    global is_bidirectional_running, bidirectional_camera, bidirectional_frame, bidirectional_recognizer
    global gesture_buffer
    
    print("🔄 [BIDIRECTIONAL] Stopping...")
    is_bidirectional_running = False
    time.sleep(1)
    
    if bidirectional_camera:
        try:
            bidirectional_camera.release()
            print("✅ [BIDIRECTIONAL] Camera released")
        except Exception as e:
            print(f"❌ [BIDIRECTIONAL] Error releasing camera: {e}")
        bidirectional_camera = None
    
    if bidirectional_recognizer:
        try:
            del bidirectional_recognizer
            print("✅ [BIDIRECTIONAL] Recognizer cleaned up")
        except Exception as e:
            print(f"❌ [BIDIRECTIONAL] Error cleaning up: {e}")
        bidirectional_recognizer = None
    
    bidirectional_frame = None
    gesture_buffer = []  # Clear buffer
    cv2.destroyAllWindows()
    print("✅ [BIDIRECTIONAL] Stopped")

# ==================== VIDEO CALL RECOGNITION ====================

def init_call_recognition(language="asl", session_id="default"):
    """Initialize VIDEO CALL sign recognition"""
    global call_recognizer, call_camera, is_call_running, call_language, call_session_gestures
    
    print(f"🔧 [CALL] Initializing {language.upper()} recognition for session {session_id}...")
    call_language = language
    
    try:
        if call_camera is not None:
            print("🔄 [CALL] Releasing existing camera...")
            try:
                call_camera.release()
            except:
                pass
            time.sleep(1)
            call_camera = None
        
        if call_recognizer is not None:
            try:
                del call_recognizer
            except:
                pass
            call_recognizer = None
        
        from gesture_recognition import GestureRecognizer
        call_recognizer = GestureRecognizer(language=language)
        
        print("📷 [CALL] Opening camera...")
        call_camera = cv2.VideoCapture(0, cv2.CAP_DSHOW)
        
        if not call_camera.isOpened():
            print("❌ [CALL] Failed with DirectShow, trying default...")
            call_camera = cv2.VideoCapture(0)
            
        if not call_camera.isOpened():
            print("❌ [CALL] Failed to open camera")
            return False
            
        call_camera.set(cv2.CAP_PROP_FRAME_WIDTH, 640)
        call_camera.set(cv2.CAP_PROP_FRAME_HEIGHT, 480)
        call_camera.set(cv2.CAP_PROP_BUFFERSIZE, 1)
        
        ret, frame = call_camera.read()
        if not ret:
            print("❌ [CALL] Failed to read from camera")
            call_camera.release()
            call_camera = None
            return False
        
        is_call_running = True
        print(f"✅ [CALL] {language.upper()} recognition initialized")
        
        global call_sentence
        call_sentence = ""
        call_session_gestures = []
        
        thread = threading.Thread(target=process_call_frames, daemon=True)
        thread.start()
        
        return True
        
    except Exception as e:
        print(f"❌ [CALL] Failed to initialize: {e}")
        if call_camera:
            call_camera.release()
        call_camera = None
        is_call_running = False
        return False

def process_call_frames():
    """Process frames for VIDEO CALL recognition"""
    global call_frame, call_gesture, call_sentence, call_language
    global last_call_time, call_session_gestures
    
    print(f"🎥 [CALL] Starting frame processing...")
    
    while is_call_running:
        try:
            if not call_camera or not call_camera.isOpened():
                time.sleep(0.1)
                continue
            
            ret, frame = call_camera.read()
            if not ret:
                time.sleep(0.1)
                continue
            
            frame = cv2.flip(frame, 1)
            
            if call_recognizer:
                try:
                    processed_frame, detected_gesture = call_recognizer.recognize_gesture(frame)
                    call_gesture = detected_gesture
                    
                    current_time = time.time()
                    if (current_time - last_call_time > 2.0 and
                        detected_gesture not in ["No hand detected", "Unknown", "Hand detected", "Error", "Analyzing...", "No gesture detected"]):
                        call_sentence += detected_gesture + " "
                        call_session_gestures.append(detected_gesture)
                        last_call_time = current_time
                        print(f"📝 [CALL] Added: {detected_gesture}")
                    
                    # Add UI overlay for call mode
                    height, width = processed_frame.shape[:2]
                    overlay = processed_frame.copy()
                    cv2.rectangle(overlay, (10, 10), (width - 10, 120), (0, 0, 0), -1)
                    cv2.rectangle(overlay, (10, height - 60), (width - 10, height - 10), (0, 0, 0), -1)
                    processed_frame = cv2.addWeighted(processed_frame, 0.7, overlay, 0.3, 0)
                    
                    cv2.putText(processed_frame, f"Mode: Video Call - {call_language.upper()}", 
                               (20, 30), cv2.FONT_HERSHEY_SIMPLEX, 0.6, (255, 255, 0), 2)
                    cv2.putText(processed_frame, f"Gesture: {call_gesture}", 
                               (20, 60), cv2.FONT_HERSHEY_SIMPLEX, 0.6, (0, 255, 0), 2)
                    cv2.putText(processed_frame, f"Text: {call_sentence.strip()}", 
                               (20, 90), cv2.FONT_HERSHEY_SIMPLEX, 0.5, (255, 255, 255), 1)
                    cv2.putText(processed_frame, "Hold gesture for 2 seconds", 
                               (20, height - 30), cv2.FONT_HERSHEY_SIMPLEX, 0.4, (255, 255, 0), 1)
                    
                    with call_frame_lock:
                        call_frame = processed_frame.copy()
                        
                except Exception as e:
                    print(f"❌ [CALL] Processing error: {e}")
                    with call_frame_lock:
                        call_frame = frame.copy()
            else:
                with call_frame_lock:
                    call_frame = frame.copy()
            
        except Exception as e:
            print(f"❌ [CALL] Frame error: {e}")
            time.sleep(0.1)
    
    print("🛑 [CALL] Frame processing stopped")

def generate_call_frames():
    """Generate frames for VIDEO CALL streaming"""
    print("📡 [CALL] Starting call stream...")
    
    try:
        while is_call_running:
            with call_frame_lock:
                if call_frame is None:
                    time.sleep(0.1)
                    continue
                frame = call_frame.copy()
            
            ret, buffer = cv2.imencode('.jpg', frame, [cv2.IMWRITE_JPEG_QUALITY, 85])
            if not ret:
                continue
            
            yield (b'--frame\r\n'
                   b'Content-Type: image/jpeg\r\n\r\n' + buffer.tobytes() + b'\r\n')
            
            time.sleep(0.033)
    except Exception as e:
        print(f"❌ [CALL] Stream error: {e}")

def stop_call_recognition():
    """Stop VIDEO CALL recognition"""
    global is_call_running, call_camera, call_frame, call_recognizer, call_session_gestures
    
    print("🔄 [CALL] Stopping recognition...")
    is_call_running = False
    time.sleep(1)
    
    if call_camera:
        try:
            call_camera.release()
            print("✅ [CALL] Camera released")
        except Exception as e:
            print(f"❌ [CALL] Error releasing camera: {e}")
        call_camera = None
    
    if call_recognizer:
        try:
            del call_recognizer
            print("✅ [CALL] Recognizer cleaned up")
        except Exception as e:
            print(f"❌ [CALL] Error cleaning up: {e}")
        call_recognizer = None
    
    call_frame = None
    call_session_gestures = []
    cv2.destroyAllWindows()
    print("✅ [CALL] Stopped")

# Session cleanup thread
def session_cleanup_worker():
    """Background thread to clean up old sessions and videos"""
    while True:
        try:
            # Clean up old video files (older than 1 hour)
            static_dir = "static"
            if os.path.exists(static_dir):
                for filename in os.listdir(static_dir):
                    if filename.endswith('.mp4'):
                        file_path = os.path.join(static_dir, filename)
                        # Skip latest files and keep recent bidirectional videos
                        if (filename not in ['latest_text_to_sign.mp4', 'latest_combined.mp4', 
                                          'caller_video.mp4', 'answerer_video.mp4'] and
                            not filename.startswith('bidirectional_')):
                            file_age = time.time() - os.path.getctime(file_path)
                            if file_age > 3600:  # 1 hour
                                try:
                                    os.remove(file_path)
                                    print(f"🧹 Cleaned up old video: {filename}")
                                except Exception as e:
                                    print(f"⚠️ Could not clean up {filename}: {e}")
                        
                        # Clean up old bidirectional videos (keep only last 10)
                        if filename.startswith('bidirectional_'):
                            file_age = time.time() - os.path.getctime(file_path)
                            if file_age > 7200:  # 2 hours
                                try:
                                    os.remove(file_path)
                                    print(f"🧹 Cleaned up old bidirectional video: {filename}")
                                except Exception as e:
                                    print(f"⚠️ Could not clean up {filename}: {e}")
            
            # Clean up old messages (keep only last 100)
            if len(session_data['messages']) > 100:
                session_data['messages'] = session_data['messages'][-100:]
                
        except Exception as e:
            print(f"❌ Session cleanup error: {e}")
        
        time.sleep(300)  # Run every 5 minutes

# Start cleanup thread
cleanup_thread = threading.Thread(target=session_cleanup_worker, daemon=True)
cleanup_thread.start()

@app.route('/')
def index():
    return render_template('index.html')

@app.route('/caller')
def caller():
    return render_template('caller.html')

@app.route('/answerer')
def answerer():
    return render_template('answerer.html')

@app.route('/api/session/join', methods=['POST'])
def join_session():
    try:
        data = request.json
        device_id = data.get('device_id')
        role = data.get('role')  # Optional: allow specifying role
        
        if not session_data['caller']:
            # First person becomes caller
            session_data['caller'] = device_id
            session_data['participants_online']['caller'] = True
            return jsonify({
                'success': True,
                'role': 'caller',
                'message': 'You are the caller',
                'session_id': device_id
            })
        elif not session_data['answerer']:
            # Second person becomes answerer
            session_data['answerer'] = device_id
            session_data['participants_online']['answerer'] = True
            return jsonify({
                'success': True,
                'role': 'answerer', 
                'message': 'You are the answerer',
                'session_id': device_id
            })
        else:
            # Check if it's a reconnection
            if device_id == session_data['caller']:
                session_data['participants_online']['caller'] = True
                return jsonify({
                    'success': True,
                    'role': 'caller',
                    'message': 'Reconnected as caller',
                    'session_id': device_id
                })
            elif device_id == session_data['answerer']:
                session_data['participants_online']['answerer'] = True
                return jsonify({
                    'success': True,
                    'role': 'answerer',
                    'message': 'Reconnected as answerer',
                    'session_id': device_id
                })
            else:
                return jsonify({
                    'success': False,
                    'error': 'Session is full (2 participants maximum)'
                })
            
    except Exception as e:
        return jsonify({'success': False, 'error': str(e)})

@app.route('/api/session/start_call', methods=['POST'])
def start_call():
    try:
        data = request.json
        session_data['call_active'] = True
        session_data['mode'] = data.get('mode', 'text-to-sign')
        session_data['language'] = data.get('language', 'asl')
        session_data['caller_language'] = data.get('caller_language', 'asl')
        session_data['answerer_language'] = data.get('answerer_language', 'bsl')
        session_data['messages'] = []
        session_data['caller_text'] = ''
        session_data['answerer_text'] = ''
        session_data['last_video_filename'] = None
        session_data['last_video_sender'] = None
        session_data['call_start_time'] = time.time()
        
        # Add call start message
        start_message = {
            'from': 'system',
            'type': 'system',
            'content': 'Call started',
            'timestamp': session_data['call_start_time']
        }
        session_data['messages'].append(start_message)
        
        return jsonify({
            'success': True,
            'message': 'Call started',
            'call_start_time': session_data['call_start_time'],
            'mode': session_data['mode'],
            'caller_language': session_data['caller_language'],
            'answerer_language': session_data['answerer_language']
        })
    except Exception as e:
        return jsonify({'success': False, 'error': str(e)})

@app.route('/api/session/end_call', methods=['POST'])
def end_call():
    try:
        call_duration = None
        if session_data['call_start_time']:
            call_duration = time.time() - session_data['call_start_time']
        
        # Add call end message
        end_message = {
            'from': 'system',
            'type': 'system',
            'content': f'Call ended. Duration: {int(call_duration)} seconds' if call_duration else 'Call ended',
            'timestamp': time.time()
        }
        session_data['messages'].append(end_message)
        
        session_data['call_active'] = False
        session_data['call_start_time'] = None
        
        return jsonify({
            'success': True, 
            'message': 'Call ended',
            'call_duration': call_duration
        })
    except Exception as e:
        return jsonify({'success': False, 'error': str(e)})

@app.route('/api/session/join_call', methods=['POST'])
def join_call():
    try:
        data = request.json
        role = data.get('role')
        
        if role == 'caller':
            session_data['participants_online']['caller'] = True
        elif role == 'answerer':
            session_data['participants_online']['answerer'] = True
            
        join_message = {
            'from': 'system',
            'type': 'system',
            'content': f'{role.capitalize()} joined the call',
            'timestamp': time.time()
        }
        session_data['messages'].append(join_message)
        
        return jsonify({'success': True, 'message': 'Joined call'})
    except Exception as e:
        return jsonify({'success': False, 'error': str(e)})

@app.route('/api/session/leave_call', methods=['POST'])
def leave_call():
    try:
        data = request.json
        role = data.get('role')
        
        if role == 'caller':
            session_data['participants_online']['caller'] = False
        elif role == 'answerer':
            session_data['participants_online']['answerer'] = False
            
        leave_message = {
            'from': 'system',
            'type': 'system',
            'content': f'{role.capitalize()} left the call',
            'timestamp': time.time()
        }
        session_data['messages'].append(leave_message)
        
        # If both participants leave, end the call
        if not session_data['participants_online']['caller'] and not session_data['participants_online']['answerer']:
            session_data['call_active'] = False
            session_data['call_start_time'] = None
        
        return jsonify({'success': True, 'message': 'Left call'})
    except Exception as e:
        return jsonify({'success': False, 'error': str(e)})

@app.route('/api/session/send_message', methods=['POST'])
def send_message():
    try:
        data = request.json
        message = {
            'from': data.get('from'),
            'type': data.get('type', 'text'),
            'content': data.get('content'),
            'video_url': data.get('video_url'),
            'video_filename': data.get('video_filename'),
            'timestamp': time.time()
        }
        session_data['messages'].append(message)
        
        # Keep only last 100 messages
        if len(session_data['messages']) > 100:
            session_data['messages'] = session_data['messages'][-100:]
            
        return jsonify({'success': True, 'message': 'Message sent'})
    except Exception as e:
        return jsonify({'success': False, 'error': str(e)})

@app.route('/api/session/send_video', methods=['POST'])
def send_video():
    try:
        data = request.json
        from_user = data.get('from')
        video_url = data.get('video_url')
        text_content = data.get('text_content', 'Sign language video')
        video_filename = data.get('video_filename')
        
        # Extract filename from video URL if not provided
        if not video_filename and video_url:
            if 'text_to_sign' in video_url:
                filename = "latest_text_to_sign.mp4"
            elif 'combined' in video_url:
                filename = "latest_combined.mp4"
            else:
                filename = video_url.split('/')[-1].split('?')[0]
            video_filename = filename
        
        session_data['last_video_filename'] = video_filename
        session_data['last_video_sender'] = from_user
        
        message = {
            'from': from_user,
            'type': 'video',
            'content': text_content,
            'video_filename': video_filename,
            'timestamp': time.time()
        }
        session_data['messages'].append(message)
        
        return jsonify({
            'success': True, 
            'message': 'Video sent',
            'video_filename': video_filename,
            'sender': from_user
        })
    except Exception as e:
        return jsonify({'success': False, 'error': str(e)})

@app.route('/api/session/update_text', methods=['POST'])
def update_text():
    try:
        data = request.json
        from_user = data.get('from')
        text = data.get('text', '')
        
        if from_user == 'caller':
            session_data['caller_text'] = text
        else:
            session_data['answerer_text'] = text
            
        # Also add as a message if it's meaningful text
        if text and text not in ['No text recognized yet...', 'Text from your signs will appear here...', 'Text cleared']:
            message = {
                'from': from_user,
                'type': 'text',
                'content': text,
                'timestamp': time.time()
            }
            session_data['messages'].append(message)
        
        return jsonify({'success': True, 'message': 'Text updated'})
    except Exception as e:
        return jsonify({'success': False, 'error': str(e)})

@app.route('/api/session/caller_status')
def caller_status():
    try:
        call_duration = None
        if session_data['call_start_time']:
            call_duration = time.time() - session_data['call_start_time']
            
        return jsonify({
            'success': True,
            'call_active': session_data['call_active'],
            'mode': session_data['mode'],
            'language': session_data['language'],
            'caller_language': session_data['caller_language'],
            'answerer_language': session_data['answerer_language'],
            'messages': session_data['messages'],
            'answerer_text': session_data['answerer_text'],
            'last_video_filename': session_data['last_video_filename'],
            'last_video_sender': session_data['last_video_sender'],
            'call_duration': call_duration,
            'participants_online': session_data['participants_online']
        })
    except Exception as e:
        return jsonify({'success': False, 'error': str(e)})

@app.route('/api/session/answerer_status')
def answerer_status():
    try:
        call_duration = None
        if session_data['call_start_time']:
            call_duration = time.time() - session_data['call_start_time']
            
        return jsonify({
            'success': True,
            'call_active': session_data['call_active'],
            'mode': session_data['mode'],
            'language': session_data['language'],
            'caller_language': session_data['caller_language'],
            'answerer_language': session_data['answerer_language'],
            'messages': session_data['messages'],
            'caller_text': session_data['caller_text'],
            'last_video_filename': session_data['last_video_filename'],
            'last_video_sender': session_data['last_video_sender'],
            'call_duration': call_duration,
            'participants_online': session_data['participants_online']
        })
    except Exception as e:
        return jsonify({'success': False, 'error': str(e)})

@app.route('/api/session/get_video/<filename>')
def get_video_file(filename):
    """Serve any video file from static directory"""
    try:
        # Security check: prevent directory traversal
        if '..' in filename or filename.startswith('/'):
            return jsonify({'error': 'Invalid filename'}), 400
            
        video_path = os.path.join("static", filename)
        if os.path.exists(video_path):
            # Add cache busting for videos
            cache_buster = f"?t={int(time.time())}"
            return send_file(video_path, as_attachment=False, mimetype='video/mp4')
        return jsonify({'error': 'Video not found'}), 404
    except Exception as e:
        return jsonify({'error': str(e)}), 500

@app.route('/api/session/reset', methods=['POST'])
def reset_session():
    """Reset the entire session (admin function)"""
    try:
        global session_data
        session_data = {
            'caller': None,
            'answerer': None,
            'call_active': False,
            'mode': 'text-to-sign',
            'language': 'asl',
            'caller_language': 'asl',
            'answerer_language': 'bsl',
            'messages': [],
            'caller_text': '',
            'answerer_text': '',
            'last_video_filename': None,
            'last_video_sender': None,
            'call_start_time': None,
            'participants_online': {
                'caller': False,
                'answerer': False
            }
        }
        return jsonify({'success': True, 'message': 'Session reset'})
    except Exception as e:
        return jsonify({'success': False, 'error': str(e)})

# ==================== TEXT TO SIGN ROUTES =====
@app.route('/translate', methods=['POST'])
def translate_text():
    try:
        data = request.json
        text = data.get('text', '').strip()
        language = data.get('language', 'asl')
        sender = data.get('sender', 'caller')  # Add sender parameter
        
        if not text:
            return jsonify({'success': False, 'error': 'No text provided'})
        
        if language not in SIGN_LANGUAGES:
            language = DEFAULT_LANGUAGE
        
        # Use sender-specific filename to avoid conflicts
        if sender == 'caller':
            output_filename = "caller_video.mp4"
        else:
            output_filename = "answerer_video.mp4"
            
        output_path = os.path.join("static", output_filename)
        
        # Remove previous video if exists
        if os.path.exists(output_path):
            try:
                os.remove(output_path)
                print(f"🗑️ Removed previous {sender} video")
            except Exception as e:
                print(f"⚠️ Could not remove previous video: {e}")
        
        success = text_to_sign(text, language, output_path)
        
        if success and os.path.exists(output_path):
            return jsonify({
                'success': True,
                'message': f'Video created for: {text}',
                'video_url': f'/api/session/get_video/{output_filename}',
                'video_filename': output_filename
            })
        else:
            return jsonify({'success': False, 'error': 'Could not generate video'})
    except Exception as e:
        return jsonify({'success': False, 'error': str(e)})

# New route for text-to-sign video
@app.route('/video/text_to_sign')
def serve_text_to_sign_video():
    video_path = os.path.join("static", "latest_text_to_sign.mp4")
    if os.path.exists(video_path):
        print(f"🎬 Serving text-to-sign video: {video_path}")
        return send_file(video_path, as_attachment=False, mimetype='video/mp4')
    else:
        print(f"❌ Text-to-sign video not found: {video_path}")
        return jsonify({'error': 'Video not found'}), 404

# Updated route for bidirectional video
@app.route('/video/bidirectional')
def serve_bidirectional_video():
    video_path = os.path.join("static", "latest_combined.mp4")
    if os.path.exists(video_path):
        print(f"🎬 Serving bidirectional video: {video_path}")
        return send_file(video_path, as_attachment=False, mimetype='video/mp4')
    else:
        print(f"❌ Bidirectional video not found: {video_path}")
        return jsonify({'error': 'Video not found'}), 404

# ===== VIDEO CALL ROUTES =====

@app.route('/api/call/start_recognition', methods=['POST'])
def start_call_recognition():
    """Start sign recognition for video call"""
    try:
        data = request.json
        language = data.get('language', 'asl')
        session_id = data.get('session_id', 'default')
        
        if language not in ['asl', 'bsl', 'isl']:
            language = 'asl'
        
        success = init_call_recognition(language, session_id)
        
        if success:
            return jsonify({
                'success': True,
                'message': f'Call recognition started for {language.upper()}',
                'language': language.upper(),
                'session_id': session_id
            })
        else:
            return jsonify({'success': False, 'error': 'Failed to start recognition'})
            
    except Exception as e:
        return jsonify({'success': False, 'error': str(e)})

@app.route('/api/call/stop_recognition', methods=['POST'])
def stop_call_recognition_route():
    """Stop sign recognition for video call"""
    try:
        stop_call_recognition()
        return jsonify({'success': True, 'message': 'Call recognition stopped'})
    except Exception as e:
        return jsonify({'success': False, 'error': str(e)})

@app.route('/api/call/get_recognized_text', methods=['GET'])
def get_call_recognized_text():
    """Get currently recognized text from video call"""
    try:
        return jsonify({
            'success': True,
            'text': call_sentence.strip(),
            'current_gesture': call_gesture,
            'gesture_count': len(call_session_gestures),
            'running': is_call_running,
            'language': call_language.upper()
        })
    except Exception as e:
        return jsonify({'success': False, 'error': str(e)})

@app.route('/api/call/translate_text', methods=['POST'])
def call_translate_text():
    """Translate text to sign language video for video call"""
    try:
        data = request.json
        text = data.get('text', '').strip()
        language = data.get('language', 'asl')
        session_id = data.get('session_id', 'default')
        
        if not text:
            return jsonify({'success': False, 'error': 'No text provided'})
        
        if language not in SIGN_LANGUAGES:
            language = DEFAULT_LANGUAGE
        
        # Create unique filename for this call session
        output_filename = f"call_{session_id}.mp4"
        output_path = os.path.join("static", output_filename)
        
        # Remove previous video if exists
        if os.path.exists(output_path):
            try:
                os.remove(output_path)
            except Exception as e:
                print(f"⚠️ Could not remove previous video: {e}")
        
        success = text_to_sign(text, language, output_path)
        
        if success and os.path.exists(output_path):
            return jsonify({
                'success': True,
                'video_url': f'/api/session/get_video/{output_filename}?t={int(time.time() * 1000)}',
                'message': f'Video created for: {text}',
                'filename': output_filename
            })
        else:
            return jsonify({'success': False, 'error': 'Could not generate video'})
            
    except Exception as e:
        return jsonify({'success': False, 'error': str(e)})

@app.route('/api/call/feed')
def call_feed():
    """Video feed for call recognition"""
    if not is_call_running:
        return jsonify({'error': 'Call recognition not running'}), 400
    return Response(generate_call_frames(), 
                   mimetype='multipart/x-mixed-replace; boundary=frame')

@app.route('/api/call/clear_text', methods=['POST'])
def clear_call_text():
    """Clear the recognized text for video call"""
    global call_sentence, call_session_gestures
    call_sentence = ""
    call_session_gestures = []
    return jsonify({'success': True, 'message': 'Call text cleared'})

# ===== BIDIRECTIONAL TRANSLATION ROUTES =====
@app.route('/start_bidirectional')
def start_bidirectional():
    global bidirectional_text, translated_video_queue, current_translated_video, gesture_buffer
    try:
        source = request.args.get('source', 'asl')
        target = request.args.get('target', 'bsl')
        
        if source not in ['asl', 'bsl', 'isl']:
            source = 'asl'
        if target not in ['asl', 'bsl', 'isl']:
            target = 'bsl'
            
        print(f"🔄 [BIDIRECTIONAL] Starting: {source.upper()} → {target.upper()}...")
        
        stop_bidirectional_recognition()
        time.sleep(2)
        
        success = init_bidirectional_recognition(source, target)
        if success:
            bidirectional_text = ""
            translated_video_queue = []
            current_translated_video = None
            gesture_buffer = []
            return jsonify({
                'success': True, 
                'message': f'Translation started: {source.upper()} → {target.upper()}',
                'source': source.upper(),
                'target': target.upper()
            })
        else:
            return jsonify({'success': False, 'error': 'Failed to start translation'})
    except Exception as e:
        return jsonify({'success': False, 'error': str(e)})

@app.route('/stop_bidirectional')
def stop_bidirectional():
    stop_bidirectional_recognition()
    return jsonify({'success': True, 'message': 'Translation stopped'})

@app.route('/bidirectional_feed')
def bidirectional_feed():
    if not is_bidirectional_running:
        return jsonify({'error': 'Translation not running'}), 400
    return Response(generate_bidirectional_frames(), 
                   mimetype='multipart/x-mixed-replace; boundary=frame')

# Add a new route to get specific bidirectional video
@app.route('/api/bidirectional/video/<filename>')
def get_bidirectional_video(filename):
    """Serve bidirectional video files"""
    try:
        # Security check
        if '..' in filename or filename.startswith('/'):
            return jsonify({'error': 'Invalid filename'}), 400
            
        video_path = os.path.join("static", filename)
        if os.path.exists(video_path):
            return send_file(video_path, as_attachment=False, mimetype='video/mp4')
        return jsonify({'error': 'Video not found'}), 404
    except Exception as e:
        return jsonify({'error': str(e)}), 500

# Update the get_bidirectional_data route
@app.route('/get_bidirectional_data')
def get_bidirectional_data():
    with video_queue_lock:
        latest_video = current_translated_video.copy() if current_translated_video else None
    
    # Get all bidirectional videos
    bidirectional_videos = []
    static_dir = "static"
    if os.path.exists(static_dir):
        for filename in os.listdir(static_dir):
            if filename.startswith('bidirectional_') and filename.endswith('.mp4'):
                file_path = os.path.join(static_dir, filename)
                file_time = os.path.getctime(file_path)
                bidirectional_videos.append({
                    'filename': filename,
                    'timestamp': file_time,
                    'url': f'/api/bidirectional/video/{filename}'
                })
        
        # Sort by timestamp (newest first)
        bidirectional_videos.sort(key=lambda x: x['timestamp'], reverse=True)
    
    return jsonify({
        'current_gesture': bidirectional_gesture,
        'text': bidirectional_text.strip(),
        'running': is_bidirectional_running,
        'source_language': source_language.upper(),
        'target_language': target_language.upper(),
        'latest_video': latest_video,
        'all_videos': bidirectional_videos[:5],  # Return last 5 videos
        'buffer_count': len(gesture_buffer),
        'buffer_max': COMBINE_AFTER_GESTURES
    })

@app.route('/clear_bidirectional')
def clear_bidirectional():
    global bidirectional_text, gesture_buffer
    bidirectional_text = ""
    gesture_buffer = []  # Clear buffer when clearing text
    return jsonify({'success': True, 'message': 'Translation text and buffer cleared'})

@app.route('/get_translated_videos')
def get_translated_videos():
    """Get list of all translated videos"""
    with video_queue_lock:
        videos = translated_video_queue.copy()
    
    # Check if latest combined video exists
    latest_video_path = os.path.join("static", "latest_combined.mp4")
    has_latest_video = os.path.exists(latest_video_path)
    
    return jsonify({
        'success': True,
        'videos': videos,
        'has_latest_video': has_latest_video,
        'buffer_count': len(gesture_buffer),
        'buffer_max': COMBINE_AFTER_GESTURES
    })

# ===== DEBUG ROUTE =====
@app.route('/debug')
def debug_info():
    # Check if latest videos exist
    text_to_sign_exists = os.path.exists(os.path.join("static", "latest_text_to_sign.mp4"))
    bidirectional_exists = os.path.exists(os.path.join("static", "latest_combined.mp4"))
    caller_video_exists = os.path.exists(os.path.join("static", "caller_video.mp4"))
    answerer_video_exists = os.path.exists(os.path.join("static", "answerer_video.mp4"))
    
    return jsonify({
        'text_to_sign': {
            'languages': list(SIGN_LANGUAGES.keys()),
            'has_latest_video': text_to_sign_exists,
            'video_path': 'latest_text_to_sign.mp4',
            'caller_video': caller_video_exists,
            'answerer_video': answerer_video_exists
        },
        'bidirectional': {
            'source': source_language,
            'target': target_language,
            'status': 'running' if is_bidirectional_running else 'stopped',
            'text': bidirectional_text,
            'streaming': is_bidirectional_streaming,
            'video_count': len(translated_video_queue),
            'has_latest_video': bidirectional_exists,
            'video_path': 'latest_combined.mp4',
            'buffer_count': len(gesture_buffer),
            'buffer_max': COMBINE_AFTER_GESTURES
        },
        'video_call': {
            'status': 'running' if is_call_running else 'stopped',
            'language': call_language,
            'sentence': call_sentence,
            'gesture_count': len(call_session_gestures)
        },
        'session': {
            'caller': session_data['caller'],
            'answerer': session_data['answerer'],
            'call_active': session_data['call_active'],
            'mode': session_data['mode'],
            'language': session_data['language'],
            'caller_language': session_data['caller_language'],
            'answerer_language': session_data['answerer_language'],
            'message_count': len(session_data['messages']),
            'caller_text': session_data['caller_text'],
            'answerer_text': session_data['answerer_text'],
            'last_video_filename': session_data['last_video_filename'],
            'last_video_sender': session_data['last_video_sender'],
            'call_start_time': session_data['call_start_time'],
            'participants_online': session_data['participants_online']
        }
    })

if __name__ == '__main__':
    os.makedirs("static", exist_ok=True)
    
    print("🚀 Starting Complete Sign Language Translation App...")
    print("\n📁 Available Sign Languages:")
    for lang in SIGN_LANGUAGES:
        signs = get_words_in_database(lang)
        print(f"   - {lang.upper()}: {len(signs)} signs")
    
    print(f"\n🔄 Bidirectional Translation: Combines videos every {COMBINE_AFTER_GESTURES} gestures")
    print("🎬 Video Features:")
    print("   - EXTRA LARGE output frames (500px height)")
    print("   - Latest videos REPLACE previous ones")
    print("   - High quality encoding (3000k bitrate)")
    print("   - Separate caller/answerer video files")
    print("   - Automatic session cleanup (every 5 minutes)")
    print("\n🌐 Server starting on http://localhost:5001")
    print("\n✨ Features:")
    print("   1️⃣  Text to Sign - Convert text to LARGE sign language videos")
    print("   2️⃣  Sign to Text - Convert signs to text")
    print("   3️⃣  Bidirectional Mode - Real-time cross-language translation")
    print("   4️⃣  Video Call - Real-time video calls with translation")
    print("   5️⃣  Session Management - Multi-user call sessions with video tracking")
    print("\n   Supported Languages: ASL, BSL, ISL (with 2-hand detection for BSL & ISL)")
    print("\n" + "="*60)
    
    app.run(host='0.0.0.0', port=5001, debug=True, threaded=True)
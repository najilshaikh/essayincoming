from dotenv import load_dotenv
from pathlib import Path
import os



import base64
cookie_env_var = "COOKIE_ENV"
vscode_root = Path(__file__).parent.parent  # This points to the vscode workspace root
cookies_path = vscode_root / "cookies.txt"
print("vscode_root is ", vscode_root)

if cookies_path.exists():
    print(f"cookies.txt found at {cookies_path}, using local file.")
else:
    cookies_b64 = os.getenv(cookie_env_var)
    if cookies_b64:
        try:
            decoded_cookies = base64.b64decode(cookies_b64).decode("utf-8")
            with open(cookies_path, "w", encoding="utf-8") as f:
                f.write(decoded_cookies)
            print(f"cookies.txt created from base64 environment variable at {cookies_path}.")
        except Exception as e:
            print(f"Error decoding COOKIE_ENV: {e}")
    else:
        print(f"No cookies.txt found and COOKIE_ENV not set. YouTube downloads will fail.")

# Load .env FIRST before anything else
env_path = Path(__file__).parent.parent.parent / '.env'
load_dotenv(dotenv_path=env_path, override=True)

# Debug output
print(f"🔑 Loading .env from: {env_path}")
api_key = os.getenv('OPENAI_API_KEY')
if api_key:
    print(f"🔑 API Key loaded: YES")
    print(f"🔑 API Key starts with: {api_key[:20]}...")
else:
    print(f"🔑 API Key loaded: NO - NOT FOUND!")

import sys
sys.path.append(os.path.abspath(os.path.join(os.path.dirname(__file__), "..")))
#print("🐍 Running with:", sys.executable)
#print("🔢 Python version:", sys.version)
from flask import Flask, render_template, request, Response, jsonify
import markdown
import json

import redis
import logging
logging.basicConfig(level=logging.DEBUG)
import uuid
import threading
import time
from backend.transcribe_to_ebook import (
    generate_ebook_content,
    transcribe_audio,
    download_youtube_audio
)

import backend.transcribe_to_ebook as t
print("Loaded from:", t.__file__)


# Local fallback for progress tracking if Redis is not available
USE_LOCAL_PROGRESS = False
try:
    redis_host = os.getenv("REDISHOST")
    redis_port = int(os.getenv("REDISPORT", 6379))
    redis_password = os.getenv("REDISPASSWORD")
    if redis_host:
        r = redis.Redis(host=redis_host, port=redis_port, password=redis_password, decode_responses=True)
        r.ping()
        print("Connected to Redis at", redis_host)
    else:
        raise Exception("No REDISHOST set")
except Exception as e:
    print(f"Redis not available or not configured ({e}), using local progress tracking.")
    USE_LOCAL_PROGRESS = True
    r = None
    progress_data = {}

app = Flask(__name__)

# Cancel endpoint: mark a task as canceled
@app.route('/cancel/<task_id>', methods=['POST'])
def cancel_task(task_id):
    cancel_obj = {'canceled': True}
    if 'USE_LOCAL_PROGRESS' in globals() and USE_LOCAL_PROGRESS:
        progress_data[task_id + '_cancel'] = json.dumps(cancel_obj)
    else:
        r.set(task_id + '_cancel', json.dumps(cancel_obj))
    return jsonify({'status': 'canceled'})

# Progress tracking
progress_data = {}

@app.route('/progress/<task_id>')
def progress_stream(task_id):
    def generate():
        while True:
            if USE_LOCAL_PROGRESS:
                data_json = progress_data.get(task_id)
            else:
                data_json = r.get(task_id)
            if data_json:
                data = json.loads(data_json)
                yield f"data: {json.dumps(data)}\n\n"
                if data.get('complete'):
                    break
            else:
                yield f"data: {json.dumps({'error': 'Task not found', 'complete': True})}\n\n"
                break
            time.sleep(0.5)
    return Response(generate(), mimetype='text/event-stream')

@app.route("/", methods=["GET", "POST"])
def index():
    if request.method == "POST":
        # Generate unique task ID
        task_id = str(uuid.uuid4())
        
        # Get form data
        youtube_url = request.form.get("youtube_url", "").strip()
        audio_file = request.files.get("audio_file")
        instructions = request.form.get("instructions", "").strip()
        
        #debug logging
        print(f"Debug - YouTube URL: '{youtube_url}'")
        print(f"Debug - Audio file: {audio_file}")
        print(f"Debug - Audio filename: {audio_file.filename if audio_file else 'None'}")
        
        # Validation
        if youtube_url and audio_file and audio_file.filename:
            return jsonify({'error': "Please provide either an audio file OR a YouTube link, not both."})
        


        # Handle file upload before threading (files can't be passed to threads)
        uploaded_filepath = None
        if audio_file and audio_file.filename:
            uploaded_filepath = os.path.join("uploads", audio_file.filename)
            os.makedirs("uploads", exist_ok=True)
            audio_file.save(uploaded_filepath)


        # Initialize progress tracking0
        if USE_LOCAL_PROGRESS:
            progress_data[task_id] = json.dumps({'progress': 0, 'status': 'Starting...', 'complete': False})
        else:
            r.set(task_id, json.dumps({'progress': 0, 'status': 'Starting...', 'complete': False}))
        logging.debug(f"Set task {task_id} in progress store (initial status)")

        # Start background processing
        thread = threading.Thread(target=process_audio_background, 
                                args=(task_id, youtube_url, uploaded_filepath, instructions))
        thread.start()

        # Return task ID to client
        return jsonify({'task_id': task_id})
    return render_template("index.html")

def process_audio_background(task_id, youtube_url, uploaded_filepath, instructions):
    def is_canceled():
        key = task_id + '_cancel'
        if USE_LOCAL_PROGRESS:
            return progress_data.get(key) and json.loads(progress_data[key]).get('canceled')
        else:
            val = r.get(key)
            return val and json.loads(val).get('canceled')
        if is_canceled():
            update_progress(0, "Canceled by user.")
            return
    try:
        # Update progress callback

        def update_progress(progress, status):
            if USE_LOCAL_PROGRESS:
                progress_data[task_id] = json.dumps({'progress': progress, 'status': status, 'complete': False})
            else:
                r.set(task_id, json.dumps({'progress': progress, 'status': status, 'complete': False}))
            logging.debug(f"Updated task {task_id} in progress store: progress={progress}, status={status}")

        update_progress(5, "Processing request...")

        # Handle YouTube input
        video_title = None
        filepath = None

        if youtube_url:
            if is_canceled():
                update_progress(0, "Canceled by user.")
                return
            update_progress(10, "Downloading from YouTube...")
            try:
                filepath, video_title = t.download_youtube_audio(youtube_url, progress_callback=update_progress)
                if filepath is None:
                    if USE_LOCAL_PROGRESS:
                        progress_data[task_id] = json.dumps({'error': "Download failed. Please check the YouTube URL or try again later.", 'complete': True})
                    else:
                        r.set(task_id, json.dumps({'error': "Download failed. Please check the YouTube URL or try again later.", 'complete': True}))
                    return
            except Exception as e:
                if USE_LOCAL_PROGRESS:
                    progress_data[task_id] = json.dumps({'error': f"Download failed: {str(e)}", 'complete': True})
                else:
                    r.set(task_id, json.dumps({'error': f"Download failed: {str(e)}", 'complete': True}))
                return

        # Handle uploaded file input
        elif uploaded_filepath:
            if is_canceled():
                update_progress(0, "Canceled by user.")
                return
            update_progress(10, "Processing uploaded file...")
            filepath = uploaded_filepath

        update_progress(15, "Preparing for transcription...")
        if is_canceled():
            update_progress(0, "Canceled by user.")
            return

        # Check file size
        file_size = os.path.getsize(filepath)
        if is_canceled():
            update_progress(0, "Canceled by user.")
            return
        if file_size > 24 * 1024 * 1024:  # 24MB
            update_progress(20, "Large file detected - preparing chunks...")
        else:
            update_progress(20, "Starting transcription...")

        # Transcribe with progress updates
        if is_canceled():
            update_progress(0, "Canceled by user.")
            return
        transcript = transcribe_audio(filepath, lambda prog, status: (update_progress(prog, status), is_canceled() and (_ for _ in ()).throw(Exception("Canceled by user."))))

        if is_canceled():
            update_progress(0, "Canceled by user.")
            return
        update_progress(80, "Generating summary...")

        # Generate content
        ebook_text = generate_ebook_content(transcript, user_instructions=instructions, video_title=video_title)
        if is_canceled():
            update_progress(0, "Canceled by user.")
            return

        update_progress(95, "Formatting content...")
        if is_canceled():
            update_progress(0, "Canceled by user.")
            return

        # Convert Markdown to HTML
        html_content = markdown.markdown(ebook_text, extensions=['extra'])

        # Clean up audio file (uploaded or downloaded)
        if filepath and os.path.exists(filepath):
            os.remove(filepath)
            print(f"Cleaned up audio file: {filepath}")


        update_progress(100, "Complete!")

        # Mark as complete with result
        result_obj = {
            'progress': 100,
            'status': 'Complete!',
            'complete': True,
            'result': html_content
        }
        if USE_LOCAL_PROGRESS:
            progress_data[task_id] = json.dumps(result_obj)
        else:
            r.set(task_id, json.dumps(result_obj))

    except Exception as e:
        if USE_LOCAL_PROGRESS:
            progress_data[task_id] = json.dumps({'error': str(e), 'complete': True})
        else:
            r.set(task_id, json.dumps({'error': str(e), 'complete': True}))



@app.route('/result/<task_id>')
def get_result(task_id):
    print(f"Debug - Result route called for task_id: {task_id}")
    if USE_LOCAL_PROGRESS:
        data_json = progress_data.get(task_id)
    else:
        data_json = r.get(task_id)
    logging.debug(f"Fetched task {task_id} from progress store in get_result: {data_json}")
    if data_json:
        data = json.loads(data_json)
        print(f"Debug - Task data: {data}")
        if data.get('complete'):
            if not USE_LOCAL_PROGRESS:
                r.delete(task_id)
            else:
                progress_data.pop(task_id, None)
            if 'result' in data:
                print("Debug - Serving result via viewer.html")
                return render_template("viewer.html", content=data['result'])
            elif 'error' in data:
                print("Debug - Serving error via index.html")
                return render_template("index.html", error=data['error'])
        else:
            print("Debug - Task not complete yet")
            return render_template("index.html", error="Processing not complete yet")
    print("Debug - Task not found")
    return render_template("index.html", error="Task not found or not complete")

if __name__ == "__main__":
    app.run(host='0.0.0.0', port=int(os.environ.get('PORT', 5000)))
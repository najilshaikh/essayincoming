import os
from dotenv import load_dotenv
import openai
from reportlab.lib.pagesizes import LETTER
from reportlab.lib.styles import getSampleStyleSheet
from reportlab.platypus import SimpleDocTemplate, Paragraph, Spacer
from ebooklib import epub
import yt_dlp
import subprocess
import tempfile
import concurrent.futures
import threading

# Load environment variables from .env file
load_dotenv()

openai.api_key = os.getenv("OPENAI_API_KEY")
audio_path="Resonote\\backend\\audio\\Steve Jobs Secrets of Life.mp3"
def transcribe_audio(audio_path, progress_callback=None):
    """Transcribe an audio file to text using Whisper, handling large files by chunking."""
    
    # Check file size (25MB = 26214400 bytes)
    file_size = os.path.getsize(audio_path)
    max_size = 24 * 1024 * 1024  # 24MB to be safe
    
    if file_size <= max_size:
        # File is small enough, transcribe normally
        if progress_callback:
            progress_callback(25, f"Transcribing audio file ({file_size/1024/1024:.1f}MB)...")
        print(f"File size: {file_size/1024/1024:.1f}MB - transcribing directly")
        with open(audio_path, "rb") as audio_file:
            transcript = openai.audio.transcriptions.create(
                model="whisper-1",
                file=audio_file
            )
        if progress_callback:
            progress_callback(70, "Transcription complete")
        return transcript.text
    
    else:
        # File is too large, need to chunk it
        if progress_callback:
            progress_callback(20, f"Large file detected ({file_size/1024/1024:.1f}MB) - preparing chunks...")
        print(f"File size: {file_size/1024/1024:.1f}MB - chunking for transcription")
        return transcribe_large_audio(audio_path, progress_callback)

def transcribe_large_audio(audio_path, progress_callback=None):
    """Handle large audio files by splitting them into chunks using ffmpeg."""
    
    # Get audio duration using ffprobe
    try:
        result = subprocess.run([
            'ffprobe', '-v', 'quiet', '-show_entries', 'format=duration',
            '-of', 'csv=p=0', audio_path
        ], capture_output=True, text=True, check=True)
        duration = float(result.stdout.strip())
    except (subprocess.CalledProcessError, FileNotFoundError):
        # Fallback: try to process without chunking and handle error gracefully
        if progress_callback:
            progress_callback(25, "Could not determine duration - attempting direct transcription...")
        print("Could not determine audio duration. Trying to transcribe as-is...")
        try:
            with open(audio_path, "rb") as audio_file:
                transcript = openai.audio.transcriptions.create(
                    model="whisper-1",
                    file=audio_file
                )
            return transcript.text
        except Exception as e:
            raise Exception(f"Audio file too large and ffmpeg not available for chunking. Please install ffmpeg or use a smaller file. Error: {str(e)}")
    
    # Calculate number of chunks (10 minutes = 600 seconds per chunk for faster processing)
    chunk_duration = 600  # 10 minutes - smaller chunks process faster
    num_chunks = int((duration + chunk_duration - 1) // chunk_duration)  # Round up
    
    if progress_callback:
        progress_callback(25, f"Audio: {duration/60:.1f} min - splitting into {num_chunks} chunks...")
    
    print(f"Audio duration: {duration/60:.1f} minutes")
    print(f"Split into {num_chunks} chunks of ~{chunk_duration/60} minutes each")
    
    # Extract all chunks first (fast operation)
    chunk_files = []
    for i in range(num_chunks):
        start_time = i * chunk_duration
        if progress_callback:
            progress_callback(25 + int(i * 5 / num_chunks), f"Extracting chunk {i+1}/{num_chunks}...")
        
        # Create temporary file for this chunk
        with tempfile.NamedTemporaryFile(suffix='.mp3', delete=False) as temp_file:
            temp_chunk_path = temp_file.name
        
        try:
            # Extract chunk using ffmpeg with speed optimizations
            subprocess.run([
                'ffmpeg', '-i', audio_path, '-ss', str(start_time),
                '-t', str(chunk_duration), '-acodec', 'mp3', 
                '-ac', '1',  # Convert to mono for faster processing
                '-ar', '16000',  # Lower sample rate (Whisper works well with 16kHz)
                '-ab', '64k',  # Lower bitrate for faster upload
                '-y', temp_chunk_path
            ], capture_output=True, check=True)
            chunk_files.append((i, temp_chunk_path, start_time))
        except subprocess.CalledProcessError as e:
            print(f"Warning: Failed to extract chunk {i+1}, skipping...")
            continue
    
    if progress_callback:
        progress_callback(30, f"Starting parallel transcription of {len(chunk_files)} chunks...")
    
    # Transcribe chunks in parallel (SPEED BOOST!)
    transcripts = [None] * num_chunks
    completed_chunks = 0
    lock = threading.Lock()
    
    def transcribe_chunk(chunk_info):
        nonlocal completed_chunks
        i, chunk_path, start_time = chunk_info
        try:
            with open(chunk_path, "rb") as chunk_file:
                transcript = openai.audio.transcriptions.create(
                    model="whisper-1",
                    file=chunk_file
                )
            
            transcripts[i] = transcript.text
            
            with lock:
                completed_chunks += 1
                if progress_callback:
                    progress = 30 + int(completed_chunks * 40 / len(chunk_files))
                    progress_callback(progress, f"Completed chunk {i+1}/{num_chunks} ({completed_chunks}/{len(chunk_files)} done)")
            
            return transcript.text
        except Exception as e:
            print(f"Warning: Failed to transcribe chunk {i+1}: {e}")
            with lock:
                completed_chunks += 1
            return None
        finally:
            # Clean up temporary file
            if os.path.exists(chunk_path):
                os.remove(chunk_path)
    
    # Process chunks in parallel (max 3 concurrent to avoid API rate limits)
    with concurrent.futures.ThreadPoolExecutor(max_workers=3) as executor:
        futures = [executor.submit(transcribe_chunk, chunk_info) for chunk_info in chunk_files]
        concurrent.futures.wait(futures)
    
    if not transcripts:
        raise Exception("Failed to transcribe any chunks. Please check your audio file.")
    
    # Combine all transcripts
    if progress_callback:
        progress_callback(70, f"Combining {len(transcripts)} transcribed chunks...")
    
    full_transcript = " ".join(transcripts)
    print(f"Transcription complete! Total length: {len(full_transcript)} characters")
    
    return full_transcript

def generate_ebook_content(transcript_text, user_instructions=None, video_title=None):
    """Use GPT to turn transcript into structured ebook chapters with optional custom instructions."""
    system_prompt = (
        "You are an expert writer who creates clear, well-structured summaries and notes. "
        "Use Markdown formatting with proper heading hierarchy: "
        "- Use # for the main title only "
        "- Use ## for major sections "
        "- Use ### for subsections "
        "- Use **bold** for emphasis within paragraphs "
        "- Use bullet points (-) only for actual lists, not for every piece of information "
        "- Write most content as regular paragraphs, not bullet points "
        "- If you can identify the actual title/topic from the content, use that as the main heading instead of generic titles."
    )

    # Try to extract actual title from transcript if not provided
    title_instruction = ""
    if video_title:
        title_instruction = f"Use '{video_title}' as the main title."
    else:
        title_instruction = "Try to identify the actual title or main topic from the transcript content and use that as your main heading instead of generic phrases like 'Notes on...'."

    user_prompt = f"{title_instruction}\n\nCreate a well-structured summary of this transcript. Use proper heading hierarchy and write most content as paragraphs, not bullet points. Only use bullet points for actual lists:\n\n{transcript_text}"

    # Append user instructions if provided
    if user_instructions and user_instructions.strip():
        user_prompt += f"\n\nUser instructions: {user_instructions.strip()}"

    response = openai.chat.completions.create(
        model="gpt-4o",  # 3-5x faster than gpt-4o-mini
        messages=[
            {"role": "system", "content": system_prompt},
            {"role": "user", "content": user_prompt}
        ]
    )
    return response.choices[0].message.content

def save_as_EPUB(transcript_text, filename="Podscribe/backend/output/ebook.epub"):
    try:

        os.makedirs(os.path.dirname(filename), exist_ok=True)
        book = epub.EpubBook()

        # Metadata
        book.set_identifier("podscript-ebook")
        book.set_title("Podscript Transcript Ebook")
        book.set_language("en")
        book.add_author("Podscript")

        # Split transcript into chapters by blank lines
        paragraphs = [p.strip() for p in transcript_text.split("\n") if p.strip()]
        chapter_content = "<h1>Transcript</h1>"
        for p in paragraphs:
            chapter_content += f"<p>{p}</p>"

        # Create chapter
        c1 = epub.EpubHtml(title="Transcript", file_name="chap_01.xhtml", lang="en")
        c1.content = chapter_content
        book.add_item(c1)

        # Table of contents
        book.toc = (epub.Link("chap_01.xhtml", "Transcript", "intro"),)

        # Spine (reading order)
        book.spine = ["nav", c1]

        # Required items
        book.add_item(epub.EpubNcx())
        book.add_item(epub.EpubNav())

        # Save book
        epub.write_epub(filename, book)
        print(f"Ebook saved as {filename}")
    except Exception as e:
        print("Failed to save as EPUB")

def download_youtube_audio(youtube_url, output_folder="downloads"):
    """Downloads audio from a YouTube URL and returns (filepath, video_title)."""
    import base64
    try:
        os.makedirs(output_folder, exist_ok=True)

        # Check for base64-encoded cookies in environment variable (for Railway)
        cookies_b64 = os.getenv('YOUTUBE_COOKIES_B64')
        temp_cookies_path = None

        if cookies_b64:
            try:
                decoded = base64.b64decode(cookies_b64)
                # Write to a temporary file
                temp_file = tempfile.NamedTemporaryFile(delete=False, suffix='.txt')
                temp_file.write(decoded)
                temp_file.close()
                temp_cookies_path = temp_file.name
                print(f"🍪 Using cookies from base64 env var, temp file: {temp_cookies_path}")
            except Exception as e:
                print(f"Failed to decode base64 cookies: {e}")

        # Fallback: Find cookies.txt in the project root (vscode/)
        project_root = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
        cookies_path = os.path.join(project_root, 'cookies.txt')

        ydl_opts = {
            'format': 'bestaudio/best',
            'outtmpl': os.path.join(output_folder, '%(title)s.%(ext)s'),
            'postprocessors': [{
                'key': 'FFmpegExtractAudio',
                'preferredcodec': 'mp3',
                'preferredquality': '192',
            }],
        }

        # Use temp cookies file if available, else cookies.txt if it exists
        if temp_cookies_path:
            ydl_opts['cookiefile'] = temp_cookies_path
        elif os.path.exists(cookies_path):
            ydl_opts['cookiefile'] = cookies_path
            print(f"🍪 Using cookies from: {cookies_path}")
        else:
            print(f"⚠️ Warning: No cookies found (neither base64 env nor cookies.txt at {cookies_path})")

        max_retries = 3
        for attempt in range(max_retries):
            try:
                print(f"Attempt {attempt + 1} to download: {youtube_url}")
                with yt_dlp.YoutubeDL(ydl_opts) as ydl:
                    info = ydl.extract_info(youtube_url, download=True)
                    filename = ydl.prepare_filename(info)
                    video_title = info.get('title', 'Unknown Video')
                    audio_file = os.path.splitext(filename)[0] + ".mp3"
                    print(f"Successfully downloaded: {video_title}")
                    # Clean up temp cookies file if used
                    if temp_cookies_path and os.path.exists(temp_cookies_path):
                        os.remove(temp_cookies_path)
                    return audio_file, video_title
            except Exception as e:
                print(f"Attempt {attempt + 1} failed: {str(e)}")
                if attempt == max_retries - 1:  # Last attempt
                    # Clean up temp cookies file if used
                    if temp_cookies_path and os.path.exists(temp_cookies_path):
                        os.remove(temp_cookies_path)
                    raise Exception(f"Failed to download after {max_retries} attempts. Last error: {str(e)}")
                import time
                time.sleep(2)  # Wait 2 seconds before retry
        # Clean up temp cookies file if used
        if temp_cookies_path and os.path.exists(temp_cookies_path):
            os.remove(temp_cookies_path)
    except Exception as e:
        print(f"Error in download_youtube_audio: {str(e)}")
        return None, None


def main_process(audio_path, instructions=None):
    # --- Transcribe ---
    transcript = transcribe_audio(audio_path)

    # Save transcript
    os.makedirs("Podscript/backend/transcribes", exist_ok=True)
    transcript_file = os.path.join("Podscript/backend/transcribes", "transcribe.txt")
    with open(transcript_file, "w", encoding="utf-8") as f:
        f.write(transcript)

    # Generate ebook
    ebook_text = generate_ebook_content(transcript, user_instructions=instructions)

    # Save EPUB
    output_path = "C:\\Users\\shaik\\OneDrive\\Documents\\VS Code\\Podscript\\backend\\output\\ebook.epub"

    save_as_EPUB(ebook_text, output_path)

    return output_path

if __name__ == "__main__":
    main_process(audio_path)
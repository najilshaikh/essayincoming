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
import glob
import shutil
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
    with concurrent.futures.ThreadPoolExecutor(max_workers=15) as executor:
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
        "- OUTPUT ONLY VALID HTML. NO PLAIN TEXT IS ALLOWED.\n"
        "- Use <h1> only for the main title.\n"
        "- Use <h2> for headings of major sections.\n"
        "- Use <h3> for headings of subsections.\n"
        "- If information is presented in rows/columns or comparisons, you MUST output it as a valid HTML <table>.\n"
        "- NEVER inline table content as plain text.\n"
        "- A table MUST include <table>, <thead>, <tbody>, <tr>, <th>, and <td> tags.\n"
        "- Headings (<h2>, <h3>) MUST NOT appear inside or on the same line as table content.\n"
        "- If you cannot structure a table correctly, use paragraphs instead. Never output collapsed tables.\n"
        "- Example table structure:\n"
        "<table>\n"
        "  <thead>\n"
        "    <tr><th>Government Form</th><th>Main Characteristic</th><th>Examples</th><th>Challenges</th></tr>\n"
        "  </thead>\n"
        "  <tbody>\n"
        "    <tr><td>Monarchy</td><td>Hereditary rule</td><td>UK, Japan, Saudi Arabia</td><td>Potential for unsuitable leaders</td></tr>\n"
        "    <tr><td>Democracy</td><td>Citizen control through voting</td><td>Norway, Sweden</td><td>Potential instability</td></tr>\n"
        "  </tbody>\n"
        "</table>\n"
        "- Use <strong> for emphasis within paragraphs.\n"
        "- Use <ul> and <li> only for actual lists, not for every piece of information.\n"
        "- Write most content inside <p> paragraphs, using lists only when appropriate.\n"
        "- If you can identify the actual title/topic from the content, use that as the <h1> heading instead of generic titles.\n"
    )

    # Try to extract actual title from transcript if not provided
    title_instruction = ""
    if video_title:
        title_instruction = f"Use '{video_title}' as the main title."
    else:
        title_instruction = "Try to identify the actual title or main topic from the transcript content and use that as your main heading instead of generic phrases like 'Notes on...'."

    user_prompt = f"""{title_instruction}\n\n
    Create detailed, descriptive study notes from this transcript, not a short summary.

    Requirements:
    - Preserve all important ideas, arguments, examples, definitions, steps, and explanations.
    - Expand brief or unclear points into complete explanatory paragraphs.
    - Aim for roughly 1,500 to 2,500 words when the transcript has enough substance.
    - Use proper heading hierarchy with <h1>, <h2>, and <h3>.
    - Write most content as rich paragraphs.
    - Use bullet points only for actual lists, steps, pros/cons, features, or grouped takeaways.
    - Add tables when comparing concepts, categories, timelines, or options.
    - Do not invent facts that are not supported by the transcript.

    Transcript:\n\n{transcript_text}"""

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
        book.set_identifier("essayincoming-ebook")
        book.set_title("essayincoming Transcript Ebook")
        book.set_language("en")
        book.add_author("essayincoming")

        # Split transcript into chapters by blank lines
        chapter_content = transcript_text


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

def youtube_cookie_file():
    project_root = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
    cookies_path = os.path.join(project_root, 'cookies.txt')
    return cookies_path if os.path.isfile(cookies_path) else None

def youtube_network_opts():
    proxy = os.getenv("YOUTUBE_PROXY")
    return {"proxy": proxy} if proxy else {}

def download_youtube_audio(youtube_url, output_folder="downloads", progress_callback=None):
    """Downloads audio from a YouTube URL and returns (filepath, video_title)."""
    try:
        os.makedirs(output_folder, exist_ok=True)
        base_ydl_opts = {
            'format': 'bestaudio[abr<=64]/bestaudio/best',
            'outtmpl': os.path.join(output_folder, '%(title)s.%(ext)s'),
            'postprocessors': [{
                'key': 'FFmpegExtractAudio',
                'preferredcodec': 'mp3',
                'preferredquality': '64',
            }],
        }

        cookies_path = youtube_cookie_file()
        attempts = [cookies_path, None, None] if cookies_path else [None, None, None]
        last_error = None

        for attempt, cookie_path in enumerate(attempts):
            if progress_callback:
                mode = "with cookies" if cookie_path else "without cookies"
                progress_callback(10 + attempt * 2, f"Attempt {attempt + 1} to download from YouTube {mode}...")
            try:
                ydl_opts = {**base_ydl_opts, **youtube_network_opts()}
                if cookie_path:
                    ydl_opts['cookiefile'] = cookie_path
                with yt_dlp.YoutubeDL(ydl_opts) as ydl:
                    info = ydl.extract_info(youtube_url, download=True)
                    filename = ydl.prepare_filename(info)
                    video_title = info.get('title', 'Unknown Video')
                    audio_file = os.path.splitext(filename)[0] + ".mp3"
                    print(f"Successfully downloaded: {video_title}")
                    if progress_callback:
                        progress_callback(15, f"Download complete: {video_title}")
                    return audio_file, video_title
            except Exception as e:
                last_error = e
                print(f"Attempt {attempt + 1} failed: {e}")
                if progress_callback:
                    progress_callback(10 + attempt * 2 + 1, f"Download attempt {attempt + 1} failed. Retrying...")
                if attempt == len(attempts) - 1:
                    raise RuntimeError(f"Failed to download after {len(attempts)} attempts. Last error: {last_error}") from last_error
                import time
                time.sleep(2)
    except Exception as e:
        print(f"Error in download_youtube_audio: {str(e)}")
        if progress_callback:
            progress_callback(10, f"Download failed: {str(e)}")
        return None, None

def has_youtube_cookie_file():
    return youtube_cookie_file() is not None


def _parse_subtitles_file(subtitle_path):
    with open(subtitle_path, 'r', encoding='utf-8', errors='ignore') as f:
        lines = f.readlines()

    text_lines = []
    ext = os.path.splitext(subtitle_path)[1].lower()
    for line in lines:
        stripped = line.strip()
        if not stripped:
            continue
        if ext == '.vtt':
            if '-->' in stripped or stripped.startswith('WEBVTT') or stripped.startswith('NOTE'):
                continue
            if stripped.isdigit():
                continue
            text_lines.append(stripped)
        elif ext == '.srt':
            if stripped.isdigit() or '-->' in stripped:
                continue
            text_lines.append(stripped)
        else:
            text_lines.append(stripped)

    return ' '.join(text_lines).strip()


def extract_youtube_subtitles(youtube_url, output_folder='downloads', progress_callback=None, lang='en'):
    """Extract subtitles from a YouTube URL and return plain transcript text."""
    os.makedirs(output_folder, exist_ok=True)
    temp_dir = tempfile.mkdtemp(prefix='yt_subs_', dir=output_folder)
    try:
        base_ydl_opts = {
            'skip_download': True,
            'writesubtitles': True,
            'writeautomaticsub': True,
            'subtitleslangs': [lang, f'{lang}.*', 'en.*', '.*'],
            'subtitlesformat': 'vtt',
            'outtmpl': os.path.join(temp_dir, '%(id)s.%(ext)s'),
            'quiet': True,
            'no_warnings': True,
        }
        cookies_path = youtube_cookie_file()
        attempts = [cookies_path, None] if cookies_path else [None]
        info = None
        subtitle_file = None
        extraction_errors = []

        for cookie_path in attempts:
            if progress_callback:
                mode = "with cookies" if cookie_path else "without cookies"
                progress_callback(10, f'Checking YouTube captions {mode}...')
            ydl_opts = {**base_ydl_opts, **youtube_network_opts()}
            if cookie_path:
                ydl_opts['cookiefile'] = cookie_path
            try:
                with yt_dlp.YoutubeDL(ydl_opts) as ydl:
                    info = ydl.extract_info(youtube_url, download=True)
                if not info:
                    extraction_errors.append(RuntimeError('Could not retrieve video metadata for captions.'))
                    continue
            except Exception as e:
                extraction_errors.append(e)
                continue

            subtitle_files = [
                path for path in glob.glob(os.path.join(temp_dir, '*'))
                if os.path.isfile(path) and os.path.splitext(path)[1].lower() in {'.vtt', '.srt'}
            ]
            preferred_suffixes = (f'.{lang}.vtt', f'.{lang}.srt', '.en.vtt', '.en.srt')
            subtitle_file = next(
                (path for suffix in preferred_suffixes for path in subtitle_files if path.lower().endswith(suffix.lower())),
                subtitle_files[0] if subtitle_files else None,
            )
            if subtitle_file:
                break
            extraction_errors.append(RuntimeError('No captions were found for this video.'))

        if not info:
            error = extraction_errors[-1] if extraction_errors else RuntimeError('Could not retrieve video metadata for captions.')
            raise RuntimeError(f"Caption extraction failed after {len(attempts)} attempt(s): {error}") from error

        if not subtitle_file:
            error = extraction_errors[-1] if extraction_errors else RuntimeError('No captions were found for this video.')
            raise RuntimeError(f"Caption extraction failed after {len(attempts)} attempt(s): {error}") from error

        transcript = _parse_subtitles_file(subtitle_file)
        if not transcript:
            raise RuntimeError('Captions were downloaded but contained no text.')

        return transcript, info.get('title', 'Unknown Video')
    finally:
        shutil.rmtree(temp_dir, ignore_errors=True)


def main_process(audio_path, instructions=None):
    # --- Transcribe ---
    transcript = transcribe_audio(audio_path)

    # Save transcript
    os.makedirs("essayincoming/backend/transcribes", exist_ok=True)
    transcript_file = os.path.join("essayincoming/backend/transcribes", "transcribe.txt")
    with open(transcript_file, "w", encoding="utf-8") as f:
        f.write(transcript)

    # Generate ebook
    ebook_text = generate_ebook_content(transcript, user_instructions=instructions)

    # Save EPUB
    output_path = "C:\\Users\\shaik\\OneDrive\\Documents\\VS Code\\essayincoming\\backend\\output\\ebook.epub"

    save_as_EPUB(ebook_text, output_path)

    return output_path

if __name__ == "__main__":
    main_process(audio_path)

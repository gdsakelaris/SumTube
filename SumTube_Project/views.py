import pycountry
import tempfile
import openai
import yt_dlp
import math
import json
import os
import re
from datetime import datetime
try:
    import speech_recognition as sr
    SR_AVAILABLE = True
except ImportError:
    SR_AVAILABLE = False
    sr = None
from .models import Video, Ticket
from django.contrib.auth.decorators import login_required
from django.shortcuts import render
from json import JSONDecodeError

# Load OpenAI API key from environment variable
openai.api_key = os.getenv('OPENAI_API_KEY')

if not openai.api_key:
    raise ValueError("OPENAI_API_KEY environment variable is required")

# Try to find ffmpeg in common locations or Downloads
ffmpeg_path = None
if os.system('ffmpeg -version >nul 2>&1') == 0:
    ffmpeg_path = 'ffmpeg'
else:
    # Check Downloads folder for ffmpeg
    downloads_path = os.path.join(os.path.expanduser('~'), 'Downloads')
    possible_paths = [
        os.path.join(downloads_path, 'ffmpeg-2025-10-27-git-68152978b5-essentials_build', 'bin', 'ffmpeg.exe'),
        os.path.join(downloads_path, 'ffmpeg-8.0', 'ffmpeg-8.0', 'bin', 'ffmpeg.exe'),
        os.path.join(downloads_path, 'ffmpeg-8.0', 'bin', 'ffmpeg.exe'),
        os.path.join(downloads_path, 'ffmpeg', 'bin', 'ffmpeg.exe'),
        os.path.join(downloads_path, 'ffmpeg.exe'),
        'C:\\ffmpeg\\bin\\ffmpeg.exe'
    ]
    for path in possible_paths:
        if os.path.exists(path):
            ffmpeg_path = path
            break

tempStem = os.path.join(tempfile.gettempdir(), 'out')
tempWebm = os.path.join(tempfile.gettempdir(), 'out.webm')
tempFlac = os.path.join(tempfile.gettempdir(), 'out.flac')


# Functions

def transcribe_audio(audio_file):
    if not SR_AVAILABLE:
        return "Speech recognition not available (Python 3.13 compatibility issue)"
    
    recognizer = sr.Recognizer()
    recognizer.energy_threshold = 300
    transcript = ''

    with sr.AudioFile(audio_file) as source:
        audio_duration = math.ceil(source.DURATION)
        num_chunks = 6 

        chunk_size = math.ceil(audio_duration / num_chunks)
        overlap = 2  

        for i in range(num_chunks):
            start = i * (chunk_size - overlap)
            end = min((i + 1) * chunk_size, audio_duration)

            audio_data = recognizer.record(
                source, offset=start, duration=end - start)

            try:
                chunk_transcript = recognizer.recognize_google(audio_data)
                transcript += chunk_transcript + ' '
            except sr.UnknownValueError:
                print("Google Speech Recognition could not understand audio")
            except sr.RequestError as e:
                print(
                    f"\nCould not request results from Google Speech Recognition service; {e}\n")
    if len(transcript) > 0:
        transcript = transcript[0].upper() + transcript[1:] + "."
    return transcript


def downloadAndTranscribe(youtube_url, fileStem):
    # Download the YouTube audio and data using yt-dlp
    tempFp = os.path.join(fileStem, 'out')
    try:
        with yt_dlp.YoutubeDL({'format': 'bestaudio/best', 'writesubtitles': True, 'writeautomaticsub': True, 'extractaudio': True, 'outtmpl': f'{tempFp}.%(ext)s'}) as ydlp:
            yt_dict = ydlp.extract_info(youtube_url, download=False)
            # print(json.dumps(ydlp.sanitize_info(yt_dict)))
            ydlp.download([youtube_url])
    except Exception as ex:
        strEx = str(ex)
        print('\nYT-DLP FAILED WITH ERROR: \n' + strEx)
        return f'YT-DLP FAILED WITH ERROR: {strEx}'

    # Convert .webm to .flac using FFmpeg
    try:
        if ffmpeg_path is None:
            return f'FFMPEG NOT FOUND: Please install ffmpeg and add it to PATH, or place ffmpeg.exe in Downloads folder'
        
        ffmpeg_cmd = f'"{ffmpeg_path}" -y -i "{tempFp}.webm" -c:a flac "{tempFp}.flac"'
        os.system(ffmpeg_cmd)
        print(f"\nFFMPEG PRODUCED {tempFp}.flac")
    except Exception as ex:
        strEx = str(ex)
        print('\nFFMPEG FAILED WITH ERROR: \n' + strEx)
        return f'FFMPEG FAILED WITH ERROR: {strEx}'

    # Try to extract subtitles first
    subtitle_text = ""
    try:
        # Look for subtitle files in the same directory
        import glob
        subtitle_files = glob.glob(f"{tempFp}*.vtt") + glob.glob(f"{tempFp}*.srt")
        if subtitle_files:
            with open(subtitle_files[0], 'r', encoding='utf-8') as f:
                subtitle_content = f.read()
                # Simple extraction of text from VTT/SRT format
                import re
                # Remove timestamps and formatting
                subtitle_text = re.sub(r'\d{2}:\d{2}:\d{2}\.\d{3} --> \d{2}:\d{2}:\d{2}\.\d{3}', '', subtitle_content)
                subtitle_text = re.sub(r'<[^>]+>', '', subtitle_text)  # Remove HTML tags
                subtitle_text = re.sub(r'^\d+$', '', subtitle_text, flags=re.MULTILINE)  # Remove line numbers
                subtitle_text = re.sub(r'\n+', ' ', subtitle_text)  # Replace newlines with spaces
                subtitle_text = subtitle_text.strip()
                print(f"\n SUBTITLE TRANSCRIPT: {subtitle_text[:200]}... \n")
    except Exception as e:
        print(f"Subtitle extraction failed: {e}")

    # Transcribe the Youtube Audio (fallback if no subtitles)
    transcript = transcribe_audio(tempFp + '.flac')
    print(f"\n SPEECH TRANSCRIPT: {transcript} \n")

    # Use subtitle text if available, otherwise use speech recognition
    final_transcript = subtitle_text if subtitle_text and len(subtitle_text) > 50 else transcript

    # Return the YT data dictionary
    return { 'dict': yt_dict, 'transcript': final_transcript }

    # try:
    #     # Get video id from URL
    #     video_id = YouTube(youtube_url).video_id

    #     # Get the transcript of the video
    #     transcript_list = YouTubeTranscriptApi.get_transcript(video_id)

    #     # Concatenate the text from each transcript
    #     YTtranscript = ' '.join(transcript['text']
    #                             for transcript in transcript_list)

    #     # Capitalize the transcript
    #     YTtranscript = YTtranscript.capitalize() + '.'

    #     # return YTtranscript
    #     return {'dict': yt_dict, 'STtranscript': STtranscript, 'YTtranscript': YTtranscript}
    # except Exception as ex:
    #     print(f"\nTranscription failed with error: {str(ex)}\n")
    #     return ''
    #     # return {'dict': yt_dict, 'STtranscript': STtranscript, 'YTtranscript': YTtranscript}

# Regex the Youtube ID from a URL

def extract_video_id(url):
    # Check if it's a playlist URL first
    if 'playlist' in url.lower() or 'list=' in url.lower():
        return None
    
    # Regular expression pattern to match YouTube video IDs
    pattern = r"(?:(?:youtu\.be\/|v\/|vi\/|u\/\w\/|embed\/|shorts\/)|(?:(?:watch)?\?v(?:i)?=|\&v(?:i)?=))([^#\&\?]+)"

    # Find the video ID using the pattern
    match = re.search(pattern, url)

    if match:
        video_id = match.group(1)
        return video_id
    else:
        return None

# Views
@login_required
def get_results(request):
    if request.method == 'POST':
        proceed = False
        
        # Get URL from POST
        inputUrl = request.POST.get('address')
        inputTokens = request.POST.get('input-tokens')
        print(inputTokens)
        ytId = extract_video_id(inputUrl)
        if ytId is not None:
            print(f"\nTHIS IS ID {ytId}\n")
        else:
            # ID could not be Regexed or is a playlist
            print(f"\nERROR: INPUTTED URL WAS NOT A VALID SINGLE VIDEO URL, NO ID EXTRACTED\n")
            if 'playlist' in inputUrl.lower() or 'list=' in inputUrl.lower():
                return render(request, 'error.html', {'error': f'Playlist URLs are not supported. Please provide a single video URL: {inputUrl}'})
            else:
                return render(request, 'error.html', {'error': f'Inputted URL was invalid. Could not recognize Youtube ID in URL: {inputUrl}'})

        # Use default language (English)
        inputLangCode = 'en'
        langString = 'English'

        # Check if the URL already exists in the database
        if Video.objects.filter(ytId=ytId, lang=langString).exists():
            # URL already exists, get the Video object
            vid = Video.objects.get(ytId=ytId, lang=langString)
            # Retrieve data from Video
            context = {
                'ytId': vid.ytId,
                'inputUrl': vid.url,
                'vidTitle': vid.title,
                'date': vid.published_date,
                'description': vid.description,
                'transcript': vid.STtranscript,
                'gptRaw': vid.STRaw,
                'lang': vid.lang,
                'gptSummary': vid.STSummary,
                # Removed recommendations
                # 'gptRec1': vid.STRec1,
                # 'gptRec2': vid.STRec2,
                # 'STRec3': vid.STRec3,
            }
            # Pass the context to the template
            return render(request, 'results.html', context)
        
        # URL does not exist - need to download and transcribe
        STtranscript = 'null'
        YTtranscript = 'null'

        # Hand 'tempDir' in a 'with' context manager
        with tempfile.TemporaryDirectory() as tempDir:
            try:
                # Returns Metadata and Transcript
                dataAndTranscript = downloadAndTranscribe(
                    inputUrl, tempDir)
                if isinstance(dataAndTranscript, str):
                    return render(request, 'error.html', {'error': f'DOWNLOAD AND TRANSCRIBE FAILED WITH ERROR: {dataAndTranscript}'})
                elif isinstance(dataAndTranscript, dict):
                    proceed = True
            except Exception as ex:
                strEx = str(ex)
                print("DOWNLOAD AND TRANSCRIBE FAILED WITH ERROR: " + strEx)
                return render(request, 'error.html', {'error': f'DOWNLOAD AND TRANSCRIBE FAILED WITH ERROR: {strEx}'})

#######################################################################################################################################################################
# It is obvious that the issue is being met above this line, causing it to fail with one of those message prefixes. 
        # OPENAI API
        if proceed:
            # Take data
            transcript = dataAndTranscript['transcript']
            yt_data = dataAndTranscript['dict']
            # For compatibility, set both STtranscript and YTtranscript
            STtranscript = transcript
            YTtranscript = transcript
            title = yt_data.get('title', 'Title Not Found')
            dateObj = datetime.strptime(
                yt_data.get('upload_date'), "%Y%m%d")
            date = dateObj.strftime('%Y-%m-%d')
            description = yt_data.get(
                'description', 'Description Not Found')
            # language = yt_data.get('subtitles', {}).get('language')
            # subtitles = yt_data.get('subtitles', {})   # if user-loaded, can get .vtt
            # Youtube metadata for prompt
            video_data = {
                "title": title,
                "description": description,
                "STtranscript": STtranscript,
                "YTtranscript": YTtranscript
            }

            # Create a much simpler prompt to reduce token usage
            prompt = f"Summarize this video transcript in detail. Focus on what people actually discuss:\n\nTitle: {title}\n\nTranscript: {STtranscript}\n\nProvide a comprehensive summary of their conversation in JSON format: {{\"summary\": \"your detailed summary here\"}}"

            # Check if we have actual transcript content and truncate if too long
            if not STtranscript or STtranscript == 'null' or len(STtranscript.strip()) < 50:
                return render(request, 'error.html', {'error': 'Unable to generate transcript from video audio. Speech recognition is not available due to Python 3.13 compatibility issues. Please try a video with subtitles or use a different Python version.'})
            
            # Truncate transcript if too long (keep first ~6000 characters with gpt-4)
            if len(STtranscript) > 6000:
                STtranscript = STtranscript[:6000] + "... [transcript truncated]"


            try:
                # Make Completion API call using gpt-4 (highest token limit)
                response = openai.ChatCompletion.create(
                    model="gpt-4",
                    messages=[
                        {"role": "user", "content": prompt}
                    ],
                    max_tokens=2000,  # Reduced to fit within 8192 token limit
                    temperature=0.7,
                )
            except Exception as ex:
                strEx = str(ex)
                print("OPENAI FAILED WITH ERROR: " + strEx)
                return render(request, 'error.html', {'error': f'OPENAI FAILED WITH ERROR: {strEx}'})

            # Get the response
            STRaw = response.choices[0].message.content
            print(STRaw)
            print(inputLangCode)
            print(langString)
            # Parse the JSON
            STSummary = 'JSON Parsing Failed'
            try:
                # Clean the response by removing control characters
                import re
                cleaned_response = re.sub(r'[\x00-\x1f\x7f-\x9f]', '', STRaw)
                STJson = json.loads(cleaned_response)
                STSummary = STJson['summary']
            except JSONDecodeError as e:
                print(f"JSON parsing error: {e}")
                # Try to extract summary manually if JSON parsing fails
                if '"summary":' in STRaw:
                    try:
                        start = STRaw.find('"summary": "') + 12
                        end = STRaw.rfind('"}')
                        if start > 11 and end > start:
                            STSummary = STRaw[start:end].replace('\\"', '"').replace('\\n', '\n')
                    except:
                        pass

            # Delete old entry if exists, then save new one
            Video.objects.filter(ytId=ytId, lang=langString).delete()
            
            # Save to DB
            Video.objects.create(
                ytId=ytId,
                url=inputUrl,
                title=title,
                description=description,
                published_date=date,
                STtranscript=STtranscript,
                YTtranscript=YTtranscript,
                STRaw=STRaw,
                lang=langString,
                STSummary=STSummary,
                STRec1='',  # Empty since we removed recommendations
                STRec2='',  # Empty since we removed recommendations
                # STRec3=STRec3,
            )
            vid = Video.objects.get(ytId=ytId, lang=langString)

            # Pass context to template
            context = {
                'ytId': vid.ytId,
                'inputUrl': vid.url,
                'vidTitle': vid.title,
                'date': vid.published_date,
                'description': vid.description,
                'transcript': vid.STtranscript,
                'gptRaw': vid.STRaw,
                'lang': vid.lang,
                'gptSummary': vid.STSummary,
                # Removed recommendations
                # 'STRec1': vid.STRec1,
                # 'STRec2': vid.STRec2,
                # 'STRec3': vid.STRec3,
            }
            return render(request, 'results.html', context)
        else:
            return render(request, 'results.html')
    else:
        # HTML Request was not 'POST'
        return render(request, 'results.html')


@login_required
def index(request):
    # get video objects
    # videos = Video.objects.all()
    # context = {'videos': videos}
    return render(request, 'index.html')

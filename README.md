# SumTube - AI-Powered YouTube Video Summary Platform

A Django web application that generates comprehensive summaries of YouTube videos using AI, focusing on what people actually discuss in their conversations.

## Features

- **AI-Powered Summaries**: Uses GPT-4 to generate detailed summaries of video conversations
- **YouTube Integration**: Downloads and processes YouTube videos with subtitle extraction
- **Smart Transcript Handling**: Prioritizes YouTube subtitles over speech recognition
- **Clean Interface**: Simple, focused user experience
- **Production Ready**: Configured for EC2 deployment with Nginx and Gunicorn

## Quick Start (Local Development)

1. **Set up your API key**:
   ```bash
   # The .env file already contains your API key
   # If you need to update it, edit the .env file:
   OPENAI_API_KEY=sk-proj-your-actual-key-here
   ```

2. **Run the application**:
   ```bash
   # Windows (checks for .env file)
   run_local.bat
   
   # Or manually
   .\venv\Scripts\python.exe manage.py migrate
   .\venv\Scripts\python.exe manage.py runserver
   ```

3. **Access the application**: http://127.0.0.1:8000

## Production Deployment

See `DEPLOYMENT_GUIDE.md` for complete EC2 deployment instructions.

### Quick Deployment
1. Upload project to EC2 instance
2. Run: `chmod +x deploy.sh && ./deploy.sh`
3. Update environment variables in `/etc/environment`
4. Create superuser and test

## Configuration

### Environment Variables
- `OPENAI_API_KEY`: Your OpenAI API key
- `DJANGO_SECRET_KEY`: Django secret key for production
- `DB_*`: Database connection settings

### Key Settings
- **Model**: GPT-4 for high-quality summaries
- **Token Limit**: Configured for 8192 tokens
- **Transcript Limit**: 6000 characters max
- **Language**: English (hardcoded)

## Technical Stack

- **Backend**: Django 4.2.2
- **AI**: OpenAI GPT-4
- **Video Processing**: yt-dlp, FFmpeg
- **Database**: PostgreSQL (production) / SQLite (development)
- **Web Server**: Nginx + Gunicorn
- **Deployment**: Amazon EC2

## Project Structure

```
ST394_2023/
├── SumTube/                 # Django project settings
├── SumTube_Project/         # Main application
│   ├── templates/          # HTML templates
│   ├── static/            # Static assets
│   └── views.py           # Core application logic
├── requirements.txt        # Python dependencies
├── deploy.sh              # Deployment script
├── nginx.conf             # Nginx configuration
├── sumtube.service        # Systemd service file
└── DEPLOYMENT_GUIDE.md    # Complete deployment guide
```

## API Integration

The application integrates with:
- **OpenAI API**: For generating video summaries
- **YouTube**: For video metadata and subtitle extraction
- **yt-dlp**: For video downloading and processing

## Security Features

- CSRF protection
- XSS protection headers
- Secure session cookies
- Input validation
- SQL injection protection

## Troubleshooting

### Common Issues
1. **Token limit errors**: Reduce transcript length or completion tokens
2. **Embed errors**: Check video embedding permissions
3. **Speech recognition**: Use videos with subtitles (Python 3.13 compatibility issue)

### Logs
- Application: `sudo journalctl -u sumtube -f`
- Nginx: `sudo tail -f /var/log/nginx/error.log`
- Django: `/var/log/sumtube/django.log`

## License

This project is for educational and personal use.
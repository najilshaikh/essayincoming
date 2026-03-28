# Podscript

A web application for transcribing podcasts and YouTube videos into ebooks.

## Features

- 🎥 **YouTube Integration**: Download and transcribe audio from YouTube videos
- 📁 **File Upload**: Upload your own audio files for transcription
- 📝 **AI-Powered Transcription**: Uses Faster Whisper for accurate transcription
- 📚 **eBook Generation**: Converts transcripts into formatted HTML content
- 👤 **User Accounts**: Sign up, login, and manage your ebooks
- 💾 **eBook Library**: Save and access your transcriptions

## Getting Started

### Prerequisites

- Python 3.8+
- PostgreSQL (for production) or SQLite (for local development)
- OpenAI API key (for content generation)
- Resend API key (for email functionality)

### Installation

1. Clone the repository:
   ```bash
   git clone https://github.com/najilshaikh/Podscript.git
   cd Podscript
   ```

2. Install dependencies:
   ```bash
   pip install -r Podscript/requirements.txt
   ```

3. Set up environment variables:
   Create a `.env` file in the project root with:
   ```
   SECRET_KEY=your-secret-key
   OPENAI_API_KEY=your-openai-key
   RESEND_API_KEY=your-resend-key
   DATABASE_URL=your-database-url (optional, defaults to SQLite)
   REDISHOST=your-redis-host (optional)
   REDISPORT=6379
   REDISPASSWORD=your-redis-password (optional)
   ```

4. Initialize the database:
   Visit `/create_db` endpoint after starting the server

5. Run the application:
   ```bash
   cd Podscript/frontend
   python app.py
   ```

## Usage

1. **Sign Up/Login**: Create an account or log in
2. **Upload or Link**: Provide a YouTube URL or upload an audio file
3. **Add Instructions**: Optionally provide custom instructions for content generation
4. **Process**: Click submit and wait for transcription and generation
5. **View/Edit**: Access your ebook in the library, edit and save

## Mobile Git Workflow

**Working on mobile?** If you're making commits from a mobile Git app (like Working Copy on iOS or Termux on Android), check out our detailed guide:

👉 **[Mobile Git Guide - How to Push Commits from Your Phone](MOBILE_GIT_GUIDE.md)**

This guide covers:
- Pushing commits from popular mobile Git clients
- Setting up GitHub authentication on mobile
- Troubleshooting common issues
- Step-by-step instructions for iOS and Android

## Development Tools

### Windows Desktop: Quick Sync Script

For Windows desktop users, use the included batch script to quickly commit and push changes:

```batch
sync_to_github.bat
```

This script will:
1. Stage all changes
2. Prompt for a commit message
3. Commit the changes
4. Push to GitHub

## Project Structure

```
Podscript/
├── Podscript/
│   ├── backend/          # Backend processing
│   │   ├── transcribe_to_ebook.py
│   │   └── ...
│   ├── frontend/         # Flask web application
│   │   ├── app.py        # Main application
│   │   ├── models.py     # Database models
│   │   ├── templates/    # HTML templates
│   │   └── static/       # CSS, JS, images
│   └── requirements.txt
├── sync_to_github.bat    # Windows sync script
├── MOBILE_GIT_GUIDE.md   # Mobile Git instructions
└── README.md
```

## Technologies Used

- **Backend**: Python, Flask, Faster Whisper, OpenAI
- **Frontend**: HTML, CSS, JavaScript
- **Database**: PostgreSQL/SQLite with SQLAlchemy
- **Authentication**: Flask-Login
- **Task Queue**: Redis (optional)
- **Email**: Resend API

## Contributing

Contributions are welcome! Please feel free to submit a Pull Request.

## License

This project is open source and available for personal and educational use.

## Support

For questions or issues:
- Check the [Mobile Git Guide](MOBILE_GIT_GUIDE.md) for mobile workflow help
- Open an issue on GitHub
- Contact the maintainer

## Acknowledgments

- Faster Whisper for transcription
- OpenAI for content generation
- Flask for the web framework

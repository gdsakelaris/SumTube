# Production-safe version without hardcoded API key
# Use this for EC2 deployment

# Load OpenAI API key from environment variable only
openai.api_key = os.getenv('OPENAI_API_KEY')

if not openai.api_key:
    raise ValueError("OPENAI_API_KEY environment variable is required")

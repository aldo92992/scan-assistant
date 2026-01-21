import sys
import os

# Add src to path
sys.path.append(os.getcwd() + "/src")

try:
    from scan_assistant.main import app
    print("Successfully imported app")
except ImportError as e:
    print(f"ImportError: {e}")
    sys.exit(1)
except Exception as e:
    print(f"Error: {e}")
    sys.exit(1)

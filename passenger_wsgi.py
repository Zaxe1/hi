import sys, os

# Set up the path to your application
sys.path.append(os.getcwd())

# Import your Flask app instance
# If your Flask app is created in app.py as 'app = Flask(__name__)', then import 'app'
from app import app as application

# Passenger requires the callable to be named 'application'

#!/bin/bash

echo "🚀 Starting NiftyAutoTrader Quick Start"

# Create virtual environment
echo "🐍 Creating virtual environment..."
python -m venv venv
source venv/bin/activate

# Install dependencies
echo "📦 Installing dependencies..."
pip install -r requirements.txt

# Set up environment variables
echo "🔒 Setting up environment variables..."
cp .env.example .env

echo "✅ Quick Start complete!"
echo "👉 Edit .env with your credentials, then run: python app.py"

# Speak2Order v3

**Speak2Order** is an AI-driven voice and text-based food ordering system. It features a modern, responsive user interface, real-time order tracking, a complete restaurant dashboard, and voice-first ordering capabilities powered by NLP.

## Features

- **Voice & Text Ordering**: Use your voice or text to place orders, modify them, and track their status.
- **Multilingual Support**: Supports multiple languages in voice processing.
- **Restaurant Dashboard**: Includes real-time analytics, order management, and menu controls.
- **Intelligent Recommendations**: AI-based dish recommendations and offers.
- **Interactive UI**: Modern glassmorphism design with seamless animations.

## Tech Stack

- **Backend**: Python, Flask
- **Database**: MongoDB
- **NLP/Voice**: spaCy, SpeechRecognition, PyAudio
- **Frontend**: HTML5, Vanilla CSS, JavaScript

## Installation

1. Clone the repository:
   ```bash
   git clone https://github.com/gnana1907/Speak2Order.git
   cd Speak2Order
   ```

2. Install dependencies:
   ```bash
   pip install -r requirements.txt
   ```

3. Set up environment variables:
   Create a `.env` file in the root directory and configure necessary variables (e.g., `SECRET_KEY`, `MONGO_URI`, `FLASK_PORT`).

4. Run the application:
   ```bash
   python app.py
   ```

The application will start on `http://localhost:5000` (or the port specified in `.env`).
- **User App**: `http://localhost:5000`
- **Restaurant Dashboard**: `http://localhost:5000/restaurant`

## NLP & Voice Features

The NLP module relies on `spaCy` to process text formatting and understand user intent (Create, Modify, Track, Cancel, Cart). The voice capture uses `SpeechRecognition` and `PyAudio` to record user input from the microphone and transcribe it locally before feeding it into the NLP pipeline.

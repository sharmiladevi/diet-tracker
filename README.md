# Diet Tracker

A full-stack diet tracking application that helps manage and monitor daily food intake and calorie consumption for family members.

## 📁 Project Structure

This is a monorepo containing both backend and frontend applications:

```
Diet Tracker/
├── dt_backend/          # Python/FastAPI backend
│   ├── app/
│   │   ├── config/      # Configuration files
│   │   ├── services/    # Business logic
│   │   ├── models.py    # Data models
│   │   └── main.py      # FastAPI application
│   ├── requirements.txt
│   └── README.md
│
└── dt_frontend/         # React frontend
    ├── src/
    ├── public/
    ├── package.json
    └── README.md
```

## 🚀 Getting Started

### Prerequisites

- Python 3.8+
- Node.js 14+
- npm or yarn
- Google Sheets API credentials (for backend)

### Backend Setup

1. Navigate to the backend directory:
   ```bash
   cd dt_backend
   ```

2. Create and activate a virtual environment:
   ```bash
   python3 -m venv venv
   source venv/bin/activate  # On Windows: venv\Scripts\activate
   ```

3. Install dependencies:
   ```bash
   pip install -r requirements.txt
   ```

4. Set up credentials:
   - Place your Google Sheets service account JSON file in `dt_backend/credentials/`
   - Create a `.env` file with necessary environment variables

5. Run the backend server:
   ```bash
   cd app
   uvicorn main:app --reload
   ```

   The backend API will be available at `http://localhost:8000`

### Frontend Setup

1. Navigate to the frontend directory:
   ```bash
   cd dt_frontend
   ```

2. Install dependencies:
   ```bash
   npm install
   ```

3. Start the development server:
   ```bash
   npm start
   ```

   The React app will be available at `http://localhost:3000`

## 🛠️ Technologies Used

### Backend
- **FastAPI** - Modern Python web framework
- **Google Sheets API** - Data storage and management
- **OpenAI API** - AI-powered calorie calculation
- **Python 3.x** - Core programming language

### Frontend
- **React** - UI library
- **JavaScript (ES6+)** - Programming language
- **CSS** - Styling

## 📝 Features

- Track daily food intake
- Calculate calories automatically using AI
- Manage multiple family members
- Integration with Google Sheets for data persistence
- Real-time calorie tracking and monitoring

## 🔒 Security Note

Make sure to:
- Never commit credentials or API keys to the repository
- Keep your `.env` files local
- Add sensitive files to `.gitignore`

## 📄 License

This project is for personal use.

## 👥 Contributing

This is a personal project, but suggestions and improvements are welcome!


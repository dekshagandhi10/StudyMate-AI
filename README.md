# 📚 StudyMate AI
### Your Personal Learning Companion

StudyMate AI is an AI-powered learning companion designed to help students study smarter, understand concepts, and prepare for exams more effectively.

Built using **Python, Streamlit, and UnoRouter**, StudyMate AI transforms study material into useful learning resources through an interactive and student-friendly interface.

## ✨ Features

- **AI-Powered Summaries:** Convert study material into quick revision notes, detailed notes, and exam-ready summaries.
- **Smart Flashcards:** Create flashcards to practice important concepts and test your understanding.
- **Interactive Quizzes:** Test your knowledge through quizzes generated from your study material.
- **Topic-Based Learning:** Explore and understand topics from your notes.
- **Light and Dark Themes:** Choose a comfortable interface for your learning experience.

## 🛠️ Technologies Used

- Python
- Streamlit
- UnoRouter API
- OpenAI Python SDK

## 🤖 AI Integration

StudyMate AI uses UnoRouter to connect with an AI model for generating study summaries. This helps students turn their study material into structured and easy-to-understand notes.

## 🚀 Run Locally

1. Clone the repository:

   ```bash
   git clone https://github.com/dekshagandhi10/StudyMate-AI
   ```

2. Open the project folder:

   ```bash
   cd StudyMate-AI
   ```

3. Install dependencies:

   ```bash
   pip install -r requirements.txt
   ```

4. Create `.streamlit/secrets.toml` and add your UnoRouter API key:

   ```toml
   UNOROUTER_API_KEY = "YOUR_API_KEY"
   ```

5. Run the application:

   ```bash
   streamlit run app.py
   ```

## 🔐 Security

API keys are stored locally using Streamlit secrets and are not included in the public repository.

## 🎯 Project Goal

To make learning more interactive, organized, and accessible by bringing useful AI-powered study tools together in one platform.

---

**Built with ❤️ for students.**


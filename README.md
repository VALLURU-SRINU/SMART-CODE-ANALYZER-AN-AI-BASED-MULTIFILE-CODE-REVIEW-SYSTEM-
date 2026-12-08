# SMART-CODE-ANALYZER-AN-AI-BASED-MULTIFILE-CODE-REVIEW-SYSTEM-
An AI-based multi-file code review system. Upload a software project as a ZIP file, choose the files you want checked, and get bugs, programming errors and improvement recommendations. Each finding comes with its line number, severity, a suggested fix and its possible real-world impact. Every file also gets a code quality score from 0 to 100.
Features
ZIP upload with safe extraction
Automatic language detection (Python, JavaScript, Java, C++, C)
Select one file, all files, or a set number of files
AI analysis of bugs, errors and recommendations
Automatic backup model if the first one fails
Per-file status (successful, partial, skipped, failed)
Dashboard with score trend and recent activity
Searchable history saved as CSV
Download reports as JSON or Markdown
Tech Stack

Python, Streamlit, Pandas, Groq API (GPT-OSS models and a Qwen model), CSV, JSON, Markdown

Setup
Clone the repository:
git clone https://github.com/<your-username>/smart-code-analyzer.git
cd smart-code-analyzer
Install dependencies:
pip install -r requirements.txt
Create a .env file (copy from .env.example) and add your key:
GROQ_API_KEY=your_key_here
Run the app:
streamlit run app.py

(Change app.py to your actual main file name.)

Test Results

Tested on 40 files (Python, JavaScript, Java, C++). Found 185 bugs, 82 errors and 257 recommendations. 87.6% of the reported bugs were confirmed by manual checking. Average analysis time was about 7.8 seconds per file.

Known Limitations
Each file is analyzed on its own, so cross-file bugs can be missed
No GitHub link support yet (ZIP upload only)
Some AI findings can be wrong, so please verify before changing code
Needs an internet connection and a Groq API key
History is stored in CSV, with no user accounts

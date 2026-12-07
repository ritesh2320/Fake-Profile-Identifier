# Fake Profile Identifier

An AI and Machine Learning-based web application designed to identify potentially fake social media profiles using profile parameters, image analysis, and text-based sentiment analysis.

## 📌 Project Overview

Fake Profile Identifier helps analyze social media profiles and identify suspicious or potentially fake accounts using machine learning techniques.

The system analyzes different profile characteristics and uses sentiment analysis to support the identification process.

## ✨ Key Features

- **Profile Identification:** Analyzes profile parameters to identify potentially fake accounts.
- **Image Sentiment Analysis:** Analyzes uploaded images to identify sentiment-related information.
- **Text Sentiment Analysis:** Uses Natural Language Processing (NLP) to analyze text and determine sentiment.
- **Machine Learning:** Uses trained machine learning models for profile classification.
- **Web Interface:** Provides a user-friendly interface for interacting with the system.

## 🛠️ Technologies Used

- Python
- Django
- Machine Learning
- Natural Language Processing (NLP)
- TensorFlow / Keras
- Scikit-learn
- HTML
- CSS
- JavaScript

## 📂 Project Structure

```text
Fake-Profile-Identifier/
│
├── app/
├── dataset/
│   ├── sentiment_bert_model/
│   ├── sentiment_model.h5
│   └── ...
│
├── fake_profile/
├── static/
├── templates/
├── manage.py
├── db.sqlite3
├── .gitattributes
└── README.md
```

## ⚙️ Installation and Setup

### 1. Clone the Repository

```bash
git clone https://github.com/ritesh2320/Fake-Profile-Identifier.git
```

### 2. Navigate to the Project Directory

```bash
cd Fake-Profile-Identifier
```

### 3. Create a Virtual Environment

```bash
python -m venv venv
```

### 4. Activate the Virtual Environment

**Windows:**

```bash
venv\Scripts\activate
```

### 5. Install Dependencies

```bash
pip install -r requirements.txt
```

### 6. Apply Database Migrations

```bash
python manage.py migrate
```

### 7. Run the Development Server

```bash
python manage.py runserver
```

Open your browser and visit:

```text
http://127.0.0.1:8000/
```

## 🧠 Main Modules

| Module | Description |
|---|---|
| Profile Identification | Identifies potentially fake profiles using profile parameters. |
| Image Sentiment Analysis | Performs sentiment analysis on images. |
| Text Sentiment Analysis | Analyzes text using NLP techniques. |

## 📊 Machine Learning Models

The project includes trained machine learning and deep learning model files for analysis and classification.

Large model files are managed using **Git Large File Storage (Git LFS)**.

## 🚀 Future Enhancements

- Improve profile classification accuracy.
- Integrate advanced deep learning models.
- Enhance image and text analysis.
- Improve the user interface and user experience.
- Add support for additional social media platforms.

## 👨‍💻 Author

**Ritesh Shelar**

GitHub: [@ritesh2320](https://github.com/ritesh2320)

---

⭐ If you find this project interesting, consider giving it a star!

# 🎓 Learning Path Generator with Model Context Protocol (MCP)

<p align="center">
  <a href="https://learning-path-mcp.streamlit.app/" target="_blank">
    <img src="https://img.shields.io/badge/Live%20Demo-Streamlit-FF4B4B?style=for-the-badge&logo=streamlit" />
  </a>
  <a href="https://github.com/arun-kavali" target="_blank">
    <img src="https://img.shields.io/badge/GitHub-Repository-181717?style=for-the-badge&logo=github" />
  </a>
  <img src="https://img.shields.io/badge/Python-3.10+-3776AB?style=for-the-badge&logo=python" />
  <img src="https://img.shields.io/badge/Streamlit-Web_App-FF4B4B?style=for-the-badge&logo=streamlit" />
  <img src="https://img.shields.io/badge/Google-Gemini_AI-4285F4?style=for-the-badge&logo=google" />
</p>

---

# 📌 Overview

**Learning Path Generator** is an AI-powered educational assistant that creates personalized learning roadmaps based on a user's goals. Built with **Streamlit** and the **Model Context Protocol (MCP)**, the application integrates with external productivity tools such as **YouTube**, **Google Drive**, and **Notion** to deliver structured learning resources and organize study materials.

The application leverages **Google Gemini** to generate customized learning plans while MCP enables seamless interaction with external services.

---

# ✨ Features

### 🎯 Personalized Learning Paths
- Generates customized learning roadmaps based on user goals.
- Adapts recommendations to different learning objectives.

### 🤖 AI-Powered Planning
- Uses Google Gemini to create structured learning plans.
- Produces organized, step-by-step study schedules.

### 🎥 YouTube Integration
- Retrieves relevant educational video resources.
- Enhances learning with curated video content.

### 📁 Google Drive Integration
- Store and organize generated learning materials.
- Access study resources from your Google Drive.

### 📝 Notion Integration
- Save learning plans directly into Notion.
- Organize notes and progress in a structured workspace.

### ⚡ Model Context Protocol (MCP)
- Connects the application with external services through MCP.
- Demonstrates real-world AI agent interoperability.

### 🎨 Interactive Streamlit Interface
- Clean and responsive web interface.
- Easy configuration through the application sidebar.

---

# 🏗 Technology Stack

## Frontend

- Streamlit

## Backend

- Python 3.10+

## Artificial Intelligence

- Google Gemini API

## Integrations

- Model Context Protocol (MCP)
- YouTube
- Google Drive
- Notion
- Pipedream

---

# 🔄 Application Workflow

```text
User Learning Goal
          │
          ▼
Google Gemini AI
          │
          ▼
Generate Personalized Learning Plan
          │
          ▼
MCP Integration Layer
          │
 ┌────────┼─────────┐
 │        │         │
 ▼        ▼         ▼
YouTube  Drive    Notion
 │        │         │
 └────────┼─────────┘
          ▼
Interactive Learning Dashboard
```

---

# 📂 Project Structure

```text
Learning-Path-Generator/
│
├── app.py                 # Main Streamlit application
├── utils.py               # Utility functions
├── prompt.py              # AI prompt templates
├── requirements.txt       # Project dependencies
├── README.md
└── .streamlit/
```

---

# 🚀 Getting Started

## Prerequisites

- Python 3.10 or later
- Google Gemini API Key
- Pipedream Workflow URLs
- Google Drive or Notion account

---

## Clone the Repository

```bash
git clone <repository-url>

cd Learning-Path-Generator
```

---

## Install Dependencies

```bash
pip install -r requirements.txt
```

---

## Run the Application

```bash
streamlit run app.py
```

The application will be available at:

```
http://localhost:8501
```

---

# ⚙️ Configuration

Before generating a learning path, configure the following:

### Required

- Google Gemini API Key
- Pipedream YouTube URL

### Optional

- Google Drive Pipedream URL
- Notion Pipedream URL

These values can be entered directly from the application's sidebar.

---

# 📖 How to Use

1. Launch the Streamlit application.
2. Enter your Google Gemini API Key.
3. Configure the required Pipedream integration URLs.
4. Choose your preferred secondary integration (Google Drive or Notion).
5. Enter your learning goal.

Example:

```
Learn Python for Data Science in 30 days
```

6. Click **Generate Learning Path**.
7. Review your personalized roadmap and learning resources.

---

# 🌐 Live Demo

### 🚀 Application

https://learning-path-mcp.streamlit.app/

---

# 📊 Core Capabilities

- AI-generated learning roadmaps
- Personalized study planning
- Educational video recommendations
- Google Drive integration
- Notion integration
- MCP-powered external tool communication
- Interactive Streamlit interface

---

# 🔐 Integrations

This project demonstrates how the **Model Context Protocol (MCP)** enables AI applications to securely communicate with external services.

Supported integrations include:

- Google Gemini
- YouTube
- Google Drive
- Notion
- Pipedream Workflows

---

# 💡 Use Cases

- Students
- Self-learners
- Professionals preparing for interviews
- Certification preparation
- Skill development
- Personalized study planning

---

# 👨‍💻 Author

## Arun Kavali

Final Year Computer Science Engineering Student

Interested in:

- Artificial Intelligence
- Generative AI
- AI Agents
- Model Context Protocol (MCP)
- Full Stack Development
- Cloud Technologies

GitHub:

https://github.com/arun-kavali

---

# ⭐ Project Vision

Learning Path Generator demonstrates how Large Language Models and the Model Context Protocol (MCP) can be combined to create intelligent educational assistants capable of generating personalized learning experiences while seamlessly integrating with external productivity platforms.

The project showcases practical applications of AI agents, workflow automation, and MCP-based tool integration in modern education.

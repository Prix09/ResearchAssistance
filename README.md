# ResearchAssistance

ResearchAssistance is an AI-powered research assistant that investigates
questions using web sources, uploaded documents, or both.

## Features

- Plan-first research workflow
- Web search and content extraction using Tavily
- PDF and DOCX document processing
- Semantic document retrieval using ChromaDB
- Source quality ranking
- Claim-level verification
- Claim confidence scoring
- Contradiction detection
- Citation and bibliography generation
- Markdown and PDF report export
- Workflow persistence using SQLite
- Execution monitoring using LangSmith

## Technology Stack

- Python
- Streamlit
- LangChain
- LangGraph
- Groq
- Tavily
- ChromaDB
- Sentence Transformers
- SQLite
- LangSmith

## Research Modes

### Web
Uses Tavily to search and extract relevant web content.

### Documents
Processes uploaded PDF and DOCX files and retrieves relevant
information using ChromaDB.

### Hybrid
Combines web research and uploaded-document retrieval.

## Project Setup

1. Clone the repository.

2. Create a virtual environment.

   ```bash
   python -m venv venv
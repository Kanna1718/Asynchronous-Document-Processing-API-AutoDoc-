from celery import Celery
from dotenv import load_dotenv
import os
from langchain_google_genai import ChatGoogleGenerativeAI
from langchain_core.prompts import ChatPromptTemplate
from langchain_core.output_parsers import StrOutputParser
from langchain_core.runnables import RunnableMap
from langchain_community.document_loaders import PyPDFLoader
from sentence_transformers import SentenceTransformer
import json
import re

load_dotenv()

def clean_text(text):
    """
    Cleans raw text extracted from PDFs:
    1. Removes control characters (garbage).
    2. Fixes hyphenated words.
    3. Remove layout noise (standalone zeros).
    4. Flattens text.
    """
    # 1. Remove control characters (e.g. \x00, \x01) but KEEP newlines/tabs/unicode
    # Only remove chars with ord < 32 that are not \n, \t, \r
    text = "".join(ch for ch in text if (ord(ch) >= 32 or ch in '\n\t\r') and ch != '\x00')

    # 2. Fix hyphenation (e.g., "infor-\nmation" -> "information")
    text = re.sub(r'-\s*\n\s*', '', text)

    text = re.sub(r'-\s*\u\s*', '', text)

    # 3. Remove standalone '0', '0.00' (common in tables)
    # Using specific patterns to avoid killing valid numbers
    text = re.sub(r'(?<![\d.,])0(?![[\d.,])', ' ', text)  # Standalone 0
    text = re.sub(r'(?<![\d.,])0,00(?![[\d.,])', ' ', text) # 0,00
    text = re.sub(r'(?<![\d.,])0.00(?![[\d.,])', ' ', text) # 0.00

    # 4. Collapse whitespace
    text = re.sub(r'\s+', ' ', text)
    
    return text.strip()

# Local NLP Imports
import nltk
from sumy.parsers.plaintext import PlaintextParser
from sumy.nlp.tokenizers import Tokenizer
from sumy.summarizers.lsa import LsaSummarizer

# Ensure NLTK data is downloaded (runs once)
try:
    nltk.data.find('tokenizers/punkt')
except LookupError:
    nltk.download('punkt')
    nltk.download('punkt_tab')

def local_summarize(text, sentences_count=3):
    """
    Uses LSA (Latent Semantic Analysis) to extract a summary locally.
    """
    try:
        parser = PlaintextParser.from_string(text, Tokenizer("english"))
        summarizer = LsaSummarizer()
        summary = summarizer(parser.document, sentences_count)
        return " ".join([str(sentence) for sentence in summary])
    except Exception as e:
        print(f"Local summary failed: {e}")
        return text[:200] + "..." # Fallback to truncation

def local_classify(text):
    """
    Simple keyword-based classification for fallback.
    """
    text_lower = text.lower()
    if "resume" in text_lower or "curriculum vitae" in text_lower or "experience" in text_lower:
        return "Resume"
    elif "invoice" in text_lower or "bill to" in text_lower or "total" in text_lower:
        return "Invoice"
    elif "contract" in text_lower or "agreement" in text_lower:
        return "Contract"
    else:
        return "Document"

# Configuration
REDIS_URL = os.getenv("REDIS_URL", "redis://localhost:6379/0")
GOOGLE_API_KEY = os.getenv("GOOGLE_API_KEY")

if not GOOGLE_API_KEY:
    print("⚠️ WARNING: GOOGLE_API_KEY is not set. OCR tasks will fail.")

celery = Celery(
    "worker",
    broker=REDIS_URL,
    backend=REDIS_URL,
)

# AI Model & Fallback Logic
MODELS_TO_TRY = ["gemini-1.0-pro"]

def get_fallback_chain(text_content):
    """
    Tries to invoke the chain with multiple models in sequence.
    If one fails with RESOURCE_EXHAUSTED, it tries the next.
    """
    last_exception = None
    
    for model_name in MODELS_TO_TRY:
        try:
            print(f"🔄 Trying model: {model_name}...")
            llm = ChatGoogleGenerativeAI(model=model_name, api_key=GOOGLE_API_KEY)
            
            # Re-create chains with the new LLM
            classify_chain = classify_prompt | llm | StrOutputParser()
            extract_chain = extract_prompt | llm | StrOutputParser()
            summary_chain = summary_prompt | llm | StrOutputParser()

            # Create the main chain
            chain = (
                RunnableMap({
                    "doc_type": classify_chain,
                    "text": lambda x: x["text"],
                })
                | RunnableMap({
                    "doc_type": lambda x: x["doc_type"],
                    "text": lambda x: x["text"],
                    "extracted": extract_chain,
                    "summary": summary_chain, 
                })
            )
            
            # Invoke
            return chain.invoke({"text": text_content})
            
        except Exception as e:
            print(f"❌ Model {model_name} failed: {e}")
            last_exception = e
            if "RESOURCE_EXHAUSTED" in str(e) or "429" in str(e):
                continue # Try next model
            else:
                raise e # Stop for non-quota errors
                
    raise last_exception


@celery.task
def ocr_task(path):
    print(f"Starting OCR task for: {path}")
    
    if not GOOGLE_API_KEY:
        return {"error": "Google API Key missing"}

    try:
        loader = PyPDFLoader(path)
        pages = loader.load()
        content = "\n".join([page.page_content for page in pages])
        
        # Try AI processing first
        try:
             result = get_fallback_chain(content)
             return result
        except Exception as ai_error:
             print(f"⚠️ All AI models failed: {ai_error}. Falling back to Local NLP.")
             
             cleaned_content = clean_text(content)
             local_summary = local_summarize(cleaned_content)
             local_type = local_classify(cleaned_content)
             
             # Graceful Fallback: Return locally processed data
             return {
                 "text": cleaned_content,
                 "doc_type": f"{local_type} (Local NLP)",
                 "summary": local_summary,
                 "extracted": json.dumps({"raw_text": cleaned_content, "note": "Extracted via local fallback"}) 
             }

    except Exception as e:
        print(f"OCR File Read Failed: {e}")
        return {"error": str(e)}

@celery.task
def embedding_task(sentences):
    # Note: Loading model on every task is inefficient for large scale. 
    # In production, this should be a global object or a separate service.
    model = SentenceTransformer('sentence-transformers/all-MiniLM-L6-v2')
    embeddings = model.encode(sentences)
    return embeddings.tolist()




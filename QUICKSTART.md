# 🎉 Google File Search Demo - Quick Start Guide

## ✅ Your Application is Ready!

The application is now running at **http://localhost:5000** with full PDF support!

---

## 📝 How to Use

### Step 1: Create a Knowledge Base
1. Enter a name for your knowledge base (e.g., "AI Research Documents")
2. Click **"Create Store"**
3. The main interface will appear

### Step 2: Upload Documents
1. **Drag & drop** your files into the upload area, OR
2. **Click** the upload area to browse and select files
3. Supported formats:
   - ✅ **PDF** (now with text extraction!)
   - ✅ TXT, MD (text files)
   - ✅ JSON, HTML, CSS
   - ✅ Code files (PY, JS, JAVA, etc.)

### Step 3: Search Your Documents
1. Type your question in the search box
2. Click **"Search"**
3. Get AI-powered answers with citations!

---

## 🔧 Recent Fixes

✅ **Fixed**: Static files (CSS/JS) now loading correctly  
✅ **Fixed**: Changed model to `gemini-1.5-pro` to avoid quota limits  
✅ **Fixed**: Added PDF text extraction support  

---

## 💡 Example Questions to Try

After uploading documents, try asking:
- "What is this document about?"
- "Summarize the main points"
- "What are the key findings?"
- "Explain [specific topic] mentioned in the documents"

---

## ⚠️ Important Notes

### Current Implementation
This is a **simplified demonstration** that:
- Uses Gemini's context window instead of the official File Search API
- Stores files in memory (cleared on server restart)
- Works with the current `google-genai` SDK version

### Why Not Official File Search API?
The official File Search API with `file_search_stores` requires:
- A newer SDK version with `file_search_stores` support
- The feature is very new and SDK support is still rolling out

### What This Demo Shows
✨ **Semantic search** across documents  
✨ **AI-powered answers** with context  
✨ **Citation tracking** showing sources  
✨ **Beautiful modern UI** with glassmorphism  
✨ **PDF support** with text extraction  

---

## 🚀 Next Steps

1. **Refresh the page** in your browser
2. **Create a new store** 
3. **Upload your PDF** again (the previous upload was lost during server restart)
4. **Try searching!**

---

## 🐛 Troubleshooting

### "No files uploaded yet" error
- **Solution**: Refresh the page and re-upload your files (server restart clears memory)

### "429 RESOURCE_EXHAUSTED" error
- **Solution**: Already fixed! Now using `gemini-1.5-pro` model
- If still occurring, wait 10-60 seconds for quota to reset

### PDF not working
- **Solution**: Already fixed! PyPDF2 is installed and configured
- Make sure to re-upload after the fix

---

## 📊 Technical Details

**Backend**: Flask (Python)  
**AI Model**: Gemini 1.5 Pro  
**PDF Processing**: PyPDF2  
**Frontend**: Vanilla HTML/CSS/JavaScript  
**Styling**: Custom CSS with glassmorphism effects  

---

**Enjoy exploring Google's AI-powered document search!** 🎊

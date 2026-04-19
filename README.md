# LLM File Assistant

An LLM-powered file-system assistant that uses **Anthropic Claude** with **function/tool calling** to read, list, write, and search documents (PDF, DOCX, TXT) through plain-English queries.

---

## Project Structure

```
llm_file_assistant/
├── fs_tools.py            # Part A – core file-system tools
├── llm_file_assistant.py  # Part B – LLM integration & CLI
├── requirements.txt
├── README.md
└── resumes/               # sample files for testing
    ├── resume_john_doe.txt
    └── resume_jane_smith.txt
```

---

## 🔑 Where to Add Your API Key

### Option A – Environment variable (recommended)
```bash
export ANTHROPIC_API_KEY="sk-ant-..."
```

### Option B – Edit the file directly
Open `llm_file_assistant.py` and replace the placeholder on **line 23**:
```python
ANTHROPIC_API_KEY: str = os.environ.get("ANTHROPIC_API_KEY", "YOUR_API_KEY_HERE")
#                                                               ^^^^^^^^^^^^^^^^^^
#                                                               Replace this string
```

---

## Installation

```bash
pip install -r requirements.txt
```

---

## Running

```bash
python llm_file_assistant.py
```

### Example queries

```
You › List all resumes in the resumes folder
You › Read all resumes in the resumes folder
You › Find resumes mentioning Python experience
You › Create a summary file for resume_john_doe.txt
You › Search for "machine learning" in resumes/resume_jane_smith.txt
```

---

## How It Works

1. **User** types a plain-English query.
2. **Claude** decides which tool(s) to call (`read_file`, `list_files`, `write_file`, `search_in_file`).
3. **`dispatch_tool()`** in `fs_tools.py` executes the call locally and returns JSON results.
4. Results are fed back to Claude, which synthesises a final answer.
5. The loop repeats until Claude's `stop_reason` is `"end_turn"`.

---

## Tool Reference (fs_tools.py)

| Tool | Description |
|------|-------------|
| `read_file(filepath)` | Extract text from PDF / DOCX / TXT |
| `list_files(directory, extension?)` | List files, optionally filtered |
| `write_file(filepath, content)` | Write text, auto-creates dirs |
| `search_in_file(filepath, keyword)` | Case-insensitive search with context |

---

## Switching to OpenAI

Replace the API call in `llm_file_assistant.py` with the OpenAI client:

```python
# pip install openai
import openai
client = openai.OpenAI(api_key="YOUR_OPENAI_KEY_HERE")  # 🔑 add your key here

response = client.chat.completions.create(
    model="gpt-4o",
    tools=[...],   # convert TOOL_SCHEMAS to OpenAI format (use "parameters" instead of "input_schema")
    messages=[...],
)
```

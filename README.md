# Gemini agents + Promptfoo demo

Three small agent files, no agent framework, no separate web application.
Promptfoo runs the Python agents and displays assertions in its results viewer.

| Agent | What it demonstrates |
| --- | --- |
| [chatbot.py](chatbot.py) | Simple chat, in-memory CLI history, real multi-turn Promptfoo conversations |
| [rag_agent.py](rag_agent.py) | Requirements file -> Gemini embeddings -> persistent local Chroma -> JSON test cases, citations, and in-memory follow-ups |
| [tool_agent.py](tool_agent.py) | Gemini chooses calculator/order tools; Python executes them and exposes names, arguments, results, and the final answer |

Shared Gemini connection helpers are in `chatbot.py` to keep exactly three agent
implementation files. `tests/test_agents.py` contains offline unit tests, not another agent.

## 1. Setup (Windows PowerShell)

Use Python 3.12 and a Promptfoo-supported Node version: Node 22.22.2+, 24.15.0+,
or 26+. Run commands from this project directory.

```powershell
python -m venv .venv
.\.venv\Scripts\python.exe -m pip install -r requirements.txt
npm install
Copy-Item .env.example .env
```

Only copy the example on first setup; do not overwrite an existing `.env`.
Edit `.env` and set your Google AI Studio key:

```dotenv
GOOGLE_API_KEY=your-key-here
GEMINI_MODEL=gemini-3.8-flash
GEMINI_EMBEDDING_MODEL=gemini-embedding-001
RAG_SOURCE=data\requirements.md
CHROMA_PATH=.chroma
PROMPTFOO_DISABLE_TELEMETRY=1
ANONYMIZED_TELEMETRY=False
```

Choose a generation model available to your API key if the default is unavailable.
The RAG implementation uses text embeddings from `gemini-embedding-001`,
768 dimensions, and separate `RETRIEVAL_DOCUMENT` / `RETRIEVAL_QUERY` task types.
Keep that embedding model for this demo.

Tell Promptfoo to use the project's Python environment, once per terminal:

```powershell
$env:PROMPTFOO_PYTHON = (Resolve-Path .\.venv\Scripts\python.exe).Path
$env:PROMPTFOO_DISABLE_TELEMETRY = "1"
```

No virtual-environment activation or PowerShell execution-policy change is needed.
Both Python and Promptfoo load `.env`.

**If `npm` fails with `npm-prefix.js` / "Could not determine Node.js install
directory":** use `& 'C:\Program Files\nodejs\npm.cmd'` instead of `npm` in the
commands below. This avoids the broken nested PowerShell shim on this machine.
For example:

```powershell
& 'C:\Program Files\nodejs\npm.cmd' install
& 'C:\Program Files\nodejs\npm.cmd' run eval
```

## 2. Supply your requirements file and build the vector index

The included [sample requirements](data/requirements.md) are fictional.
Replace `RAG_SOURCE` with your own **UTF-8 TXT or Markdown file path**, including an
absolute path if preferred. No PDF parsing, vector server, or embedding download
is needed.

```powershell
.\.venv\Scripts\python.exe rag_agent.py --index ".\data\requirements.md"
```

For your own file:

```powershell
# Also set RAG_SOURCE in .env to this same path.
.\.venv\Scripts\python.exe rag_agent.py --index "C:\Demo\my-requirements.txt"
```

Chroma persists vectors under `CHROMA_PATH`. Indexing and querying send the document
chunks / query to Google's Gemini API; generation and LLM grading also send
retrieved content and outputs. Use only material you are authorized to send.
Do not use secrets or confidential documents for the presentation.

**Reindex after changing file contents or the embedding model.** Collection names
include a content/model fingerprint, so an outdated index is not silently reused.
Reindexing the same file is idempotent. Incomplete indexes are rejected.
Old fingerprinted collections remain on disk; this demo does not delete user data.

The sample retrieval assertions expect the included login/shipping requirements.
When using another file, update the queries, expected facts, and rubrics in
[evals-retrieval.yaml](evals-retrieval.yaml) and [evals-rag.yaml](evals-rag.yaml).

## 3. Try each agent before evaluating

```powershell
# Interactive chatbot: /reset clears memory; /quit exits.
.\.venv\Scripts\python.exe chatbot.py

# Interactive RAG generator with follow-up memory.
.\.venv\Scripts\python.exe rag_agent.py

# One RAG request, JSON output.
.\.venv\Scripts\python.exe rag_agent.py --query "Generate 3 login test cases."

# Inspect actual retrieved chunks without generating test cases.
.\.venv\Scripts\python.exe rag_agent.py --retrieve-only --top-k 1 --query "What is the login lockout rule?"

# Tool names, arguments, executed results, and answer are visible as JSON.
.\.venv\Scripts\python.exe tool_agent.py "Multiply 12 by 7 using the calculator."
.\.venv\Scripts\python.exe tool_agent.py "Look up order ORD-1001."
```

For RAG memory, first ask `Generate 1 positive test case for login password length.`
Then ask `Now add 2 boundary cases for that same feature.`
The second JSON response should report `memory_turns: 2`.

Example RAG response shape (illustrative, not a recorded Gemini result):

```json
{
  "status": "ok",
  "answer": "Generated a password-length boundary case.",
  "test_cases": [
    {
      "id": "TC-1",
      "title": "Minimum password length",
      "category": "boundary",
      "steps": ["Enter an 8-character password."],
      "expected_result": "The password meets the length requirement.",
      "source_ids": ["chunk-1"]
    }
  ],
  "query": "Generate 1 boundary case for login password length.",
  "context": "[chunk-1] ...retrieved requirements...",
  "retrieved": [
    {
      "id": "chunk-1",
      "text": "...retrieved requirements...",
      "distance": 0.18,
      "source": "C:\\Demo\\requirements.md"
    }
  ],
  "memory_turns": 1
}
```

`insufficient_context` returns an explanation and no test cases.
`distance` is cosine distance: smaller means closer, not a calibrated confidence.
The nearest chunks can still be irrelevant; test grounding and abstention too.

## 4. Run evaluations

Chatbot evaluations are in [chatbot-evals](chatbot-evals). Focused RAG and
tool-agent demonstrations are in [rag-evals](rag-evals) and
[tool-evals](tool-evals). The original combined RAG and tool evaluations remain
at the project root, and their existing npm commands still work. Run commands
from the project root.

All eval scripts disable response caching and run one case at a time.
Model-graded checks can make several additional Gemini calls per case.

| Command | Demo |
| --- | --- |
| `npm run eval` | Basic deterministic checks and latency |
| `npm run eval:conversation` | Real previous outputs, recall, updates, conversation isolation and relevance |
| `npm run eval:conversation-relevance` | Live multi-turn Tokyo trip chat: check earlier conversation and each new follow-up reply |
| `npm run eval:recorded-conversation-relevance` | Review saved multi-turn input/output examples, including a deliberately off-topic chat |
| `npm run eval:answer-relevance` | Gemini generates questions from each answer and uses embeddings to compare them with the original question |
| `npm run eval:retrieval` | Top-k, retrieved facts, context recall and relevance, without answer generation |
| `npm run eval:rag` | JSON schema, exact case count/categories, citations, grounding, memory, unknown feature |
| `npm run eval:tools` | Tool selection F1, exact arguments, executed values, non-use, errors, multiple tools |
| `npm run eval:quality` | Gemini judge and semantic similarity |
| `npm run eval:llm-rubric` | Custom requirements: beginner-friendly explanations and instruction following |
| `npm run eval:factuality` | Compare factual claims with reference answers |
| `npm run eval:closedqa` | Check whether an answer meets a specific requirement |
| `npm run eval:g-eval` | Score clarity, correctness, and completeness against criteria |
| `npm run eval:similarity` | Use Gemini embeddings to compare meaning with a reference answer |
| `npm run eval:select-best` | Compare basic and beginner-focused prompts and select the better answer |
| `npm run eval:formats` | JSON, HTML, XML, SQL and reference-overlap metrics |
| `npm run eval:failure` | Deliberately wrong expectation; should exit nonzero |
| `npm run view` | Open the local Promptfoo results viewer |

### Focused RAG and tool demonstrations

The RAG examples below use the included requirements and need its index.
From the project root, configure the Python environment and index the file
before running them:

```powershell
$env:PROMPTFOO_PYTHON = (Resolve-Path .\.venv\Scripts\python.exe).Path
.\.venv\Scripts\python.exe .\rag_agent.py --index .\data\requirements.md
```

The RAG checks expect facts in that specific example document. If `RAG_SOURCE`
is set to a different file, reset it to `data\requirements.md` for these demos,
or adapt the questions and expected facts to the indexed document. Index again
if the document or embedding model changes.

| Command | What it demonstrates |
| --- | --- |
| `npm run eval:rag:context-relevance` | Whether retrieved context relates to the question; no test-case generation |
| `npm run eval:rag:context-recall` | Whether retrieved context includes reference facts |
| `npm run eval:rag:faithfulness` | Whether generated cases are supported by retrieved context |
| `npm run eval:rag:structure-citations` | JSON structure, case count/categories, and retrieved citation IDs |
| `npm run eval:rag:memory` | Sequential follow-ups using earlier requests |
| `npm run eval:rag:insufficient-context` | Abstaining when the feature is not documented |
| `npm run eval:rag:case-boundaries` | Generated password-length cases for 7, 8, 64, and 65 characters |
| `npm run eval:rag:case-results` | Generated 49/50 USD shipping cases and their expected fees |
| `npm run eval:rag:case-quality` | Actionable steps, nonblank fields, and distinct scenarios |
| `npm run eval:rag:case-coverage` | Coverage of three distinct login requirements |
| `npm run eval:tools:selection` | Tool-name selection and call count |
| `npm run eval:tools:arguments-results` | Actual arguments, tool results, and answer |
| `npm run eval:tools:errors` | Unknown-order and division-by-zero handling |
| `npm run eval:tools:no-tool` | Avoiding unnecessary calls and asking for a missing ID |
| `npm run eval:tools:multiple-tools` | Two distinct tools, exact arguments/results, and final answer |

Each YAML description explains its teaching goal. Run one command at a time,
then use `npm run view` to inspect the actual answer, context or tool-call
records, and individual assertion results. On Windows, if the PowerShell npm
shim is blocked, use `& 'C:\Program Files\nodejs\npm.cmd' run <script>` with
your own Node installation path. Gemini calls, embeddings, and AI reviewers may
use quota and incur costs. Reviewers can be wrong, and valid citation IDs do
not prove that a case is supported by its source.
The four `case-*` examples evaluate the **generated test cases**, not a running
shop: they check counts and fields directly and use AI rubrics for semantic
coverage, expected results, actionability, and duplication. A number appearing
in a case does not by itself prove it is the test input. Review each rubric
result and the cases yourself; model judges can misinterpret them. The generator
also rejects invalid citations and duplicate IDs before returning a response.

Promptfoo saves live evaluation history locally. Do not use `--share` for private
results. These commands do not start a hosted service.

Useful focused commands:

```powershell
npm run eval:tools -- --filter-pattern "Calculator"
npm run eval:rag -- --filter-first-n 1
npm run eval -- --delay 1500
New-Item -ItemType Directory -Force results | Out-Null
npm run eval:tools -- -o ".\results\tools.json"
```

### Conversation and memory design

- Interactive chatbot and RAG history live only in their Python process.
  `/reset` clears the CLI session; exiting forgets it. Chroma vectors persist.
- Promptfoo chatbot tests use `_conversation` and `metadata.conversationId`.
  The provider receives actual previous model responses, not fabricated fixtures.
  Different conversation IDs are isolated, including interleaved turns.
  The prompt's `{% set history = _conversation %}` tells Promptfoo to supply
  history, while `use_conversation_history` tells the Python provider to send
  those turns to Gemini along with the current `query`.
- Each RAG eval creates a fresh session. The `turns` array executes sequentially
  inside that session and is cleared in `finally`, even on an error.
  `disableVarExpansion: true` prevents Promptfoo splitting that array into
  independent cases. Each response records `memory_turns`; the final eval output
  also exposes earlier generated turns as `conversation`.
- The conversational eval's exact-match assertions check the current answer.
  When history is available, `conversation-relevance` grades the previous turns
  supplied in `_conversation`, not the current response. The live
  `eval:conversation-relevance` suite additionally uses `llm-rubric` to check
  the newest reply against its question and actual conversation history.

### Conversation relevance example

In [evals-conversation-relevance.yaml](chatbot-evals/evals-conversation-relevance.yaml),
three tests continue the same `tokyo-trip` conversation. First ask for two places
to visit, then ask what food to try "there", and finally request a plan using the
places and food the chatbot actually suggested. All replies are generated live.
`conversation-relevance` reviews available history with threshold `0.8` and
`windowSize: 3`; a companion `llm-rubric` checks each current response using that
history, including the final response. This tests staying on topic through
follow-ups, not just independent questions. AI reviewers can make mistakes and
relevance is not proof of factual correctness. Run the entire conversation;
filtering out its opening turns removes the history needed by later questions.

For the documentation-style example with both `input` and `output` already
supplied, use [evals-recorded-conversation-relevance.yaml](chatbot-evals/evals-recorded-conversation-relevance.yaml).
It reviews two saved multi-turn chats: one on-topic and one deliberately off-topic.
The second should fail, so a nonzero exit is expected. These are illustrative
recordings, not fresh chatbot responses. The local `echo` provider avoids an
unnecessary generation call; Gemini grades the supplied `_conversation`.
`windowSize: 3` lets each review consider recent exchanges for follow-up context.

```powershell
& 'C:\Program Files\nodejs\npm.cmd' run eval:conversation-relevance
& 'C:\Program Files\nodejs\npm.cmd' run eval:recorded-conversation-relevance
& 'C:\Program Files\nodejs\npm.cmd' run view
```

### Answer relevance example

[evals-answer-relevance.yaml](chatbot-evals/evals-answer-relevance.yaml) checks three
independent questions about testing, Tokyo, and Python using `answer-relevance`.
The text grader makes three question-generation calls based on each answer;
the Gemini embedding grader compares those generated questions with the original
question. The resulting score must be at least `0.7`. This measures relevance,
not factual correctness, and uses additional generation and embedding API calls.
Both graders use your `GOOGLE_API_KEY`; no OpenAI key is required.

```powershell
$env:PROMPTFOO_PYTHON = (Resolve-Path .\.venv\Scripts\python.exe).Path
& 'C:\Program Files\nodejs\npm.cmd' run eval:answer-relevance
& 'C:\Program Files\nodejs\npm.cmd' run view
```

### Individual chatbot metric demos

Each new metric has its own file in [chatbot-evals](chatbot-evals), with two
small test cases. The text graders read `GEMINI_MODEL` and use the same Google
key as the chatbot. Similarity uses `gemini-embedding-001`, not a text judge.
Reference answers and criteria are visible next to each test for teaching.

`select-best` is different: it generates two responses per topic, one for each
prompt, then judges them together. It is a relative comparison, not an absolute
quality gate. The unselected response is normally marked as a failure, so this
demo can exit nonzero even when it works correctly. Do not expect both columns
to pass or assume the beginner-focused prompt will always win.

```powershell
$env:PROMPTFOO_PYTHON = (Resolve-Path .\.venv\Scripts\python.exe).Path
& 'C:\Program Files\nodejs\npm.cmd' run eval:llm-rubric
& 'C:\Program Files\nodejs\npm.cmd' run eval:factuality
& 'C:\Program Files\nodejs\npm.cmd' run eval:closedqa
& 'C:\Program Files\nodejs\npm.cmd' run eval:g-eval
& 'C:\Program Files\nodejs\npm.cmd' run eval:similarity
& 'C:\Program Files\nodejs\npm.cmd' run eval:select-best
& 'C:\Program Files\nodejs\npm.cmd' run view
```

These are separate runs, so present one metric at a time to control quota usage.
Similarity and reference-based judges are not independent proof of correctness.

## 5. Assertion coverage

| Category | Runnable assertions |
| --- | --- |
| Text | `equals`, `contains`, `icontains`, `contains-all`, `contains-any`, `icontains-all`, `icontains-any`, `starts-with`, `regex` |
| Negative expectations | `not-contains`, `not-icontains` |
| Structured output | `is-json` with schema, `contains-json`, `is-html`, `contains-html`, `is-xml`, `contains-xml`, `is-sql`, `contains-sql` |
| Custom/grouped | `javascript`, `python`, `assert-set`, named metrics |
| Reference overlap | `rouge-n`, `rouge-l`, `rouge-s`, `bleu`, `gleu`, `levenshtein` |
| Model judges | `llm-rubric`, `factuality`, `model-graded-closedqa`, `g-eval`, `select-best` |
| Embedding metrics | `similar`, `answer-relevance` |
| RAG | `context-recall`, `context-relevance`, `context-faithfulness` |
| Conversations | `conversation-relevance` plus recall, update and isolation checks |
| Tools | `tool-call-f1` plus JSON schema / JavaScript for arguments, results, non-use and domain errors |
| Operational | `latency` with caching disabled |

All configured judges and embedding graders use Google, not OpenAI.
These are representative, runnable evaluation families, **not every assertion
Promptfoo offers**. Specialized trace/trajectory assertions need emitted tracing
spans; this minimal demo instead checks actual execution records. Native
OpenAI-function-schema assertions are not applied to Gemini's different envelope.
Ruby, webhooks, moderation services, multimodal assertions and classifiers need
extra runtimes/services and are intentionally not included.

The Python providers report generation token usage, including tool-loop calls,
but do **not** invent monetary costs. RAG embedding usage and judge calls are not
included in the custom provider's generation usage. A `cost` assertion would need
accurate provider-reported pricing, so it is not configured. Latency checks are
measurements, not hard request cancellation or a spending cap.

JSON structure and valid citations do not establish factual accuracy:
`context-faithfulness` checks grounding; retrieval recall checks the evidence
needed for a known fact; `llm-rubric` assesses usable test-case quality.
Likewise, tool-call F1 checks names, **not arguments, order, or frequency**.
The companion JavaScript assertions check arguments/results and exact counts.
LLM judges are nondeterministic evaluators, not an absolute oracle.

## 6. Suggested 10-15 minute presentation

1. Show the three agent files and explain the shared `call_api` contract.
2. Run the chatbot suite. Open the viewer and inspect individual assertions.
3. Run conversation tests: separate project IDs, recall, then an updated fact.
4. Index the sample file. Show retrieval-only output before generated test cases.
5. Run RAG tests. Contrast valid JSON, correct retrieval, grounded content, and
   an undocumented feature. Show a follow-up that depends on memory.
6. Run tool tests. Inspect `calculate` arguments and `84` in the executed result.
   Show why a convincing final answer alone is insufficient.
7. Run quality tests to explain deterministic checks versus Gemini-as-judge.
8. Run the intentional failure. Change `London` to `Paris` in
   [evals-failure.yaml](chatbot-evals/evals-failure.yaml), rerun, and compare the results.
9. Keep the format gallery as optional extra coverage.

Before presenting, run live evals with your own key, check your quota, and keep
the results viewer ready. Repeated runs consume API quota; temperature zero does
not guarantee identical model responses.

## 7. Offline validation and troubleshooting

```powershell
.\.venv\Scripts\python.exe -m unittest discover -s tests -v
.\node_modules\.bin\promptfoo.cmd validate config -c evals-rag.yaml
```

The unit tests mock Gemini responses/embeddings but exercise real Python agent
logic and real local Chroma persistence. They do not prove live retrieval quality.
The project was also checked with offline Promptfoo output fixtures to exercise
deterministic YAML assertions; these are not live Gemini results.

- **Missing key:** set `GOOGLE_API_KEY` locally, never in source control.
- **Module import errors in Promptfoo:** set `PROMPTFOO_PYTHON` to the venv path.
- **No index / changed source:** index the exact `RAG_SOURCE` file again.
- **429 / quota exhausted:** run fewer tests, add `--delay`, or wait for quota.
  Graders may make multiple requests per assertion, so delay is not a quota guarantee.
- **404 model not found:** choose an available generation model in `GEMINI_MODEL`.
- **Assertion failure:** inspect the actual answer, retrieved text, tool records,
  and grader reason. Do not weaken the assertion merely to obtain a green result.
- **Provider/API/invalid JSON errors:** these surface as explicit errors, not
  fallback success answers. Tool domain errors are structured results the agent
  must explain.

References: [Promptfoo getting started](https://www.promptfoo.dev/docs/getting-started/),
[Python providers](https://www.promptfoo.dev/docs/providers/python/),
[assertions](https://www.promptfoo.dev/docs/configuration/expected-outputs/),
[Google providers](https://www.promptfoo.dev/docs/providers/google/).

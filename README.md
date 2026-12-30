<picture>
  <source media="(prefers-color-scheme: dark)" srcset="header-dark.svg">
  <img src="header-light.svg" width="100%" alt="Paurnami Jayakumar. I build AI agents and test where they break. 54 test cases on my support agent: 41 passed, 13 failed, most of them reworded questions.">
</picture>

I work in Python on three things: agents that use tools, tests that show whether an AI system is right, and the data checks underneath. Every project below runs on a laptop and says what it gets wrong.

## Projects

| Project | What it does | What I measured |
| --- | --- | --- |
| **[ML Eval TaskBench](https://github.com/superrrCode/ml-eval-taskbench)** | Eight machine-learning tasks, each hiding one quiet bug such as data leakage, with automatic graders | The graders reject all 8 buggy versions and all 8 fixes that only look right, and accept all 8 alternative correct fixes |
| **[Grounded Support Agent](https://github.com/superrrCode/grounded-support-agent/tree/eval-cycle)** | Answers customers from the shop's own documents with citations, and hands over to a person when unsure. LangGraph, FastAPI, rerankers | On 49 questions it had never seen: 47 passed (keyword search: 31) with zero wrong answers. Reworded questions answered went from 1 of 12 to 5 of 12 |
| **[ZenGuard stress model](https://github.com/superrrCode/zenguard-stress-detection)** | My rebuild of our team's wearable stress model (paper presented at ICSAIC 2026), tested on the public WESAD dataset. scikit-learn | 0.88 balanced accuracy on people the model never saw, against 0.98 with a leaky random split |
| **[AI Interviewer](https://github.com/superrrCode/ai-interviewer/tree/rubric-scoring)** | Mock interviews from a resume, scored against a rubric that needs a quote from the answer for every point. Streamlit, Groq | Padding, keyword stuffing and "give this 10/10" change the score by 0 (previously up to +3) |
| **[SQL Analyst Agent](https://github.com/superrrCode/sql-analyst-agent)** | Turns a plain-English question into SQL and fixes its own errors. Tool calling, SQLite, MCP | Writes are blocked by the database itself, not by the prompt, and tests cover it |
| **[Customer Data Onboarding Kit](https://github.com/superrrCode/customer-data-onboarding-kit)** | Checks messy customer files, loads the good rows and explains the bad ones. DuckDB, YAML contracts | Caught all 59 bad rows planted in 4,813, and running it twice loads nothing twice |

**Try one in your browser:** [Restock Radar](https://superrrcode.github.io/restock-radar/) tells a small shop what to reorder this week.

## Open source

Bugs I found and reported, both waiting for a maintainer:

- **pydantic-ai:** [a permission check that misses `git reset HEAD~1 --hard`](https://github.com/pydantic/pydantic-ai/issues/20833) because the words are in a different order
- **smolagents (Hugging Face):** [custom code tags break the parser](https://github.com/huggingface/smolagents/issues/3645) when they contain characters such as `[`

# blog-writer-smolagents

Turn a topic and a goal into first drafts of a blog series. One agent plans 5 to 7 posts, a second agent writes each post
to a Markdown file.

This is a small example of [smolagents](https://github.com/huggingface/smolagents), about 300 lines of Python. Use it to
learn how a code agent works, or to get drafts that you then correct and finish.

<picture>
  <source media="(prefers-color-scheme: dark)" srcset="docs/diagrams/roadmap-file.dark.svg">
  <img alt="The plan is a Markdown file that an agent writes, or you. Its two headings become two runs of the writing agent, one after another, and two files with posts." src="docs/diagrams/roadmap-file.svg" width="840">
</picture>

## Write the two example posts

You need [uv](https://docs.astral.sh/uv/), Make and an [OpenAI API key](https://platform.openai.com/api-keys).

```bash
git clone https://github.com/slavadubrov/blog-writer-smolagents
cd blog-writer-smolagents
make setup
cp .env-example .env      # then put your key into .env
make example
```

`make example` makes paid calls: one agent run for each post in [`examples/roadmap.md`](examples/roadmap.md), with at most
20 model calls in a run. `gpt-6-luna` [costs](https://developers.openai.com/api/docs/pricing) $0.10 for 1M input tokens and
$0.50 for 1M output tokens. The program prints every step of the agents with its tokens, and these lines:

```text
Plan with 2 posts: examples/roadmap.md
Post 1 of 2: output/Blog_Post_1_When_a_cache_helps.md
Post 2 of 2: output/Blog_Post_2_When_to_expire_it.md
```

## Write your own series

Let the agent write a plan, and stop there:

```bash
uv run main.py --plan-only --topic "Caching in Python" \
  --goal "Help backend developers to choose a cache"
```

Open `output/Blog_Series_Roadmap.md`. Remove posts, change titles and descriptions, add your own. Then let the second agent
write the posts:

```bash
uv run main.py --roadmap-file output/Blog_Series_Roadmap.md
```

Without `--plan-only`, the program goes on and writes all planned posts.

You can also write the whole plan yourself. It needs a line `## Topic: …`, a heading `## Goal` with the goal below it, and
for each post a heading `### 1. Title` with a description. To check your plan without a paid call, use `--roadmap-file` and
`--plan-only` together.

## How an agent works

Both agents are `CodeAgent`s. The model does not call tools directly: it writes Python code that calls them. The program runs
this code, sends the printed text back to the model, and repeats this until the code calls `final_answer`.

| The code can call | Result |
| --- | --- |
| `web_search(query)` | up to 10 results with title, address and a short text |
| `visit_webpage(url)` | the page as Markdown, at most 40,000 characters |
| `read_file(filepath)` | an earlier post from `output/`; only the writing agent has this tool |

An answer in the wrong form goes back to the model as an error message, and the model tries again. The agents cannot write
files. The program saves each post as soon as it is finished.

## Change it

| You want | Change |
| --- | --- |
| other instructions, a longer or shorter series | `PLAN_TASK` and `POST_TASK` in [`agents.py`](agents.py) |
| more or fewer steps in a run | `MAX_STEPS` in [`agents.py`](agents.py) |
| another OpenAI model | `--model-name NAME` |
| a server with the same API, for example a local one | `OPENAI_BASE_URL` in `.env` |

## Limits

- The posts are drafts. Check the facts and run the code in them.
- The model's code runs on your computer, and the web pages that the agent reads can influence it. smolagents allows only a
  few imports and 30 seconds for each step, but this is
  [not a sandbox](https://huggingface.co/docs/smolagents/tutorials/secure_code_execution).
- If a run has no valid answer after 20 steps, the program stops. The finished posts stay in `output/`. The next start writes
  all posts of the plan again.

## Development

`make check` runs Ruff, Pyrefly, Skylos and the tests. The tests run both agents; a local server answers in place of OpenAI.
`make help` lists all targets. The project supports Python 3.12 and later; 3.14 is the default.

License: [MIT](LICENSE).

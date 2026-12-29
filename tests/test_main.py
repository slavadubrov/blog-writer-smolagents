"""Run the program with both agents. A local server answers in place of OpenAI."""

import json
import re
from collections import defaultdict
from http.server import BaseHTTPRequestHandler, HTTPServer
from pathlib import Path
from threading import Thread

import pytest

from main import main

PLAN = [
    {"title": "Topics and partitions", "description": "How Kafka stores messages."},
    {"title": "Consumers/groups", "description": "Who reads what."},
]
SEARCH_RESULT = {"title": "Kafka docs", "href": "https://example.com", "body": "Logs."}


class FakeOpenAI:
    """Sends the next line of `scripts` for the run that asks: "plan", "post 1", ...

    The last line of a script is sent again and again.
    """

    def __init__(self):
        self.url = ""
        self.requests = defaultdict(list)
        self.scripts = {
            "plan": [f"final_answer({PLAN!r})"],
            "post 1": ['final_answer({"title": "One", "content": "First post."})'],
            "post 2": ['final_answer({"title": "Two", "content": "# Two\\n\\nLast."})'],
        }

    def answer(self, request: dict) -> str:
        number = re.search(r"POST NUMBER: (\d+)", json.dumps(request["messages"]))
        run = f"post {number[1]}" if number else "plan"
        script = self.scripts[run]
        code = script[min(len(self.requests[run]), len(script) - 1)]
        self.requests[run].append(request)
        return f"Thought: next step\n<code>\n{code}\n</code>"

    def seen(self, run: str, step: int) -> str:
        """All text that the model got in one step of one run."""
        messages = self.requests[run][step - 1]["messages"]
        return "\n".join(part["text"] for m in messages for part in m["content"])


@pytest.fixture
def openai(tmp_path, monkeypatch):
    fake = FakeOpenAI()

    class Handler(BaseHTTPRequestHandler):
        def do_POST(self):
            size = int(self.headers["Content-Length"])
            text = fake.answer(json.loads(self.rfile.read(size)))
            message = {"role": "assistant", "content": text}
            self.reply(
                "application/json",
                json.dumps(
                    {
                        "id": "1",
                        "object": "chat.completion",
                        "created": 0,
                        "model": "fake",
                        "choices": [
                            {"index": 0, "finish_reason": "stop", "message": message}
                        ],
                        "usage": {
                            "prompt_tokens": 1,
                            "completion_tokens": 1,
                            "total_tokens": 2,
                        },
                    }
                ),
            )

        def do_GET(self):
            self.reply("text/html", "<h1>Kafka</h1><p>A <b>log</b>.</p>")

        def reply(self, content_type, body):
            self.send_response(200)
            self.send_header("Content-Type", content_type)
            self.end_headers()
            self.wfile.write(body.encode())

        def log_message(self, format, *args):
            pass

    server = HTTPServer(("127.0.0.1", 0), Handler)
    Thread(target=server.serve_forever, args=[0.01], daemon=True).start()
    fake.url = f"http://127.0.0.1:{server.server_port}"
    monkeypatch.setenv("OPENAI_API_KEY", "not-a-key")
    monkeypatch.setenv("OPENAI_BASE_URL", fake.url)
    monkeypatch.setattr("ddgs.DDGS.text", lambda *args, **kwargs: [SEARCH_RESULT])
    monkeypatch.chdir(tmp_path)
    yield fake
    server.shutdown()
    server.server_close()


def output():
    return {path.name: path.read_text() for path in Path("output").iterdir()}


def test_a_topic_becomes_a_plan_and_one_file_for_each_post(openai):
    main(["--topic", "Kafka", "--goal", "Teach it"])
    files = output()
    assert list(openai.requests) == ["plan", "post 1", "post 2"]
    assert "### 2. Consumers/groups\n\nWho reads what.\n" in files.pop(
        "Blog_Series_Roadmap.md"
    )
    assert files == {
        "Blog_Post_1_Topics_and_partitions.md": "# One\n\nFirst post.\n",
        "Blog_Post_2_Consumers_groups.md": "# Two\n\nLast.\n",
    }


def test_the_plan_can_be_changed_before_the_posts_are_written(openai):
    main(["--topic", "Kafka", "--goal", "Teach it", "--plan-only"])
    plan = Path("output/Blog_Series_Roadmap.md")
    plan.write_text(plan.read_text().replace("Consumers/groups", "Consumers"))
    main(["--roadmap-file", str(plan)])
    assert list(openai.requests) == ["plan", "post 1", "post 2"]
    assert "Blog_Post_2_Consumers.md" in output()


def test_the_writer_can_read_the_posts_before_its_own(openai):
    openai.scripts["post 2"].insert(
        0, 'print(read_file("output/Blog_Post_1_Topics_and_partitions.md"))'
    )
    main(["--topic", "Kafka", "--goal", "Teach it"])
    assert "BEFORE THIS ONE: none" in openai.seen("post 1", step=1)
    assert "Blog_Post_1_Topics_and_partitions.md" in openai.seen("post 2", step=1)
    assert "First post." in openai.seen("post 2", step=2)


def test_both_web_tools_work(openai):
    openai.scripts["plan"].insert(
        0, f'print(web_search("kafka"))\nprint(visit_webpage("{openai.url}/docs"))'
    )
    main(["--topic", "Kafka", "--goal", "Teach it", "--plan-only"])
    assert "[Kafka docs](https://example.com)" in openai.seen("plan", step=2)
    assert "A **log**." in openai.seen("plan", step=2)


def test_the_request_fits_a_reasoning_model(openai):
    # Without `stop` a model can go on and invent the result of its own code.
    openai.scripts["plan"].insert(
        0, 'print("real")\n</code>\nObservation: ok\n<code>\nfinal_answer("invented")'
    )
    main(["--topic", "Kafka", "--goal", "Teach it", "--plan-only"])
    first = openai.requests["plan"][0]
    assert first["model"] == "gpt-6-luna"
    assert "stop" not in first and "temperature" not in first
    assert "real" in openai.seen("plan", step=2)
    assert "invented" not in openai.seen("plan", step=2)


def test_a_wrong_answer_goes_back_to_the_model(openai):
    openai.scripts["plan"].insert(0, 'final_answer("I saved the plan to a file.")')
    main(["--topic", "Kafka", "--goal", "Teach it", "--plan-only"])
    assert len(openai.requests["plan"]) == 2
    assert "Input should be a valid list" in openai.seen("plan", step=2)


def test_finished_posts_stay_when_a_later_one_fails(openai):
    openai.scripts["post 2"] = ["print('still thinking')"]
    with pytest.raises(Exception, match="writing_agent gave no valid answer in 20"):
        main(["--topic", "Kafka", "--goal", "Teach it"])
    assert "Blog_Post_1_Topics_and_partitions.md" in output()


def test_a_missing_key_stops_with_a_hint(openai, monkeypatch):
    monkeypatch.setenv("OPENAI_API_KEY", "")
    with pytest.raises(SystemExit, match="OPENAI_API_KEY is missing"):
        main(["--topic", "Kafka", "--goal", "Teach it"])

"""Optional free/local AI brief draft via Ollama. Never runs in pipeline by default."""
import argparse
import json
from pathlib import Path
from urllib.request import Request, urlopen


def draft_with_ollama(prompt_file: str | Path, output_file: str | Path,
                     model: str = "llama3.2", host: str = "http://127.0.0.1:11434"):
    prompt = Path(prompt_file).read_text(encoding="utf-8")
    request = Request(
        f"{host.rstrip('/')}/api/generate",
        data=json.dumps({"model": model, "prompt": prompt, "stream": False}).encode("utf-8"),
        headers={"Content-Type": "application/json"}, method="POST")
    try:
        with urlopen(request, timeout=180) as resp:
            body = json.loads(resp.read().decode("utf-8"))
    except Exception as e:
        raise RuntimeError("Local Ollama is unavailable; install/start it and pull a model first. "
                           "No paid API is required. See README for optional instructions.") from e
    answer = body.get("response", "").strip()
    if not answer:
        raise RuntimeError("Local model returned no text")
    out = Path(output_file)
    out.parent.mkdir(parents=True, exist_ok=True)
    out.write_text("# UNREVIEWED LOCAL LLM DRAFT — DO NOT PUBLISH WITHOUT FACT CHECK\n\n" +
                   answer + "\n", encoding="utf-8")
    return out


def main():
    p = argparse.ArgumentParser()
    p.add_argument("--prompt", default="outputs/ai_assisted_reporting_prompt.md")
    p.add_argument("--output", default="outputs/unreviewed_local_llm_draft.md")
    p.add_argument("--model", default="llama3.2")
    args = p.parse_args()
    path = draft_with_ollama(args.prompt, args.output, model=args.model)
    print(f"Saved draft requiring human review: {path}")

if __name__ == "__main__":
    main()

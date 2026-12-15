"""Claude, for thinking and writing. Uses ANTHROPIC_API_KEY when set, else your installed Claude Code, else templates."""
import json
import os
import shutil
import subprocess
import tempfile
from pathlib import Path

from ..core import STOP, AgentError, spec

def mode(demo=False):
    """api | cli | placeholder. CLAUDE_PROVIDER in .env forces one."""
    if demo:
        return "placeholder"
    forced = os.environ.get("CLAUDE_PROVIDER", "auto").lower()
    if forced in ("api", "cli", "placeholder"):
        return forced
    return "api" if os.environ.get("ANTHROPIC_API_KEY") else "cli" if shutil.which("claude") else "placeholder"


def ask(p, agent, task, schema=None, web=False):
    STOP.check()
    _, system = spec(agent)
    p.report("api", f"Claude as {agent}" + (" + web search" if web else ""))
    p.count("claude_calls")
    text = (_api if mode(p.demo) == "api" else _cli)(p.cfg, system, task, schema, web)
    if not schema:
        return text
    try:
        return text if isinstance(text, dict) else json.loads(text)
    except ValueError:
        raise AgentError(f"Claude's answer for {agent} was not usable. Run continue to try again.")


def _api(cfg, system, task, schema, web):
    try:
        import anthropic
    except ImportError:
        raise AgentError("ANTHROPIC_API_KEY is set but the anthropic package is missing. Run: pip install -r requirements.txt")
    out = {"effort": cfg["claude_effort"]}
    if schema:
        out["format"] = {"type": "json_schema", "schema": schema}
    messages = [{"role": "user", "content": task}]
    tools = [{"type": "web_search_20260318", "name": "web_search", "max_uses": 6}] if web else []
    try:
        client = anthropic.Anthropic()
        for _ in range(5):
            # if a safety check declines, the API retries on a fallback model by itself
            with client.beta.messages.stream(model=cfg["claude_model"], max_tokens=32000, system=system, messages=messages,
                                             output_config=out, betas=["server-side-fallback-2026-07-01"], fallbacks="default",
                                             **({"tools": tools} if tools else {})) as s:
                r = s.get_final_message()
            if r.stop_reason != "pause_turn":
                break
            messages = messages[:1] + [{"role": "assistant", "content": r.content}]
    except anthropic.AuthenticationError:
        raise AgentError("Claude rejected ANTHROPIC_API_KEY. Check it in .env.")
    except anthropic.RateLimitError:
        raise AgentError("Claude is rate limited right now. Wait a minute, then run continue.")
    except anthropic.APIStatusError as e:
        raise AgentError(f"Claude API error {e.status_code}: {e.message}")
    except anthropic.APIConnectionError:
        raise AgentError("Could not reach the Claude API. Check your internet.")
    if r.stop_reason in ("refusal", "max_tokens", "pause_turn"):
        raise AgentError(f"Claude stopped early ({r.stop_reason}). Adjust the brief or run continue to try again.")
    return "".join(b.text for b in r.content if b.type == "text")


def _cli(cfg, system, task, schema, web):
    exe = shutil.which("claude")
    if not exe:
        raise AgentError("Claude Code is not installed. Add ANTHROPIC_API_KEY to .env, or use --demo.")
    # no files, no connectors, no project settings: it can only write text (and search the web for the Strategist)
    cmd = [exe, "-p", "--output-format", "json", "--system-prompt-file", "system.md", "--model", cfg["claude_model"],
           "--effort", cfg["claude_effort"], "--strict-mcp-config", "--setting-sources", "", "--no-session-persistence",
           "--disable-slash-commands", "--tools", "WebSearch" if web else ""]
    if web:
        cmd += ["--allowed-tools", "WebSearch"]
    if schema:
        cmd += ["--json-schema", json.dumps(schema)]
    with tempfile.TemporaryDirectory() as d:
        Path(d, "system.md").write_text(system, encoding="utf-8")  # too long for a Windows command line
        r = subprocess.Popen(cmd, cwd=d, stdin=subprocess.PIPE, stdout=subprocess.PIPE, stderr=subprocess.PIPE, text=True, encoding="utf-8", errors="replace")
        STOP.procs.add(r)
        try:
            stdout, stderr = r.communicate(task, timeout=900)
        except subprocess.TimeoutExpired:
            raise AgentError("Claude Code took over 15 minutes. Run continue to try again.")
        finally:  # also on Ctrl+C: never leave a call running
            STOP.procs.discard(r)
            if r.poll() is None:
                r.kill()
                r.wait()
    STOP.check()
    try:
        out = json.loads(stdout)
        if isinstance(out, list):
            out = next(x for x in reversed(out) if x.get("type") == "result")
    except (ValueError, StopIteration):
        raise AgentError("Claude Code failed: " + (stderr or stdout).strip()[-300:])
    if out.get("is_error") or r.returncode:
        raise AgentError("Claude Code said: " + str(out.get("result") or out.get("subtype"))[:300])
    return out.get("structured_output") or out.get("result", "") if schema else out.get("result", "")

"""Digest of one Claude Code session, from its local transcript. Prints markdown; changes nothing, sends nothing.
Usage: python3 -I session_digest.py [session id or .jsonl path] [--prompts N]
With no session: the latest one for the current folder. --prompts prints the first N typed prompts (private text; off by default)."""
import argparse
import collections
import datetime
import re
import sys
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parent))
sys.dont_write_bytecode = True  # leave no cache files in the plugin folder
import transcripts as tr  # noqa: E402

CHECKING = re.compile(r"\bdid you\b|\bdidn'?t\b|\bstill\b|\bfailed\b|\bnot working\b|\bwrong\b", re.I)


def find(arg, root, cwd):
    if arg and Path(arg).is_file():
        return Path(arg)
    if arg:
        if not re.fullmatch(r"[0-9a-fA-F-]{8,36}", arg):
            sys.exit(f"No such session: {arg}")
        hits = list(root.glob(f"*/{arg}*.jsonl"))
    else:
        hits = sorted((root / re.sub(r"[^A-Za-z0-9]", "-", str(cwd))).glob("*.jsonl"), key=lambda p: p.stat().st_mtime)[-1:]
    if len(hits) != 1:
        sys.exit(f"{len(hits)} sessions match; give the full path of one.")
    return hits[0]


def digest(path, show=0):
    calls, failed, chars, repeats, models = (collections.Counter() for _ in range(5))
    names, times, prompts, fails, compactions, output, peak = {}, [], [], [], [], {}, 0
    for no, d in tr.entries(path):
        if d.get("isSidechain") and not tr.is_helper(path):
            continue
        if d.get("subtype") == "compact_boundary":
            compactions.append(no)
        m = tr.as_dict(d.get("message"))
        if d.get("type") in ("user", "assistant") and d.get("timestamp"):
            try:
                times.append(datetime.datetime.fromisoformat(str(d["timestamp"]).replace("Z", "+00:00")))
            except ValueError:
                pass
        if d.get("type") == "assistant":
            u = tr.as_dict(m.get("usage"))
            if m.get("id") and not str(m.get("model")).startswith("<"):
                if m["id"] not in output:
                    models[m.get("model")] += 1
                output[m["id"]] = u.get("output_tokens") or 0
                peak = max(peak, tr.context_size(u))
            for b in tr.blocks(d):
                if b.get("type") == "tool_use":
                    names[b.get("id")] = b.get("name")
                    calls[b.get("name")] += 1
                    if tr.as_dict(b.get("input")).get("command"):
                        repeats[str(b["input"]["command"])] += 1
        elif d.get("type") == "user":
            for b in tr.blocks(d):
                if b.get("type") == "tool_result":
                    n = names.get(b.get("tool_use_id"), "unknown")
                    chars[n] += tr.result_size(b)
                    if b.get("is_error"):
                        failed[n] += 1
                        fails.append(f"{n} at line {no}")
            text = tr.typed_text(d)
            if text:
                prompts.append(" ".join(text.split()))
    times.sort()
    active = sum(min((b - a).total_seconds(), 300) for a, b in zip(times, times[1:])) / 60
    top = lambda c, n=10: ", ".join(f"{k} {v}" for k, v in c.most_common(n) if v) or "none"  # noqa: E731
    out = [f"# Session {path.stem[:8]}", ""]
    if times:
        out.append(f"- {times[0]:%Y-%m-%d %H:%M} to {times[-1]:%Y-%m-%d %H:%M} UTC, about {active:.0f} active minutes (gaps capped at 5)")
    out += [f"- Typed prompts {len(prompts)}, of which {sum(bool(CHECKING.search(p)) for p in prompts)} check up on or correct earlier work",
            f"- Replies {len(output)}, output tokens {sum(output.values()):,}, largest context {peak:,} tokens, models: {top(models)}",
            f"- Compactions {len(compactions)}" + (f" (lines {', '.join(map(str, compactions))})" if compactions else ""),
            f"- Tool calls: {top(calls)}",
            f"- Failed calls: {top(failed)}" + (f" ({'; '.join(fails[:12])})" if fails else ""),
            f"- Most text returned (characters): {top(chars, 5)}",
            f"- Commands run three times or more: {sum(v > 2 for v in repeats.values())}, the most repeated {max(repeats.values(), default=0)} times"]
    if show > 0:
        out += ["", f"## First {min(show, len(prompts))} of {len(prompts)} prompts (private: do not copy into a report)", ""]
        out += [f"{i}. {p[:160]}" for i, p in enumerate(prompts[:show], 1)]
    return "\n".join(out)


if __name__ == "__main__":
    ap = argparse.ArgumentParser(description=__doc__)
    ap.add_argument("session", nargs="?")
    ap.add_argument("--prompts", type=int, default=0)
    a = ap.parse_args()
    sys.stdout.reconfigure(encoding="utf-8", errors="replace")
    print(digest(find(a.session, tr.root(), Path.cwd()), a.prompts))

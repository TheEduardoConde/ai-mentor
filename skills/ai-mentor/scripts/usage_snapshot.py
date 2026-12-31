"""Counts of how Claude Code is used, from local transcripts. Prints markdown; changes nothing, sends nothing, prints no message text.
It does print project folder names (the full path), skill names and tool names.
Usage: python3 -I usage_snapshot.py [--days 30]"""
import argparse
import collections
import sys
import time
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parent))
sys.dont_write_bytecode = True  # leave no cache files in the plugin folder
import transcripts as tr  # noqa: E402


def collect(root, since):
    s = {"sessions": 0, "helpers": 0, "prompts": 0, "compactions": 0, "peaks": [], "starts": [],
         "main": collections.Counter(), "helper": collections.Counter(), "calls": collections.Counter(),
         "chars": collections.Counter(), "failed": collections.Counter(), "projects": collections.Counter(), "skills": collections.Counter()}
    seen = set()  # a resumed session repeats earlier messages in a new file
    files = [p for p in root.rglob("*.jsonl") if p.stat().st_mtime >= since] if root.is_dir() else []
    for path in files:
        helper, names, peak, start, last = tr.is_helper(path), {}, 0, None, {}
        for _, d in tr.entries(path):
            if d.get("isSidechain") and not helper:
                continue
            if d.get("subtype") == "compact_boundary" and d.get("uuid") not in seen:
                if d.get("uuid"):
                    seen.add(d["uuid"])
                s["compactions"] += 1
            m = tr.as_dict(d.get("message"))
            if d.get("type") == "assistant":
                u, mid = tr.as_dict(m.get("usage")), m.get("id")
                if mid and u and not str(m.get("model")).startswith("<"):
                    last[mid] = (m.get("model"), tr.context_size(u), u.get("output_tokens") or 0)
                for b in tr.blocks(d):
                    if b.get("type") == "tool_use" and b.get("id") not in seen:
                        seen.add(b.get("id"))
                        names[b.get("id")] = b.get("name")
                        s["calls"][b.get("name")] += 1
                        if b.get("name") == "Skill":
                            s["skills"][str(tr.as_dict(b.get("input")).get("skill"))] += 1
            elif d.get("type") == "user":
                for b in tr.blocks(d):
                    if b.get("type") == "tool_result" and b.get("tool_use_id") in names:
                        n = names[b["tool_use_id"]]
                        s["chars"][n] += tr.result_size(b)
                        s["failed"][n] += bool(b.get("is_error"))
                if not helper and d.get("uuid") not in seen and tr.typed_text(d):
                    seen.add(d.get("uuid"))
                    s["prompts"] += 1
        for mid, (model, ctx, out) in last.items():
            start = ctx if start is None else start
            peak = max(peak, ctx)
            if mid not in seen:
                seen.add(mid)
                s["helper" if helper else "main"][model] += out
        if not last:
            continue  # no replies: not a conversation
        s["helpers" if helper else "sessions"] += 1
        if not helper and peak:
            s["peaks"].append(peak)
            s["starts"].append(start)
            s["projects"][path.relative_to(root).parts[0]] += 1
    return s


def middle(xs):
    return sorted(xs)[len(xs) // 2] if xs else 0


def share(c):
    total = sum(c.values())
    return ", ".join(f"{k} {100 * v / total:.0f}%" for k, v in c.most_common(5)) if total else "none"


def report(s, days):
    out = [f"# Claude Code usage, files changed in the last {days} days", "",
           f"- Sessions {s['sessions']}, helper runs {s['helpers']}, typed prompts {s['prompts']}, compactions {s['compactions']}",
           f"- Context already loaded at a session's first reply (middle value): {middle(s['starts']):,} tokens",
           f"- Largest context in a session: middle value {middle(s['peaks']):,}, highest {max(s['peaks'], default=0):,} tokens",
           f"- Model share of output, main conversations: {share(s['main'])}",
           f"- Model share of output, helpers: {share(s['helper'])}",
           f"- Sessions by project folder: {', '.join(f'{k} {v}' for k, v in s['projects'].most_common(8)) or 'none'}",
           f"- Skills used: {', '.join(f'{k} {v}' for k, v in s['skills'].most_common(12)) or 'none'}", "",
           "| Tool | Calls | Failed | Text returned (thousand characters) |", "|---|---|---|---|"]
    out += [f"| {n} | {s['calls'][n]} | {s['failed'][n]} | {c // 1000:,} |" for n, c in s["chars"].most_common(12)]
    return "\n".join(out + ["", "Only sessions saved on this computer are counted. Older ones may already have been cleaned up."])


if __name__ == "__main__":
    ap = argparse.ArgumentParser(description=__doc__)
    ap.add_argument("--days", type=int, default=30)
    days = ap.parse_args().days
    sys.stdout.reconfigure(encoding="utf-8", errors="replace")
    print(report(collect(tr.root(), time.time() - days * 86400), days))

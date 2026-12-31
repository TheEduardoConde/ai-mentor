# AI Mentor

A Claude Code plugin that reviews how you work with Claude, using the session files already on your computer, and coaches you.

Most advice about AI is generic. This starts with your numbers: how much is loaded by the first reply, which tools fill the conversation, what fails, and which models your helpers run on.

## Install

```sh
claude plugin marketplace add TheEduardoConde/ai-mentor
claude plugin install ai-mentor@ai-mentor
```

Needs Python 3.10 or later. No packages.

## Use

| Say | You get |
|---|---|
| "Review how I use Claude Code" | Up to five findings, ranked, with one to do first |
| "Review my last session" | Up to three findings from one conversation |
| "Should I use a helper for this?" | A short answer, nothing measured |

Each main suggestion has five parts: the change, the evidence, the lesson, the source, and how you will know it worked.

Example, with made-up numbers:

> **Change:** move finished items out of your startup file. You lose nothing; they go to an archive.
> **Why:** each session starts with 90,000 tokens loaded, and that file is a third of it. The model reads all of it before your first question.
> **Lesson:** a file that is loaded every time turns into an archive unless something moves old text out.
> **Source:** our own data only.
> **How we'll know:** the "already loaded" number is under 60,000 next week.

## Privacy

- The scripts only read. They change nothing and make no network calls. The tests check that they leave the session files as they were.
- They print counts, not your messages. One option, `--prompts N`, prints your own prompts, and it is off by default.
- What a script prints goes into your Claude conversation, like anything else Claude reads. That includes project folder names (the full path, so your user name can show), skill names and tool names. Look before you share a report.

## Limits

- It sees only sessions saved on this computer. Claude Code deletes old ones after a while.
- The session file format is not a public standard. A Claude Code update can break the counts.
- Token counts are not your bill.

## Run the scripts yourself

```sh
python3 -I skills/ai-mentor/scripts/usage_snapshot.py --days 30
python3 -I skills/ai-mentor/scripts/session_digest.py <session id>
python3 -m unittest discover -s tests
```

MIT license. Not affiliated with Anthropic.

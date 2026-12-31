# Principles

What to check a setup against. These are working opinions, not laws: the user's own data wins.

## 1. The context window is working memory
Each session starts from zero and knows only what is loaded. Too little and the model guesses; too much and the useful part is diluted.
**Check:** Are always-loaded files short and current, or have they become archives? Is one rule written in several places, drifting apart?

## 2. Give freedom where mistakes are cheap
Reading, searching, drafting and local edits can run freely. Sending, paying, deleting and publishing need a person.
**Check:** Is the user approving harmless things all day? Are the risky ones stopped by permissions or a hook, or only by a sentence the model can miss?

## 3. Make checking fast
Producing is quick; checking is the bottleneck. Ask for small pieces, and for proof: test output, a file read back, totals that match.
**Check:** Do prompts like "did you...?" and "it still..." show the user finding failures the model should have reported?

## 4. Ability is uneven
A model can write a solid legal summary and still miscount or invent a citation.
**Check:** Do money, dates, counts and quotes come from a script or a source instead of the model's memory?

## 5. Match the model to the job
Ask of each piece of work: is this reading or deciding? Bulk reading, sorting and pulling out facts can often go to a smaller, cheaper model, with a
sample checked by a stronger one. Decisions, code and anything sent to a person stay on the strong one.
**Check:** Which models do the helpers run on? A helper may simply inherit the main session's model.

## 6. Use a helper when only the conclusion matters
A helper reads in its own window and returns the answer, so the main conversation stays small. If you will need the details again, read them yourself.
**Check:** Which tools put the most text into the main conversation? Was it needed twice?

## 7. Say what done looks like
Give a test, a file or a number that must match, and let the model work toward it instead of dictating steps.
**Check:** Do requests say what done looks like?

## 8. Turn a repeated mistake into a lasting fix
Once is a note. Twice is a small rule. Three times is a script or a hook. A rule with no exceptions belongs in a hook or permission, not in prose.
**Check:** Is the same correction typed again and again?

## 9. Remove as often as you add
Every skill, rule and dashboard costs attention and upkeep.
**Check:** What wasn't used in the period you measured?

## 10. One topic per session
Unrelated work in one conversation makes each answer worse and every message heavier. Keep state in files, so a new session is cheap to start.
**Check:** How large do conversations get? How many topics does a typical one cover?

## Read more
- Anthropic, Claude Code best practices: https://code.claude.com/docs/en/best-practices
- Simon Willison, Agentic Engineering Patterns: https://simonwillison.net/guides/agentic-engineering-patterns/
- Birgitta Böckeler, Harness engineering: https://martinfowler.com/articles/harness-engineering.html
- HumanLayer, Writing a good CLAUDE.md: https://www.humanlayer.dev/blog/writing-a-good-claude-md

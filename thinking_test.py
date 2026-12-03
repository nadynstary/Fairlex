import re, time
from google.genai import errors
from gemini_config import MODEL, make_config
from RAG.fairlex_RAG import retrieve_data, build_prompt, label, gemini   # use rag if that's your folder name

IN_SCOPE = [
    "We may share your personal information with our marketing partners and advertisers.",
    "We can change these terms at any time without notice.",
    "We keep your data for as long as we need it, even after you delete your account.",
]
OUT_OF_SCOPE = [
    "These terms are governed by the laws of California.",
    "Payments are non-refundable after 14 days.",
]
LEVELS = ["low", "high"]

def norm(s): return re.sub(r"\s+", "", s).lower()

def call(prompt, level):
    cfg = make_config(level)
    for attempt in range(4):
        try:
            t = time.time()
            r = gemini.models.generate_content(model=MODEL, contents=prompt, config=cfg)
            return r.text, time.time() - t
        except errors.APIError as e:
            if e.code not in (429, 500, 503, 504) or attempt == 3:
                raise
            time.sleep(2 ** attempt)

rows, log = [], []
for group, clauses in [("in", IN_SCOPE), ("out", OUT_OF_SCOPE)]:
    for clause in clauses:
        hits = retrieve_data(clause, n=4)
        valid_labels = {norm(label(h["meta"])) for h in hits}
        prompt = build_prompt(clause, hits)
        for level in LEVELS:
            text, secs = call(prompt, level)
            cites = [c for c in re.findall(r"\[([^\]]+)\]", text) if re.search(r"article|annex", c, re.I)]
            bad = [c for c in cites if norm(c) not in valid_labels]
            rows.append((group, level, len(cites), len(bad), secs, len(text)))
            log.append(f"## [{group}] {level} | {clause}\nbad citations: {bad}\n\n{text}\n")
            print(f"{group:3} {level:5} cites={len(cites)} bad={len(bad)} {secs:.1f}s")

print("\nlevel | avg seconds | total citations | invalid citations")
for level in LEVELS:
    r = [x for x in rows if x[1] == level]
    print(f"{level:5} | {sum(x[4] for x in r)/len(r):.1f} | {sum(x[2] for x in r)} | {sum(x[3] for x in r)}")

open("thinking_results.md", "w", encoding="utf-8").write("\n".join(log))
print("\nFull answers saved to thinking_results.md")
import sys, tempfile, traceback
from pathlib import Path


sys.path.insert(0, str(Path(__file__).parent))

results = []

def test(name, fn):
    print(f"running: {name} ...", flush=True)
    try:
        detail = fn()
        results.append((name, "PASS", str(detail)[:1500]))
        print("  PASS", flush=True)
    except Exception as e:
        results.append((name, "FAIL", f"{type(e).__name__}: {str(e)[:100]}"))
        print("  FAIL", flush=True)
        traceback.print_exc()
CLAUSE = "We may share your personal information with our marketing partners and advertisers."
SAMPLE = ("Terms of Service. We collect your name, email and browsing data. "
          "We may share this data with third parties for advertising. "
          "We can change these terms at any time without notice. ") * 10

# ---------- imports ----------
def t_imports():
    global CATEGORIES_PROMPTS, read_file, extract_text_url, summarizer
    global retrieve_data, label, explain_clause, pick_clauses, analyze_document
    from scripts.categorization import CATEGORIES_PROMPTS
    from scripts.extractor import read_file
    from scripts.url_extractor import extract_text_url
    from scripts.summarizer import summarizer
    try:
        from RAG.fairlex_RAG import retrieve_data, label, explain_clause, pick_clauses, analyze_document
    except ModuleNotFoundError:
        from RAG.fairlex_RAG import retrieve_data, label, explain_clause, pick_clauses, analyze_document
    return "all modules imported"
test("Imports", t_imports)

# ---------- categories ----------
def t_categories():
    assert len(CATEGORIES_PROMPTS) == 8, f"expected 8 categories, got {len(CATEGORIES_PROMPTS)}"
    assert "Other" in CATEGORIES_PROMPTS
    return list(CATEGORIES_PROMPTS)
test("Category prompts", t_categories)

# ---------- extractors ----------
def t_read_txt():
    with tempfile.NamedTemporaryFile("w", suffix=".txt", delete=False, encoding="utf-8") as f:
        f.write(SAMPLE)
    text = read_file(f.name)
    assert len(text) > 100
    return f"{len(text)} chars"
test("read_file (.txt path)", t_read_txt)

def t_read_pdf():
    p = Path(r"C:\Users\nadeen\Downloads\terms-and-conditions-template-03.pdf")
    if not p.exists():
        raise FileNotFoundError("put a sample PDF at this path or edit the path")
    text = read_file(str(p))
    assert len(text) > 100
    return f"{len(text)} chars"
test("read_file (.pdf path)", t_read_pdf)

def t_url():
    text = extract_text_url("https://www.anthropic.com/legal/consumer-terms")
    assert len(text) > 500
    return f"{len(text)} chars"
test("extract_text_url (valid)", t_url)

def t_url_bad():
    try:
        extract_text_url("http://localhost:8000")
    except ValueError:
        return "blocked as expected"
    raise AssertionError("localhost URL was not blocked")
test("extract_text_url (blocks localhost)", t_url_bad)

# ---------- retrieval ----------
def t_retrieve():
    hits = retrieve_data(CLAUSE, n=4)
    assert len(hits) == 4
    return f"best {hits[0]['distance']:.3f} -> {label(hits[0]['meta'])}"
test("retrieve_data (no filter)", t_retrieve)

def t_retrieve_filter():
    for j in ["EU", "BH", "SA"]:
        hits = retrieve_data(CLAUSE, n=3, jurisdiction=j)
        assert hits and all(h["meta"]["jurisdiction"] == j for h in hits), f"filter {j} failed"
    return "EU, BH, SA filters OK"
test("retrieve_data (jurisdiction filter)", t_retrieve_filter)

def t_annex_label():
    hits = retrieve_data("we can change the terms at any time without notice", n=10)
    return [label(h["meta"]) for h in hits][:3]
test("label() incl. annex chunks", t_annex_label)

# ---------- Gemini-dependent ----------
def t_summarizer():
    out = summarizer(SAMPLE, "Creating a new account")
    assert isinstance(out, str) and len(out) > 50
    return f"{len(out)} chars"
test("summarizer", t_summarizer)

def t_explain():
    answer, hits = explain_clause(CLAUSE)
    assert answer and hits
    return f"answer {len(answer)} chars, {len(hits)} sources"
test("explain_clause", t_explain)

def t_explain_out_of_scope():
    answer, hits = explain_clause("These terms are governed by the laws of California.")
    return answer[:80].replace("\n", " ")
test("explain_clause (out-of-scope clause)", t_explain_out_of_scope)

def t_pick():
    clauses = pick_clauses(SAMPLE, k=3)
    assert isinstance(clauses, list) and len(clauses) > 0, "no clauses returned"
    return f"{len(clauses)} clauses"
test("pick_clauses", t_pick)

def t_analyze():
    res = analyze_document(SAMPLE, k=2)
    assert res and all({"clause", "answer", "hits"} <= r.keys() for r in res)
    return f"{len(res)} results"
test("analyze_document", t_analyze)

# ---------- report ----------
print("\n" + "=" * 70)
lines = [f"{'PASS' if s == 'PASS' else 'FAIL'} | {n} | {d}" for n, s, d in results]
print("\n".join(lines))
passed = sum(s == "PASS" for _, s, _ in results)
summary = f"\n{passed}/{len(results)} tests passed"
print(summary)
Path("test_results.txt").write_text("\n".join(lines) + summary, encoding="utf-8")
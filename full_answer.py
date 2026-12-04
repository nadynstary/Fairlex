from RAG.fairlex_RAG import explain_clause, label   # use rag if that's your folder name

clause = "These terms are governed by the laws of California."
answer, hits = explain_clause(clause)

print(answer)
print("\nSources retrieved:")
for h in hits:
    print(f'  {h["distance"]:.3f}  {label(h["meta"])}')
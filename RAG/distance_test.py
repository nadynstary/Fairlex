from RAG.fairlex_RAG import retrieve_data

in_scope = [
    "We may share your personal information with our marketing partners.",
    # ...add about 14 more
]
out_scope = [
    "These terms are governed by the laws of California.",
    "What's the weather today?",
    # ...add about 13 more
]

def best(q):
    return retrieve_data(q, n=1)[0]["distance"]

ins  = sorted(best(q) for q in in_scope)
outs = sorted(best(q) for q in out_scope)

print("IN SCOPE  best distances:", [round(d, 3) for d in ins])
print("OUT SCOPE best distances:", [round(d, 3) for d in outs])
print(f"in-scope max: {ins[-1]:.3f}   out-of-scope min: {outs[0]:.3f}")

for t in [x / 100 for x in range(35, 66, 2)]:
    accepted_in  = sum(d <= t for d in ins)
    rejected_out = sum(d > t for d in outs)
    print(f"threshold {t:.2f}: accepts {accepted_in}/{len(ins)} in-scope, "
          f"rejects {rejected_out}/{len(outs)} out-of-scope")
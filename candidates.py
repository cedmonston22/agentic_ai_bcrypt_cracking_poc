from nltk.corpus import words

MIN_LEN = 6
MAX_LEN = 10


def load_candidates(min_len=MIN_LEN, max_len=MAX_LEN):
    seen = set()
    result = []
    for w in words.words():
        lw = w.lower()
        if lw.isalpha() and min_len <= len(lw) <= max_len and lw not in seen:
            seen.add(lw)
            result.append(lw)
    return result


def make_shards(candidates, num_shards):
    shards = [[] for _ in range(num_shards)]
    for i, word in enumerate(candidates):
        shards[i % num_shards].append(word)
    return shards


def plant_target(candidates, password, index):
    out = [w for w in candidates if w != password]
    index = max(0, min(index, len(out)))
    out.insert(index, password)
    return out


if __name__ == "__main__":
    cands = load_candidates()
    print("total candidates:", len(cands))
    print("sunshine present:", "sunshine" in cands)
    print("sunshine index:", cands.index("sunshine") if "sunshine" in cands else "N/A")
    for n in (1, 2, 4, 8, 12):
        shards = make_shards(cands, n)
        sizes = [len(s) for s in shards]
        print(f"{n} shards -> sizes {sizes[:4]}{'...' if n > 4 else ''}")

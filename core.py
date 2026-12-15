"""知识库核心：检索 + 回答。Slack / Web / 飞书等入口共用。"""
import os, re
import yaml

KB = yaml.safe_load(open(os.path.join(os.path.dirname(__file__), "knowledge.yaml"), encoding="utf-8"))
FALLBACK = "这个问题我暂时没有找到标准答案，已记录。建议联系 your local admin，或换个说法再问我一次。"

def _grams(s):
    s = re.sub(r"\s+", "", s.lower())
    return {s[i:i+2] for i in range(len(s)-1)} | {s}

def retrieve(query):
    q = query.lower()
    best, best_score = None, 0.0
    for item in KB:
        score = 0.0
        for kw in item.get("keywords", []):
            if kw.lower() in q:
                score += 2.0 + len(kw) / 10
        gq, gk = _grams(q), _grams(item["question"] + " ".join(item.get("keywords", [])))
        if gq and gk:
            score += len(gq & gk) / max(len(gq), 1)
        if score > best_score:
            best, best_score = item, score
    return best if best_score >= 1.0 else None

def answer(query):
    hit = retrieve(query)
    return hit["answer"] if hit else FALLBACK

def answer_with_status(query):
    """返回 (是否Bot能解决, 答案或None, 命中条目id或None, 分数)"""
    q = query.lower()
    best, best_score = None, 0.0
    for item in KB:
        score = 0.0
        for kw in item.get("keywords", []):
            if kw.lower() in q:
                score += 2.0 + len(kw) / 10
        gq, gk = _grams(q), _grams(item["question"] + " ".join(item.get("keywords", [])))
        if gq and gk:
            score += len(gq & gk) / max(len(gq), 1)
        if score > best_score:
            best, best_score = item, score
    if best is not None and best_score >= 1.0:
        return True, best["answer"], best.get("id"), round(best_score, 2)
    return False, None, None, round(best_score, 2)

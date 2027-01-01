"""Distilled cue classifier. No external resources or raw training records at runtime."""
from pathlib import Path
from functools import lru_cache
import re, math, json, unicodedata
from collections import Counter

def terms(text,section):
    text=unicodedata.normalize("NFKC",text).lower()
    text=re.sub(r"[a-z0-9]+","0",text)
    text=re.sub(r"\s+","",text)
    for clause in re.split(r'[。.\n，,;；？！?!]',text):
        if not clause:continue
        u='^'+clause+'$'
        for n in (1,2,3,4):
            for j in range(len(u)+1-n):
                yield u[j:j+n]
        for tag,words in CUES.items():
            if any(t in clause for t in words):
                yield '#'+tag
                yield f'#{section}.{tag}'

CUES={k:v.split() for k,v in {
'close':'完了 好了 过了 了 已 刚 刚才 之前 昨 刚刚 今早 收到 办妥 搞定 办好 结束 签收 盖章 完毕 记下 归档 存档 做完 当时 齐了',
'claim':'确实 证实 就是 确认 原因是 结果 结论 认定 复测后 证明 归因 造成 合格 通过 一致 证据确凿 均为 反馈 确定 到场 签过',
'plan':'应该 建议 待 计划 拟 需 再 之后 以后 先 准备 打算 要求 请 记得 考虑 不准 禁止',
'if':'若 如果 假设 要是 只要 才 是否 怎么 可能 也许 或许 吗 待核 等 疑点 疑似 疑问 怀疑',
'neg':'不 未 没 别 尚 无法 缺 还没 暂无 不能 并非 需补 仍需 暂时 眼下 没有',
'scope':'批 客户 历史 整批 抽检 交付 入库 许可 放行 批准 结案 销项 完结 签掉'}.items()}

@lru_cache(1)
def load():
    file=Path(__file__).with_name('cues16.json')
    if file.exists():return json.loads(file.read_bytes())
    return None
def likelihood(text,n,model=None):
    if model is None:model=load()
    if not model:return None
    # Same binary TF-IDF L2 normalization as the fitted estimator.
    w=model['features'];bias=model['bias'];features=set(terms(text,n))
    vec=[w[f] for f in features if f in w]
    if not vec:return None
    z=bias+sum(a*b for a,b in vec)/math.sqrt(sum(a*a for a,b in vec))
    return round(1/(1+math.exp(-z)),6)

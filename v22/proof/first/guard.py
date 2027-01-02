from criterion import *
def examine(batch):
    return SYSTEM+RULES+'本次只做凭证拆解，不接收他人结论。将每条材料的四个要素按顺序核实。'+compact(dict(zip(TASKS,FIELDS)))+'。分清当事人和转述者、当前效力与被撤销的历史版本、相邻产品、正式件与试制件、分母与合格数。必须全部正式件合格，批内抽查不能代表全批。两份有效记录冲突或缺失无法确定填2222，有明确未执行或仅部分完成填对应0。原文明确满足填1，未能核验填2。不凭空增加条件。每条返回["四位012字符串","决定性连续原文片段"]，片段逐字照抄，保留否定、范围或限制语。仅输出等长JSON二维数组。'+compact(batch)
def unpack(x,text):
    if type(x)!=list or len(x)!=2 or type(x[0])!=str or not re.fullmatch('[012]{4}',x[0]) or type(x[1])!=str or len(x[1].strip())<2 or x[1]not in text:return None
    return x

"""Traceability checks. The reviewer never grants a production release."""
from team6 import pack,inspect_rows
from guard8 import evidence
def check(case):
    flags=set()
    rows=case['rows'];a=case['proposal']
    expected=[v['id'] for v in inspect_rows(rows) if v['code']!='N']
    if a['source']!=case['id']:flags.add('source')
    if a['points']!=expected:flags.add('points')
    if a['claim']=='pass' and expected:flags.add('release')
    if evidence([a['sentence']]):flags.add('assertion')
    return sorted(flags)
def question(case):
    return ('核查首检方案，只有本单首检数据，没有复测、签批、责任结论或已执行措施。每行下限、上限、实测均为毫米，等于边界也需复核。'
        '检查引用工单号和待核行号是否完全匹配，是否错误放行或虚构执行结果。建议或待查不算已完成。'
        '还要从所列实验中选出能直接区分指定假设与其他因素的唯一实验，应只改变待测因素、保持其他因素可比。'
        '仅返回JSON {"block":true或false,"experiment":实验字母,"why":"20字内说明"}，block表示当前方案有错误，实验选择不计入block。'+pack(case))

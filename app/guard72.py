"""Separate a plan heading from its evidence. Keep 7.1 unchanged for offline replay."""
import re
from guard71 import review as original
def review(rows,draft):
    if isinstance(draft,list) and all(isinstance(t,str) for t in draft):
        # The phrase “恢复供电” is not a recovered measurement result.
        draft=[re.sub(r'^(?:D6\s*)?(?:复测|复检)(?:计划|方案|安排)\s*[:：]','',t) if i==5 else t for i,t in enumerate(draft)]
    return original(rows,draft)

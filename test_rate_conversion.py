# -*- coding: utf-8 -*-
"""测试报酬率转换逻辑"""

def convert_rate(v):
    """当前的转换逻辑：提示已标注(%)，始终除以100"""
    return v / 100


# 用户输入的值
inputs = {
    "投资风险补偿率": 1.5,
    "管理负担补偿率": 1.5,
    "缺乏流动性补偿率": 1.0,
    "投资优惠率": -0.5,
}

print("报酬率转换测试:\n")
converted = {}
for name, val in inputs.items():
    result = convert_rate(val)
    converted[name] = result
    print(f"  {name}: {val} → {result} ({result*100:.2f}%)")

total = sum(converted.values())
print(f"\n风险报酬率合计: {total} ({total*100:.2f}%)")
print(f"预期结果: 0.035 (3.50%)")

if abs(total - 0.035) < 0.0001:
    print("\n✓ 计算正确！")
else:
    print(f"\n✗ 计算错误！差异: {total - 0.035}")

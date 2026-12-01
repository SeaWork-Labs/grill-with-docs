#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""
make_demo.py — 生成 grill-with-docs 的中性演示输出（assets/demo-output.md）。

演示内容：
  1. check-answer 对「带引用」与「无引用疑似脑补」两种回答的校验；
  2. extract 对示例文档 chunks 的知识抽取（绑定 chunk_id）；
  3. conflicts 对矛盾陈述的提示。
示例用中性技术文档（阈值/负载/扩容规则），不夹带金融/选股等敏感观感。
"""

import os
import sys

HERE = os.path.dirname(os.path.abspath(__file__))
sys.path.insert(0, HERE)

import grill_tool as gt  # noqa: E402

OUT = os.path.abspath(os.path.join(HERE, '..', 'assets', 'demo-output.md'))


def build():
    lines = []
    lines.append('# 文档拷问与知识整理（grill-with-docs）演示输出\n')
    lines.append('> 中性场景：一份技术规格文档的问答与知识抽取。\n')

    # ── 1. check-answer ──
    lines.append('## 一、引用校验（check-answer）\n')
    good = '阈值规定为 42 个[chunk-01｜P3]，且文档未说明上限。'
    bad = '这个系统支持无限扩容，性能非常好，不会有任何问题。'
    g = gt.check_answer(good)
    b = gt.check_answer(bad)
    lines.append('- 带引用的回答 → compliant=%s，无引用声明数=%d' % (g['compliant'], len(g['uncited_claims'])))
    lines.append('- 无引用的回答 → compliant=%s，疑似脑补句=%s' % (
        b['compliant'], '；'.join('「%s」' % s for s in b['uncited_claims'])))
    lines.append('')

    # ── 2. extract ──
    lines.append('## 二、知识抽取（extract）\n')
    chunks = [
        {'chunk_id': 'chunk-01', 'page': 3, 'text': '阈值定义为 42 个。步骤一先校验输入。'},
        {'chunk_id': 'chunk-02', 'page': 5, 'text': '前提条件：仅当负载低于 80% 时允许扩容。'},
        {'chunk_id': 'chunk-03', 'page': 7, 'text': '禁止在负载高时自动重启服务。'},
    ]
    items = gt.extract(chunks)
    for it in items:
        lines.append('- `[%s｜P%s]` **%s**：%s' % (it['chunk_id'], it['page'], it['type'], it['text']))
    lines.append('')

    # ── 3. conflicts ──
    lines.append('## 三、矛盾提示（conflicts）\n')
    cf = gt.conflicts([
        {'chunk_id': 'chunk-02', 'text': '仅当负载低于 80% 时允许扩容。'},
        {'chunk_id': 'chunk-03', 'text': '禁止在负载高时自动重启服务。'},
        {'chunk_id': 'chunk-04', 'text': '允许在负载高时自动重启服务。'},
    ])
    if cf:
        for pair in cf:
            lines.append('- 冲突：%s（%s） ↔ %s（%s）' % (
                pair['a']['text'], pair['a']['chunk_id'],
                pair['b']['text'], pair['b']['chunk_id']))
    else:
        lines.append('- 未检测到明显矛盾。')
    lines.append('')

    lines.append('## 四、边界说明\n')
    lines.append('- 文档优先、禁止幻觉：文档没有就声明【原文没有提及】；\n')
    lines.append('- 强制溯源：每条结论带 [chunk-ID｜Pxx]，show source 可调完整原文块；\n')
    lines.append('- 保真不篡改限定词，strict 模式不向外推演；\n')
    lines.append('- 抽取与矛盾检测为启发式辅助，最终采信由用户裁定。\n')

    return '\n'.join(lines)


def main():
    text = build()
    with open(OUT, 'w', encoding='utf-8') as f:
        f.write(text)
    print('demo written:', OUT)


if __name__ == '__main__':
    main()

#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""
grill_tool.py — 文档拷问与知识整理的辅助工具（纯标准库，无外部依赖）

子命令：
  check-answer <text>    扫描回答的引用标记与「未提及」占位，标出无引用的疑似脑补句
  extract <json>         对文档 chunks 做启发式知识抽取，每条绑定 chunk_id
  conflicts <json>       对抽取结果做矛盾提示（否定词 vs 许可词 + 主语重叠）
  selftest               跑内置断言，验证脚本可用

用法：
  python scripts/grill_tool.py check-answer "答案是 42[chunk-03｜P7]"
  python scripts/grill_tool.py extract chunks.json
  python scripts/grill_tool.py conflicts items.json

说明：脚本只做可程序化的引用校验/抽取/矛盾提示；回答三分支判定、
冲突最终采信等由 LLM 按 SKILL.md 执行。抽取与矛盾检测为启发式，仅供参考。
"""

import sys
import json
import re
import os

# ── 抽取规则（关键词 → 知识类型）──────────────────────────────
EXTRACT_RULES = [
    ('定义/术语', ['定义为', '是指', '称为', '指的是', '即', '术语', '含义']),
    ('前提/边界', ['前提', '条件', '适用', '仅当', '仅限于', '例外', '边界', '在…下']),
    ('步骤/流程', ['步骤', '首先', '然后', '第一步', '接着', '最后', '顺序', '流程']),
    ('风险/约束', ['禁止', '不得', '必须', '不能', '风险', '不允许', '严禁', '不可', '应当']),
    ('假设/结论', ['假设', '结论', '因此', '表明', '综上', '得出', '推断']),
]
UNITS = ['个', '元', '秒', '分', '小时', '天', '次', '%', '度', '兆', 'GB', 'MB',
         '条', '项', '倍', 'px', 'mm', 'kg']
NEG_WORDS = ['禁止', '不得', '不允许', '不能', '严禁', '不支持', '无法', '不可']
POS_WORDS = ['允许', '可以', '支持', '能够', '可', '能', '建议']
NO_MENTION = ['没有提及', '未提及', '无相关信息', '原文没有', '没有说明', '未说明']

CITATION_RE = re.compile(r'\[chunk-?[^\]]{0,40}\|?[^\]]*\]')


def _split(text):
    return [s for s in re.split(r'[。！？\n;；.!?]', text) if s.strip()]


def _classify(sent):
    types = []
    for t, kws in EXTRACT_RULES:
        if any(kw in sent for kw in kws):
            types.append(t)
    return types


def extract(chunks):
    """对文档 chunks 做启发式知识抽取，返回带 chunk_id 的条目列表。"""
    items = []
    for ch in chunks:
        if not isinstance(ch, dict):
            continue
        cid = ch.get('chunk_id', '?')
        page = ch.get('page')
        doc_id = ch.get('doc_id', '')
        text = ch.get('text', '')
        for sent in _split(text):
            sent = sent.strip()
            if len(sent) < 4:
                continue
            types = _classify(sent)
            if re.search(r'\d', sent) and any(u in sent for u in UNITS):
                types.append('数值/参数')
            if types:
                items.append({
                    'chunk_id': cid, 'doc_id': doc_id, 'page': page,
                    'type': '/'.join(sorted(set(types))), 'text': sent,
                })
    return items


def check_answer(text):
    """扫描回答的引用与未提及占位，标出无引用的疑似脑补句。"""
    sentences = _split(text)
    total = 0
    cited = 0
    uncited = []
    has_no_mention = any(m in text for m in NO_MENTION)
    for s in sentences:
        s = s.strip()
        if len(s) < 4:
            continue
        if s.endswith('？') or s.endswith('?'):
            continue  # 问句不计入声明
        total += 1
        if CITATION_RE.search(s):
            cited += 1
        elif any(m in s for m in NO_MENTION):
            cited += 1  # 显式「未提及」视为合规
        else:
            uncited.append(s)
    return {
        'total_sentences': total,
        'cited_sentences': cited,
        'uncited_claims': uncited,
        'has_no_mention_marker': has_no_mention,
        'compliant': len(uncited) == 0,
    }


def _subject_overlap(a, b):
    punct = r'[，。、；：！？\s（）()\[\]「」“”\'""]'
    stop = {'负载', '条件', '前提', '时', '当', '下', '其', '该', '这', '中',
            '内', '外', '情况', '系统', '服务', '进行', '如果', '是否'}
    ca, cb = re.sub(punct, '', a), re.sub(punct, '', b)
    sa = {ca[i:i + 2] for i in range(len(ca) - 1)} - stop
    sb = {cb[i:i + 2] for i in range(len(cb) - 1)} - stop
    return len(sa & sb) > 0


def conflicts(items):
    """启发式矛盾提示：否定词 vs 许可词 + 主语重叠。"""
    flagged = []
    for i in range(len(items)):
        for j in range(i + 1, len(items)):
            a = items[i].get('text', '')
            b = items[j].get('text', '')
            a_neg = any(n in a for n in NEG_WORDS)
            b_pos = any(p in b for p in POS_WORDS)
            b_neg = any(n in b for n in NEG_WORDS)
            a_pos = any(p in a for p in POS_WORDS)
            if (a_neg and b_pos) or (b_neg and a_pos):
                if _subject_overlap(a, b):
                    flagged.append({'a': items[i], 'b': items[j]})
    return flagged


def _selftest():
    chunks = [
        {'chunk_id': 'chunk-01', 'page': 3, 'text': '阈值定义为 42 个。步骤一先校验输入。'},
        {'chunk_id': 'chunk-02', 'page': 5, 'text': '前提条件：仅当负载低于 80% 时允许扩容。'},
    ]
    items = extract(chunks)
    assert items and all('chunk_id' in it for it in items), items

    good = check_answer('答案是 42 个[chunk-01｜P3]，且文档未说明上限。')
    assert good['compliant'] and good['uncited_claims'] == [], good

    bad = check_answer('这个系统支持无限扩容，性能非常好。')
    assert bad['uncited_claims'], bad

    cf = conflicts([
        {'chunk_id': 'c1', 'text': '禁止在负载高时扩容。'},
        {'chunk_id': 'c2', 'text': '允许在负载高时扩容。'},
    ])
    assert len(cf) >= 1, cf

    print('selftest PASS')
    return True


def _load_json(arg):
    if os.path.isfile(arg):
        with open(arg, encoding='utf-8') as f:
            return json.load(f)
    return json.loads(arg)


def main():
    if len(sys.argv) < 2:
        print(__doc__)
        sys.exit(1)
    cmd = sys.argv[1]

    if cmd == 'selftest':
        _selftest()
        return

    if cmd == 'check-answer':
        if len(sys.argv) < 3:
            print('用法: check-answer <text>'); sys.exit(2)
        print(json.dumps(check_answer(' '.join(sys.argv[2:])), ensure_ascii=False, indent=2))

    elif cmd == 'extract':
        if len(sys.argv) < 3:
            print('用法: extract <json>'); sys.exit(2)
        try:
            data = _load_json(sys.argv[2])
        except Exception as e:
            print('JSON 解析失败: %s' % e); sys.exit(2)
        if not isinstance(data, list):
            data = data.get('chunks', [])
        items = extract(data)
        print(json.dumps(items, ensure_ascii=False, indent=2))

    elif cmd == 'conflicts':
        if len(sys.argv) < 3:
            print('用法: conflicts <json>'); sys.exit(2)
        try:
            data = _load_json(sys.argv[2])
        except Exception as e:
            print('JSON 解析失败: %s' % e); sys.exit(2)
        if not isinstance(data, list):
            data = data.get('items', [])
        flagged = conflicts(data)
        print(json.dumps(flagged, ensure_ascii=False, indent=2))

    else:
        print('未知指令: %s' % cmd)
        print(__doc__)
        sys.exit(2)


if __name__ == '__main__':
    main()

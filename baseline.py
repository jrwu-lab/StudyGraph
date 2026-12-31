import re, unicodedata
from pathlib import Path
from lxml import etree

SUBJECTS = {
    "考研数学": "高等数学 线性代数 概率论 数理统计 微积分 导数 微分方程 不定积分 定积分 极限 矩阵 特征值 行列式 二次型 随机变量 分布函数 圆柱面 曲线积分 格林公式 绝对值 线性相关 柯西 函数",
    "计算机 408": "数据结构 计算机组成原理 操作系统 计算机网络 二叉树 树高 链表 数组 滑动窗口 最短路径 双指针 递归 图论 邻接表 连通分量 哈希 动态规划 进程调度 页面置换 虚拟内存 死锁 拥塞控制 TCP IP协议 指令周期 流水线 缓存一致性",
    "考研政治": "马克思主义 马原 毛中特 毛泽东思想 史纲 近现代史纲要 思修 思想道德与法治 新思想 时政 唯物辩证法 辩证唯物主义 唯物史观 剩余价值 矛盾的普遍性 生产关系 认识论 科学社会主义 社会主义核心价值观",
    "考研英语": "完形填空 阅读理解 英语作文 考研词汇 英译汉 英语翻译 长难句 语法填空 定语从句 翻译真题 readingcomprehension cloze writing",
}
ALIASES = {"考研数学": ["数学", "数一", "数二", "数三"], "计算机 408": ["408", "数据结构"],
           "考研政治": ["政治", "马原", "史纲"], "考研英语": ["英语", "英一", "英二"]}
def norm(s):
    return re.sub(r"\s+", "", unicodedata.normalize("NFKC", s)).lower()


def recommend(name, body):
    """可解释基线。文件名只作弱提示，分数不是概率。"""
    text, title = norm(body), norm(Path(name).stem)
    results = []
    for key, terms in SUBJECTS.items():
        hits = [t for t in terms.split() if norm(t) in text]
        hint = next((t for t in ALIASES[key] if t in title), "")
        results.append(dict(subject=key, hits=hits, hint=hint, score=2*len(hits)+int(bool(hint))))
    results.sort(key=lambda r: -r["score"])
    best, other = results[:2]
    state = "推荐"
    if not best["hits"]:
        state = "正文证据不足"
    elif other["score"] >= 4 and other["score"] >= best["score"] * .6:
        state = "可能混合科目"
    elif best["score"] - other["score"] < 2 or len(best["hits"]) == 1:
        state = "需要确认"
    return dict(state=state, suggested=best["subject"] if state == "推荐" else "待分类",
                candidates=[r for r in results if r["score"]])


def xml(z, part):
    if z.getinfo(part).file_size > 50_000_000:
        raise ValueError("XML 过大，请拆分文档。")
    return etree.fromstring(z.read(part), parser=etree.XMLParser(resolve_entities=False, no_network=True))

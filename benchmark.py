"""End-to-end checks against only the four bundled examples. Run as a script."""
import os
import json
import sys
import tempfile
from pathlib import Path

ROOT = Path(__file__).resolve().parent
QUESTIONS = [
    ("切比雪夫不等式", "概率论", 1),
    ("二项分布", "概率论", 3),
    ("分布函数", "概率论", 5),
    ("方向向量", "几何", 1),
    ("矩阵的行列式", "几何", 3),
    ("法向量", "几何", 5),
    ("二叉树层序遍历", "数据结构", 1),
    ("双指针", "数据结构", 3),
    ("连通分量", "数据结构", 5),
    ("上层建筑", "马原", 1),
    ("实践是认识的来源", "马原", 2),
    ("矛盾的特殊性", "马原", 3),
    ("只知道均值和方差，如何估计区间外的概率", "概率论", 1),
    ("每一层最后一个出队的节点", "数据结构", 1),
    ("寻找数组里加起来等于十的两个数", "数据结构", 3),
    ("如何从两点写出空间直线", "几何", 1),
]
ABSENT = ["月球的平均半径", "线粒体如何合成 ATP", "红黑树的删除操作", "矩阵的奇异值分解"]

def run(folder):
    os.environ["STUDY_DATA"] = folder
    from core import conn, init
    from pipeline import register_file, process
    from retrieval import retrieve
    from unittest.mock import patch
    init()
    with conn() as db:
        db.execute("INSERT INTO users VALUES (1, 'Example', '!')")
    for i, path in enumerate(sorted((ROOT / "examples").glob("*.md"))):
        # Stable document IDs give tied scores a reproducible order.
        with patch("pipeline.uid", return_value=f"doc{i}"):
            key, _ = register_file(1, path, path.name)
        process(key)
    with conn() as db:
        refs = {r[0]: (r[1], r[2]) for r in db.execute(
            "SELECT c.id,d.name,c.loc FROM cards c JOIN docs d ON d.id=c.doc")}
        print(len(refs), "cards", db.execute("SELECT COUNT(DISTINCT root) FROM study_index").fetchone()[0], "groups")
    replay = {}
    for method in ("bm25", "vector", "hybrid"):
        ranks = []
        for q, name, loc in QUESTIONS:
            results, reliable = retrieve(1, q, method=method)
            groups = list(dict.fromkeys(h["root"] for h in results))
            rank = next((i for i, k in enumerate(groups, 1)
                         if name in refs[k][0] and refs[k][1] == f"第 {loc} 节"), None)
            replay.setdefault(q, {})[method] = {
                "rank":rank, "title":results[0]["title"], "hit":results[0]["loc"],
                "source":results[0]["source"], "reliable":reliable,
                "reason":results[0]["reason"], "bm":results[0]["bm"],
                "cos":results[0]["similarity"], "root":list(refs[groups[0]])}
            ranks.append(rank)
            if method == "hybrid":
                print(q, rank, "accepted" if reliable else "weak", refs[groups[0]])
        print(method, ranks, "Hit@1", ranks.count(1), "Hit@3", sum(0 < (i or 0) <= 3 for i in ranks),
              "MRR", round(sum(1/i for i in ranks if i)/len(ranks), 3))
    for q in ABSENT:
        good = retrieve(1, q)[1]
        replay[q] = {"missing":not good}
        print(q, "accepted" if good else "weak")
    if "--export" in sys.argv:
        materials = {p.name:p.read_text("utf8").strip().split("\n\n")
                     for p in sorted((ROOT/"examples").glob("*.md"))}
        data = dict(results=replay, materials=materials)
        (ROOT/"docs"/"data.js").write_text("const replay = " + json.dumps(
            data, ensure_ascii=False, indent=2)+";\n", encoding="utf8")

if __name__ == "__main__":
    (ROOT / "tmp").mkdir(exist_ok=True)
    with tempfile.TemporaryDirectory(dir=ROOT / "tmp") as folder:
        run(folder)

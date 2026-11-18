"""
知衡 · 底库封装（成员 C）

作用：把 A、B 算出来的特征向量存起来，并提供"给我最相似的 K 个"的查询。

第 1 周：接口先定好，内部用 numpy 暴力算（几百条数据足够快）。
第 2 周：装上 faiss 后自动切换，代码不用改 —— 这就是封装的意义。

用法：
    store = KBStore(dim=512)
    store.add(["kb_1001"], [[0.1, 0.2, ...]])
    hits = store.search([0.1, 0.2, ...], top_k=5)
    # -> [{"work_id": "kb_1001", "score": 0.93}, ...]
"""

import json
import os
from typing import Dict, List, Optional, Sequence

import numpy as np

try:
    import faiss  # type: ignore
    HAS_FAISS = True
except ImportError:
    faiss = None
    HAS_FAISS = False


class KBStore:
    """
    向量底库。对外只有 4 个方法：add / search / save / load，
    外加一个 size 属性。谁都不需要知道底层是 faiss 还是 numpy。
    """

    def __init__(self, dim: int, index_path: Optional[str] = None):
        self.dim = dim
        self.ids: List[str] = []
        self._matrix: List[np.ndarray] = []       # numpy 模式的存储
        self.index = None                          # faiss 模式的索引
        self.index_path = index_path

        if HAS_FAISS:
            # 内积索引；向量需先归一化，内积即余弦相似度
            self.index = faiss.IndexFlatIP(dim)

        if index_path and os.path.exists(index_path):
            self.load(index_path)

    # ---------------- 写入 ----------------
    def add(self, ids: Sequence[str], vectors: Sequence[Sequence[float]]) -> int:
        """
        批量入库。返回实际写入的条数。
        向量会先做 L2 归一化，保证内积 = 余弦相似度。
        """
        if len(ids) != len(vectors):
            raise ValueError("ids 与 vectors 数量不一致")

        vecs = np.asarray(vectors, dtype="float32")
        if vecs.ndim != 2 or vecs.shape[1] != self.dim:
            raise ValueError(f"向量维度应为 {self.dim}，实际 {vecs.shape}")

        # 归一化（避免除零）
        norms = np.linalg.norm(vecs, axis=1, keepdims=True)
        norms[norms == 0] = 1.0
        vecs = vecs / norms

        if HAS_FAISS:
            self.index.add(vecs)
        else:
            self._matrix.extend(list(vecs))

        self.ids.extend(ids)
        return len(ids)

    # ---------------- 查询 ----------------
    def search(self, vector: Sequence[float], top_k: int = 5) -> List[Dict]:
        """返回最相似的 top_k 条：[{"work_id": ..., "score": 0.93}, ...]"""
        if self.size == 0:
            return []

        q = np.asarray(vector, dtype="float32").reshape(1, -1)
        if q.shape[1] != self.dim:
            raise ValueError(f"查询向量维度应为 {self.dim}，实际 {q.shape[1]}")

        n = q / (np.linalg.norm(q) or 1.0)
        k = min(top_k, self.size)

        if HAS_FAISS:
            scores, idx = self.index.search(n, k)
            scores, idx = scores[0], idx[0]
        else:
            mat = np.vstack(self._matrix)
            sims = (mat @ n[0])
            idx = np.argsort(-sims)[:k]
            scores = sims[idx]

        return [
            {"work_id": self.ids[int(i)], "score": round(float(s), 4)}
            for i, s in zip(idx, scores)
            if i >= 0
        ]

    # ---------------- 持久化 ----------------
    def save(self, path: Optional[str] = None) -> str:
        """
        保存到磁盘。**注意：.index 文件不进 Git**（见 .gitignore）。
        只存向量和 id，底库的标题等元信息由数据库负责。
        """
        path = path or self.index_path
        if not path:
            raise ValueError("未指定保存路径")

        if HAS_FAISS:
            faiss.write_index(self.index, path)
        else:
            np.save(path + ".npy", np.vstack(self._matrix) if self._matrix else np.zeros((0, self.dim)))

        with open(path + ".ids.json", "w", encoding="utf-8") as f:
            json.dump(self.ids, f, ensure_ascii=False)
        return path

    def load(self, path: str) -> "KBStore":
        if HAS_FAISS and os.path.exists(path):
            self.index = faiss.read_index(path)
        elif os.path.exists(path + ".npy"):
            arr = np.load(path + ".npy")
            self._matrix = list(arr)
        else:
            return self

        ids_file = path + ".ids.json"
        if os.path.exists(ids_file):
            with open(ids_file, encoding="utf-8") as f:
                self.ids = json.load(f)
        return self

    @property
    def size(self) -> int:
        return len(self.ids)

    @property
    def backend(self) -> str:
        return "faiss" if HAS_FAISS else "numpy(brute-force)"


# ---------------------------------------------------------------
# 自测：python -m app.kb.faiss_store
# ---------------------------------------------------------------
if __name__ == "__main__":
    print("底库后端:", "faiss" if HAS_FAISS else "numpy（未装 faiss，第 2 周再装）")

    rng = np.random.default_rng(42)
    dim = 16
    store = KBStore(dim=dim)

    ids = [f"kb_{1000 + i}" for i in range(50)]
    vecs = rng.random((50, dim))
    store.add(ids, vecs)
    print(f"入库 {store.size} 条")

    hits = store.search(vecs[3], top_k=3)
    print("查询第 4 条自身，应命中自己:", hits)

    assert hits[0]["work_id"] == ids[3], "最相似应该是自己"
    assert hits[0]["score"] > 0.99, "自相似度应接近 1"

    print("\n✅ 自测通过：add / search 正常")

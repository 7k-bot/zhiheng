/* 自动生成自 mock/precheck_text.json，请勿手改。
   第 2 周换成真实接口后，这个文件就可以删掉。 */
window.MOCK = {
  "precheck": {
    "task_id": "t_0001",
    "mode": "self_check",
    "score": 82,
    "level": "red",
    "level_label": "高风险",
    "tags": [
      "suspected_rewrite",
      "paragraph_copy",
      "ai_generated"
    ],
    "tags_label": [
      "疑似洗稿",
      "段落级复制",
      "AI 生成痕迹"
    ],
    "comparison": {
      "scope": "kb",
      "ref_work": {
        "work_id": "kb_1001",
        "title": "出租屋改造，我花了3000块",
        "author": "家居研究所",
        "published_at": "2024-09"
      },
      "kb_total": 12846,
      "elapsed_ms": 3200
    },
    "file": {
      "file_id": "f_0001",
      "filename": "公众号推文_出租屋改造的7个细节.docx",
      "char_count": 1842,
      "sha256": "9f2c8e1b4a7d3f5c6e8a0b1d2c3e4f5a6b7c8d9e0f1a2b3c4d5e6f7a8b9c0d1e"
    },
    "radar": {
      "modality": "text",
      "total": 78.9,
      "dims": [
        {
          "key": "style",
          "name": "行文习惯",
          "value": 0.88,
          "weight": 0.35,
          "contribution": 30.8
        },
        {
          "key": "plot",
          "name": "故事剧情",
          "value": 0.82,
          "weight": 0.3,
          "contribution": 24.6
        },
        {
          "key": "character",
          "name": "人物设定",
          "value": 0.64,
          "weight": 0.2,
          "contribution": 12.8
        },
        {
          "key": "term",
          "name": "专属名词",
          "value": 0.71,
          "weight": 0.15,
          "contribution": 10.7
        }
      ]
    },
    "board": {
      "ai_generated_prob": 0.87,
      "ai_generated_level": "high",
      "commercial_level": "high",
      "originality": 0.28,
      "exemption_applied": false,
      "exemption_line": 0.4,
      "items": [
        {
          "key": "ai",
          "name": "AI 生成概率",
          "value": 0.87,
          "level": "high",
          "note": "模板化过渡 4 处、句长过于均匀"
        },
        {
          "key": "commercial",
          "name": "商业牟利特征",
          "value": "high",
          "level": "high",
          "note": "品牌指向 3 处、导购句式"
        },
        {
          "key": "originality",
          "name": "原创 / 复用占比",
          "value": 0.28,
          "level": "low",
          "note": "复用表述 72%"
        }
      ]
    },
    "adjustments": {
      "base": 78.9,
      "items": [
        {
          "key": "ai_forge",
          "name": "AI 伪造成分",
          "delta": 6.0,
          "reason": "生成概率 87%，高于 60% 阈值"
        },
        {
          "key": "commercial",
          "name": "商业牟利",
          "delta": 3.0,
          "reason": "构成商业使用场景"
        },
        {
          "key": "exemption",
          "name": "原创豁免",
          "delta": -6.0,
          "reason": "原创仅 28%，未达 40% 豁免线"
        }
      ],
      "final": 82
    },
    "details": [
      {
        "key": "style",
        "name": "行文习惯",
        "category": "文本维度",
        "value": 0.88,
        "status": "high",
        "contribution": 30.8,
        "basis": "第 2 段段落级复制 92%；第 9 段金句逐字重合 100%"
      },
      {
        "key": "plot",
        "name": "故事剧情",
        "category": "文本维度",
        "value": 0.82,
        "status": "high",
        "contribution": 24.6,
        "basis": "“7 个细节”排列顺序与底库完全同构，“灯光分层”同列第 4 位"
      },
      {
        "key": "character",
        "name": "人物设定 · 立意偏离",
        "category": "文本维度",
        "value": 0.64,
        "status": "medium",
        "contribution": 12.8,
        "basis": "自称“从业八年设计师”与账号历史人设不符；结尾由低成本转向高客单主张"
      },
      {
        "key": "term",
        "name": "专属名词",
        "category": "文本维度",
        "value": 0.71,
        "status": "medium",
        "contribution": 10.7,
        "basis": "“奶油风 / 微水泥 / 无主灯”三词组合同现；“藏八露二”表述复用"
      },
      {
        "key": "ai",
        "name": "AI 生成概率",
        "category": "伪造检测",
        "value": 0.87,
        "status": "high",
        "contribution": 6.0,
        "basis": "模板化过渡 4 处、句长分布过于均匀、缺少现场细节"
      },
      {
        "key": "commercial",
        "name": "商业牟利特征",
        "category": "合规研判",
        "value": "high",
        "status": "medium",
        "contribution": 3.0,
        "basis": "品牌指向 3 处、导购句式、文末带货入口"
      },
      {
        "key": "originality",
        "name": "原创演绎占比",
        "category": "合规研判",
        "value": 0.28,
        "status": "low",
        "contribution": -6.0,
        "basis": "未达 40% 二创豁免线，仅小幅降级，不足以抵扣段落级复制"
      }
    ],
    "created_at": "2026-11-19T10:12:50+08:00"
  }
};

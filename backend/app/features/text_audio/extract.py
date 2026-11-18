"""
文本 / 音频特征提取（成员 A 实现）

C 已经把函数签名和返回结构定好了，你只要把 TODO 填掉。
返回结构见 docs/api_contract.md 第 5.2 节。

自测：
    python -c "from app.features.text_audio.extract import extract_text; import json; \
print(json.dumps(extract_text(r'D:\\test.docx','f_0001'), ensure_ascii=False, indent=2))"
"""


def extract_text(file_path: str, file_id: str) -> dict:
    """
    输入：一个文本文件（docx / txt / md）
    输出：DimensionResult（见契约 5.2）

    TODO(A)：
      1. 抽正文 -> 按段落切分
      2. 算四个维度的相似度：plot / character / term / style
      3. 把命中的段落记进 hits（必须带 para、char_start、char_end）
      4. 估一个 ai_generated_prob、commercial_level、originality
    """
    raise NotImplementedError("A 待实现：文本特征提取")


def extract_audio(file_path: str, file_id: str) -> dict:
    """
    输入：一个音频文件
    输出：DimensionResult（音频维度可先用 dialogue / voiceprint 两个 key）

    TODO(A)：
      1. 提取音频指纹（可用 librosa / 自相关特征）
      2. 与底库比对，得到相似度
      3. 命中的时间段记进 hits（start / end，单位秒）
    """
    raise NotImplementedError("A 待实现：音频指纹提取")

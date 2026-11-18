"""
图像 / 视频特征提取（成员 B 实现）

C 已经把函数签名和返回结构定好了，你只要把 TODO 填掉。
返回结构见 docs/api_contract.md 第 5.3、5.4 节。

自测：
    python -c "from app.features.vision.extract import extract_image; import json; \
print(json.dumps(extract_image(r'D:\\test.jpg','f_0002'), ensure_ascii=False, indent=2))"
"""


def extract_image(file_path: str, file_id: str) -> dict:
    """
    输入：一张图片
    输出：DimensionResult（见契约 5.3）

    TODO(B)：
      1. 全局特征（颜色直方图 / CLIP 向量）
      2. 目标检测，拿到角色、Logo 的坐标框
      3. 四个维度相似度：character_image / pose / color_style / text_logo
      4. 命中区域记进 hits（必须带 bbox = [x, y, w, h]）
    """
    raise NotImplementedError("B 待实现：图像特征提取")


def extract_video(file_path: str, file_id: str) -> dict:
    """
    输入：一段视频
    输出：DimensionResult（见契约 5.4）

    TODO(B)：
      1. ffmpeg 抽帧（建议 1~2 fps 起步，别一帧一帧来）
      2. 逐帧算特征并与底库比对
      3. 连续的高相似帧合并成区间 -> hits 的 start / end
      4. 五个维度：shot_reuse / person / dialogue / voiceprint / story
      5. 若有换脸检测，同时给 bbox 和 start/end
    """
    raise NotImplementedError("B 待实现：视频抽帧与特征提取")

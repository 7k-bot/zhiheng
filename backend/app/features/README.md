# 这里是 A / B 的地盘

> **C 只在这里放"函数签名"，不放实现。** 你们照着填空就行。

## A：文本 / 音频

目录：`backend/app/features/text_audio/`

要实现的函数（见 `extract.py`）：

```python
def extract_text(file_path: str, file_id: str) -> dict
def extract_audio(file_path: str, file_id: str) -> dict
```

返回值必须是 `docs/api_contract.md` 第 5.2 节的 `DimensionResult` 结构。

**关键点**

| 要求 | 说明 |
|---|---|
| 维度 key 不能改名 | `plot` / `character` / `term` / `style` |
| `hits` 必须给位置 | `para`（第几段）、`char_start`、`char_end`（字符偏移） |
| 相似度用 0~1 小数 | 不要给百分数 |
| 别自己算总分 | 总分由 C 的 `app/core/scoring.py` 算 |

## B：视觉 / 视频

目录：`backend/app/features/vision/`

要实现的函数（见 `extract.py`）：

```python
def extract_image(file_path: str, file_id: str) -> dict
def extract_video(file_path: str, file_id: str) -> dict
```

**关键点**

| 要求 | 说明 |
|---|---|
| 维度 key 不能改名 | `character_image` / `pose` / `color_style` / `text_logo`<br>`shot_reuse` / `person` / `dialogue` / `voiceprint` / `story` |
| 图片要给 bbox | `[x, y, w, h]`，相对原图像素 |
| 视频要给时间区间 | `[start_sec, end_sec]`，秒，保留 1 位小数 |
| 换脸标记两者都要 | 同时给 `bbox` 和 `start/end` |

## 怎么自测

写完以后，在 `backend/` 目录下跑：

```bash
python -c "from app.features.text_audio.extract import extract_text; import json; print(json.dumps(extract_text(r'D:\test.docx','f_0001'), ensure_ascii=False, indent=2))"
```

能打印出符合契约的 JSON 就算完成。

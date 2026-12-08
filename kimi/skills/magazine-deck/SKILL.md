---
name: magazine-deck
description: 十三画册：把图片和文案一次生成艺术画册感的 16:9 PowerPoint（.pptx）。当用户说"做成杂志感 PPT / 杂志风 PPT"、"图片加文案排成画册/艺术杂志/editorial 风格"、"用这些照片做一本杂志感的册子"、"排成十三画册"，或需要封面、目录、章节扉页、图文跨页、满版图、图片墙、引言页、数字页、结尾页的编辑排版 PPT 时使用。引擎为本技能自带的 Python 脚本（python-pptx + Pillow）。
---

# Magazine Deck — 艺术杂志感 PPT 生成

把用户给的图片 + 文案整理成一份 JSON spec，调用本技能自带的引擎生成 .pptx，然后把成品文件交付给用户。

## 调用方式（唯一入口）

引擎位于本技能目录下的 `scripts/`，必须用解释器显式调用（不要 `./` 执行）：

```bash
python3 <本技能目录>/scripts/make_deck.py --spec <工作目录>/deck.json --out /mnt/agents/output/<中文文件名>.pptx
```

- 先用 `--print-plan` 可以不生成文件、只打印页面类型列表，用于核对结构。
- 成功时 stdout 输出 `{"ok": true, "path": ..., "slides": ..., "pages": [...]}`；失败输出 `{"ok": false, "error": ...}`，按 error 修 spec 后重跑。
- 依赖：Python 能 `import pptx, PIL`（沙盒已具备）。字体为宋体（标题）、微软雅黑（正文）、Georgia（西文），缺字体会替换，断行略有变化，属正常现象。
- 图片路径写绝对路径最稳；相对路径按 spec 文件所在目录解析。生成前把用户上传的图片放到工作目录。

## spec 字段

```json
{
  "title": "主标题", "title_en": "EN TITLE", "kicker": "眉标", "issue": "期号",
  "author": "署名", "short_title": "页眉短标题",
  "theme": "paper", "accent": "#RRGGBB",
  "cover": {"image": "cover.jpg", "layout": "framed", "lead": "封面引言"},
  "toc_image": "目录页竖图.jpg", "toc_title": "目录", "toc_label": "INDEX",
  "contents": true,
  "sections": [
    {
      "title": "章节标题", "en": "SECTION EN", "no": "01", "label": "栏目标签",
      "lead": "导语", "body": "正文第一段\n\n正文第二段",
      "quote": "引言文字", "quote_en": "QUOTE EN", "by": "引言署名",
      "images": [{"path": "a.jpg", "caption": "图注", "mode": "muted", "focus": [0.5, 0.5]}],
      "stats": [{"value": "98", "label": "指标"}, {"value": "12", "label": "指标"}],
      "layout": "split", "divider": true, "divider_image": "扉页图.jpg"
    }
  ],
  "closing": {"title": "结尾标题", "title_en": "END", "note": "结语", "contact": ["联系方式"], "image": "尾图.jpg"}
}
```

- **theme**：`paper`（暖白，默认）、`mono`（石墨）、`moss`（苔绿）、`clay`（陶土）、`night`（夜色）；`accent` 可覆盖主题点缀色。
- **cover.layout**：`framed`（右图左字，默认）、`full`（满版大图）、`plain`（纯文字）。
- **sections[].layout** 可强制版式：`split`（图文跨页）、`full`（满版图）、`grid`（2–4 张图片墙）、`quote`（引言页）、`text`（纯文字）、`stats`（数字页，2–4 个数字）。不填则按内容自动选：有 stats→stats；有 quote→quote；≥2 图→grid；1 图有文→split；1 图无文→full；其余→text/quote。
- **divider: true** 在该节前插入章节扉页（大序号+标题+图）。
- **body** 用空行分段，每节保持几段以内——引擎不做长文转录，文案过长先帮用户提炼。
- **图片处理**：按相框比例裁切不拉伸；`mode` 可选 `color` / `muted`（默认，轻去饱和偏暖）/ `warm` / `mono` / `dim`；`focus` 为 [0–1, 0–1] 的裁切焦点，主体靠边时用它保住主体。

## 工作流程

1. 收齐图片与文案；文案缺章节结构时，按 `---` 分节、每节首行作小标题来理解，或主动帮用户分节。
2. 写 spec JSON 到工作目录，必要时先 `--print-plan` 核对页面序列。
3. 运行引擎生成 .pptx 到 `/mnt/agents/output/`，文件名用用户语言、可读。
4. 把成品文件交付给用户，并附一句话说明页数、主题与页面结构；失败就如实报错，不要声称已生成。

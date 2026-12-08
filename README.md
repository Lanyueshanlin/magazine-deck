# 十三画册 Magazine Deck

把照片和文案一键排成 16:9 艺术画册 PPT：暖纸底、细线分栏、衬线大标题、满版大图；
封面、目录、章节扉页、图文跨页、图片墙、引言、数字页按内容自动编排；
暖白 / 石墨 / 苔绿 / 陶土 / 夜色 五种色调；图片按比例裁切不拉伸，支持暖调 / 黑白 / 压暗统一调色。

本仓库提供**双平台插件源码**：

| 目录 | 平台 | 形态 |
| --- | --- | --- |
| `kimi/` | Kimi（Kimi Agent / Kimi 智能助手） | 自定义插件包源目录 |
| `dsh/` | DSH 桌面版（DeepSeek 系宿主） | DSH 插件目录 |

引擎相同：Python + python-pptx + Pillow，位于各自的 `deck/` / `scripts/` 下。

## 在 Kimi 中安装

方式一（推荐）：把 `kimi/` 作为自定义插件源，在 Kimi 对话里让助手
用插件构建器打包并发布到你自己的「我创建的」列表，再到
插件页 → 自定义 → 我创建的 手动安装。

方式二：将 `kimi/` 打成 zip（改后缀 `.kplugin`）后，走平台支持的自定义插件导入流程。

安装后，把照片和文案发给助手，说「排成十三画册」或「做成杂志感 PPT」即可。
文案用单独一行 `---` 分章节，每节第一行作小标题。

## 在 DSH 中安装

1. 把 `dsh/` 复制到本机固定位置（之后不要移动、不要删除）；
2. DSH → 插件（Plugins）→ 添加插件（Add plugin）→ 选中该目录；
3. 刷新页面，输入框左侧出现「▤ 杂志风 PPT」即成功。

> ⚠️ 目录方式是软链接：在 DSH 插件面板里卸载会把该目录清空，请先备份。
> 需要 `python-pptx` 与 `Pillow`；字体宋体 / 微软雅黑 / Georgia，缺字体会改变断行观感。
> 面板用法：拖入图片 → 填标题与文案 → 选主题 → 一键生成。

## 引擎参数

```bash
python make_deck.py --spec deck.json --out deck.pptx   # 生成
python make_deck.py --spec deck.json --print-plan       # 只预览页面序列
```

spec 字段（JSON）：`title` `title_en` `kicker` `issue` `author` `theme` `accent`
`cover{image,layout,lead}` `toc_image` `sections[]{title,en,lead,body,quote,images,stats,layout,divider}`
`closing{...}`。`layout` 可强制 `split/full/grid/quote/text/stats`，缺省自动选择；
图片 `mode` 支持 `color/muted/warm/mono/dim`。详见 `dsh/docs/DETAIL.md`。

## License

MIT © 揽月山林 LYSL

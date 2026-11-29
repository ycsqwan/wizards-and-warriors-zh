# data/ 说明

构建输入。除 `pakwork/` 外，全部为 UTF-8 JSON / 文本。

| 文件 | 内容 | 消费者 |
|---|---|---|
| `zh_full.json` | D6STRING 译文，`{ "8629": {"en": "...", "zh": "..."} }` | `apply_full.py`、`build_slots.py` |
| `sb_all_zh.json` | GMDATA/NPCDATA StringBuff 译文，键 `sb:GMDATA.PAK:组:序` | `pak_build_full.py`、`build_slots.py` |
| `sb_existing.json` | StringBuff 既有译文基线（合并前） | `pak_build_full.py` |
| `textpak_zh.json` | TEXTPAK 译文，键 `text:9050` | `textpak_apply.py`、`build_slots.py` |
| `textpak_fill.json` | 2026-11-29 补翻的 89 条（已并入 `textpak_zh.json`，留档） | — |
| `textpak_source.json` | TEXTPAK 原文、offset、槽长；决定能否就地写入 | `textpak_apply.py` |
| `draw_map.json` | Font_DrawString 入口的英文→中文精确映射（回复 + 物品名） | `hook_gbk.py` |
| `reply_map.json` | 仅回复的映射（回退用） | `hook_gbk.py` |
| `rsp_zh.json` | 回复菜单（rspBuff）译文 | `build_slots.py` |
| `dat_names_*.json` | 物品 / 怪物 / NPC / 道具名译文 | `build_slots.py` |
| `slot_map.txt` | `GBK码位 槽号` 两列，共 2598 字 | `build_fontset.py`、`hook_gbk.py` |
| `glossary.tsv` | 术语表 `en / zh / tier / forbidden / note`；译文可用 `{{en}}` 引用 | `glossary.py`、`check_glossary.py` |
| `slot_chars.txt` | `GBK码位 字符`，字体生成的字表顺序 | `build_fontset.py` |
| `manifest.json` | 发布快照清单（文件名、大小、sha256） | `verify_package.py` |
| `pakwork/*.orig.TXT` | 从原版 PAK 提取的 StringBuff 行（`gm=N M @= 原文`） | `pak_build_full.py` |

## 注意

- `pakwork/` 里的文件是与原版对齐的英文索引；如果仓库要公开，先删除这两份文件，
  或用游戏本体重新提取。
- `slot_map.txt` 一旦变动，所有字体与 exe 都要重建，否则汉字会错位。
- `manifest.json` 由 `tools/build/update_manifest.py` 生成，不要手改哈希。

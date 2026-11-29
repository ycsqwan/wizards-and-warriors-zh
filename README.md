# Wizards & Warriors 简体中文补丁 —— 开发资料库

《Wizards & Warriors》(Heuristic Park, 2000，Deep6 引擎) 的简体中文补丁。原版游戏目录**零改动**：
补丁由「打过 GBK 绘制钩子的 `deep6.exe` + 若干改写的文本数据文件」组成，全部放在独立副本里，
把副本删掉即回到原版。

本仓库只保存**译文、构建脚本、校验脚本和文档**，不含任何游戏本体或游戏派生的二进制文件
（`deep6.exe`、`D6*.DAT`、`*.PAK`、`D6FNT*.FNT/P16` 等一律不入库）。

## 下载

- 最新安装包：[Releases](https://github.com/ycsqwan/wizards-and-warriors-zh/releases)
- 汉化问题请到 [Issues](https://github.com/ycsqwan/wizards-and-warriors-zh/issues) 反馈，附截图和复现步骤。

汉化：一般通过毬吃（ycsqwan）

## 当前状态（2026-11-29）

| 项目 | 状态 |
|---|---|
| `D6STRING.DAT` | 1854 / 1854 非空条目（12 条源串本身为空） |
| `GMDATA.PAK` StringBuff | 2857 / 2857 |
| `NPCDATA.PAK` StringBuff | 5516 / 5516 非空条目（7 条源串为空） |
| `TEXTPAK.000` | 269 / 269 |
| 字体 | Fusion Pixel 8/10/12px，29 个字体统一 2598 字槽表 |
| 实机验证 | 铁匠铺购买（含全新启动重进）、Onabe 对话、商店提示文本、战斗日志物品名 |
| 已知遗留 | 卖出/修理/鉴定/解咒未实测；物品名已随 D6ITEM 中文化，句子内也显示中文 |

历史问题与定位过程见 `docs/技术问题汇总.md`（含铁匠铺 `0x1AE09C` 崩溃的根因）。

## 截图

实机截图，640×480 原始分辨率。

<table>
<tr>
<td width="50%"><img src="docs/screenshots/01-main-menu.jpg" alt="主菜单"><br><sub>主菜单</sub></td>
<td width="50%"><img src="docs/screenshots/02-valeia.jpg" alt="瓦莱娅村"><br><sub>瓦莱娅村</sub></td>
</tr>
<tr>
<td><img src="docs/screenshots/03-inn.jpg" alt="旅店"><br><sub>旅店</sub></td>
<td><img src="docs/screenshots/04-smithy.jpg" alt="铁匠铺"><br><sub>铁匠铺</sub></td>
</tr>
<tr>
<td><img src="docs/screenshots/05-shop.jpg" alt="商店"><br><sub>商店</sub></td>
<td><img src="docs/screenshots/06-combat-log.jpg" alt="战斗日志"><br><sub>战斗日志</sub></td>
</tr>
</table>

## 目录结构

```
data/            译文与索引（构建的唯一输入）
  zh_full.json           D6STRING 译文 { id: {en, zh} }
  sb_all_zh.json         GMDATA/NPCDATA StringBuff 译文 { sb:PAK:组:序: 中文 }
  textpak_zh.json        TEXTPAK 译文 { text:NNNN: 中文 }
  textpak_fill.json      2026-11-29 补翻的 89 条
  textpak_source.json    TEXTPAK 原文与槽位（offset/length）
  draw_map.json          Font_DrawString 显示映射（回复 + 物品名，1627 条）
  reply_map.json         同上，仅回复（676 条）
  rsp_zh.json            rspBuff 回复菜单译文
  dat_names_*.json       物品/怪物/NPC/道具名译文
  slot_map.txt           汉字 → 字形槽位（2598 字）
  slot_chars.txt         同上，纯字符表
  manifest.json          发布快照的文件清单与哈希
  pakwork/               从原版 PAK 提取的 StringBuff 索引（构建用）
tools/
  build/          构建流水线
  check/          校验与审计
  test/           实机自动化辅助（点击、焦点、截图裁剪）
docs/             技术记录与项目规范
vendor/           第三方参考资料说明（不内置代码）
```

## 环境

- Windows + Python 3.10+
- 原版游戏（GOG 版，`D:\goggame\Wizards and Warriors`），只读
- Fusion Pixel 8/10/12px TTF（OFL-1.1），路径见 `tools/build/build_fontset.py` 顶部
- 参考文档：[OpenDeep6SDK](https://github.com/maccasdude/OpenDeep6SDK)（MIT），用于 Deep6 文件格式与模块说明

### 路径约定

脚本按工作目录 `D:\wwch` 编写（`ref/`、`backup/`、`pakwork/`、`test_full/`）。
本仓库是源码与译文备份，克隆后需要按 `docs/项目规范.md` 的说明把 `data/` 放到工作目录的 `ref/` 下，
或修改脚本顶部的路径常量。支持环境变量覆盖的入口：

- `WW_OUT_EXE`、`WW_MAP`：`hook_gbk.py` 的输出 exe 与槽表
- `WW_ZH`：`apply_full.py` 的译文表

## 构建

```bat
:: 1. 分配字槽（读 data 下全部译文）
python tools\build\build_slots.py

:: 2. 用 Fusion Pixel 重建 29 个字体
python tools\build\build_fontset.py --chars ref\slot_chars.txt --map ref\slot_map.txt ^
    --out ref\fontset_full --all

:: 3. 打 exe：复制原版 Font_DrawString，改为 GBK→槽位查表
python tools\build\hook_gbk.py

:: 4. 写 D6STRING（就地改，放不下才追加到文件尾）
python tools\build\apply_full.py --game D:\wwch\test_full

:: 5. 重建 GMDATA / NPCDATA 的 StringBuff
python tools\build\pak_build_full.py

:: 6. 写 TEXTPAK（就地改，保持原布局）
python tools\build\textpak_apply.py
```

## 校验

```bat
python tools\check\audit_missing.py            :: 覆盖率与缺口
python tools\check\check_format_specs.py <新> <原>   :: printf 占位符顺序
python tools\check\check_textpak_specs.py <原> <新>
python tools\check\check_str_termination.py <目录>   :: 定长字符串槽 NUL
python tools\check\check_item_names.py <D6ITEM>      :: char[22] 名字
python tools\check\verify_package.py <目录>          :: 整包对照发布清单
```

## 三条硬约束

1. **printf 占位符顺序必须与英文一致。** Watcom 的 printf 按出现顺序取参，`%s`/`%d` 互换会把
   整数当指针，崩在运行库 `0x5AE09C`。`apply_full.py` 会在写入前拦下顺序不符的条目。
2. **`char[N]` 字段必须在 N 字节内出现 NUL。** D6ITEM 的 `name`/`unidname` 是 `char[22]`。
3. **汉字必须在 `slot_map.txt` 的 2598 字之内。** 新字需要先重建字体，否则显示为错字。

## 术语

专名与固定译法见 `data/glossary.tsv`，规则与变更记录见 `docs/术语规范.md`。
译文里用 `{{English}}` 引用术语，构建时由 `tools/build/glossary.py` 解析：

```json
"text:9070": "因对冷酷的{{Cet}}领主怀有狂热的忠诚……"
```

改译文后跑：

```bat
python tools\check\check_glossary.py .
```

2026-11-29 的统一记录（Ukabu、Erathsmedor、Shinwiki、Valeia、Ishad N'ha、Gael Serran、Hydra）
在 `docs/术语规范.md` §4。

## 许可与合规

- 本仓库的**脚本**可视为 MIT；**译文**仅供学习交流，不得商用。
- 游戏文本、字模、数据结构版权归 Heuristic Park / Activision 及原权利人。
- Fusion Pixel 字体为 SIL OFL 1.1；OpenDeep6SDK 为 MIT（仅参考，未内置）。
- 不分发游戏本体；使用需自备正版。仓库如公开，请先移除 `data/pakwork/` 与原版对齐的英文索引。

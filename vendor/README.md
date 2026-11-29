# 第三方参考资料

本仓库**不内置**以下项目，需要时自行克隆。

## OpenDeep6SDK — MIT

- 仓库：https://github.com/maccasdude/OpenDeep6SDK
- 用途：Deep6 引擎与全部文件格式的参考文档（`docs/REFERENCE.md`，263 KB），
  以及 Python 格式读写实现（`formats/d6font.py`、`d6data.py` 等）。
- 本项目实际用到：
  - `D6ITEM.DAT` 记录布局（0x11C 字节，`name`/`unidname` 为 `char[22]`）
  - `D6FNT*.FNT` 字体布局（128 字形、`glyphsize`、槽位加载表）
  - `deep6.exe` 为 Watcom C/C++ 10.x，调试信息含 4906 个函数名
  - 校验脚本直接 `import` 其 `formats/d6data.py`
- 本地克隆：`git clone --depth 1 https://github.com/maccasdude/OpenDeep6SDK.git D:\wwch\ref\OpenDeep6SDK`

## vimrc1111/wiz8-mod — 无许可证（仅方法参考）

- 仓库：https://github.com/vimrc1111/wiz8-mod
- 用途：Wizardry 8 繁中化的工程方法参考（原版零改动、代理 DLL、运行时扩字表、
  物品名保留英文、签名校验 hook、绘制日志 + 截图 diff 验收）。
- **没有 LICENSE，代码不可复制**，只借鉴思路。

## Fusion Pixel Font — SIL OFL 1.1

- 用途：本项目全部中文点阵字形（8px / 10px / 12px，zh_hans proportional）。
- 字体验收条件：`ascent - descent == upem` 才能落在整数网格。

## agluszak/wizardry-8-decomp — 部分受限

- 仓库：https://github.com/agluszak/wizardry-8-decomp
- 引擎不同（MSVC6 / SurRender），代码无移植价值；SGP 部分受 Strategy First 非商业协议约束。

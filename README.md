# oh-my-kettu

个人 Kettu 主题与扩展仓库。目前仅收录主题，后续可按需扩展更多主题、Skills、Commands、Roles 或 Workflows。

## 目录结构

```text
oh-my-kettu/
├── README.md
└── themes/
    └── line-puppy-sketch/     # 线条小狗 · 极简线稿 (Format 2, v0.2.1)
        ├── theme.json
        ├── theme.css
        ├── README.md
        ├── README.zh-CN.md
        └── assets/
```

> 每个主题子目录下只保留 `theme.json`、`theme.css`、可选 `README*.md` 与 `assets/`，以符合 Kettu 第 2 版主题包的校验要求。

## 当前主题

| 主题目录 | 名称 | 版本 | 说明 |
| --- | --- | --- | --- |
| `themes/line-puppy-sketch` | 线条小狗 · 极简线稿 | `0.2.1` | 极简粗线条手绘风，面向桌面端、Web、iOS、Android 与鸿蒙全端适配：浅/深双模式、8/8 声明式选项、透明底循环动态 WebP + 2K 静态插画（桌面贴底两角、移动端居中避开底部输入栏）、6 张无缝 PNG 纸纹平铺图、随包 `.ttf` 手写标题字体、5 类原创 `.wav` 提示音效、75 枚手绘 SVG 图标、TextMate 配色与自定义槽位 CSS。 |

> **素材与字体许可提示**：
> - `themes/line-puppy-sketch/assets/backgrounds/sketch-*` 与 `app-icon.png` / `preview.png` 包含线条小狗（Moonlab Studio）角色形象素材，版权归原作者所有。
> - `assets/fonts/lxgw-marker-gothic.ttf` 为 **LXGW Marker Gothic（霞鹜漫黑）**，遵循 **SIL Open Font License 1.1**；`assets/sounds/*.wav`、PNG 纸纹与所有 `.svg` 图标均为原创合成/绘制。

## 安装方式

### 本地导入

1. 在 Kettu 打开「添加 › 文件夹或文件」
2. 选择文件夹：`themes/line-puppy-sketch`

### 从 GitHub 扫描安装

推送到 GitHub 后，在 Kettu 打开「添加 › GitHub」：

- 扫描整个仓库：`owner/oh-my-kettu`（或完整仓库链接）
- 或直接指向单个主题子目录：`https://github.com/owner/oh-my-kettu/tree/main/themes/line-puppy-sketch`
- 点击 **扫描仓库**，勾选对应主题后确认安装。

> 如果仓库设为 Private，需先确保本地/客户端有该仓库的访问权限。

## 本地校验

在新增或修改主题后，可用 Kettu 的 `marketplace_check` 检查对应子目录（如 `themes/line-puppy-sketch`）是否存在 schema 或资源超限问题。

## 版本号规范

仓库内每个主题独立维护 `SemVer` 版本号（`major.minor.patch`），`theme.json` 与本文件表格保持同步：

| 改动类型 | 版本规则 | 示例 |
| --- | --- | --- |
| 日常调试 / 未定稿修改 / 仅改文档 | **不改版本号**（同一批改动收口时再统一递增） | `0.1.0` → `0.1.0` |
| 修订号 `patch`（`z`） | 修复 Bug、对比度、CSS 细节、选项冲突，且准备导入/发布时 +1 | `0.1.0 → 0.1.1` |
| 次版本号 `minor`（`y`） | 新增可见能力或成批素材（新选项、字体、音效、图标包、壁纸等） | `0.1.x → 0.2.0` |
| 主版本号 `major`（`x`） | 主题整体定稿对外长期维护时升 `1.0.0`；此后做不兼容变更（删改选项 ID、推翻视觉风格）再 +1 | `0.x.y → 1.0.0` |

> 仅在明确收口/发布节点递增版本号并在 commit 标题标注；中间调试提交不要递增版本号。

# oh-my-kettu

个人 Kettu 主题与扩展仓库。目前仅收录主题，后续可按需扩展更多主题、Skills、Commands、Roles 或 Workflows。

## 目录结构

```text
oh-my-kettu/
├── README.md
└── themes/
    └── line-puppy-sketch/     # 线条小狗 · 极简线稿 (Format 2, v1.2.0)
        ├── theme.json
        ├── theme.css
        └── assets/
```

> 每个主题子目录下只保留 `theme.json`、`theme.css` 与 `assets/`，以符合 Kettu 第 2 版主题包的校验要求。

## 当前主题

| 主题目录 | 名称 | 版本 | 说明 |
| --- | --- | --- | --- |
| `themes/line-puppy-sketch` | 线条小狗 · 极简线稿 | `1.2.0` | 极简粗线条手绘风，补齐 Format 2 全部 10 层能力：浅/深双模式、8/8 声明式选项、2K 静图 + 1080p 循环视频、6 张无缝 SVG 纸纹背景、随包手写风标题字体、5 类原创提示音效、75 枚手绘 SVG 图标、TextMate 配色与自定义槽位 CSS。 |

> **素材与字体许可提示**：
> - `themes/line-puppy-sketch/assets/backgrounds/sketch-*` 与 `app-icon.png` / `preview.png` 包含线条小狗（Moonlab Studio）角色形象素材，**仅限个人本地自用**；仓库请保持 **Private（私有）**，勿公开提交到 Kettu 市场。
> - `assets/fonts/lxgw-marker-gothic.woff2` 为 **LXGW Marker Gothic（霞鹜漫黑）**，遵循 **SIL Open Font License 1.1**；`assets/sounds/*.wav` 与所有 `.svg` 纸纹/图标均为原创合成/绘制。

## 安装方式

### 本地导入

1. 在 Kettu 打开「添加 › 文件夹或文件」
2. 选择文件夹：`themes/line-puppy-sketch`

### 从 GitHub 扫描安装

推送到 GitHub 后，在 Kettu 打开「添加 › GitHub」：

- 扫描整个仓库：`owner/oh-my-kettu`（或完整仓库链接）
- 或直接指向单个主题子目录：`https://github.com/owner/oh-my-kettu/tree/main/themes/line-puppy-sketch`
- 点击 **扫描仓库**，勾选对应主题后确认安装。

> 如果仓库设为 Private，需先确保本地/客户端有该仓库的访问权限；若公开仓库，请仅保留原创或有合法授权的主题资源。

## 本地校验

在新增或修改主题后，可用 Kettu 的 `marketplace_check` 检查对应子目录（如 `themes/line-puppy-sketch`）是否存在 schema 或资源超限问题。

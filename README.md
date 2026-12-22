# oh-my-kettu

个人 Kettu 主题与扩展仓库。目前仅收录主题，后续可按需扩展更多主题、Skills、Commands、Roles 或 Workflows。

## 目录结构

```text
oh-my-kettu/
├── README.md
└── themes/
    └── line-puppy-sketch/     # 线条小狗 · 极简线稿 (Format 2, v1.1.1)
        ├── theme.json
        ├── theme.css
        └── assets/
```

> 每个主题子目录下只保留 `theme.json`、`theme.css` 与 `assets/`，以符合 Kettu 第 2 版主题包的校验要求。

## 当前主题

| 主题目录 | 名称 | 版本 | 说明 |
| --- | --- | --- | --- |
| `themes/line-puppy-sketch` | 线条小狗 · 极简线稿 | `1.1.1` | 极简粗线条手绘风，浅色 / 深色双模式，含 2K 背景图、1080p 静音循环动态壁纸、自定义图标、TextMate 配色与 7 项声明式选项。 |

> **素材版权提示**：`themes/line-puppy-sketch/assets/` 中的壁纸、动效与应用图标包含线条小狗（Moonlab Studio）角色形象素材，**仅限个人本地自用**。如果要推送到 GitHub，请将仓库设为 **Private（私有）**，也不要把含版权角色素材的主题公开提交到 Kettu 市场。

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

# AstrBot Galgame 角色生日查询

基于 AstrBot 的 QQ / OneBot 插件，用于查询 Galgame 角色生日。

## 功能

- 查询今日生日角色
- 查询指定日期生日角色
- 查询指定角色生日
- 支持日文名、中文名、罗马音搜索
- 支持角色图片输出
- 同名同生日角色合并展示，并保留多作品与多张图片

## 安装

将本仓库放入 AstrBot 插件目录：

```bash
cd AstrBot/data/plugins
git clone https://github.com/ckur39/astrbot_plugin_gal_birthday.git
```

然后重启 AstrBot，或在 AstrBot WebUI 中重载插件。

依赖会从 `requirements.txt` 安装。若没有自动安装，可手动执行：

```bash
pip install -r requirements.txt
```

## 使用方法

| 指令示例 | 说明 |
| --- | --- |
| `/今日生日` | 查询并展示所有当天生日的角色信息 |
| `/生日 xx-xx` | 查询并展示所有生日在`xx-xx`的角色信息 |
| `/查角色 name` | 查询并展示所有名字含`name`的角色信息 |
```text
/今日生日

/生日 2-22

/查角色 クロ
/查角色 小黑
/查角色 kuro
```
## 输出示例

```text
name：クロ
chinese_name：小黑
生日：02-22
出自：
さくら、もゆ。-as the Night's, Reincarnation-
```
注：由于数据里中文名较少，查不到可以多用日文或罗马音查找

## birthday.json 格式

插件默认读取同目录下的 `birthday.json`。

```json
[
  {
    "name": "小町 つぐみ",
    "chinese_name": "小町 鸫",
    "birthday": "07-05",
    "game": "Ever17",
    "image": "archive/main/ae/ae75127e45c840f2991fdad0fc1b39b8.jpg"
  }
]
```

字段说明：

| 字段 | 说明 |
| --- | --- |
| `name` | 角色原名 |
| `chinese_name` | 中文名，没有可填 `null` |
| `birthday` | 生日，格式为 `MM-DD` |
| `game` | 角色出自作品 |
| `image` | 图片路径或完整图片链接 |

## 数据来源与声明

本项目的 `birthday.json` 由月幕 Galgame 的公开档案数据 / 开放 API 数据整理而来。

本项目声明：

- 本项目为第三方 AstrBot 插件，不是月幕 Galgame 官方项目。
- 本项目不与月幕 Galgame 存在合作、授权、认可或背书关系。
- 本项目仅用于学习、整理、检索与非商业用途。
- 角色资料、作品信息、图片等数据版权归原作品、权利方及相关数据来源所有。
- 若公开分发包含 `birthday.json`，请保留本数据来源说明。

相关来源：

- 月幕 Galgame 开放 API 文档：https://www.ymgal.games/developer
- 月幕开发者文档仓库：https://github.com/ymgal/docs

## 同名角色处理

合并规则：

```text
同 name + 同 chinese_name + 同 birthday：合并展示
同 name 但 birthday 不同：分开展示
同 name 但 chinese_name 不同：分开展示
```

合并后会展示多个作品来源，并最多展示 3 张不同图片。可在 `main.py` 中修改：

```python
MAX_IMAGES_PER_CHAR = 3
```

## 项目结构

```text
astrbot_plugin_gal_birthday/
├── main.py
├── birthday.json
├── birthday.example.json
├── metadata.yaml
├── requirements.txt
├── _conf_schema.json
├── README.md
├── DATA_SOURCE.md
├── LICENSE
├── CHANGELOG.md
└── .gitignore
```

## License

本项目代码使用 MIT License。

数据来源部分请遵守月幕 Galgame 官方开发者须知及相关数据来源要求。

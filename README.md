# 半亩方塘

几米宋主理的兴趣社区，网站见 [community.jimmysong.io](https://community.jimmysong.io/)。

## 本地运行

在源码根目录使用 Hugo extended 0.165.0 和 Python 3.10 或更新版本。每次使用新目录。

```sh
output=$(mktemp -d)
hugo --panicOnWarning --destination "$output"
python3 scripts/offline.py "$output" "$output-offline"
python3 scripts/serve.py "$output"
```

打开终端打印的回环地址，按 Ctrl+C 停止。离线浏览可打开生成的离线目录中的 index.html。默认构建关闭索引和统计。仅在正式站点叠加 discovery.yaml 与 pages.yaml。使用 Python 运行 python3 tests/site.py，使用 Node.js 22 或更新版本运行 node tests/analytics.mjs，可离线核对页面和统计边界。

首页和内页模板在 layouts，站点信息在 data/community.yaml，颜色在 data/colors.json。试验田使用 content/fields 下的页面包，项目标识由 logo 字段选择，缺省显示标题首字。Orca 是非官方用户交流主题。更换域名、文章或资源时须一并审阅模板内的地址校验和离线清单。

## 许可范围

[Apache License 2.0](LICENSE) 仅适用于自有程序代码，具体范围见 [NOTICE](NOTICE)。文章、编辑数据、标志、品牌、插画、图标、角色和第三方商标的权利归各自权利人。复用代码时请替换站点内容和品牌素材，另行确认所需授权。

桔桔和嘎嘎的四张 WebP 及站点品牌素材由各权利人保留权利。Orca 图标取自 macOS 版 Orca 1.4.328，GitHub 标志用于项目源码入口。两者仅用于识别对应产品，不表示官方认可或合作。

# 文武源（bin）

基于 GitHub Pages 的静态 APT 越狱软件源，兼容 Sileo / Zebra / Cydia。

- 源地址：`https://1435577044.github.io/bin/`
- 仓库名：`bin`
- 显示名称：文武源

## 目录说明

- `debs/`：存放所有 `.deb` 安装包。新版本发布后旧版本不要删除，便于回退。
- `Packages` / `Packages.gz` / `Packages.xz`：由 `make_repo.py` 生成的包索引。
- `Release`：源元信息及索引文件哈希；`Architectures` 覆盖 `iphoneos-arm64e`、`iphoneos-arm64`、`iphoneos-arm`。
- `index.html`：落地页，提供一键添加和手动添加说明。
- `.nojekyll`：阻止 Jekyll 处理，确保索引文件原样发布。
- `.gitattributes`：避免换行符转换导致哈希不匹配。

## 发布新版本

1. 用 Theos 编译出 `.deb`，确认 `control` 中的 `Architecture` 与目标越狱环境一致。
2. 把 `.deb` 复制进 `debs/`。
3. 重新生成索引：

   ```bash
   python3 make_repo.py --dir .
   ```

4. 提交并推送：

   ```bash
   git add -A
   git commit -m "repo: 发布新版本"
   git push origin main
   ```

5. 等待 GitHub Pages 更新（通常 30–60 秒），在真机包管理器中刷新源并安装。

## 自检

```bash
curl -s https://1435577044.github.io/bin/Release
curl -s https://1435577044.github.io/bin/Packages | grep -E '^(Package|Version|Filename):'
```

## 说明

请只在你拥有或明确授权的设备上使用；越狱可能导致设备失去保修，发布软件需遵守当地法律与相关协议。

# エージェント向け指示

プルリクエストを作成するときは、[CONTRIBUTING.md](CONTRIBUTING.md) を参照し、それに従う。

## 機械チェック

| 制約 | 検査 |
| --- | --- |
| `@State` は `@State(initialValue:)` と書く | `python3 -m unittest discover -s Tests/Checks -v` |
| バンドル ID は `Resources/Info.plist` の `CFBundleIdentifier` と揃える | `python3 -m unittest discover -s Tests/Checks -v` |
| パイプの読み手に `grep -q` を書かない。`grep ... >/dev/null` と書く | `python3 -m unittest discover -s Tests/Checks -v` |

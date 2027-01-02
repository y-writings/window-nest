# WindowNest

WindowNest は、起動中のアプリとそのウインドウをキーボードで選ぶ macOS ウインドウスイッチャーです。ウインドウが1つのアプリはアプリの確定時に直接前面化し、複数あるアプリは次の一覧でウインドウを選んで前面化します。矢印キーでアプリを選択しただけでは、前面アプリを変更しません。

## 動作環境

- macOS 14 Sonoma 以降（`SCScreenshotManager` を使用するため）
- ソースビルド時は Swift 6.0 以降 / Xcode 16 以降（完全版 Xcode を推奨）
- Accessibility（アクセシビリティ）権限
- Screen & System Audio Recording（画面収録）権限（サムネイル表示用）

初期検証対象は macOS 27.0.1 です。CI 環境は macOS 実機ではないため、実際のウインドウ列挙・キャプチャ・前面化については下記の実機確認手順を実施してください。

## Homebrew

このリポジトリを Homebrew の tap として追加し、Cask からインストールできます。
リポジトリ名が `homebrew-` で始まらないため、tap するときに URL を指定します。
Cask は Developer ID で署名・Apple で公証した universal アプリ（Apple Silicon / Intel）を
既定で `/Applications/WindowNest.app` に配置します。ソースビルドは不要です。
Homebrew 6.0 以降が必要です。

Cask は、対象タグの **Release macOS app** が成功し、生成された Cask 更新 PR が
マージされたあとに利用できます。初回公開に必要な設定は「署名済み Cask の公開」を参照してください。
公開前は下記のソースビルド用 Formula を利用できます。

公式以外の tap は信頼が必要です。tap 全体ではなく、インストールする Cask だけを信頼します。

```bash
brew tap yororaji/window-nest https://github.com/yororaji/window-nest
brew trust --cask yororaji/window-nest/window-nest
brew install --cask window-nest
```

URL 付きの `brew tap` は省略できません。省略すると `yororaji/homebrew-window-nest` を探しにいきます。
**`--cask` を省略すると、同名のソースビルド用 Formula が選ばれます。**
更新は `brew upgrade --cask window-nest` です。

### ナイトリー

ナイトリーの Cask は `window-nest-nightly` です。
`nightly-YYYY.MM.DD` または `nightly-YYYY.MM.DD-suffix` タグの署名・公証済みアプリを
`/Applications/WindowNest.app` に配置します。`main` の先端そのものではありません。
信頼は Cask ごとに必要です。

```bash
brew tap yororaji/window-nest https://github.com/yororaji/window-nest
brew trust --cask yororaji/window-nest/window-nest-nightly
brew install --cask window-nest-nightly
```

更新は `brew upgrade --cask window-nest-nightly` です。
安定版とナイトリーは同じアプリと `window-nest` コマンドを配置するため、同時にはインストールできません。
切り替えるときはアプリを終了し、入っている方を `brew uninstall --cask` してから入れます。

### Formula 版から Cask 版への移行

以前の `brew install window-nest-nightly` は Formula 版です。
`brew upgrade` だけでは Cask 版へ切り替わらず、`/Applications` にも配置されません。
先に Cask が公開済みであることを確認します。

```bash
brew update
brew info --cask yororaji/window-nest/window-nest-nightly
```

Cask の情報が表示されたら、メニューバーの **Quit WindowNest** から終了し、次を実行します。
安定版から移行する場合は、コマンドの `window-nest-nightly` を `window-nest` に置き換えます。

```bash
brew uninstall --formula window-nest-nightly
brew trust --cask yororaji/window-nest/window-nest-nightly
brew install --cask window-nest-nightly
```

通常のアンインストールでは保存設定を削除しません。移行後は `/Applications/WindowNest.app` に
アクセシビリティと画面収録を許可し直してください。

### 起動と権限

安定版・ナイトリーとも起動コマンドは同じです。`window-nest` はメニューバーアプリを開いてすぐに戻ります。

```bash
window-nest
open /Applications/WindowNest.app
```

初回は「権限設定」のとおり、アクセシビリティと画面収録を許可してください。
システム設定の一覧に無い場合は、**＋** から `/Applications/WindowNest.app` を追加します。
`--appdir` で配置先を指定した場合は、その場所のアプリを開き、許可してください。

### ソースビルド用 Formula

署名済み Cask と別に、Swift 6.0 / Xcode 16 以降でソースからビルドする Formula も残しています。
安定版は `weekly-2026.10.26`、ナイトリーは Nightly が更新するタグをビルドします。

```bash
brew tap yororaji/window-nest https://github.com/yororaji/window-nest
brew trust --formula yororaji/window-nest/window-nest-nightly
brew install --formula window-nest-nightly
```

安定版は `window-nest-nightly` を `window-nest` に置き換えます。
`main` をその場でビルドする場合は `brew install --HEAD yororaji/window-nest/window-nest` です。
Formula 同士、または Cask と同時にはインストールせず、先にインストール済みの方をアンインストールしてください。
Formula の起動コマンドも `window-nest` ですが、アプリの場所は次です。`/Applications` には配置しません。

```text
$(brew --prefix)/opt/window-nest-nightly/WindowNest.app
```

安定版は `opt/window-nest` です。権限を追加するときは `⌘⇧G` でこの場所を入力できます。
Formula はアドホック署名のため、`brew upgrade --formula` のあと権限が効かなくなった場合は、
「権限設定」の `tccutil reset` 手順で、このバンドルを許可し直してください。

### 署名済み Cask の公開

配布を有効にするには、リポジトリの Actions Secrets に次を登録します。

- `MACOS_CERTIFICATE_BASE64`: Developer ID Application 証明書と秘密鍵を含む
  `.p12` の Base64
- `MACOS_CERTIFICATE_PASSWORD`: `.p12` のパスワード
- `MACOS_SIGN_IDENTITY`: Developer ID Application の署名 ID
- `APPLE_ID`: 公証に使う Apple ID
- `APPLE_TEAM_ID`: Apple Developer の Team ID
- `APPLE_APP_PASSWORD`: 公証用のアプリ用パスワード

Cask 更新 PR は、既存の PR Creator / Approver GitHub App の設定を使用します。
**Release macOS app** を手動実行し、既存の `weekly-YYYY.MM.DD` または
`nightly-YYYY.MM.DD[-suffix]` タグを指定すると、そのコミットをテスト・universal ビルドし、
Developer ID 署名・公証後の ZIP を GitHub Release に公開します。
nightly は pre-release とし、安定版の Latest を置き換えません。

公開 ZIP から SHA256 を計算し、`Casks/window-nest.rb` または
`Casks/window-nest-nightly.rb` の更新 PR を作成し、自動マージを有効にします。
PR のブランチはチャネルごとに分けます。
再実行では既存 ZIP を再利用し、公開済みアーカイブは上書きしません。
公開途中で失敗した場合も、同じタグで **Release macOS app** を再実行できます。

Nightly は毎日 15:00 UTC（日本時間 0:00）に、前回のタグから `Sources/`、`Package.swift`、
`Package.resolved`、`Resources/` に変更があるときだけテスト・ビルド・タグ作成・Formula 更新を実行し、
続けて同じタグを **Release macOS app** に渡します。
初回はアプリの変更がないとスキップするため、設定後に既存タグ（例: `nightly-2026.11.05`）で
**Release macOS app** を手動実行してください。

Nightly の手動実行は `force` が既定 true で、同じコミットのタグがあれば再利用して公開処理を呼びます。
`force=false` は定期実行と同じ変更判定です。同日に別のコミットを出す場合は、
`calver_date` に `YYYY.MM.DD-suffix` を指定します。
weekly タグの作成は **Release macOS app** を自動起動します。

新しい `weekly-*` タグを安定版にするには、`Formula/window-nest.rb` の `url` と `sha256` を、
そのタグの GitHub アーカイブに更新します。これはソースビルド用 Formula のみの操作です。

## ビルドと起動

macOS の Swift / Xcode ツールチェーンを使用します。初回のアプリ作成前に `mise install python` を実行してください。mise が固定する Python 3.12.14 を署名設定の読み取りに使います。
ソースからビルドする際は、SwiftPM が GitHub から固定リビジョンの
[Telemetry SDK](https://github.com/yororaji/telemetry) を取得します。

macOS 27 SDK では SwiftUI の `@State` に同名のマクロが追加されています。WindowNest は
`State` の property wrapper initializer を明示しているため、`SwiftUIMacros` を含まない
Command Line Tools だけの環境でも通常のビルドと app bundle の作成ができます。

```bash
xcode-select -p
mise install python
mise run build
mise run app
```

`external macro implementation type 'SwiftUIMacros.StateMacro' could not be found`
が表示される場合は、
この対応を含む最新版であることを確認してください。別のソースや依存パッケージで同じエラーが出る場合は、
完全版 Xcode をインストールし、使用する Developer Directory を切り替えます。

```bash
sudo xcode-select --switch /Applications/Xcode.app/Contents/Developer
xcode-select -p
xcrun swift --version
mise run build
```

`xcode-select -p` が `/Library/Developer/CommandLineTools` を示す場合は Command Line Tools、
`/Applications/Xcode.app/Contents/Developer` を示す場合は完全版 Xcode が選択されています。
Xcode の配置先が異なる場合は、実際の `.app/Contents/Developer` を指定してください。

```bash
mise run app
open .build/WindowNest.app
```

| コマンド             | 内容                                             |
| -------------------- | ------------------------------------------------ |
| `mise run build`     | 開発用ビルド（`make build`）                     |
| `mise run test`      | 自動テスト（`make test`）                        |
| `mise run app`       | Release ビルドと `.app` 作成・署名（macOS）      |
| `mise run clean`     | ホストのビルド生成物を削除（`make clean`）       |
| `mise run uninstall` | 手動ビルド版の `.app` を削除（`make uninstall`） |

mise がない場合は、従来どおり `make build` / `make test` / `make app` を利用できます。共有署名設定を読む `make app` には Python 3.11 以上を PATH に用意してください。
タスク実行時のツール自動インストールは無効にしています。共通の lint ツールが必要な場合は、明示的に `mise install` を実行してください。

初回起動後、メニューバーの重なった四角形アイコンから WindowNest を表示できます。

### 手動ビルド版のアンインストール

`make app` / `mise run app` で作成した `.build/WindowNest.app` は、次の手順で削除できます。

1. メニューバーの **Quit WindowNest** からアプリを終了します。
2. **保存設定と権限も消す場合だけ**、アプリを削除する前に次を実行します。設定や許可を残したい場合は、この手順を省略してください。

   ```bash
   # アクセシビリティ・画面収録の許可をリセット
   tccutil reset Accessibility dev.ywritings.WindowNest
   tccutil reset ScreenCapture dev.ywritings.WindowNest

   # ショートカットなどの保存設定を削除
   defaults delete dev.ywritings.WindowNest
   ```

   設定を保存していない場合、`defaults delete` は対象のドメインが存在しない旨を表示します。その場合は設定の削除は不要です。

3. リポジトリのルートで次を実行します。

   ```bash
   mise run uninstall
   ```

   mise がない場合は `make uninstall` を実行してください。
   このコマンドは `.build/WindowNest.app` だけを削除し、保存設定・権限・その他のビルド生成物は残します。

`/Applications` などへ自分でコピーした `WindowNest.app` があれば、そのコピーも削除してください。
ログイン項目に手動登録していた場合は、その登録も解除します。

ビルド生成物をまとめて削除する場合は、手順3の代わりにリポジトリのルートで次を実行します。

```bash
rm -rf .build
```

`mise run clean` / `make clean` だけでは、保存設定や macOS の権限は削除されません。

## Docker での開発

Docker と Docker Compose を起動しておけば、ホストに Swift を追加せずに共通ロジックを開発・テストできます。
公式の Swift 6.0.3 イメージを digest で固定しています。Apple Silicon / Intel の両方に対応します。

```bash
mise run docker:build
mise run docker:test
mise run docker:shell
```

各タスクは必要なイメージをビルドし、終了時にコンテナを削除します。
ソースはホストのエディタで編集してください。`Package.swift`、`Package.resolved`、`Sources/`、`Tests/` を
読み取り専用でマウントするため、変更はコンテナ内にも反映されます。
ビルド生成物とキャッシュは Docker の名前付き volume に保存し、ホストの `.build/` や Swift キャッシュとは共有しません。
シェル内では `swift build` / `swift test` を実行できます。

mise を使わずに実行することもできます。

```bash
docker compose run --build --rm dev swift build
docker compose run --build --rm dev swift test
docker compose run --build --rm dev bash
```

ビルド生成物・キャッシュとプロジェクトのコンテナを削除するには、`mise run docker:clean` を実行します。
mise がない場合は `docker compose down --volumes` で削除できます。

Docker 内で検証できるのは Linux 対応部分です。macOS 固有の UI、ウインドウ操作、画面収録はコンパイル・実行されません。
`.app` の作成・署名と実機確認には、macOS 上のツールチェーンを使用してください。

## 権限設定

初回表示時の案内に従い、**システム設定 → プライバシーとセキュリティ**で次を許可します。

1. **アクセシビリティ**: ウインドウを列挙し、選択したウインドウを前面化するために必要です。
2. **画面収録とシステムオーディオ録音**: 静止画サムネイルの取得に必要です。
3. 設定後に WindowNest を終了し、もう一度起動します。

権限がない場合、一覧上に現在の不足権限と設定方法を表示します。サムネイルだけを取得できない場合も、タイトルと代替画像からウインドウを選択できます。

### 許可済みでも「Permissions Required」が表示される場合

`CODE_SIGN_IDENTITY` を設定していない場合、`make app` / `mise run app` はアドホック署名を使います。
コードの変更後に再ビルドすると署名の識別情報が変わり、システム設定のスイッチが ON でも、以前のビルドへの許可が現在のアプリに適用されない場合があります。
この状態は再起動だけでは解消しません。
[Apple による説明](https://developer.apple.com/forums/thread/819406)も参照してください。

設定画面での OFF / ON や削除・再追加でも直らない場合は、次の手順で古い権限登録をリセットします。

1. メニューバーの **Quit WindowNest** からアプリを終了します。
2. ターミナルで次の2つのコマンドを実行します。WindowNest のアクセシビリティと画面収録の許可だけをリセットします。

   ```bash
   tccutil reset Accessibility dev.ywritings.WindowNest
   tccutil reset ScreenCapture dev.ywritings.WindowNest
   ```

   **両方のコマンドで `Successfully reset` と表示されたことを確認してください。**

3. **システム設定 → プライバシーとセキュリティ**を開き、
   **アクセシビリティ** と **画面収録とシステムオーディオ録音** の両方で WindowNest を許可し直します。
   macOS のバージョンによっては、アクセシビリティは **Device Control and Data Access** と表示されます。
   一覧にない場合は **＋** ボタンから、現在ビルドした `.build/WindowNest.app` を追加します。
   ファイル選択画面で **⌘⇧G** を押すと、アプリの場所を入力できます。
4. 再ビルドせず、許可した `.build/WindowNest.app` を起動し直し、アプリ一覧が表示されることを確認します。

`No such bundle identifier` と表示された場合は、入力した ID が `dev.ywritings.WindowNest` と一致しているか確認してください。
末尾の `t` まで含めて入力する必要があります。

### 再ビルド後も権限を維持する署名

Apple Development 証明書（Personal Team の証明書を含む）を用意し、毎回同じ証明書を使ってビルドしてください。利用可能な証明書は次のコマンドで確認できます。

```bash
security find-identity -v -p codesigning
```

#### 署名設定の読み込みと移行

`mise run app` と `make app` は、次のファイルがあれば、そこにある証明書名または SHA-1 を自動で使います。
環境変数で保存場所を指定する必要はありません。

```text
$HOME/.config/yororaji/infra-config-private/window-nest/config.toml
```

設定リポジトリは Window Nest の外に配置し、書き込み権限を信頼できる人に限定してください。
移行時は所有者が既存の `.mise/config.local.toml` から非秘密の識別子だけを次の形式で移します。
秘密鍵、パスワード、証明書ファイルは置きません。

```toml
[env]
CODE_SIGN_IDENTITY = "Example Development Identity"
```

このファイルの読み込みには Python 3.11 以上を使います。TOML はデータとして読み、mise の信頼設定は不要です。
ローカル設定、シェル、make の引数に異なる値があっても、署名には共有ファイルの値だけを使います。
アドホック署名を選ぶ場合は空文字列を指定します。読み取りエラー、キーの欠落、余分な設定、形式の誤りがあれば、
古い値には戻らずビルド前に停止します。

共有ファイルがない場合に限り、従来どおり mise が読み込む `.mise/config.local.toml` やシェルの
`CODE_SIGN_IDENTITY` を使います。未設定ならアドホック署名です。mise を使わずに指定する例を示します。

```bash
make app CODE_SIGN_IDENTITY="<証明書名または SHA-1>"
```

移行動作だけを確認するには、次のテストを任意で実行できます。Python 3.11 以上と mise があれば、
一時ホームのサンプル設定で `mise run app` の切り替えと復元を検査します。実際の設定やキーチェーンには触れず、署名もしません。

```bash
mise exec -- python3 -B -m unittest discover -s Tests/Checks -p test_app_signing.py -v
```

移行後は所有者が不要になったローカル設定だけを削除します。戻すときは元の `.mise/config.local.toml` を必要に応じて復元し、
共有の `window-nest/config.toml` を標準の場所から一時的に退避してください。

初めて署名方法を切り替えるときだけ、上記の `tccutil reset` の手順で
アクセシビリティと画面収録の両方をリセットし、現在の `.build/WindowNest.app` を許可し直してください。
以後、同じ証明書で署名していれば、通常の再ビルドで許可を登録し直す必要はありません。
証明書がない場合も既定のアドホック署名でビルドできますが、コード変更後に再登録が必要になることがあります。
ビルド時にもこの注意を表示します。

Personal Team の証明書や更新後の証明書で許可が常に引き継がれるかは、
Apple の公開資料では明文化されていません。
また、macOS 15 以降で画面収録について定期的に表示される再確認は別の仕組みであり、
この署名設定では抑止できません。

## 基本操作

既定のグローバルショートカットは **⌘⌥W** です。メニューバーの **Settings…** でキーと修飾キーを選び、**Apply** を押すと、組み合わせ全体を検証して保存・反映します。

追加の移動キーがない場合、Applications 画面を開くと検索欄へ自動的にフォーカスし、表示名を入力して現在の候補を絞り込めます。
既定の **Fuzzy** は文字が同じ順序で現れる名前に一致するため、`pass` で `1Password` を検索できます。
**Prefix** は名前の先頭からだけ一致するため、`pass` では `1Password` に一致せず、`1pa` なら一致します。
大文字小文字は区別しません。

検索方式は **Settings… → Application search** で Fuzzy / Prefix を切り替えられます。
変更はすぐに反映され、アプリを再起動しても保持されます。
検索文字列はウインドウ一覧から戻ったときは保持され、WindowNest のパネルを閉じて開き直すとクリアされます。

| 操作                                        | キー            |
| ------------------------------------------- | --------------- |
| WindowNest を開く                           | ⌘⌥W（変更可能） |
| アプリアイコンを選ぶ                        | ← / →           |
| 選択中アイコンの直下にウインドウを表示する  | ↓（Vim では j） |
| そのウインドウ候補を移動する                | ↓ / ↑           |
| アプリ名を検索する                          | 文字入力        |
| アプリを確定する（1件なら直接前面化）       | Return          |
| 選択したアプリに通常終了を要求する          | ⌘Q              |
| 選択したアプリのウインドウ一覧を表示する    | ⌘Return         |
| ウインドウを前面化する                      | Return          |
| 選択したウインドウだけを閉じる              | ⌘W              |
| 表示番号のウインドウを直接確定する          | 1–9             |
| ウインドウ一覧から戻る / アプリ一覧を閉じる | Esc             |

アプリ一覧はアイコンだけの横一列です。パネルはアイコンがすべて収まる幅まで広がり、画面幅を超えるときはアイコンを縮めて、横スクロールせず右端まで見えるようにします。選択中のアイコンは枠と背景色で区別します。↓ を押すとアイコン列を表示したまま、そのアイコンの直下にそのアプリのウインドウがすべて縦に並びます。ウインドウが1件だけでも候補として表示します。もう一度 ↓ で次の候補、↑ で前の候補へ移動し、先頭で ↑ または Esc を押すとアイコン列に戻ります。左右の移動ではアイコンの選択が変わり、開いているウインドウ一覧はそのアイコンの下へ移ります。一覧を開いた状態の Return は選択中のウインドウを前面化します。一覧を開いていない Return は従来どおり、1件なら直接前面化し、複数なら横一列のウインドウ一覧を開きます。
Enter で開くウインドウ一覧は横一列のままです。画面に収まらない分は横スクロールし、左右キーでカード1枚ぶん移動すると選択したカードが見える位置まで自動スクロールします。この一覧では上下キーで選択は変わりません。

Settings の「Cursor movement」では左・右・一覧先頭・一覧末尾・ウインドウ表示の5種類に1打鍵または2打鍵を複数登録できます。
「Vim」で `h`/`l` を左右、`j` を ↓ と同じウインドウ表示、`0`/`gg` を一覧先頭、`$`/`G` を一覧末尾に一括設定し、
「Standard」で追加キーをすべて削除します。矢印キーは常に利用できます。
一覧先頭・末尾はスクロール範囲を含む一覧全体の端へ移動します。アイコン直下のウインドウを開いているときは、アプリの端へ移動します。移動だけではウインドウを前面化しません。
以前の設定にある上下移動は読み込み時に除外し、行頭・行末のキーは一覧先頭・末尾へ引き継ぎます。

追加の移動キーが1つでも設定されている場合、Applications は一覧操作から始まります。
`/` または `⌘F` で検索欄へ移り（検索欄のクリックも可）、入力中の `Esc` で検索語と選択を
保ったまま一覧操作へ戻ります。一覧操作中の `Esc` はパネルを閉じます。Standard（追加キーなし）は
従来どおり検索欄から始まり、`Esc` で閉じます。

検索欄にフォーカスがある間は、文字入力と編集操作を優先してカスタム移動キーを一時的に無効にします。
左右上下の矢印と Return は引き続き一覧操作に使えますが、IME 変換中は Esc と Return を含めて変換操作を優先します。
Applications の一覧では検索への導線を保証するため `/` と `⌘F` が移動割り当てより優先されます。
同じキーを既に割り当てていても設定は削除されず、Windows の一覧ではその移動割り当てを利用できます。
画面遷移、検索への出入り、再表示時には `gg` などの入力途中のキー列を破棄します。

⌘Q は Applications で選択した実行インスタンスへ通常終了を要求します。同じ bundle identifier の別インスタンスを終了したり、強制終了したりはしません。
⌘Return はウインドウが1枚だけでも nest を明示的に開くため、そこで ⌘W を押すとその1枚だけに閉じる操作を要求できます。
終了・閉じる操作では、保存確認を操作できるよう WindowNest のパネルを一時的に隠します。対象の終了またはウインドウの消滅を最大30秒待ち、確認できれば一覧を再取得してパネルへ戻るため、続けて別の対象を選択できます。保存確認中やキャンセル後など確認できない場合は隠れたままですが、ショートカットで選択状態を保って戻れます。
これらの要求はキーリピートでは実行せず、応答待ちにも自動再送しません。ウインドウを閉じるには Accessibility 権限が必要ですが、閉じる操作自体には画面収録権限は不要です。

2打鍵は1秒以内に独立して押してください。修飾キーは厳密に区別され、
予約済みの上下左右の矢印、Return、Esc、1–9、⌘Q、⌘W、⌘Return や呼び出し用グローバルショートカットと競合する登録は保存されません。
今回の対応範囲は移動のみで、Emacs プリセット、Vim のモード・カウント・編集操作、確定・戻る操作の変更は含みません。

起動時とキーボード配列の変更時にも競合を確認します。保存済みの移動キーに新たな競合が生じた場合は、設定画面に警告を表示して該当する組み合わせだけを一時的に無効にします。保存内容は変更せず、競合がなくなると自動で復帰します。配列を読み取れない間は追加の移動キーを一時的に無効にし、標準の矢印キーなどは引き続き使えます。

ウインドウが選択中に閉じた場合は、前面化直前に同じプロセス ID と CGWindow ID が存在するか再確認します。存在しなければ別のウインドウを開かず、一覧を更新します。

## テレメトリ

テレメトリは既定でオフです。Release 版の `WindowNest.app` で
**Settings… → Telemetry → Share usage events** をオンにすると、
アプリは `127.0.0.1:17483` の Collector にイベントを送ります。
PostHog への転送は Collector が行います。
デバッグビルドとテストからは送信しません。

既存環境の移行は Mac の所有者がローカルで行います。

1. [telemetry #8](https://github.com/yororaji/telemetry/pull/8) と WindowNest の
   対応変更が両方マージされてから、両リポジトリを更新します。
2. WindowNest を終了し、設定の編集を止めます。
   [Collector の移行手順](https://github.com/yororaji/telemetry/blob/main/docs/architecture.md)に沿って
   ロード状態を記録し、telemetry のルートで `mise run migrate-token` を実行します。
   `posthog-token` と `collector.json` が `~/.config/yororaji/telemetry/` に移り、
   実行ファイルと SQLite キューは Application Support に残ります。
3. 移行先のファイルと権限を確認し、ロード状態が移行前と同じことを確かめます。
   移行や確認に失敗した場合はここで中断します。成功したら WindowNest のルートで
   `make app` を実行し、`.build/WindowNest.app` を再インストールして起動します。

旧版は移行後の設定を読めません。新版は旧パス
`~/Library/Application Support/telemetry/collector.json` を参照しません。
有効化時に新しい設定がない場合や仮名 ID を読み取れない場合は送信を開始しません。
設定を修正したら、テレメトリをオンにし直してください。

新規セットアップの手順は次のとおりです。

1. [Collector のセットアップ手順](https://github.com/yororaji/telemetry/blob/main/docs/architecture.md)に沿って、
   `~/.config/yororaji/telemetry/collector.json` に設定を保存します。
   `device_id` と `distinct_id` には仮名を使います。WindowNest はこのファイルから同じ仮名を読み取ります。
2. 次の `window-nest` 項目を既存の `apps` に加え、Collector を既定のポートで起動します。

   ```json
   {
     "window-nest": {
       "type": "gui",
       "labels": {
         "screen": ["switcher_panel"],
         "workflow": ["window_selection"]
       }
     }
   }
   ```

3. WindowNest のテレメトリをオンにします。起動イベントの確認にはアプリを再起動してください。
   PostHog を使わずに動作確認する場合は、既定ポートで稼働中の Collector を停止し、
   テスト用の SQLite ファイルを指定した `--queue-only` モードで確認します。

- `app_launched` はアプリ起動時に送ります。固有の属性はありません。
- `screen_viewed` は新しいパネルを表示したときに `screen=switcher_panel` を送ります。
- `workflow_completed` は選択したウインドウの前面化に成功したときに
  `workflow=window_selection` と確定から前面化までの `duration_ms` を送ります。

共通属性はアプリ ID・バージョン・種別、設定した仮名 ID、ランダムなセッション ID です。
対象のアプリ名、ウインドウのタイトル、検索語、入力キー、ウインドウの識別子は送信しません。
設定をオフにすると新規送信を停止します。すでに Collector が受理したイベントの扱いは
[Collector のプライバシー設定](https://github.com/yororaji/telemetry/blob/main/docs/privacy.md)を参照してください。
設定ファイルがない場合や Collector が停止している場合も、ウインドウ切り替えはそのまま使えます。

## 初期版の対応範囲と既知の制約

- 現在のデスクトップで画面上にある通常レイヤーのウインドウと、
  Accessibility API で最小化中と確認できたウインドウが対象です。
  全ウインドウを最小化したアプリも表示し、選択した最小化ウインドウは復帰して前面化します。
  WindowNest 自身、メニューバー常駐のみのプロセス、デスクトップ要素、
  最小化以外の非表示ウインドウは除外します。
- 別 Space、フルスクリーン、複数モニター固有の配置は初期版の保証対象外です。
- サムネイルはウインドウ一覧を開いた時の静止画です。動画のような常時更新はしません。最小化中はタイトルと代替画像で表示します。
- 公開 API の Accessibility API は CGWindow ID を直接公開しません。
  同一プロセス内で位置・サイズと取得可能なタイトルが一致し、CG と AX の両方向で候補が1つになる場合だけ前面化します。
  画面収録が未許可で CG のタイトルを取得できない場合は、位置・サイズから AX のタイトルを補います。
  同じ位置・サイズ・タイトルのウインドウなど、対応が曖昧な場合は前面化せず一覧を更新します。
- 標準のアプリケーション Exposé を変更するものではなく、独自パネルとして動作します。

## テストと実機確認

```bash
mise run test
```

macOS 27 SDK の Command Line Tools には Swift Testing の `TestingMacros` が含まれない構成があります。
その場合、通常ビルドの `SwiftUIMacros` 問題とは別に `mise run test` が失敗するため、上記の手順で
完全版 Xcode に切り替えて `mise run test` を実行してください。共通ロジックだけを確認する場合は
`mise run docker:test` も利用できますが、Docker では macOS 固有のターゲットと UI は検証されません。

自動テストは、アプリ単位のグループ、1件時の直接前面化と明示的な nest 表示、終了・個別閉鎖の対象選択、複数件時の2段階の状態遷移、矢印/数字選択、戻る操作、対象消失時の安全な選択更新、タイトルなし・取得不能時の位置照合、不一致・曖昧な候補の拒否、最小化ウインドウの追加と非表示の内部ウインドウの除外を検証します。

macOS 実機では次を確認してください。

1. ウインドウが1つのアプリと、複数ウインドウを持つアプリを開く。
2. 別アプリを操作中にグローバルショートカットを押す。
3. ウインドウが1つのアプリは、Return で一覧を挟まず直接前面化され、パネルが閉じることを確認する。
4. 複数ウインドウを持つアプリは Return 後にそのウインドウだけが表示され、左右の矢印＋Return、および 1–9 の表示番号で該当ウインドウが前面化されることを確認する。
5. Esc で1段戻り、もう一度 Esc で閉じることを確認する。
6. 選択中のウインドウを別の操作で閉じ、別ウインドウを誤って前面化せず一覧が更新されることを確認する。
7. ウインドウ確定前と Esc で閉じた後に、元のアプリが前面のままであることを確認する。
8. 画面収録が未許可でもタイトルと代替画像で選択でき、設定ボタンから画面収録の設定へ進めることを確認する。
9. Settings でショートカットを変更し、新しいキーで開けることと、Quit WindowNest で終了することを確認する。
10. Dia などの全ウインドウを最小化し、アプリが正しい件数で一覧に残り、確定すると選択したウインドウが復帰することを確認する。
11. 同じアプリで表示中と最小化中のウインドウを混在させ、選択した最小化ウインドウだけが復帰し、表示中のウインドウも引き続き選択できることを確認する。
12. アプリ一覧はアイコンだけで横一列に収まり、右端で切れたり横スクロールしたりしないこと、↓ または Vim の `j` で選択アイコンの直下に全ウインドウ（1件のアプリも含む）が出ること、↑ と Esc でアイコン列に戻れることを確認する。Enter で開くウインドウ一覧は従来どおり横スクロールし、上下キーでは選択が変わらないことを確認する。
13. アプリ一覧の末尾まで移動してから検索し、絞り込み結果の先頭カードが表示・選択されることを確認する。

## License

[MIT License](LICENSE)

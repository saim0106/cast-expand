# Cast Expand

複数人プロンプトのための「キャラ定義の代入」仕組み。**ComfyUI** と **Forge Neo** 両対応。

キャラを一度レコードとして定義しておけば、テンプレートは短く書けます：

```
@left = random(all)
@right = random(all)
{left.cast} {right.cast} headpat. The girl on the left raises her right arm and ...
```

展開は生成前に行われ、モデルが受け取るのは展開後の明示的な全文です。
書く側は短く、モデル側は正確に。

## 特徴

- キャラ定義（`cast.yaml`）: id ごとに `name` / `look`（見た目タグ塊）/ `height`（相対的な大きさを表す整数）。両環境で同じファイルを共有
- 位置（left / right / center）への固定割り当て、または `random(...)` によるランダム配役（**位置間で重複しない**）
- `{left.cast}` / `{left.name}` / `{left.look}` のフィールド参照
- `@if left.height > right.height ... @else ... @endif` の条件分岐（背が高い側だけ「屈む」文を出す、等）
- 依存ゼロ（Python 標準ライブラリのみ）
- `{a|b}` や `__wildcard__` は素通しされ、Forge Neo では sd-dynamic-prompts（導入＋有効化時）が後段で処理します（cast.yaml の look の中に書いても効きます）

## インストール

- **ComfyUI**: `comfyui/cast_prompt_node/` を `custom_nodes/` にコピーして再起動。「Cast Expand」ノードの出力を CLIPTextEncode へ（テキスト欄がソケットでなく欄として出る場合は、ノードを右クリックしてテキスト入力に変換）。既定の cast はノードの隣の `cast.yaml` で、編集は即時反映されます。
- **Forge Neo**: `forge-neo/` の3ファイルを `scripts/` にコピーして再起動。Script ドロップダウンで「Cast Expand」を選択。既定の cast はスクリプトの隣の `cast.yaml`。
- 両環境で同じ cast を使う場合は、両方の cast パスを同じファイルに向けてください。編集するのはインストール先のファイルです（`examples/` のコピーを直しても反映されません）。

## ドキュメント

検証700枚超で確立したプロンプトの型（House Style v2）の完全版マニュアルは
[docs/manual_ja.md](docs/manual_ja.md) にあります（記載例・Cast Expand の使い方・アンチパターン集・チェックリスト）。

英語の概要は [README.md](README.md) をご覧ください。

## 実例

同梱サンプル cast（騎士アリア height 4 × 魔法使いミオ height 2）と Cast Expand ノード自体で生成した例です（モデル: Nova Anime AM v8）。テンプレートと展開後プロンプトの全文は英語版 README の Examples 節にあります。

cast.yaml の基本形はこれだけです（`examples/cast.yaml` そのまま）:

```yaml
aria:
  name: "Aria the knight"
  look: "silver hair, long straight hair, blue eyes, white and gold armor, blue cape"
  height: 4
mio:
  name: "Mio the mage"
  look: "brown hair, shoulder-length wavy hair, green eyes, cream robe, wooden staff"
  height: 2
sana:
  name: "Sana the shrine maiden"
  look: "black hair, hime cut, red eyes, white and red shrine maiden outfit, long sleeves"
  height: 3
```

※ `height` は**相対的な背の高さを表す整数**です（大きいほど高い）。プロンプトには出力されず、`@if left.height > right.height` のような条件分岐専用です（例: 背の高い側だけ「屈んで手を伸ばす」文を出す）。尺度は任意で、キャラ間で揃っていれば何でも構いません（サンプルは 2〜4）。

![頭撫での例](examples/example_headpat.png)
![3人頭撫でチェーンの例](examples/example_chain.png)
![食べさせ合いの例](examples/example_feeding.png)

## ライセンス

MIT

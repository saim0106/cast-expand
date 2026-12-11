# 複数人プロンプト作成マニュアル（House Style v2）

対象モデル: Nova Anime AM v8（Anima系）／ Anima Base でも同傾向を確認済み
検証条件: 1344×768, er_sde/simple, 30 steps, CFG 4.5, 接頭辞 `masterpiece, best quality, score_7, safe,`
検証総数: 700枚超（2026-12-09〜12-11、単独採点・非盲検）

---

## 1. 型（プロンプトの並び）

```
[登場ブロック] キャラごとに「名前, 見た目タグ塊, 位置」（手書き形。Cast Expand の {pos.cast} 展開形は位置が先頭）
[錨タグ]      型のあるポーズは danbooru タグで固定（例: piggyback ride）
[動作文]      1動作1文・主語は位置・身体の使い方まで書く
[反応文]      その人の表情・反応は、その人の文の中で書く
[情景文]      場所・構図は最後に置く
```

- 動作文を**末尾に置かない**（弱まる＋役割反転が出る）。情景は最後でよい。
- 動作を先頭に持ってくる型も互角だが、基本は上の並び。

## 2. ルール集（実測根拠つき）

### 登場ブロック
- 1人1文で「位置＋名前＋見た目タグ塊」を書く（タグ並列だけだと結びつきが崩れる）。
- 名前はここだけに書く。動作文で名前を主語にすると役割反転が増える。
- 身長・年齢などの数値指定は書かない（絵の中に文字として漏れる）。高低差は "taller / shorter" の相対表現で。
- 表情を登場ブロックに入れない（配役が入れ替わる。実測 1/5・タグ形式 0/5）。

### 錨タグ
- 型のあるポーズ（おんぶ、膝枕など）は必ずタグで固定する。自然文だけのおんぶは 2/5、タグ併用で 5/5。
- タグは「キャラ＋型ポーズ」まで。それ以上（表情・構図・相互作用タグ）を足すと指定が薄まる。

### 動作文
- 主語は位置（the girl on the left / in the center / on the right）。受け手から文を始めない（行為者が入れ替わる）。
- **身体の使い方まで書く**：どちらの手か、接触点、姿勢、物の傾き。
  これが「食べさせる側／食べる側」の反転を解いた決定打（3/5 → 5/5）。
- 逆に「受け手の手を塞ぐ」指定は効かない（3/5）。縛るのではなく、行為者を積極的に指定する。
- 最小限の短文は崩壊する（0〜1/5）。短い＝きれい、ではない。

### 反応文・表情
- 表情は、その人の反応文の中で書く（実測 5/5）。タグや登場文に分離しない。
- 細部の描写（髪の揺れ等）は「今の動作をなぞる内容」だけ安全。新しい焦点物（滴、光の反射など）を足すと注意を奪われて精度が落ちる。

### その他
- 前後関係（後ろから抱く等）は、関係語だけでなく「見える結果」（前に倒れ込む等）を書くと通る。
- ローアングル指定は Anima Base では上下反転した（モデル依存の癖に注意）。

## 3. 記載例（検証で使った実文）

### 例A: おんぶ（⑦、5/5）
```
Hatsune Miku, hatsune miku, aqua hair, very long twintails, futuristic headset, grey sleeveless shirt, aqua necktie, black detached sleeves, pleated skirt, the girl on the left. Frieren, frieren, white hair, low twintails, pointy elf ears, white capelet with gold trim, black and white striped shirt, the girl on the right. piggyback ride, carrying a person on back. The girl on the left walks bent slightly forward under the weight, both of her hands hooked under the knees of the girl on her back, holding her legs up at either side of her waist. The girl on the right sits high on the carrier's back, her thighs resting over the carrier's forearms, her arms wrapped around the carrier's shoulders and her chin resting on one shoulder. They walk along a paved path in a park with green trees.
```
日本語訳（意味の確認用）:
「左の少女は重みで少し前かがみに歩き、両手を背中の少女の膝の下に回して、脚を腰の両側で持ち上げている。右の少女は担ぎ手の背の高い位置に座り、太ももを担ぎ手の前腕に乗せ、腕を担ぎ手の肩に回して顎を片方の肩に乗せている。2人は緑の木々のある公園の舗装された道を歩いている。」

### 例B: アイスを食べさせる（③、身体詳細版で 5/5）
```
（登場ブロックは例Aと同じ）The girl on the left holds her vanilla soft-serve cone in her right hand, her arm extended halfway toward the girl on the right, the cone tilted slightly upward. The girl on the right leans forward from the waist, her mouth open wide as she moves to bite the top of the soft serve, her eyes fixed on the cone. Their steps are mid-stride on a shopping street lined with cafe awnings.
```
日本語訳:
「左の少女は右手にバニラソフトクリームのコーンを持ち、右の少女の方へ腕を半分ほど伸ばしている。コーンは少し上向きに傾いている。右の少女は腰から前かがみになり、口を大きく開けてソフトクリームの先端にかぶりつこうとしている。視線はコーンに向けられている。2人はカフェの軒先が並ぶ商店街を歩いている途中である。」
（※この日本語文そのままでも生成できるかは §5 の検証結果を参照）

### 例C: 3人シーン（撫でる→驚く→見て笑う）（⑥、5/5）
```
（登場は左ミク／中央フリーレン／右フェルンの3人版）headpat. The girl on the left raises her right arm and rests her open palm flat on top of the head of the girl in the center, her fingers spread over the white hair, patting it in a gentle rhythm. The girl in the center flinches, her shoulders rising, her eyes wide and her mouth open in surprise, looking up at the hand above her. The girl on the right watches them, laughing with her right hand pressed over her mouth, her eyes narrowed shut.
```

## 4. Cast Expand の使い方

配役を変数化して、テンプレートを短く保つ仕組み。展開はモデル投入前に行われ、
モデルが受け取るのは展開後の全文（＝上の記載例と同じ形）。

### cast.yaml（キャラ定義）
書式はフラットな簡易YAML（`characters:` のような入れ子は不要）。height は相対的な大きさを表す整数（大きいほど背が高い）で、`@if` の比較に使う。同梱の `examples/cast.yaml`:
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

### テンプレート記法
- `@left = aria` … 位置にキャラを割り当て
- `@left = random(all)` … ランダム割り当て（固定割り当てとも、他の位置とも重複しない）
- `{left.cast}` … 「On the left, <名前>, <見た目>.」に展開
- `{left.name}` / `{left.look}` … 部分参照
- `@if left.height > right.height` … 高さの条件分岐（帰結文の出し分け用）
- `{a|b}` や `__wildcard__` は展開器を通り抜け、Forge Neo の dynamic prompts（導入＋有効化時）が後段で処理する
  （cast.yaml の look の中にワイルドカードを書いても効く。1枚ごとに抽選される）
- ※ `{pos.cast}` の展開形は「位置→名前→見た目」の順。手書きで「名前→見た目→位置」の順に書く形も検証済みで、どちらでも結びつきは保たれる

### 記載例: 頭撫でテンプレート（同梱の examples/headpat.tmpl、そのまま）
```
@left = random(all)
@right = random(all)
{left.cast} {right.cast} headpat. The girl on the left raises her right arm and rests her open palm flat on top of the head of the girl on the right, her fingers spread over the hair, patting it in a gentle rhythm.
@if left.height > right.height
The taller girl on the left bends slightly at the waist to reach down to the shorter girl's head.
@endif
The girl on the right flinches, her eyes wide and her mouth open in surprise, looking up at the hand above her.
```

### 環境ごとの使い方
- **Forge Neo（量産）**: Script ドロップダウンで「Cast Expand」を選択し、プロンプト欄にテンプレートを書く。
  Cast file の既定はスクリプトの隣の `cast.yaml`（UIで変更可）。展開は dynamic prompts より前に走るので併用可。
- **ComfyUI（検証）**: 「Cast Expand」ノードにテンプレートと cast ファイルを入れ、出力を CLIPTextEncode へ。
  ※ComfyUI では `__wildcard__` はそのままでは解決されない（dynamic prompts 系ノードを挟む必要あり）。

## 5. 日本語の自然文について（実測: 非推奨）

2026-12-11 に検証（③⑥各5枚、英語版 G3 と同じ内容を日本語化）:
- ③アイス: **0/5**。コーンも街並みも消え、2人の立ち絵だけになった
- ⑥頭撫で: 厳密 0/5。ただし撫でる動作自体は 5/5 で再現（反応・3人目・情景が脱落）
- ⑥が部分的に通ったのは、英語タグ `headpat.` の錨があったためとみられる

**結論: 動作・反応・情景の文は英語で書く。** 日本語は文の意味が大づかみにしか
伝わらず、細部の指定（身体の使い方、表情、情景）が落ちる。キャラ名やタグは
もともと英語なので、実務上も英語で統一するのが安全。

## 6. アンチパターン集

| やりがち | 結果 |
|---|---|
| タグだけで複数人を指定 | 結びつき崩壊（チェーン 0/5） |
| 動作文で名前を主語にする | 役割反転が増える |
| 受け手から文を始める | 受け手が行為者になる（1/5） |
| 表情をタグ／登場文に書く | 配役の入れ替わり（0〜1/5） |
| 動作文を最小限に削る | 人物消失・反転（0〜1/5） |
| 身長を数値で書く | 絵の中に文字が漏れる |
| 受け手の手を塞いで反転対策 | 効かない（3/5） |
| 細部描写で新しい物を足す | 焦点が移って精度低下 |

## 7. 新規シーンのチェックリスト

1. 登場は1人1文（位置＋名前＋見た目タグ）になっているか
2. 型ポーズには錨タグを付けたか
3. 動作文は位置主語・1動作1文・身体の使い方（手／接触点／姿勢）まで書いたか
4. 表情は各人の反応文の中にあるか
5. 情景文は最後か ／ 動作文が末尾に来ていないか
6. 数値指定・受け手先行・名前主語が混ざっていないか

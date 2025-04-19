# Python コーディングガイドライン

## 1. コードフォーマットと構造

### 1.1 インデンテーション

- タブを使用する
- コードブロックは一貫したインデンテーションを維持する

例:

```python
pythonCopydef example_function():
if True:
print("正しいインデンテーション")
for item in range(10):
print(item)
```

### 1.2 行の長さ

- 1 行は最大 150 文字以内に制限する
- 長い行は明示的な行継続（\）または括弧を使用して改行する

例:

```python
# 括弧を使用した改行
long_function_call(
argument1,
argument2,
argument3
)

# バックスラッシュを使用した改行

total = long_calculation_1 + \
 long_calculation_2 + \
 long_calculation_3
```

### 1.3 空白行

- 関数とクラスの定義の前後に 2 行の空白行を入れる
- メソッド定義の間に 1 行の空白行を入れる
- 論理的なセクションを分離するために空白行を使用する

例:

```python
class FirstClass:
"""最初のクラス"""
pass

class SecondClass:
"""2 番目のクラス"""
def first_method(self):
"""最初のメソッド"""
pass

    def second_method(self):
        """2番目のメソッド"""
        pass
```

## 2. 命名規則

### 2.1 変数と関数名

- スネークケース（lowercase\*with_underscores）を使用する
- アンダースコアで始まる変数は未使用変数として扱わない
- 意味のある、説明的な名前を選択する
- プライベート変数/メソッドは先頭にアンダースコア（\*）をつける

例:

```python
def calculate_total_price(items):
"""合計金額を計算する関数"""
    total = 0
    for item in items:
        total += item.price
        return total

class ShoppingCart:
    def **init**(self):
    self.\_items = [] # プライベート変数

        def _calculate_discount(self):
            """プライベートメソッド"""
            pass
```

### 2.2 クラス名

- キャメルケース（CamelCase）を使用する
- 名詞または名詞句を使用する

例:

```python
class ShoppingCartManager:
"""ショッピングカートを管理するクラス"""
pass

class PaymentProcessor:
"""支払い処理を行うクラス"""
pass
```

### 2.3 定数

- 大文字のスネークケース（UPPERCASE_WITH_UNDERSCORES）を使用する

例:

```python
MAX_CONNECTIONS = 10
DEFAULT_TIMEOUT = 30
API_BASE_URL = "https://api.example.com"
```

## 3. 型ヒンティングとアノテーション

### 3.1 関数と特殊メソッドの型アノテーション

- すべての関数に戻り値の型アノテーションを追加する
- 特殊メソッド（**init**など）にも戻り値の型アノテーションを追加する
- 型ヒンティングを使用して、データの型を明確にする

例:

```python
class Example:
def **init**(self) -> None:
"""初期化メソッド"""
pass

def process_data(data: list[str]) -> dict[str, int]:
"""データを処理する関数"""
return {}
```

## 4. ロギングとデバッグ

### 4.1 ログステートメント

- f-文字列を使用したログ出力は避ける
- 適切なログフォーマットを使用する

例:

```python
pythonCopyimport logging

def process_data(data): # 推奨: プレースホルダーを使用
logging.info("Processing data: %s", data)

    # 避けるべき方法
    # logging.info(f"Processing data: {data}")  # f-文字列は避ける
```

# サービスの自動検出用モジュール

# 自動で読み込むサービスのパス
SERVICES = [
    "src.services.article_collector.server",
    "src.services.nlp_processer.server",
    "src.services.exercise.server",  # Add the new exercise service
]

# 既にインポート済みのサービス(手動登録用)
IMPORTED_SERVICES = []

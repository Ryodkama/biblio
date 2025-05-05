import uuid
from collections.abc import AsyncGenerator, Generator
from datetime import UTC, datetime
from unittest.mock import AsyncMock, MagicMock

import pytest
from fastapi.testclient import TestClient
from pytest_mock import MockerFixture

from src.services.exercise.infrastructure.database.db import get_session
from src.services.exercise.infrastructure.repositories.exercise_repository import Exercise

# F401: ExerciseUnitOfWork は mocker.patch で文字列として参照するため、直接インポートは不要
# from src.services.exercise.infrastructure.repositories.unit_of_work import ExerciseUnitOfWork
from src.services.exercise.interfaces.api.v1.endpoints import public_router

# TestClientを作成
client = TestClient(public_router)
HTTP_STATUS_OK = 200
HTTP_STATUS_BAD_REQUEST = 400


# Exerciseエンティティのモックを作成するヘルパー関数
def create_mock_exercise(
    exercise_id: str | None = None,
    name: str = "Test Exercise",
    description: str | None = "A test description",
    duration: int = 30,
    created_at: datetime | None = None,
) -> Exercise:
    """Exerciseエンティティのモックを作成する"""
    if exercise_id is None:
        exercise_id = str(uuid.uuid4())
    if created_at is None:
        created_at = datetime.now(UTC)

    # MagicMockを使用して、属性アクセス可能なモックオブジェクトを作成
    mock_exercise = MagicMock(spec=Exercise)
    mock_exercise.id = exercise_id
    mock_exercise.name = name
    mock_exercise.description = description
    mock_exercise.duration = duration
    mock_exercise.created_at = created_at
    # Pydanticのfrom_ormメソッドが使用できるように__dict__属性を設定
    mock_exercise.__dict__ = {
        "id": exercise_id,
        "name": name,
        "description": description,
        "duration": duration,
        "created_at": created_at,
    }
    return mock_exercise


@pytest.fixture
def override_get_session() -> Generator[tuple[AsyncMock, MagicMock], None, None]:
    """データベースセッションの依存関係をオーバーライドするフィクスチャ"""
    mock_session = AsyncMock()
    # UnitOfWorkがセッションを取得する際にこのモックセッションを返すように設定
    mock_session_factory = MagicMock()
    mock_session_factory.return_value = mock_session

    # get_session依存関係がこのモックセッションを返すように設定
    async def _override_get_session() -> AsyncGenerator[AsyncMock, None]:
        yield mock_session

    # 依存関係をオーバーライド
    public_router.dependency_overrides[get_session] = _override_get_session

    yield mock_session, mock_session_factory

    # テスト後に依存関係のオーバーライドを解除
    public_router.dependency_overrides.clear()


# Unit of Workのモックを作成するフィクスチャ
@pytest.fixture
def mock_uow(mocker: MockerFixture, override_get_session: tuple[AsyncMock, MagicMock]) -> MagicMock:
    """モック化する Unit of Work フィクスチャ"""
    mock_session, mock_session_factory = override_get_session

    # ExerciseUnitOfWorkクラス自体をモック化
    mock_uow_class = mocker.patch(
        "src.services.exercise.interfaces.api.v1.endpoints.ExerciseUnitOfWork",
    )
    # モック化されたクラスのインスタンス(コンテキストマネージャ)をモック化
    mock_uow_instance = MagicMock()
    mock_uow_instance.__aenter__.return_value = mock_uow_instance  # async withに対応
    mock_uow_instance.__aexit__.return_value = None  # async withに対応

    # リポジトリのモックを作成
    mock_uow_instance.exercises = AsyncMock()

    # モック化されたExerciseUnitOfWorkクラスがインスタンス化されたときに、モックインスタンスを返すように設定
    mock_uow_class.return_value = mock_uow_instance

    # モックインスタンスを返す
    return mock_uow_instance


# POST /exercises のテスト
@pytest.mark.asyncio
async def test_create_exercise_success(mock_uow: MagicMock) -> None:
    """新しいエクササイズが正常に作成されることをテストする"""
    exercise_data = {"name": "Push-ups", "description": "Standard push-ups", "duration": 15}

    # find_by_nameがNoneを返すように設定(重複なし)
    mock_uow.exercises.find_by_name.return_value = None

    # Exerciseエンティティのaddメソッドが呼び出されたときに、引数として渡されたエンティティを保持するように設定
    added_exercise = None

    async def mock_add(exercise: Exercise) -> None:
        nonlocal added_exercise
        added_exercise = exercise

    mock_uow.exercises.add.side_effect = mock_add

    response = client.post("/exercises", json=exercise_data)
    if response.status_code != HTTP_STATUS_OK:
        msg = f"Expected status code 200, but got {response.status_code}"
        raise ValueError(msg)
    response_json = response.json()
    if response_json["name"] != exercise_data["name"]:
        msg = f"Expected name '{exercise_data['name']}', but got '{response_json['name']}'"
        raise ValueError(msg)
    if response_json["description"] != exercise_data["description"]:
        msg = f"Expected description '{exercise_data['description']}', but got '{response_json['description']}'"
        raise ValueError(msg)
    if response_json["duration"] != exercise_data["duration"]:
        msg = f"Expected duration {exercise_data['duration']}, got {response_json['duration']}"
        raise ValueError(msg)
    if "id" not in response_json:
        raise ValueError("Expected key 'id' in response_json")
    if "created_at" not in response_json:
        raise ValueError("Expected key 'created_at' in response_json")

    # Unit of Workのメソッドが適切に呼び出されたか確認
    mock_uow.exercises.find_by_name.assert_called_once_with(exercise_data["name"])
    mock_uow.exercises.add.assert_called_once()
    mock_uow.commit.assert_called_once()

    # addメソッドに渡されたエンティティが正しいか確認
    if added_exercise is None:
        raise ValueError("Exercise was not added")
    if added_exercise.name != exercise_data["name"]:
        msg = f"Expected name '{exercise_data['name']}', got '{added_exercise.name}'"
        raise ValueError(msg)
    if added_exercise.description != exercise_data["description"]:
        msg = f"Expected description '{exercise_data['description']}', got '{added_exercise.description}'"
        raise ValueError(msg)
    if added_exercise.duration != exercise_data["duration"]:
        msg = f"Expected duration {exercise_data['duration']}, got {added_exercise.duration}"
        raise ValueError(msg)


@pytest.mark.asyncio
async def test_create_exercise_duplicate_name(mock_uow: MagicMock) -> None:
    """同じ名前のエクササイズ作成時に400エラーが返されることをテストする"""
    exercise_data = {"name": "Push-ups", "description": "Standard push-ups", "duration": 15}

    # find_by_nameが既存のエクササイズを返すように設定(重複あり)
    mock_uow.exercises.find_by_name.return_value = create_mock_exercise(name=exercise_data["name"])

    response = client.post("/exercises", json=exercise_data)
    if response.status_code != HTTP_STATUS_BAD_REQUEST:
        msg = f"Expected status code 400, but got {response.status_code}"
        raise ValueError(msg)
    if response.json() != {"detail": "Exercise with this name already exists"}:
        msg = f"Expected detail 'Exercise with this name already exists', got {response.json()}"
        raise ValueError(msg)

    # Unit of Workのメソッドが適切に呼び出されたか確認
    mock_uow.exercises.find_by_name.assert_called_once_with(exercise_data["name"])
    mock_uow.exercises.add.assert_not_called()
    mock_uow.commit.assert_not_called()


# GET /exercises のテスト
@pytest.mark.asyncio
async def test_get_exercises_success(mock_uow: MagicMock) -> None:
    """エクササイズ一覧が正常に取得されることをテストする"""
    mock_exercises = [
        create_mock_exercise(name="Exercise 1", duration=10),
        create_mock_exercise(name="Exercise 2", duration=20),
    ]

    # find_allがモックのエクササイズリストを返すように設定
    mock_uow.exercises.find_all.return_value = mock_exercises

    response = client.get("/exercises")

    if response.status_code != HTTP_STATUS_OK:
        msg = f"Expected status code {HTTP_STATUS_OK}, but got {response.status_code}"
        raise ValueError(msg)
    response_json = response.json()
    assert len(response_json) == 2
    assert response_json[0]["name"] == "Exercise 1"
    assert response_json[1]["name"] == "Exercise 2"

    # Unit of Workのメソッドが適切に呼び出されたか確認
    mock_uow.exercises.find_all.assert_called_once_with(skip=0, limit=10)


@pytest.mark.asyncio
async def test_get_exercises_pagination(mock_uow: MagicMock) -> None:
    """エクササイズ一覧取得時のページネーションが機能することをテストする"""
    mock_exercises = [
        create_mock_exercise(name="Exercise 3", duration=30),
    ]

    # find_allがモックのエクササイズリストを返すように設定
    mock_uow.exercises.find_all.return_value = mock_exercises

    response = client.get("/exercises?skip=10&limit=1")

    assert response.status_code == 200
    response_json = response.json()
    assert len(response_json) == 1
    assert response_json[0]["name"] == "Exercise 3"

    # Unit of Workのメソッドが適切に呼び出されたか確認
    mock_uow.exercises.find_all.assert_called_once_with(skip=10, limit=1)


# GET /exercises/{exercise_id} のテスト
@pytest.mark.asyncio
async def test_get_exercise_by_id_success(mock_uow: MagicMock) -> None:
    """指定されたIDのエクササイズが正常に取得されることをテストする"""
    exercise_id = str(uuid.uuid4())
    mock_exercise = create_mock_exercise(exercise_id=exercise_id, name="Specific Exercise")

    # find_by_idがモックのエクササイズを返すように設定
    mock_uow.exercises.find_by_id.return_value = mock_exercise

    response = client.get(f"/exercises/{exercise_id}")

    assert response.status_code == 200
    response_json = response.json()
    assert response_json["id"] == exercise_id
    assert response_json["name"] == "Specific Exercise"

    # Unit of Workのメソッドが適切に呼び出されたか確認
    mock_uow.exercises.find_by_id.assert_called_once_with(exercise_id)


@pytest.mark.asyncio
async def test_get_exercise_by_id_not_found(mock_uow: MagicMock) -> None:
    """存在しないIDのエクササイズ取得時に404エラーが返されることをテストする"""
    exercise_id = str(uuid.uuid4())

    # find_by_idがNoneを返すように設定(見つからない)
    mock_uow.exercises.find_by_id.return_value = None

    response = client.get(f"/exercises/{exercise_id}")

    assert response.status_code == 404
    assert response.json() == {"detail": "Exercise not found"}

    # Unit of Workのメソッドが適切に呼び出されたか確認
    mock_uow.exercises.find_by_id.assert_called_once_with(exercise_id)

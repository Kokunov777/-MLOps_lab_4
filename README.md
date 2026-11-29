# Лабораторная работа 4 (вариант 11): MLOps-цикл для классификации дохода Adult

Windows-адаптация методички, написанной для Ubuntu. Все пути строятся через `pathlib`, команды приведены для PowerShell.

## 1. Окружение Windows

```powershell
cd D:\NGTU\4_Kyrs\6_semestr\II_interface\new_lab_4\mlops_lab
py -0                                  # доступные интерпретаторы
py -V:Astral/CPython3.12.16 -m venv .venv
.\.venv\Scripts\Activate.ps1            # вместо source .venv/bin/activate
python -m pip install -r requirements.txt
python -m pip check
python -m pip freeze > requirements.lock.txt
```

Отличия от Ubuntu: нет `sudo`; активация через `Scripts\Activate.ps1`; переменные
окружения задаются через `$env:NAME = 'value'`; вместо `curl` в PowerShell
(алиас `Invoke-WebRequest`) используется `curl.exe`; разделитель путей `\`, но
в коде везде `pathlib`, поэтому он рабочий и в Linux-контейнере.
Разработка велась в Visual Studio Code; снимки редактора с исходным кодом и
встроенным терминалом Command Prompt (`cmd.exe`) сохранены в `screenshots\vscode_*.png`.
Для воспроизводимого показа терминала используется задача `folderOpen` в
`.vscode\tasks.json` (команды только для чтения: `curl /health`, справка `train.py`,
`docker compose config`); профиль cmd задан в `.vscode\settings.json`.

## 2. Данные

Оригинальные файлы UCI Adult скопированы в `data\raw`: `adult.data` (32 561
строка), `adult.test` (16 281 строка, первая служебная строка пропускается),
`adult.names`. 14 признаков, целевая переменная `income` (0 = `<=50K`,
1 = `>50K`). `?` читается как NaN, метки `>50K.` нормализуются. Train и
validation — стратифицированное разбиение `adult.data` 80/20 с `random_state=42`.
Финальный test — официальный `adult.test`, который не используется при выборе
модели. Источник: https://archive.ics.uci.edu/dataset/2/adult

## 3. Полный цикл (терминал A — сервер, терминал B — обучение)

```powershell
# Терминал A
.\scripts\start_mlflow.ps1
# откройте http://127.0.0.1:5000 в браузере

# Терминал B
$env:MLFLOW_TRACKING_URI = 'http://127.0.0.1:5000'
curl.exe -f http://127.0.0.1:5000/health
.\.venv\Scripts\python.exe .\scripts\run_experiments.ps1  # лучше: powershell -File .\scripts\run_experiments.ps1
```

Восемь запусков сравниваются по `val_f1_macro`. Затем регистрируются две версии
(лучшая и модель для демонстрации обновления) и назначается champion:

```powershell
python src\train.py --algorithm <alg> ... --register   # выписать REGISTERED_VERSION
python src\promote.py --version <лучшая>
python src\export_model.py
python src\evaluate.py
```

## 4. Локальная проверка API до Docker

```powershell
python -m uvicorn app:app --app-dir src --host 127.0.0.1 --port 8000
# во втором терминале:
python src\check_api.py
curl.exe http://127.0.0.1:8000/health
curl.exe http://127.0.0.1:8000/metadata
curl.exe -X POST http://127.0.0.1:8000/predict -H "Content-Type: application/json" --data-binary @sample_request.json
```

## 5. Docker (на машине с Docker Desktop / Docker Engine)

```powershell
docker version
docker build -t adult-income-api:v1 .
docker image inspect adult-income-api:v1 --format '{{.Id}}'
docker run -d --name adult-income-api -p 127.0.0.1:8000:8000 adult-income-api:v1
docker ps
docker logs adult-income-api
python src\check_api.py

# обновление: promote -> export -> build v2 -> stop/rm/run v2
# откат: stop/rm/run adult-income-api:v1; promote старой версии; export_model.py

# compose
docker compose up -d --build
docker compose ps
curl.exe http://127.0.0.1:8000/health
docker compose down
```

В Docker Compose нет `sudo`; `IMAGE_TAG` задаётся так:
`$env:IMAGE_TAG = 'compose-demo'; docker compose up -d --build`.

> Фактическое выполнение: Docker Desktop 4.100.1 установлен через
> `winget install --id Docker.DockerDesktop --exact --scope machine`
> (потребовалось подтверждение UAC), после включения WSL 2 и перезагрузки
> движок Docker 29.9.3 заработал. Команды этого раздела выполнены реально:
> собраны образы `adult-income-api:v1`/`:v2`, контейнер и Compose-сервис
> проходили healthcheck, `check_api.py` дал 8 PASS из 8, обновление и откат
> подтверждены через `/metadata`. Логи: `logs/docker_*.txt`.

## 6. Воспроизводимость

`requirements.txt` (прямые зависимости), `requirements.lock.txt` (полный
freeze), `dataset_sha256` в тегах каждого run, `split.json` в артефактах,
`logs/experiment_results.jsonl`, `logs/api_check_results.json`.

## 7. Что исправлено относительно Wine-примера из PDF

* `load_wine()` заменён на чтение локальных `adult.data`/`adult.test`;
* числовые и категориальные признаки обрабатываются отдельно в
  `ColumnTransformer`, `OneHotEncoder(handle_unknown="ignore", min_frequency=5)`
  обучается только на train; `?` → NaN до разбиения как missing marker;
* `list[dict[str, float]]` в API заменён на `dict[str, Any]` с ручной проверкой:
  категории — строки, числа — конечные float, `?`/`null` — пропуски;
* модель загружается из `MODEL_DIR` с fallback на локальную папку (в Linux =
  `/app/exported_model`, на Windows = `./exported_model`);
* абсолютные пути через `Path(__file__).resolve().parents[1]`, чтобы скрипты
  работали из любого текущего каталога;
* `evaluate.py` загружает `exported_model` по абсолютному пути;
* добавлены Windows PowerShell-скрипты и `curl.exe` в командах.

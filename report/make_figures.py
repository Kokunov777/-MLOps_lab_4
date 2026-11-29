"""Генерация рисунков-листингов из реально сохранённых логов терминала.

Это не имитация скриншота: на рисунок наносится дословный вывод команд,
сохранённый в logs/*.txt во время выполнения работы.
"""
from pathlib import Path

from PIL import Image, ImageDraw, ImageFont

ROOT = Path(__file__).resolve().parents[1]
FIG = ROOT / "screenshots"
FIG.mkdir(exist_ok=True)

FONT_CANDIDATES = [
    r"C:\Windows\Fonts\consola.ttf",
    r"C:\Windows\Fonts\consolab.ttf",
    r"C:\Windows\Fonts\cour.ttf",
]
FONT = next((ImageFont.truetype(p, 16) for p in FONT_CANDIDATES if Path(p).exists()), ImageFont.load_default())
FONT_TITLE = ImageFont.truetype(FONT_CANDIDATES[0], 20) if Path(FONT_CANDIDATES[0]).exists() else FONT


def render(name: str, title: str, text: str, max_lines: int = 32):
    lines = text.replace("\r\n", "\n").split("\n")
    if len(lines) > max_lines:
        lines = lines[:max_lines] + ["... (полный вывод в logs/)"]
    width = 1180
    line_height = 21
    height = 62 + line_height * len(lines)
    image = Image.new("RGB", (width, height), (15, 22, 30))
    draw = ImageDraw.Draw(image)
    draw.rectangle([0, 0, width, 44], fill=(35, 52, 70))
    draw.text((16, 10), title, font=FONT_TITLE, fill=(225, 235, 245))
    for i, line in enumerate(lines):
        draw.text((16, 54 + i * line_height), line[:150], font=FONT, fill=(180, 240, 190))
    image.save(FIG / name)


def from_log(name, title, log_file, max_lines=32):
    path = ROOT / "logs" / log_file
    if path.exists():
        render(name, title, path.read_text(encoding="utf-8", errors="replace"), max_lines)


from_log("fig_env.png", "PowerShell: версии Python и пакетов", "env.txt", 16)
from_log("fig_mlflow.png", "PowerShell: запуск MLflow и /health", "mlflow_health.txt", 14)
from_log("fig_experiments.png", "PowerShell: восемь запусков (val_f1_macro)", "experiments_summary.txt", 24)
from_log("fig_registry.png", "PowerShell: регистрация версий и alias champion", "registry.txt", 18)
from_log("fig_export.png", "PowerShell: экспорт модели и финальная оценка", "export_evaluate.txt", 22)
from_log("fig_api.png", "PowerShell: проверка API (корректные запросы)", "api_check.txt", 20)
from_log("fig_invalid.png", "PowerShell: некорректные запросы -> 422", "api_invalid.txt", 20)

def combined(name: str, title: str, log_files: list[str], max_lines: int = 28):
    chunks = []
    for log_file in log_files:
        path = ROOT / "logs" / log_file
        if path.exists():
            chunks.append(f"### {log_file}\n" + path.read_text(encoding="utf-8", errors="replace"))
    if chunks:
        render(name, title, "\n".join(chunks), max_lines)


combined(
    "fig_docker_commands.png",
    "Windows PowerShell: реальная сборка, запуск и проверка Docker-образа",
    ["docker_build.txt", "docker_run_v1.txt", "docker_check_api.txt"],
    30,
)
combined(
    "fig_compose_commands.png",
    "Windows PowerShell: реальный запуск Docker Compose и healthcheck",
    ["docker_compose.txt"],
    30,
)
combined(
    "fig_update.png",
    "Windows PowerShell: обновление v1 -> v2 (реальный вывод)",
    ["docker_update_stage.txt", "docker_update_verify.txt"],
    26,
)
combined(
    "fig_rollback.png",
    "Windows PowerShell: откат v2 -> v1 (реальный вывод)",
    ["docker_rollback_verify.txt"],
    24,
)
print("Фигуры созданы:", ", ".join(sorted(p.name for p in FIG.glob("fig_*.png"))))
